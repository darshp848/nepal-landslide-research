#include "sn_vote.h"

#include <string.h>

static uint32_t gap(uint32_t a, uint32_t b)
{
    int32_t d = (int32_t)(a - b);
    return (uint32_t)(d < 0 ? -d : d);
}

void sn_vote_init(sn_net_t *n, const sn_vote_cfg_t *cfg, uint8_t self)
{
    memset(n, 0, sizeof *n);
    n->cfg = *cfg;
    n->self = self;
    n->speed_dmps = SN_NONE_U16;
}

static sn_ballot_t *ballot(sn_net_t *n, uint8_t unit)
{
    return unit >= 1 && unit <= n->cfg.n_units ? &n->b[unit - 1] : NULL;
}

void sn_vote_heard(sn_net_t *n, uint8_t unit, uint8_t flags, uint32_t now)
{
    sn_ballot_t *b = ballot(n, unit);
    if (b != NULL) {
        b->heard = (flags & SN_F_SHUTDOWN) == 0;
        b->active = b->active && b->heard; /* it said goodbye: its silence means nothing */
        b->heard_ms = now;
        b->flags = flags;
    }
}

void sn_vote_cast(sn_net_t *n, uint8_t unit, const sn_cast_t *v, uint32_t now)
{
    sn_ballot_t *b = ballot(n, unit);
    if (b == NULL) {
        return;
    }
    const uint8_t ev = v->evidence;
    b->active = (ev & (SN_E_SHAKE | SN_E_STRONG)) != 0;
    b->lost_after_ms = sn_vote_patience_ms(v->duration_s, v->relayed);
    if (b->active && v->has_onset) {
        if (!b->shake || gap(v->onset_ms, b->onset_ms) > 5000) { /* a new episode */
            b->strong = b->long_run = b->echo = false;
            b->mute_shake = b->mute_shake && (int32_t)(v->onset_ms - b->mute_ms) <= 0;
            b->onset_ms = v->onset_ms;
            b->max_rms_dums = 0;
        }
        b->shake = true;
        b->shake_ms = now;
        if (v->rms_dums > b->max_rms_dums) {
            b->max_rms_dums = v->rms_dums;
        }
        if ((ev & SN_E_STRONG) != 0) {
            b->strong = true;
            b->strong_ms = now;
        }
        if ((ev & SN_E_LONG) != 0) {
            b->long_run = true;
            b->long_ms = now;
        }
    }
    if ((ev & SN_E_RISE) != 0) {
        if (!b->rise || now - b->rise_ms > n->cfg.latch_ms) {
            b->rise = true;
            b->rise_sharp = v->has_rise;
            b->rise_first_ms = v->has_rise ? v->rise_ms : now;
            b->max_rise_cm = 0;
        }
        b->rise_ms = now;
        if (v->rise_cm > b->max_rise_cm) {
            b->max_rise_cm = v->rise_cm;
        }
    } else {
        b->mute_rise = false;
    }
    if ((ev & SN_E_ECHO_LOST) != 0) {
        b->echo = true;
        b->echo_ms = now;
    }
}

void sn_vote_adopt(sn_net_t *n, uint32_t now)
{
    n->adopted = true;
    n->adopted_ms = now;
}

void sn_vote_cancel(sn_net_t *n, uint32_t now)
{
    for (int i = 0; i < n->cfg.n_units; i++) {
        sn_ballot_t *b = &n->b[i];
        b->shake = b->strong = b->long_run = b->rise = b->echo = b->active = false;
        b->mute_shake = b->mute_rise = true;
        b->mute_ms = now;
    }
    n->alarm_latched = n->adopted = false;
    n->state = SN_NORMAL;
    n->reason = SN_R_CANCELLED;
}

/* Did the evidence go on for at least `ms` after the start? A start in the future did not. */
static bool lasted(uint32_t start_ms, uint32_t seen_ms, uint32_t ms)
{
    return (int32_t)(seen_ms - start_ms) >= (int32_t)ms;
}

/* Smallest delay between two units that can be told from "at the same time". */
static uint32_t common_window(const sn_net_t *n, int i, int j)
{
    uint32_t w = gap(n->cfg.pos_m[i], n->cfg.pos_m[j]) * 1000u / n->cfg.v_max_mps;
    return w < n->cfg.common_min_ms ? n->cfg.common_min_ms : w;
}

static bool same_start(const sn_net_t *n, int i, int j)
{
    return gap(n->b[i].onset_ms, n->b[j].onset_ms) <= common_window(n, i, j);
}

/* Speed and direction from the outermost two units marked in `use`, by the moment the
 * surface rose or, if that is not known, by the moment the shaking began. */
static void track(sn_net_t *n, const bool *use, bool by_rise)
{
    int up = -1, down = -1;
    for (int i = 0; i < n->cfg.n_units; i++) {
        if (use[i]) {
            up = up < 0 ? i : up;
            down = i;
        }
    }
    if (up < 0 || up == down) {
        return;
    }
    const sn_ballot_t *a = &n->b[up], *b = &n->b[down];
    const int32_t dt = by_rise ? (int32_t)(b->rise_first_ms - a->rise_first_ms)
                               : (int32_t)(b->onset_ms - a->onset_ms);
    const uint32_t size = (uint32_t)(dt < 0 ? -dt : dt);
    /* Rises are timed to a second, so for them only a tie counts as "together". */
    if (size <= (by_rise ? 2000u : common_window(n, up, down))) {
        n->direction = SN_DIR_TOGETHER;
        return;
    }
    n->direction = dt > 0 ? SN_DIR_DOWNSTREAM : SN_DIR_UPSTREAM;
    const uint32_t v = (uint32_t)(n->cfg.pos_m[down] - n->cfg.pos_m[up]) * 10000u / size;
    if (dt > 0 && v >= 5) {
        n->speed_dmps = v > 65534u ? 65534u : (uint16_t)v;
    }
}

/* More pairs of units began to shake in upstream order than in downstream order. */
static bool moves_upstream(const sn_net_t *n, const bool *shake)
{
    int up = 0, down = 0;
    for (int i = 0; i < n->cfg.n_units; i++) {
        for (int j = i + 1; j < n->cfg.n_units; j++) {
            if (shake[i] && shake[j] && !same_start(n, i, j)) {
                if ((int32_t)(n->b[j].onset_ms - n->b[i].onset_ms) > 0) {
                    down++;
                } else {
                    up++;
                }
            }
        }
    }
    return up > down;
}

void sn_vote_eval(sn_net_t *n, uint32_t now)
{
    const sn_vote_cfg_t *c = &n->cfg;
    bool fresh[SN_MAX_UNITS] = { false }, common[SN_MAX_UNITS] = { false };
    bool shake[SN_MAX_UNITS] = { false }, sharp[SN_MAX_UNITS] = { false };
    uint32_t hold[SN_MAX_UNITS];
    unsigned firm_count = 0, votes = 0, rises = 0, alive_peers = 0, level = 0, timed = 0;
    bool common_seen = false;

    n->flow_mask = n->suspect_mask = n->alive_mask = 0;
    n->has_onset = false;
    n->max_rise_cm = n->max_rms_dums = 0;
    n->direction = SN_DIR_UNKNOWN;
    n->speed_dmps = SN_NONE_U16;

    for (int i = 0; i < c->n_units; i++) {
        const sn_ballot_t *b = &n->b[i];
        fresh[i] = b->shake && !b->mute_shake && now - b->shake_ms < c->latch_ms;
        const bool rise = b->rise && !b->mute_rise && now - b->rise_ms < c->latch_ms;
        const bool echo = fresh[i] && b->echo && now - b->echo_ms < c->latch_ms;
        level += rise || echo ? 1 : 0;
        sharp[i] = rise && b->rise_sharp;
        timed += sharp[i] ? 1 : 0;
    }
    for (int i = 0; i < c->n_units; i++) {
        const sn_ballot_t *b = &n->b[i];
        bool big = b->max_rms_dums >= c->big_dums;
        for (int j = 0; fresh[i] && j < c->n_units; j++) {
            if (j != i && fresh[j] && same_start(n, i, j)) {
                common[i] = common_seen = true;
                big = big || n->b[j].max_rms_dums >= c->big_dums;
            }
        }
        /* Evidence seen after the hold counts even if the start was shared. */
        hold[i] = big ? c->hold_big_ms : c->hold_ms;
        shake[i] = fresh[i] && (!common[i] || lasted(b->onset_ms, b->shake_ms, hold[i]));
    }
    track(n, fresh, false);
    if (timed >= 2) {
        track(n, sharp, true);
    }
    const bool upstream = level == 0 && moves_upstream(n, shake);

    for (int i = 0; i < c->n_units; i++) {
        const sn_ballot_t *b = &n->b[i];
        const uint8_t bit = (uint8_t)(1u << i);
        const bool self = i + 1 == n->self;
        if (self || (b->heard && now - b->heard_ms < c->alive_ms)) {
            n->alive_mask |= bit;
            alive_peers += self ? 0 : 1;
        }
        const bool shook = shake[i] && !upstream;
        const bool strong = shook && b->strong && now - b->strong_ms < c->latch_ms &&
                            (!common[i] || lasted(b->onset_ms, b->strong_ms, hold[i]));
        const bool rise = b->rise && !b->mute_rise && now - b->rise_ms < c->latch_ms;
        const bool echo = b->echo && now - b->echo_ms < c->latch_ms;
        const bool lone_long = b->long_run && now - b->long_ms < c->latch_ms &&
                               (b->flags & SN_F_LEVEL_OK) == 0;
        const bool lost = !self && b->active && b->max_rms_dums >= c->lost_dums &&
                          now - b->heard_ms >= b->lost_after_ms;
        const bool firm = strong || (shook && (rise || echo || lone_long || lost));

        if (firm) {
            n->flow_mask |= bit;
            firm_count++;
        } else if (shook || rise) {
            n->suspect_mask |= bit;
        }
        votes += firm || shook || rise ? 1 : 0;
        rises += rise ? 1 : 0;
        if (shook || rise) {
            uint32_t start = shook ? b->onset_ms : b->rise_first_ms;
            if (!n->has_onset || (int32_t)(start - n->onset_ms) < 0) {
                n->onset_ms = start;
            }
            n->has_onset = true;
            if (rise && b->max_rise_cm > 0 && (uint16_t)b->max_rise_cm > n->max_rise_cm) {
                n->max_rise_cm = (uint16_t)b->max_rise_cm;
            }
            if (b->max_rms_dums > n->max_rms_dums) {
                n->max_rms_dums = b->max_rms_dums;
            }
        }
    }

    if (votes >= 2 && (firm_count >= 1 || rises >= 2)) {
        n->alarm_latched = true;
        n->alarm_ms = now;
    }
    n->alarm_latched = n->alarm_latched && now - n->alarm_ms < c->alarm_hold_ms;
    n->adopted = n->adopted && now - n->adopted_ms < c->alarm_hold_ms;

    if (n->alarm_latched || n->adopted) {
        n->state = SN_ALARM;
        n->reason = SN_R_AGREE;
    } else if (votes > 0) {
        n->state = SN_WATCH;
        n->reason = votes >= 2                              ? SN_R_SOFT
                    : firm_count > 0 && alive_peers == 0 ? SN_R_SINGLE_ALONE
                                                         : SN_R_SINGLE;
    } else if (upstream || common_seen) {
        n->state = SN_WATCH;
        n->reason = upstream ? SN_R_UPSTREAM : SN_R_COMMON;
    } else {
        n->state = SN_NORMAL;
        n->reason = n->reason == SN_R_CANCELLED ? SN_R_CANCELLED : SN_R_NONE;
    }
}
