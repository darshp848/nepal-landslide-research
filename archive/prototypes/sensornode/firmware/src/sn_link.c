#include "sn_link.h"

#include <string.h>

#define NVM_MAGIC 0x534E3031u /* "SN01" */

/* Random delays keep units from sending together. Neighbours must not draw alike, although they
 * differ only in a small number, so every draw is mixed well, and with the unit's own clock. */
static uint32_t rnd(sn_link_t *l, uint32_t now, uint32_t below)
{
    l->rng += 0x9E3779B9u;
    uint32_t z = l->rng ^ (now * 0x5D588B65u);
    z = (z ^ (z >> 16)) * 0x85EBCA6Bu;
    z = (z ^ (z >> 13)) * 0xC2B2AE35u;
    return (z ^ (z >> 16)) % below;
}

static int peer_slot(uint8_t src)
{
    if (src == SN_GATEWAY_ID) {
        return 0;
    }
    return src >= 1 && src < SN_PEERS ? src : -1;
}

void sn_link_init(sn_link_t *l, const sn_hal_t *hal, uint8_t net, uint8_t id, const uint8_t *key,
                  uint8_t hops, bool relay)
{
    memset(l, 0, sizeof *l);
    l->hal = hal;
    l->key = key;
    l->net = net;
    l->id = id;
    l->hops = hops;
    l->relay = relay;
    if (!hal->nvm_read(hal->ctx, &l->nvm, sizeof l->nvm) || l->nvm.magic != NVM_MAGIC) {
        memset(&l->nvm, 0, sizeof l->nvm);
        l->nvm.magic = NVM_MAGIC;
    }
    l->nvm.boot++;
    l->unstored = !hal->nvm_write(hal->ctx, &l->nvm, sizeof l->nvm);
    l->rng = id * 0x6C078965u + l->nvm.boot * 0x2545F491u;
}

static sn_tx_t *free_slot(sn_link_t *l)
{
    sn_tx_t *relay = NULL;
    for (int i = 0; i < SN_TXQ; i++) {
        if (!l->q[i].used) {
            return &l->q[i];
        }
        relay = l->q[i].raw ? &l->q[i] : relay;
    }
    l->dropped++;
    return relay; /* our own news is worth more than a copy of someone else's */
}

bool sn_link_pending(const sn_link_t *l)
{
    for (int i = 0; i < SN_TXQ; i++) {
        if (l->q[i].used) {
            return true;
        }
    }
    return false;
}

void sn_link_send(sn_link_t *l, const sn_msg_t *m, bool wake, const sn_when_t *when, uint32_t now)
{
    sn_tx_t *t = NULL;
    for (int i = 0; i < SN_TXQ && t == NULL; i++) { /* newer news replaces the same kind of old news */
        if (l->q[i].used && !l->q[i].raw && l->q[i].msg.type == m->type &&
            (m->type == SN_T_VOTE || m->type == SN_T_STATE) &&
            ((l->q[i].msg.flags ^ m->flags) & SN_F_TEST) == 0) {
            t = &l->q[i];
            wake = wake || t->wake;
        }
    }
    const bool replace = t != NULL;
    t = replace ? t : free_slot(l);
    if (t == NULL) {
        return;
    }
    /* A new random delay each time: two units whose cycles fall together collide once, not for ever. */
    const uint32_t due = replace ? t->due_ms : now + rnd(l, now, 400);
    memset(t, 0, sizeof *t);
    t->used = true;
    t->wake = wake;
    t->due_ms = due;
    if (when != NULL) {
        t->when = *when;
    }
    t->msg = *m;
}

static uint16_t ago_ds(bool has, uint32_t end_ms, uint32_t then_ms)
{
    uint32_t v = (end_ms - then_ms + 50u) / 100u;
    return !has ? SN_NONE_U16 : v > 65534u ? 65534u : (uint16_t)v;
}

static void finish(sn_link_t *l, sn_tx_t *t, uint32_t end_ms, uint8_t out[SN_FRAME_LEN])
{
    sn_msg_t *m = &t->msg;
    const uint16_t onset = ago_ds(t->when.has_onset, end_ms, t->when.onset_ms);
    if (m->type == SN_T_VOTE) {
        m->u.vote.onset_ago_ds = onset;
        m->u.vote.rise_ago_ds = ago_ds(t->when.has_rise, end_ms, t->when.rise_ms);
    } else if (m->type == SN_T_STATE) {
        m->u.state.onset_ago_ds = onset;
    }
    m->net = l->net;
    m->src = l->id;
    m->hops_done = 0;
    m->hops_left = l->hops;
    m->boot = l->nvm.boot;
    m->seq = l->seq++;
    sn_msg_encode(m, l->key, out);
}

void sn_link_poll(sn_link_t *l, uint32_t now)
{
    sn_tx_t *t = NULL;
    if (l->unstored && now - l->store_ms >= 60000u) { /* else the neighbours refuse everything after the next start */
        l->store_ms = now;
        l->unstored = !l->hal->nvm_write(l->hal->ctx, &l->nvm, sizeof l->nvm);
    }
    for (int i = 0; i < SN_TXQ; i++) {
        sn_tx_t *q = &l->q[i];
        if (q->used && (int32_t)(now - q->due_ms) >= 0 &&
            (t == NULL || (int32_t)(q->due_ms - t->due_ms) < 0)) {
            t = q;
        }
    }
    if (t == NULL) {
        return;
    }
    if (l->hal->radio_busy(l->hal->ctx)) {
        /* Everyone who waits for the same long frame starts again after it. A wide spread keeps
         * two of them from starting within the few ms in which neither can hear the other. */
        t->due_ms = now + 60u + rnd(l, now, 900);
        return;
    }
    uint32_t air = l->hal->radio_airtime_ms(l->hal->ctx, SN_FRAME_LEN, t->wake);
    uint8_t out[SN_FRAME_LEN];
    if (t->raw) {
        memcpy(out, t->frame, sizeof out);
        (void)sn_msg_relay(out, l->key, now + air - t->rx_ms);
    } else {
        finish(l, t, now + air, out);
    }
    if (l->hal->radio_send(l->hal->ctx, out, sizeof out, t->wake)) {
        l->airtime_ms += air;
        l->sent++;
        l->relayed += t->raw ? 1 : 0;
    }
    t->used = false;
}

static bool fresh(sn_link_t *l, int slot, uint16_t boot, uint16_t seq)
{
    sn_seen_t *s = &l->seen[slot];
    if ((int16_t)(boot - l->nvm.peer_boot[slot]) < 0) {
        return false; /* recorded before the sender's last known restart */
    }
    if (!s->known || boot != s->boot) {
        s->known = true;
        s->boot = boot;
        s->seq = seq;
        s->window = 1;
        if (boot != l->nvm.peer_boot[slot]) {
            l->nvm.peer_boot[slot] = boot;
            (void)l->hal->nvm_write(l->hal->ctx, &l->nvm, sizeof l->nvm);
        }
        return true;
    }
    int16_t ahead = (int16_t)(seq - s->seq);
    if (ahead > 0) {
        s->window = ahead >= 32 ? 1u : (s->window << ahead) | 1u;
        s->seq = seq;
        return true;
    }
    if (ahead <= -32 || ((s->window >> -ahead) & 1u) != 0) {
        return false;
    }
    s->window |= 1u << -ahead;
    return true;
}

bool sn_link_receive(sn_link_t *l, const uint8_t *buf, int len, sn_msg_t *m, uint32_t now)
{
    if (!sn_msg_decode(buf, len, l->key, m) || m->net != l->net || peer_slot(m->src) < 0) {
        l->rejected++;
        return false;
    }
    if (m->src == l->id || !fresh(l, peer_slot(m->src), m->boot, m->seq)) {
        return false; /* our own echo, a duplicate through another path, or a replay */
    }
    if (l->relay && m->hops_left > 0) {
        sn_tx_t *t = free_slot(l);
        if (t != NULL) {
            memset(t, 0, sizeof *t);
            memcpy(t->frame, buf, SN_FRAME_LEN);
            t->used = t->raw = true;
            t->rx_ms = now;
            /* Wake sleepers at most once a minute. Whoever heard the first copy of a vote
             * stays awake, and too many long frames would jam the channel for all. */
            t->wake = !l->woke || now - l->woke_ms > 60000u;
            if (t->wake) {
                l->woke = true;
                l->woke_ms = now;
            }
            t->due_ms = now + 100u + (uint32_t)(l->id & 7u) * 120u + rnd(l, now, 300);
        }
    }
    return true;
}
