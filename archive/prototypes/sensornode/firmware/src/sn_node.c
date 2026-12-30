#include "sn_node.h"

#include <string.h>

#define GEO_FAULTS (SN_FAULT_ADC | SN_FAULT_GEO_OPEN | SN_FAULT_GEO_SHORT | SN_FAULT_GEO_STUCK | SN_FAULT_GEO_NOISY)
#define RADAR_FAULTS (SN_FAULT_RADAR_SILENT | SN_FAULT_RADAR_ECHO)

#define FAST_LOCAL_MS 60000u
#define FAST_GROUP_MS 600000u
#define RADAR_EXTRA_MS 2000u /* a radar that says nothing this long after settling is silent */
#define NOISY_AFTER_S 1800u

static bool due(uint32_t now, uint32_t when)
{
    return (int32_t)(now - when) >= 0;
}

static uint16_t to_dums(uint32_t nm)
{
    uint32_t v = nm / 100u; /* nm/s to 0.1 um/s */
    return v > 65534u ? 65534u : (uint16_t)v;
}

static uint8_t flags(const sn_node_t *n)
{
    return (uint8_t)(((n->faults & GEO_FAULTS) == 0 ? SN_F_SEIS_OK : 0) |
                     ((n->faults & RADAR_FAULTS) == 0 ? SN_F_LEVEL_OK : 0) |
                     (n->seis.learning ? SN_F_LEARNING : 0) |
                     (n->hal->battery_mv(n->hal->ctx) < n->cfg.batt_low_mv ? SN_F_BATT_LOW : 0) |
                     (n->seis.clipped ? SN_F_CLIPPED : 0));
}

static uint16_t distance_cm(const sn_node_t *n)
{
    return n->level.distance_mm < 0 || (n->faults & RADAR_FAULTS) != 0
               ? SN_NONE_U16 : (uint16_t)(n->level.distance_mm / 10);
}

static void blank(const sn_node_t *n, sn_msg_t *m, uint8_t type)
{
    memset(m, 0, sizeof *m);
    m->type = type;
    m->flags = flags(n);
}

static void receiver_update(sn_node_t *n)
{
    sn_rx_mode_t want = n->off ? SN_RX_OFF : n->fast || n->watch ? SN_RX_CONTINUOUS : SN_RX_DUTY;
    if (want != n->rx_mode) {
        n->rx_mode = want;
        n->hal->radio_rx_mode(n->hal->ctx, want);
    }
}

static void go_fast(sn_node_t *n, uint32_t for_ms)
{
    uint32_t until = n->now + for_ms;
    if (!n->fast || (int32_t)(until - n->fast_until_ms) > 0) {
        n->fast_until_ms = until;
    }
    n->fast = true;
    receiver_update(n);
}

static uint32_t alive_ms(const sn_node_t *n)
{
    return n->watch ? n->cfg.watch_alive_ms : n->cfg.health_ms;
}

static void go_watch(sn_node_t *n, uint32_t for_ms)
{
    const uint32_t until = n->now + for_ms;
    if (!n->watch) {
        n->watch = true;
        n->health_due_ms = n->now + (uint32_t)n->cfg.unit * 1500u;
        n->watch_until_ms = until;
    } else if ((int32_t)(until - n->watch_until_ms) > 0) {
        n->watch_until_ms = until;
    }
    receiver_update(n);
}

/* ---- messages ---- */

static void send_health(sn_node_t *n, bool goodbye)
{
    sn_msg_t m;
    blank(n, &m, SN_T_HEALTH);
    m.flags |= goodbye ? SN_F_SHUTDOWN : 0;
    m.u.health.faults = n->faults;
    m.u.health.batt_mv = n->hal->battery_mv(n->hal->ctx);
    m.u.health.temp_c = n->hal->temp_c(n->hal->ctx);
    m.u.health.peers = n->net.alive_mask;
    m.u.health.background_dums = to_dums(sn_seis_background_nm(&n->seis));
    m.u.health.distance_cm = distance_cm(n);
    m.u.health.uptime_h = (uint16_t)((n->now - n->boot_ms) / 3600000u);
    /* Announce the long interval in the last few signs of life of a watch, not in one that
     * could get lost: a missed announcement would make this unit look dead. */
    const bool more = n->watch && n->watch_until_ms - n->now > 4u * n->cfg.watch_alive_ms;
    m.u.health.next_s = (uint16_t)((more ? n->cfg.watch_alive_ms : n->cfg.health_ms) / 1000u);
    m.u.health.fw_major = SN_FW_MAJOR;
    m.u.health.fw_minor = SN_FW_MINOR;
    /* In watch mode the others listen all the time, so the short frame is enough. */
    sn_link_send(&n->link, &m, !n->watch || goodbye, NULL, n->now);
    n->health_due_ms = n->now + alive_ms(n);
}

static void send_vote(sn_node_t *n)
{
    sn_msg_t m;
    blank(n, &m, SN_T_VOTE);
    const uint8_t bit = (uint8_t)(1u << (n->cfg.unit - 1));
    m.u.vote.vote = (n->net.flow_mask & bit) != 0      ? SN_VOTE_FLOW
                    : (n->net.suspect_mask & bit) != 0 ? SN_VOTE_SUSPECT : SN_VOTE_NONE;
    m.u.vote.evidence = n->evidence;
    m.u.vote.rms_dums = to_dums(n->seis.rms_nm);
    m.u.vote.background_dums = to_dums(sn_seis_background_nm(&n->seis));
    m.u.vote.rise_cm = (int16_t)(n->level.rise_now_mm / 10);
    m.u.vote.distance_cm = distance_cm(n);
    m.u.vote.duration_s = (uint16_t)((n->now - n->episode_ms) / 1000u);
    /* The first two votes, then one a minute, carry the long preamble that wakes sleepers. */
    bool wake = n->votes_sent < 2 || n->votes_sent % 12 == 0;
    const sn_when_t when = { .has_onset = n->evidence != 0, .onset_ms = n->onset_ms,
                             .has_rise = n->level.rise && n->level.rise_sharp,
                             .rise_ms = n->level.rise_ms };
    sn_link_send(&n->link, &m, wake, &when, n->now);
    if (n->votes_sent < 255) {
        n->votes_sent++;
    }
}

static void send_state(sn_node_t *n, bool drill, bool wake)
{
    sn_msg_t m;
    blank(n, &m, SN_T_STATE);
    m.u.state.speed_dmps = SN_NONE_U16;
    if (drill) {
        m.flags |= SN_F_TEST;
        m.u.state.state = SN_ALARM;
        m.u.state.reason = SN_R_AGREE;
        m.u.state.alive_mask = n->net.alive_mask;
        sn_link_send(&n->link, &m, true, NULL, n->now);
        return;
    }
    m.u.state.state = (uint8_t)n->net.state;
    m.u.state.reason = (uint8_t)n->net.reason;
    m.u.state.flow_mask = n->net.flow_mask;
    m.u.state.suspect_mask = n->net.suspect_mask;
    m.u.state.alive_mask = n->net.alive_mask;
    m.u.state.direction = (uint8_t)n->net.direction;
    m.u.state.speed_dmps = n->net.speed_dmps;
    m.u.state.max_rise_cm = n->net.max_rise_cm;
    m.u.state.max_rms_dums = n->net.max_rms_dums;
    const sn_when_t when = { .has_onset = n->net.has_onset, .onset_ms = n->net.onset_ms };
    sn_link_send(&n->link, &m, wake, &when, n->now);
}

static void send_test(sn_node_t *n)
{
    sn_msg_t m;
    blank(n, &m, SN_T_TEST);
    m.u.test.faults = n->faults;
    m.u.test.passed = n->faults == 0 ? 1 : 0;
    m.u.test.coil_ohm = n->coil_ohm;
    m.u.test.ring_dmv = n->ring_dmv;
    m.u.test.distance_cm = distance_cm(n);
    m.u.test.batt_mv = n->hal->battery_mv(n->hal->ctx);
    sn_link_send(&n->link, &m, false, NULL, n->now); /* the command has woken everyone */
}

/* Twice, ten seconds apart: nobody confirms a radio message, so any single one can get lost. */
static void report_test(sn_node_t *n)
{
    n->test_left = 2;
    n->test_due_ms = n->now;
}

/* ---- battery ---- */

/* Say goodbye three times, then sleep until the sun has done its work. Without the
 * goodbye an empty battery would look like a unit that the flow has swept away. */
static void battery_poll(sn_node_t *n)
{
    const uint16_t mv = n->hal->battery_mv(n->hal->ctx);
    if (n->off) {
        n->batt_full_s = mv >= n->cfg.batt_on_mv ? (uint16_t)(n->batt_full_s + 1u) : 0;
        return;
    }
    const bool empty = mv < n->cfg.batt_off_mv && !n->fast; /* never leave during an event */
    n->batt_empty_s = !empty ? 0 : n->batt_empty_s < 255 ? (uint8_t)(n->batt_empty_s + 1) : 255;
    if (!empty) {
        n->goodbyes = 0;
    } else if (n->batt_empty_s >= 60u + n->goodbyes * 10u) {
        if (n->goodbyes < 3) {
            send_health(n, true);
            n->goodbyes++;
        } else if (!sn_link_pending(&n->link)) {
            n->off = true;
            n->watch = false;
            n->batt_full_s = 0;
            n->hal->pin_set(n->hal->ctx, SN_PIN_RADAR_POWER, false);
            n->hal->pin_set(n->hal->ctx, SN_PIN_ALARM_OUT, false);
            sn_ads1220_sleep(n->hal);
            receiver_update(n);
        }
    }
}

/* ---- geophone ---- */

/* Coil test: 50 uA through the coil gives its resistance and pushes the mass aside.
 * Switching the current off lets the mass swing, which must give a voltage. */
#define COIL_AVG 35
#define COIL_SETTLE 70
#define UOHM_PER_CODE 610u /* 30.52 nV / 50 uA */

static void coil_test_step(sn_node_t *n, int32_t code)
{
    n->coil_n++;
    switch (n->coil) {
    case SN_COIL_ZERO:
        n->coil_sum += code;
        if (n->coil_n == COIL_AVG) {
            n->coil_zero = (int32_t)(n->coil_sum / COIL_AVG);
            n->coil_sum = 0;
            n->coil_n = 0;
            n->coil = SN_COIL_ON;
            (void)sn_ads1220_set_idac(n->hal, SN_IDAC_50UA);
        }
        break;
    case SN_COIL_ON:
        if (n->coil_n > COIL_SETTLE) {
            n->coil_sum += code;
        }
        if (n->coil_n == COIL_SETTLE + COIL_AVG) {
            n->coil_on = (int32_t)(n->coil_sum / COIL_AVG);
            n->coil_n = 0;
            n->coil_lo = n->coil_hi = 0;
            n->coil = SN_COIL_RING;
            (void)sn_ads1220_set_idac(n->hal, SN_IDAC_OFF);
        }
        break;
    case SN_COIL_RING:
        if (n->coil_n >= 2) { /* the first result straddles the switching */
            int32_t d = code - n->coil_zero;
            n->coil_lo = d < n->coil_lo ? d : n->coil_lo;
            n->coil_hi = d > n->coil_hi ? d : n->coil_hi;
        }
        if (n->coil_n == COIL_AVG) {
            int64_t dc = (int64_t)n->coil_on - n->coil_zero;
            uint32_t ohm = (uint32_t)((uint64_t)(dc < 0 ? -dc : dc) * UOHM_PER_CODE / 1000000u);
            int32_t swing = -n->coil_lo > n->coil_hi ? -n->coil_lo : n->coil_hi;
            uint32_t dmv = (uint32_t)((uint64_t)(uint32_t)swing * 3052u / 10000000u);
            n->coil_ohm = ohm > 65535u ? 65535u : (uint16_t)ohm;
            n->ring_dmv = dmv > 65535u ? 65535u : (uint16_t)dmv;
            n->faults &= (uint8_t)~(SN_FAULT_GEO_OPEN | SN_FAULT_GEO_SHORT | SN_FAULT_GEO_STUCK);
            if (ohm > n->cfg.coil_ohm * 2u) {
                n->faults |= SN_FAULT_GEO_OPEN;
            } else if (ohm < n->cfg.coil_ohm / 2u) {
                n->faults |= SN_FAULT_GEO_SHORT;
            } else if (dmv < n->cfg.ring_dmv / 2u) {
                n->faults |= SN_FAULT_GEO_STUCK;
            }
            n->coil = SN_COIL_IDLE;
            n->coil_due_ms = n->now + n->cfg.coil_test_ms;
            sn_seis_restart_episode(&n->seis);
            if (n->test_wanted) {
                n->test_wanted = false;
                report_test(n);
            }
        }
        break;
    default:
        break;
    }
}

void sn_node_on_sample(sn_node_t *n)
{
    if (n->off) {
        return;
    }
    int32_t code = sn_ads1220_read(n->hal);
    n->now = n->hal->millis(n->hal->ctx);
    n->samples++;
    if (n->coil != SN_COIL_IDLE) {
        coil_test_step(n, code);
        return;
    }
    if (sn_seis_push(&n->seis, code) && n->seis.onset_age_s == 0) {
        n->shake_ms = n->now;
    }
    sn_rec_push(&n->rec, code, n->now);
}

static void supervise_geophone(sn_node_t *n)
{
    const bool silent = n->samples - n->tick_samples < SN_ADC_SPS / 2u;
    const bool stuck = n->seis.same_codes >= SN_ADC_SPS;
    n->tick_samples = n->samples;
    if (silent || stuck) {
        if ((n->faults & SN_FAULT_ADC) == 0) {
            n->faults |= SN_FAULT_ADC;
            n->adc_retry_ms = n->now;
            n->coil = SN_COIL_IDLE;
            sn_seis_restart_episode(&n->seis);
        }
        if (due(n->now, n->adc_retry_ms)) {
            (void)sn_ads1220_start(n->hal);
            n->adc_retry_ms = n->now + 60000u;
        }
    } else if ((n->faults & SN_FAULT_ADC) != 0) {
        n->faults &= (uint8_t)~SN_FAULT_ADC;
        n->coil_due_ms = n->now; /* prove the sensor before trusting it again */
    }

    /* Half an hour of shaking with no other evidence anywhere: a bad cable or a new
     * machine next door, not a flow. Stop voting on it until it goes quiet. */
    const bool alone = n->net.state != SN_ALARM && !n->level.rise;
    n->noisy_s = n->seis.sustained ? n->noisy_s + (alone ? 1u : 0u) : 0u;
    if (n->noisy_s >= NOISY_AFTER_S ||
        (!n->seis.learning && sn_seis_background_nm(&n->seis) > n->cfg.background_max_nm)) {
        n->faults |= SN_FAULT_GEO_NOISY;
    } else if (!n->seis.active && !n->seis.sustained) {
        n->faults &= (uint8_t)~SN_FAULT_GEO_NOISY;
    }

    const bool quiet = !n->seis.active && !n->seis.sustained;
    if (n->coil == SN_COIL_IDLE && (n->faults & SN_FAULT_ADC) == 0 && n->seis.frames >= 5 &&
        due(n->now, n->coil_due_ms) && (quiet || n->test_wanted)) {
        n->coil = SN_COIL_ZERO;
        n->coil_n = 0;
        n->coil_sum = 0;
    }
}

/* ---- level radar ---- */

static void radar_power(sn_node_t *n, bool on)
{
    if (on != n->radar_on) {
        n->hal->pin_set(n->hal->ctx, SN_PIN_RADAR_POWER, on);
        n->radar_on = on;
        n->radar_on_ms = n->radar_ask_ms = n->now;
        n->radar_bytes = 0;
        n->n_readings = 0;
        sn_radar_init(&n->parser, n->cfg.radar);
    }
}

void sn_node_on_radar_byte(sn_node_t *n, uint8_t byte)
{
    int32_t mm;
    n->radar_bytes++;
    if (sn_radar_push(&n->parser, byte, &mm)) {
        if (n->n_readings == 9) {
            memmove(n->reading, n->reading + 1, 8 * sizeof n->reading[0]);
            n->n_readings = 8;
        }
        n->reading[n->n_readings++] = mm;
    }
}

static void radar_verdict(sn_node_t *n, int32_t mm)
{
    if (n->level.valid) {
        n->idle_misses = 0;
        n->same_run = mm == n->last_idle_mm ? (uint8_t)(n->same_run < 255 ? n->same_run + 1 : 255) : 0;
        n->last_idle_mm = mm;
        n->faults &= (uint8_t)~RADAR_FAULTS;
        /* Moving water never gives the same millimetre 120 times in a row. */
        if (n->same_run >= 120) {
            n->faults |= SN_FAULT_RADAR_ECHO;
        }
    } else {
        n->idle_misses = (uint8_t)(n->idle_misses < 255 ? n->idle_misses + 1 : 255);
        if (n->idle_misses >= 5) {
            n->faults &= (uint8_t)~RADAR_FAULTS;
            n->faults |= n->radar_bytes == 0 ? SN_FAULT_RADAR_SILENT : SN_FAULT_RADAR_ECHO;
        }
    }
}

static void radar_poll(sn_node_t *n)
{
    if (n->radar_on && due(n->now, n->radar_ask_ms)) {
        uint8_t q[8];
        size_t len = sn_radar_request(n->cfg.radar, q);
        if (len > 0) {
            n->hal->radar_uart_send(n->hal->ctx, q, len);
        }
        n->radar_ask_ms = n->now + 200u;
    }
    if (n->fast) {
        radar_power(n, true);
        return; /* read out once a second in tick() */
    }
    if (!n->radar_on) {
        if (due(n->now, n->radar_due_ms)) {
            radar_power(n, true);
        }
    } else if ((n->n_readings >= 5 && n->now - n->radar_on_ms >= n->cfg.radar_settle_ms) ||
               n->now - n->radar_on_ms >= n->cfg.radar_settle_ms + RADAR_EXTRA_MS) {
        int32_t mm = sn_median(n->reading, n->n_readings);
        sn_level_update(&n->level, n->now, mm);
        radar_verdict(n, mm);
        radar_power(n, false);
        const bool blind = (n->faults & GEO_FAULTS) != 0;
        uint32_t gap = blind ? n->cfg.radar_idle_blind_ms : n->cfg.radar_idle_ms;
        if ((flags(n) & SN_F_BATT_LOW) != 0) {
            gap *= 5u;
        }
        n->radar_due_ms = n->now + gap;
        if (n->level.high) {
            go_fast(n, FAST_LOCAL_MS); /* look again at once, every second */
        }
    }
}

/* ---- once a second ---- */

static uint8_t gather(const sn_node_t *n)
{
    uint8_t e = 0;
    if ((n->faults & GEO_FAULTS) == 0 && n->coil == SN_COIL_IDLE) {
        e |= n->seis.sustained ? SN_E_SHAKE : 0;
        e |= n->seis.strong ? SN_E_SHAKE | SN_E_STRONG : 0;
        e |= n->seis.long_run ? SN_E_LONG : 0;
    }
    e |= n->level.rise ? SN_E_RISE : 0;
    if ((e & SN_E_SHAKE) != 0 && n->level.lost && n->level_before_shake) {
        e |= SN_E_ECHO_LOST;
    }
    return e;
}

static void tick(sn_node_t *n)
{
    supervise_geophone(n);

    if (n->seis.active || n->level.high) {
        if (!n->fast && n->seis.active) { /* was the radar good just before the shaking? */
            n->level_before_shake = n->level.has_baseline && (n->faults & RADAR_FAULTS) == 0;
        }
        go_fast(n, FAST_LOCAL_MS);
    }
    if (n->seis.active) {
        sn_rec_trigger(&n->rec, 30);
    }
    if (n->fast && n->radar_on && n->now - n->radar_on_ms >= n->cfg.radar_settle_ms) {
        int32_t mm = sn_median(n->reading, n->n_readings);
        n->n_readings = 0;
        sn_level_update(&n->level, n->now, mm);
        n->idle_misses = n->level.valid ? 0 : n->idle_misses;
    }
    if (n->test_left > 0 && due(n->now, n->test_due_ms)) {
        send_test(n);
        n->test_left--;
        n->test_due_ms = n->now + 10000u;
    }
    if (n->watch && due(n->now, n->watch_until_ms)) {
        n->watch = false;
        receiver_update(n);
        n->health_due_ms = n->now + (uint32_t)n->cfg.unit * 5000u; /* not all at once */
    }
    if (n->fast && due(n->now, n->fast_until_ms)) {
        n->fast = false;
        receiver_update(n);
        radar_power(n, false);
        n->radar_due_ms = n->now + n->cfg.radar_idle_ms;
    }

    const uint8_t before = n->evidence;
    n->evidence = gather(n);
    if (n->evidence != 0) {
        const bool shaking = (n->evidence & SN_E_SHAKE) != 0;
        if (before == 0) {
            n->episode_ms = n->now;
            n->votes_sent = 0;
        }
        if (shaking) {
            /* By the crystal: a converter "second" is up to 3 % long, which adds up over minutes. */
            n->onset_ms = n->shake_ms;
        } else if (before == 0 || (before & SN_E_SHAKE) != 0) {
            n->onset_ms = n->now;
        }
        go_fast(n, FAST_GROUP_MS);
        go_watch(n, n->cfg.watch_auto_ms);
    }
    sn_vote_heard(&n->net, n->cfg.unit, flags(n), n->now);
    const sn_cast_t own_vote = {
        .evidence = n->evidence,
        .has_onset = (n->evidence & SN_E_SHAKE) != 0, .onset_ms = n->onset_ms,
        .has_rise = n->level.rise_sharp, .rise_ms = n->level.rise_ms,
        .rms_dums = to_dums(n->seis.rms_nm), .rise_cm = (int16_t)(n->level.rise_now_mm / 10)
    };
    sn_vote_cast(&n->net, n->cfg.unit, &own_vote, n->now);
    sn_vote_eval(&n->net, n->now);

    if ((n->evidence & ~before) != 0 || (n->evidence != 0 && due(n->now, n->vote_due_ms))) {
        send_vote(n);
        n->clear_left = 3;
        n->vote_due_ms = n->now + (n->now - n->episode_ms < SN_VOTE_FAST_FOR_S * 1000u ? SN_VOTE_MS : SN_VOTE_SLOW_MS);
    } else if (n->evidence == 0 && n->clear_left > 0 && due(n->now, n->vote_due_ms)) {
        send_vote(n); /* "it stopped": so that silence later is not read as a lost unit */
        n->clear_left--;
        n->vote_due_ms = n->now + SN_VOTE_MS;
    }

    const bool changed = n->net.state != n->told_state || n->net.reason != n->told_reason;
    if (changed) {
        n->state_since_ms = n->now;
    }
    /* An adopted alarm is not repeated as our own: that would keep it alive for ever. */
    const bool own_view = n->net.state != SN_ALARM || n->net.alarm_latched;
    if (own_view && (changed || (n->net.state != SN_NORMAL && due(n->now, n->state_due_ms)))) {
        send_state(n, false, changed && n->net.state == SN_ALARM);
        const bool new_alarm = n->net.state == SN_ALARM && n->now - n->state_since_ms < 120000u;
        n->state_due_ms = n->now + (new_alarm ? 10000u : 60000u);
    }
    if (changed) {
        n->hal->pin_set(n->hal->ctx, SN_PIN_ALARM_OUT, n->net.state == SN_ALARM);
        n->told_state = n->net.state;
        n->told_reason = n->net.reason;
    }

    n->faults = (uint8_t)(n->rec.failed || n->link.unstored ? n->faults | SN_FAULT_FLASH : n->faults);
    if (due(n->now, n->health_due_ms) || n->faults != n->told_faults) {
        n->told_faults = n->faults;
        send_health(n, false);
    }
    battery_poll(n);
}

/* ---- entry points ---- */

void sn_node_on_rx(sn_node_t *n, const uint8_t *buf, int len)
{
    sn_msg_t m;
    n->now = n->hal->millis(n->hal->ctx);
    if (n->off) {
        return;
    }
    if (!sn_link_receive(&n->link, buf, len, &m, n->now)) {
        return;
    }
    if (m.src != SN_GATEWAY_ID) {
        sn_vote_heard(&n->net, m.src, m.flags, n->now);
    }
    if (m.type == SN_T_COMMAND) {
        if (m.src != SN_GATEWAY_ID ||
            (m.u.command.dst != n->cfg.unit && m.u.command.dst != SN_UNIT_ALL)) {
            return;
        }
        switch (m.u.command.cmd) {
        case SN_CMD_PING:
            send_health(n, false);
            break;
        case SN_CMD_WATCH:
            go_watch(n, n->cfg.watch_ms);
            break;
        case SN_CMD_SELFTEST:
            go_fast(n, FAST_LOCAL_MS);
            n->test_wanted = true;
            /* One after the other, so that the answers and their relayed copies do not collide. */
            n->coil_due_ms = n->now + (n->cfg.unit - 1u) * 1500u;
            if ((n->faults & SN_FAULT_ADC) != 0) { /* no converter, so no coil test to wait for */
                n->test_wanted = false;
                report_test(n);
            }
            break;
        case SN_CMD_DRILL:
            send_state(n, true, true); /* never touches the alarm output */
            break;
        case SN_CMD_CANCEL:
            sn_vote_cancel(&n->net, n->now);
            break;
        default:
            break;
        }
        return;
    }
    if ((m.flags & SN_F_TEST) != 0) {
        return;
    }
    if (m.type == SN_T_VOTE) {
        const sn_cast_t v = {
            .evidence = m.u.vote.evidence,
            .has_onset = m.u.vote.onset_ago_ds != SN_NONE_U16,
            .onset_ms = n->now - m.u.vote.onset_ago_ds * 100u,
            .has_rise = m.u.vote.rise_ago_ds != SN_NONE_U16, .relayed = m.hops_done > 0,
            .rise_ms = n->now - m.u.vote.rise_ago_ds * 100u,
            .rms_dums = m.u.vote.rms_dums, .duration_s = m.u.vote.duration_s,
            .rise_cm = m.u.vote.rise_cm
        };
        sn_vote_cast(&n->net, m.src, &v, n->now);
        if (v.evidence != 0) {
            go_fast(n, FAST_GROUP_MS);
            go_watch(n, n->cfg.watch_auto_ms);
        }
    } else if (m.type == SN_T_STATE && m.u.state.state == SN_ALARM) {
        sn_vote_adopt(&n->net, n->now);
        go_fast(n, FAST_GROUP_MS);
    }
}

void sn_node_poll(sn_node_t *n)
{
    n->now = n->hal->millis(n->hal->ctx);
    n->hal->watchdog_kick(n->hal->ctx);
    if (n->off) {
        if (due(n->now, n->tick_ms)) {
            n->tick_ms = n->now + 1000u;
            battery_poll(n);
            if (n->batt_full_s >= 600u) {
                const sn_cfg_t cfg = n->cfg;
                sn_node_init(n, n->hal, &cfg);
            }
        }
        return;
    }
    radar_poll(n);
    if (due(n->now, n->tick_ms)) {
        n->tick_ms += 1000u;
        if (due(n->now, n->tick_ms)) {
            n->tick_ms = n->now + 1000u; /* fell behind: do not try to catch up */
        }
        tick(n);
    }
    sn_link_poll(&n->link, n->now);
}

void sn_node_init(sn_node_t *n, const sn_hal_t *hal, const sn_cfg_t *cfg)
{
    memset(n, 0, sizeof *n);
    n->hal = hal;
    n->cfg = *cfg;
    n->now = n->boot_ms = hal->millis(hal->ctx);
    sn_seis_init(&n->seis, &n->cfg.seis);
    sn_level_init(&n->level, &n->cfg.level);
    sn_vote_init(&n->net, &n->cfg.vote, cfg->unit);
    sn_link_init(&n->link, hal, cfg->net, cfg->unit, n->cfg.key, cfg->hops, true);
    sn_rec_init(&n->rec, hal, cfg->unit, n->link.nvm.boot);
    n->last_idle_mm = -1;
    n->radar_due_ms = n->now;
    n->tick_ms = n->now + 1000u;
    n->coil_due_ms = n->now + 10000u;
    n->health_due_ms = n->now + 20000u + cfg->unit * 3000u;
    hal->pin_set(hal->ctx, SN_PIN_ALARM_OUT, false);
    hal->pin_set(hal->ctx, SN_PIN_RADAR_POWER, false);
    n->rx_mode = SN_RX_DUTY;
    hal->radio_rx_mode(hal->ctx, SN_RX_DUTY);
    if (!sn_ads1220_start(hal)) {
        n->faults |= SN_FAULT_ADC;
        n->adc_retry_ms = n->now + 60000u;
    }
}
