#include "sn_gate.h"

#include <string.h>

#include "sn_vote.h"

#define START_LIMIT_MS (35u * 60000u)  /* before the first HEALTH tells the interval */
#define SHAKEN_BEFORE_MS 300000u       /* silence this soon after shaking is a clue */
#define STATE_KEEP_MS (3u * 60000u)    /* WATCH and ALARM are repeated at least once a minute */

void sn_gate_init(sn_gate_t *g)
{
    memset(g, 0, sizeof *g);
    for (int i = 0; i < SN_GATE_UNITS; i++) {
        g->u[i].rms_dums = SN_NONE_U16;
    }
}

bool sn_gate_on_msg(sn_gate_t *g, const sn_msg_t *m, uint32_t now)
{
    if (m->src < 1 || m->src > SN_GATE_UNITS) {
        return false;
    }
    sn_unit_view_t *u = &g->u[m->src - 1];
    const bool back = u->silent;
    if (!u->known) {
        u->known = true;
        u->base_ms = START_LIMIT_MS;
    }
    u->silent = false;
    u->gone = SN_GONE_NOT;
    u->heard_ms = now;
    u->flags = m->flags;
    u->shutdown = (m->flags & SN_F_SHUTDOWN) != 0;
    if (u->vote != SN_VOTE_NONE && (int32_t)(now - u->vote_until_ms) > 0) {
        u->vote = SN_VOTE_NONE; /* the end of the episode got lost */
    }
    const bool drill = (m->flags & SN_F_TEST) != 0;
    if (m->type == SN_T_HEALTH) {
        u->faults = m->u.health.faults;
        u->batt_mv = m->u.health.batt_mv;
        u->base_ms = 3u * 1000u * m->u.health.next_s + 10000u;
        u->limit_ms = u->base_ms;
        if (u->rms_dums == SN_NONE_U16) {
            u->rms_dums = m->u.health.background_dums;
        }
    } else if (m->type == SN_T_VOTE) {
        u->rms_dums = m->u.vote.rms_dums;
        u->background_dums = m->u.vote.background_dums;
        u->vote = drill ? (uint8_t)SN_VOTE_NONE : m->u.vote.vote;
        u->vote_until_ms = now + sn_vote_patience_ms(m->u.vote.duration_s, m->hops_done > 0);
        const uint16_t ago = m->u.vote.onset_ago_ds != SN_NONE_U16 ? m->u.vote.onset_ago_ds : m->u.vote.rise_ago_ds;
        u->has_onset = ago != SN_NONE_U16;
        u->onset_ms = now - (u->has_onset ? ago * 100u : 0u);
        const bool shaking = (m->u.vote.evidence & (SN_E_SHAKE | SN_E_STRONG)) != 0;
        if (shaking && !drill) {
            g->shaken = true;
            g->shaken_ms = now;
        }
        u->limit_ms = m->u.vote.evidence == 0 ? u->base_ms
                      : sn_vote_patience_ms(m->u.vote.duration_s, m->hops_done > 0);
    } else if (m->type == SN_T_TEST) {
        u->faults = m->u.test.faults;
        u->batt_mv = m->u.test.batt_mv;
    } else if (m->type == SN_T_STATE && !drill) {
        const bool higher = m->u.state.state >= (uint8_t)g->state;
        if (higher || now - g->state_ms > STATE_KEEP_MS) {
            g->state = (sn_state_t)m->u.state.state;
            g->reason = m->u.state.reason;
            g->state_ms = now;
        }
    }
    return back;
}

uint8_t sn_gate_poll(sn_gate_t *g, uint32_t now)
{
    for (uint8_t i = 0; i < SN_GATE_UNITS; i++) {
        sn_unit_view_t *u = &g->u[i];
        /* After a goodbye there is nothing to wait for. */
        const uint32_t limit = u->shutdown ? 60000u : u->limit_ms > 0 ? u->limit_ms : START_LIMIT_MS;
        if (!u->known || u->silent || now - u->heard_ms <= limit) {
            continue;
        }
        const bool shaken = g->shaken && ((int32_t)(g->shaken_ms - u->heard_ms) >= 0 ||
                                          u->heard_ms - g->shaken_ms < SHAKEN_BEFORE_MS);
        u->silent = true;
        u->gone = u->shutdown                         ? SN_GONE_BATTERY
                  : shaken                            ? SN_GONE_AFTER_SHAKING
                  : (u->flags & SN_F_BATT_LOW) != 0 ? SN_GONE_BATTERY_LOW
                                                      : SN_GONE_SUDDEN;
        return (uint8_t)(i + 1u);
    }
    if (g->state != SN_NORMAL && now - g->state_ms > STATE_KEEP_MS) {
        g->state = SN_NORMAL;
        g->reason = SN_R_NONE;
    }
    return 0;
}

const char *sn_gone_text(sn_gone_t g)
{
    static const char *const t[] = { "no", "battery", "battery_low", "after_shaking", "sudden" };
    return t[g <= SN_GONE_SUDDEN ? g : 0];
}
