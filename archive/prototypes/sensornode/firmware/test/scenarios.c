/* Whole-valley tests: three units and a gateway in the simulator, judged by the pass marks
 * in docs/HOST_TEST_MARKS.md.
 *
 *   scenarios [-s first_seed] [-n percent of runs] [-j threads] [-v] [-m] [name ...]
 *   -v prints every run that failed, -m writes a Markdown table */
#include <math.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "sim.h"

/* ---- random choices of one run ---- */

typedef struct {
    uint64_t s;
} pick_t;

static double uni(pick_t *p, double lo, double hi)
{
    uint64_t z = (p->s += UINT64_C(0x9E3779B97F4A7C15));
    z = (z ^ (z >> 30)) * UINT64_C(0xBF58476D1CE4E5B9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94D049BB133111EB);
    z ^= z >> 31;
    return lo + (hi - lo) * ((double)(z >> 11) / 9007199254740992.0);
}

static int whole(pick_t *p, int lo, int hi)
{
    int v = (int)floor(uni(p, lo, hi + 1.0));
    return v > hi ? hi : v;
}

static double logu(pick_t *p, double lo, double hi)
{
    return exp(uni(p, log(lo), log(hi)));
}

/* ---- results of one run ---- */

typedef struct {
    bool ok, alarm;
    double x; /* what the row reports, for example seconds */
    int false_silent; /* times the gateway gave up on a unit that was alive */
    char note[120];
} run_t;

typedef struct {
    const char *name;
    int runs;
    double need;         /* share of runs that must be good */
    const char *mark;
    const char *x_name;  /* meaning of x, or NULL */
    void (*go)(uint64_t seed, int index, run_t *r);
    bool judged;
} scenario_t;

/* ---- worlds ---- */

static void base(sim_world_t *w, pick_t *p)
{
    sim_world_default(w);
    w->river_ums = logu(p, 1.0, 6.0);
    w->water_m = uni(p, 4.0, 8.0);
    for (int i = 0; i < SIM_UNITS; i++) {
        w->site_gain[i] = logu(p, 0.7, 1.4);
    }
    w->radar_kind = uni(p, 0, 1) < 0.5 ? SN_RADAR_LD2413 : SN_RADAR_SEN0676;
}

static void flow(sim_world_t *w, pick_t *p, double ref_ums, double v, double h, double t0)
{
    w->flow = true;
    w->flow_t0 = t0;
    w->flow_x0 = -1500.0;
    w->flow_v = v;
    w->flow_h_m = h;
    w->flow_len_m = uni(p, 300.0, 1000.0);
    w->flow_rise_s = uni(p, 2.0, 10.0);
    w->flow_ref_ums = ref_ums;
    w->flow_ref_m = 15.0;
    w->minutes = (t0 + (w->pos_m[SIM_UNITS - 1] + 1500.0) / v) / 60.0 + 4.0;
}

static void flow_small(sim_world_t *w, pick_t *p, double t0)
{
    flow(w, p, 100.0, uni(p, 3.0, 8.0), uni(p, 1.0, 2.0), t0);
}

static void flow_medium(sim_world_t *w, pick_t *p, double t0)
{
    flow(w, p, 500.0, uni(p, 5.0, 15.0), uni(p, 1.5, 4.0), t0);
}

static void flow_huge(sim_world_t *w, pick_t *p, double t0)
{
    flow(w, p, 3000.0, uni(p, 30.0, 50.0), uni(p, 10.0, 30.0), t0);
    w->kill_h_m = 5.0;
    w->kill_after_s = 5.0;
}

static sim_t *run_world(const sim_world_t *w, uint64_t seed)
{
    sim_t *s = sim_new(w, seed);
    sim_run_until(s, w->minutes * 60.0);
    return s;
}

/* ---- judging ---- */

/* Arrival of the front at the second unit that is not dead from the start. */
static double second_front(const sim_world_t *w, const sim_result_t *r)
{
    int seen = 0;
    for (int i = 0; i < SIM_UNITS; i++) {
        if (w->dead_t[i] < 0.0 && ++seen == 2) {
            return r->t_front[i];
        }
    }
    return -1.0;
}

static void close_run(sim_t *s, run_t *o)
{
    o->false_silent = sim_result(s)->false_silent;
    sim_free(s);
}

static void judge_in_time(const sim_world_t *w, uint64_t seed, double limit, run_t *o)
{
    sim_t *s = run_world(w, seed);
    const sim_result_t *r = sim_result(s);
    const double front = second_front(w, r);
    o->alarm = r->t_gw_alarm >= 0.0;
    o->x = o->alarm ? r->t_gw_alarm - front : NAN;
    o->ok = o->alarm && o->x <= limit;
    snprintf(o->note, sizeof o->note, "v %.1f h %.1f votes %.0f %.0f %.0f fronts %.0f %.0f %.0f alarm %.0f",
             w->flow_v, w->flow_h_m, r->t_first_vote[0], r->t_first_vote[1], r->t_first_vote[2],
             r->t_front[0], r->t_front[1], r->t_front[2], r->t_gw_alarm);
    close_run(s, o);
}

static void judge_no_alarm(const sim_world_t *w, uint64_t seed, run_t *o)
{
    sim_t *s = run_world(w, seed);
    const sim_result_t *r = sim_result(s);
    o->alarm = r->t_gw_alarm >= 0.0 || r->alarm_out > 0;
    o->ok = !o->alarm;
    o->x = r->t_gw_watch >= 0.0 ? 1.0 : 0.0;
    snprintf(o->note, sizeof o->note, "alarm %.0f reasons %#x rms %.0f %.0f %.0f", r->t_gw_alarm,
             (unsigned)r->reasons_seen, r->max_rms_ums[0], r->max_rms_ums[1], r->max_rms_ums[2]);
    close_run(s, o);
}

/* ---- flows ---- */

static void sc_flow_small(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    flow_small(&w, &p, uni(&p, 120, 300));
    judge_in_time(&w, seed, 15.0, o);
}

static void sc_flow_medium(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    flow_medium(&w, &p, uni(&p, 120, 300));
    judge_in_time(&w, seed, 15.0, o);
}

static void sc_flow_huge(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    flow_huge(&w, &p, uni(&p, 120, 300));
    judge_in_time(&w, seed, 1000.0 / w.flow_v, o);
}

static void sc_flood_slow(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    flow(&w, &p, 10.0, uni(&p, 3, 6), 9.0, uni(&p, 120, 300));
    w.flow_rise_s = 1800.0;
    w.flow_len_m = 5000.0;
    w.minutes += 8.0;
    judge_in_time(&w, seed, 300.0, o);
}

static void quake_m5(sim_world_t *w, pick_t *p, double t0)
{
    w->quake = true;
    w->quake_t0 = t0;
    w->quake_pgv_ums = logu(p, 500.0, 10000.0);
    w->quake_sp_s = uni(p, 3.0, 15.0);
    w->quake_dur_s = uni(p, 4.0, 10.0);
}

static void sc_flow_after_quake(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    quake_m5(&w, &p, 150.0);
    /* the front reaches the first unit 2 to 6 min after the shaking began */
    double v = uni(&p, 5, 15), at_first = 150.0 + uni(&p, 120, 360);
    flow(&w, &p, 500.0, v, uni(&p, 1.5, 4.0), 0.0);
    w.flow_x0 = -fmin(1500.0, v * (at_first - 160.0));
    w.flow_t0 = at_first + w.flow_x0 / v;
    w.minutes = (at_first + 2000.0 / v) / 60.0 + 4.0;
    judge_in_time(&w, seed, 15.0, o);
}

/* Speed and direction. first: judge the first ALARM message instead of the last one.
 * no_radar: the geophones have to do it alone. */
static void speed(uint64_t seed, int index, bool first, bool no_radar, run_t *o)
{
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    const double t0 = uni(&p, 120, 300);
    for (int i = 0; i < SIM_UNITS && no_radar; i++) {
        w.radar_fault[i] = RAD_SILENT;
    }
    if (index % 3 == 0) {
        flow_small(&w, &p, t0);
    } else if (index % 3 == 1) {
        flow_medium(&w, &p, t0);
    } else {
        flow_huge(&w, &p, t0);
        w.flow_v = uni(&p, 15.0, 48.0);
        w.minutes = (t0 + 3500.0 / w.flow_v) / 60.0 + 4.0;
    }
    sim_t *s = run_world(&w, seed);
    const sim_result_t *r = sim_result(s);
    const double v = first ? r->first_speed_mps : r->speed_mps, err = v > 0 ? v / w.flow_v - 1.0 : NAN;
    o->alarm = r->t_gw_alarm >= 0;
    o->ok = r->direction == SN_DIR_DOWNSTREAM && fabs(err) <= 0.25;
    o->x = 100.0 * fabs(err);
    snprintf(o->note, sizeof o->note, "kind %d true %.1f first %.1f last %.1f direction %d", index % 3,
             w.flow_v, r->first_speed_mps, r->speed_mps, r->direction);
    close_run(s, o);
}

static void sc_speed(uint64_t seed, int index, run_t *o) { speed(seed, index, false, false, o); }
static void sc_speed_first(uint64_t seed, int index, run_t *o) { speed(seed, index, true, false, o); }

static void sc_speed_geophone(uint64_t seed, int index, run_t *o)
{
    speed(seed, 3 * index + 2, false, true, o); /* huge flows only: the others raise no alarm without radars */
}

/* ---- nuisances ---- */

static void trucks(sim_world_t *w, pick_t *p, int n)
{
    double t = uni(p, 90, 150), dir = uni(p, 0, 1) < 0.5 ? 1.0 : -1.0, v = uni(p, 4, 14);
    w->n_trucks = n;
    w->truck_ref_ums = 310.0; /* worst published peak, 2 mm/s at 5 m, carried to 10 m, as RMS */
    for (int k = 0; k < n; k++) {
        w->truck_t0[k] = t;
        w->truck_v[k] = dir * v;
        t += uni(p, 3, 15);
    }
    for (int i = 0; i < SIM_UNITS; i++) {
        w->road_offset_m[i] = logu(p, 20, 100);
    }
    w->minutes = (t + 5000.0 / v) / 60.0 + 1.0;
}

static void sc_truck(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    trucks(&w, &p, 1);
    judge_no_alarm(&w, seed, o);
}

static void sc_convoy(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    trucks(&w, &p, whole(&p, 5, 20));
    judge_no_alarm(&w, seed, o);
}

static void sc_convoy_blind(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    trucks(&w, &p, whole(&p, 5, 20));
    for (int i = 0; i < SIM_UNITS; i++) {
        w.radar_fault[i] = RAD_SILENT;
        w.truck_t0[i] += 0.0;
    }
    for (int k = 0; k < w.n_trucks; k++) {
        w.truck_t0[k] += 400.0; /* time to notice that the radars are dead */
    }
    w.minutes += 7.0;
    judge_no_alarm(&w, seed, o);
}

static void sc_rain(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    w.rain = true;
    w.rain_drops_per_s = uni(&p, 5, 40);
    w.rain_drop_ums = uni(&p, 2, 8);
    w.river_rise_m_per_h = uni(&p, 0.5, 2.8);
    w.river_noise_gain = uni(&p, 1.0, 4.0);
    w.minutes = 60.0;
    judge_no_alarm(&w, seed, o);
}

static void animals(uint64_t seed, bool walking, run_t *o)
{
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    w.animals = true;
    w.animal_t0 = uni(&p, 90, 200);
    w.animal_t1 = w.animal_t0 + uni(&p, 120, 600);
    w.step_peak_ums = uni(&p, 10, 60);
    w.steps_per_s = uni(&p, 1, 12);
    w.animal_unit = whole(&p, 0, 2);
    w.animal_height_m = uni(&p, 0.6, 1.8);
    if (walking) {
        w.herd_v = uni(&p, 0.7, 1.5) * (uni(&p, 0, 1) < 0.5 ? 1.0 : -1.0);
        w.animal_t1 = w.animal_t0 + 2200.0 / fabs(w.herd_v);
    }
    w.minutes = w.animal_t1 / 60.0 + 3.0;
    judge_no_alarm(&w, seed, o);
}

static void sc_animal(uint64_t seed, int index, run_t *o)
{
    (void)index;
    animals(seed, true, o);
}

static void sc_herds(uint64_t seed, int index, run_t *o)
{
    (void)index;
    animals(seed, false, o);
}

static void sc_quake(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    quake_m5(&w, &p, uni(&p, 90, 200));
    w.minutes = 10.0;
    judge_no_alarm(&w, seed, o);
}

static void sc_quake_big(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    w.quake = true;
    w.quake_t0 = uni(&p, 90, 200);
    w.quake_pgv_ums = logu(&p, 1e5, 4e5);
    w.quake_sp_s = uni(&p, 5, 15);
    w.quake_dur_s = uni(&p, 20, 40);
    w.minutes = 20.0;
    judge_no_alarm(&w, seed, o);
}

static void sc_upstream(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    flow(&w, &p, 500.0, uni(&p, 3, 15), 0.0, uni(&p, 120, 300));
    w.flow_upstream = true;
    w.flow_x0 = 3500.0;
    judge_no_alarm(&w, seed, o);
}

static void sc_quiet(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    w.minutes = 1440.0;
    judge_no_alarm(&w, seed, o);
    o->ok = !o->alarm && o->x <= 1.0;
}

/* ---- broken parts ---- */

static const char *const FAULT_NAME[9] = { "coil open", "coil shorted", "mass jammed", "noisy cable",
    "converter frozen", "converter silent", "radar silent", "radar frozen", "radar without echo" };

static void breakdown(sim_world_t *w, int unit, int kind, double t)
{
    if (kind < 6) {
        w->geo_fault[unit] = (sim_geo_fault_t)(GEO_OPEN + kind);
        w->geo_fault_t[unit] = t;
    } else {
        w->radar_fault[unit] = (sim_radar_fault_t)(RAD_SILENT + kind - 6);
        w->radar_fault_t[unit] = t;
    }
}

static void sc_dead_sensor(uint64_t seed, int index, run_t *o)
{
    static const double limit_min[9] = { 390, 390, 390, 60, 10, 10, 10, 180, 10 };
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    const int kind = index % 9, unit = whole(&p, 0, 2);
    const double t = uni(&p, 100, 900);
    breakdown(&w, unit, kind, t);
    w.minutes = limit_min[kind] + 20.0;
    sim_t *s = run_world(&w, seed);
    const sim_result_t *r = sim_result(s);
    o->alarm = r->t_gw_alarm >= 0 || r->alarm_out > 0;
    o->x = r->t_fault_gw[unit] >= 0 ? (r->t_fault_gw[unit] - t) / 60.0 : NAN;
    o->ok = !o->alarm && r->t_fault_gw[unit] >= t && o->x <= limit_min[kind];
    for (int i = 0; i < SIM_UNITS; i++) {
        o->ok = o->ok && (i == unit || r->t_fault_gw[i] < 0); /* no healthy unit reports a fault */
    }
    snprintf(o->note, sizeof o->note, "%s in unit %d after %.1f min, alarm %d", FAULT_NAME[kind], unit + 1,
             o->x, o->alarm);
    close_run(s, o);
}

static void sc_dead_sensor_flow(uint64_t seed, int index, run_t *o)
{
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    const int kind = index % 9, unit = whole(&p, 0, 2);
    breakdown(&w, unit, kind, uni(&p, 0, 60));
    flow_medium(&w, &p, uni(&p, 300, 600));
    char note[60];
    snprintf(note, sizeof note, "%s in unit %d", FAULT_NAME[kind], unit + 1);
    judge_in_time(&w, seed, 15.0, o);
    size_t n = strlen(o->note);
    snprintf(o->note + n, sizeof o->note - n, " %.40s", note);
}

static void sc_dead_unit_flow(uint64_t seed, int index, run_t *o)
{
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    w.dead_t[index % 3] = 0.0;
    flow_medium(&w, &p, uni(&p, 120, 300));
    judge_in_time(&w, seed, 15.0, o);
}

static void sc_two_dead_flow(uint64_t seed, int index, run_t *o)
{
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    w.dead_t[index % 3] = w.dead_t[(index + 1) % 3] = 0.0;
    flow_medium(&w, &p, uni(&p, 120, 300));
    judge_no_alarm(&w, seed, o);
    sim_t *s = run_world(&w, seed);
    o->ok = !o->alarm && (sim_result(s)->reasons_seen & (1 << SN_R_SINGLE_ALONE)) != 0;
    close_run(s, o);
}

static void sc_dead_link_flow(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    w.loss = 0.3;
    flow_medium(&w, &p, uni(&p, 120, 300));
    judge_in_time(&w, seed, 15.0, o);
}

static void sc_relay_flow(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    const int cut[3][2] = { { 0, 2 }, { 0, SIM_GW }, { 2, SIM_GW } };
    for (int k = 0; k < 3; k++) {
        w.no_link[cut[k][0]][cut[k][1]] = w.no_link[cut[k][1]][cut[k][0]] = true;
    }
    flow_medium(&w, &p, uni(&p, 120, 300));
    judge_in_time(&w, seed, 15.0, o);
}

static void sc_battery_empty(uint64_t seed, int index, run_t *o)
{
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    const int unit = index % 3;
    w.batt_mv[unit] = uni(&p, 3150, 3250);
    w.batt_fall_mv_per_min[unit] = uni(&p, 10, 40);
    w.minutes = 110.0;
    sim_t *s = run_world(&w, seed);
    const sim_result_t *r = sim_result(s);
    o->alarm = r->t_gw_alarm >= 0;
    o->ok = !o->alarm && r->t_goodbye[unit] >= 0 && r->t_silent[unit] > r->t_goodbye[unit] &&
            r->gone[unit] == SN_GONE_BATTERY;
    snprintf(o->note, sizeof o->note, "goodbye %.0f silent %.0f why %s", r->t_goodbye[unit],
             r->t_silent[unit], sn_gone_text(r->gone[unit]));
    close_run(s, o);
}

static void sc_swept_away(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    flow_huge(&w, &p, uni(&p, 120, 300));
    sim_t *s = run_world(&w, seed);
    const sim_result_t *r = sim_result(s);
    o->ok = true;
    for (int i = 0; i < SIM_UNITS; i++) {
        o->ok = o->ok && r->t_dead[i] >= 0 && r->t_silent[i] >= r->t_dead[i] &&
                r->gone[i] == SN_GONE_AFTER_SHAKING;
        o->x = fmax(o->x, r->t_silent[i] - r->t_dead[i]);
    }
    snprintf(o->note, sizeof o->note, "%s %s %s, silent after %.0f %.0f %.0f s", sn_gone_text(r->gone[0]),
             sn_gone_text(r->gone[1]), sn_gone_text(r->gone[2]), r->t_silent[0] - r->t_dead[0],
             r->t_silent[1] - r->t_dead[1], r->t_silent[2] - r->t_dead[2]);
    close_run(s, o);
}

static void sc_watch_mode(uint64_t seed, int index, run_t *o)
{
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    const int unit = index % 3;
    w.dead_t[unit] = uni(&p, 200, 1500);
    w.minutes = w.dead_t[unit] / 60.0 + 5.0;
    sim_t *s = sim_new(&w, seed);
    sim_run_until(s, 100.0);
    sim_command(s, SN_CMD_WATCH, SN_UNIT_ALL);
    sim_run_until(s, w.minutes * 60.0);
    const sim_result_t *r = sim_result(s);
    o->x = r->t_silent[unit] >= 0 ? r->t_silent[unit] - w.dead_t[unit] : NAN;
    o->ok = r->t_silent[unit] >= w.dead_t[unit] && o->x <= 120.0;
    for (int i = 0; i < SIM_UNITS; i++) {
        o->ok = o->ok && (i == unit || r->t_silent[i] < 0);
    }
    snprintf(o->note, sizeof o->note, "died %.0f silent %.0f", w.dead_t[unit], r->t_silent[unit]);
    close_run(s, o);
}

static void sc_drill(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    sim_t *s = sim_new(&w, seed);
    sim_run_until(s, 100.0);
    sim_command(s, SN_CMD_SELFTEST, SN_UNIT_ALL);
    sim_run_until(s, 130.0);
    sim_command(s, SN_CMD_DRILL, SN_UNIT_ALL);
    sim_run_until(s, 200.0);
    const sim_result_t *r = sim_result(s);
    o->alarm = r->t_gw_alarm >= 0 || r->alarm_out > 0;
    o->ok = !o->alarm && r->t_gw_drill >= 0;
    for (int i = 0; i < SIM_UNITS; i++) {
        uint8_t f[SN_FRAME_LEN];
        sn_msg_t m;
        bool got = sim_capture(s, SN_T_STATE, (uint8_t)(i + 1), f) &&
                   sn_msg_decode(f, SN_FRAME_LEN, sim_node(s, i)->cfg.key, &m);
        o->ok = o->ok && r->test_passed[i] == 1 && got && (m.flags & SN_F_TEST) != 0;
    }
    snprintf(o->note, sizeof o->note, "tests %d %d %d drill %.0f alarm out %d", r->test_passed[0],
             r->test_passed[1], r->test_passed[2], r->t_gw_drill, r->alarm_out);
    close_run(s, o);
}

static void sc_forged(uint64_t seed, int index, run_t *o)
{
    (void)index;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    w.minutes = 6.0;
    sim_t *s = sim_new(&w, seed);
    sim_run_until(s, 200.0);
    const uint32_t before = sim_result(s)->gw_frames;
    int sent = 0;
    uint8_t f[SN_FRAME_LEN], g[SN_FRAME_LEN];
    sn_msg_t m;
    memset(&m, 0, sizeof m);
    m.type = SN_T_STATE;
    m.net = 1;
    m.src = 2;
    m.boot = 1;
    m.seq = 500;
    m.u.state.state = SN_ALARM;
    m.u.state.reason = SN_R_AGREE;
    sn_msg_encode(&m, (const uint8_t *)"not-the-real-key", f); /* wrong key */
    sim_inject(s, f, SN_FRAME_LEN);
    sent++;
    if (sim_capture(s, SN_T_HEALTH, 1, f)) { /* a real frame: replayed, then changed bit by bit */
        sim_inject(s, f, SN_FRAME_LEN);
        sent++;
        for (int k = 0; k < SN_FRAME_LEN * 8; k++, sent++) {
            memcpy(g, f, sizeof g);
            g[k / 8] ^= (uint8_t)(1u << (k % 8));
            sim_inject(s, g, SN_FRAME_LEN);
        }
        sim_inject(s, f, SN_FRAME_LEN - 1);
    }
    const uint32_t after = sim_result(s)->gw_frames;
    sim_run_until(s, 360.0);
    o->alarm = sim_result(s)->t_gw_alarm >= 0 || sim_result(s)->alarm_out > 0;
    o->ok = after == before && !o->alarm && sent > 200;
    snprintf(o->note, sizeof o->note, "%d forged frames, %u accepted", sent, (unsigned)(after - before));
    close_run(s, o);
}

/* ---- the list ---- */

static const scenario_t LIST[] = {
    { "flow_small", 200, 0.95, "95 % in time", "s after front", sc_flow_small, true },
    { "flow_medium", 200, 0.98, "98 % in time", "s after front", sc_flow_medium, true },
    { "flow_huge", 200, 0.95, "95 % before the third unit", "s after front", sc_flow_huge, true },
    { "flood_slow", 100, 0.95, "95 % within 5 min", "s after start", sc_flood_slow, true },
    { "flow_after_quake", 200, 0.95, "95 % in time", "s after front", sc_flow_after_quake, true },
    { "speed", 200, 0.90, "90 % right within 25 %", "% error", sc_speed, true },
    { "truck", 200, 1.0, "0 alarms", "watch", sc_truck, true },
    { "convoy", 200, 1.0, "0 alarms", "watch", sc_convoy, true },
    { "rain", 100, 1.0, "0 alarms", "watch", sc_rain, true },
    { "animal", 200, 1.0, "0 alarms", "watch", sc_animal, true },
    { "quake", 200, 1.0, "0 alarms", "watch", sc_quake, true },
    { "quake_big", 200, 1.0, "0 alarms", "watch", sc_quake_big, true },
    { "upstream", 200, 1.0, "0 alarms", "watch", sc_upstream, true },
    { "quiet", 12, 1.0, "0 alarms in 24 h", "watch", sc_quiet, true },
    { "dead_sensor", 36, 1.0, "reported in time, 0 alarms", "min to report", sc_dead_sensor, true },
    { "dead_sensor_flow", 225, 0.95, "95 % in time", "s after front", sc_dead_sensor_flow, true },
    { "dead_unit_flow", 200, 0.95, "95 % in time", "s after front", sc_dead_unit_flow, true },
    { "two_dead_flow", 100, 0.95, "0 alarms, 95 % WATCH", "watch", sc_two_dead_flow, true },
    { "dead_link_flow", 200, 0.95, "95 % in time", "s after front", sc_dead_link_flow, true },
    { "relay_flow", 100, 0.95, "95 % in time", "s after front", sc_relay_flow, true },
    { "battery_empty", 50, 0.98, "98 % recognised", NULL, sc_battery_empty, true },
    { "swept_away", 200, 0.95, "95 % recognised", "s to notice", sc_swept_away, true },
    { "watch_mode", 50, 0.95, "95 % within 2 min", "s to notice", sc_watch_mode, true },
    { "drill", 20, 1.0, "all answer, no siren", NULL, sc_drill, true },
    { "forged", 20, 1.0, "none accepted", NULL, sc_forged, true },
    { "speed_first", 200, 0.0, "no mark", "% error", sc_speed_first, false },
    { "speed_geophone", 100, 0.0, "no mark", "% error", sc_speed_geophone, false },
    { "herds_everywhere", 200, 0.0, "no mark", "watch", sc_herds, false },
    { "convoy_blind", 200, 0.0, "no mark", "watch", sc_convoy_blind, false },
};
#define N_LIST ((int)(sizeof LIST / sizeof LIST[0]))

/* ---- the "misses" sweeps: how weak or how shallow may a flow be? ---- */

static const double SWEEP[] = { 5, 10, 15, 20, 30, 50, 100, 200, 500 };
static const double DEPTH[] = { 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.5, 3.0 };
#define N_SWEEP 9
#define SWEEP_RUNS 40

/* block 0: strength, all sensors good; 1: strength, radars dead; 2: strength, geophones dead;
 * 3: depth, all sensors good */
static void sweep_run(uint64_t seed, int index, run_t *o)
{
    const int block = index / (N_SWEEP * SWEEP_RUNS), step = index / SWEEP_RUNS % N_SWEEP;
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    const double ref = block == 3 ? 300.0 : SWEEP[step], v = uni(&p, 5, 15), h = uni(&p, 1.5, 4.0);
    flow(&w, &p, ref, v, block == 3 ? DEPTH[step] : h, uni(&p, 500, 600));
    for (int i = 0; i < SIM_UNITS; i++) {
        w.radar_fault[i] = block == 1 ? RAD_SILENT : RAD_GOOD;
        w.geo_fault[i] = block == 2 ? GEO_OPEN : GEO_GOOD;
    }
    judge_in_time(&w, seed, 15.0, o);
}

/* ---- what a quiet day costs ---- */

static void radio_day(uint64_t seed, int index, run_t *o)
{
    pick_t p = { seed };
    sim_world_t w;
    base(&w, &p);
    w.minutes = 1440.0;
    if (index % 2 == 1) { /* a truck at every full hour for ten hours */
        trucks(&w, &p, 10);
        for (int k = 0; k < 10; k++) {
            w.truck_t0[k] = 3600.0 * (k + 1);
        }
        w.minutes = 1440.0;
    }
    sim_t *s = run_world(&w, seed);
    const sim_result_t *r = sim_result(s);
    snprintf(o->note, sizeof o->note, "| %s | %.0f | %.0f | %.0f | %u |",
             index % 2 ? "ten trucks" : "quiet", r->airtime_ms[1] / 1000.0, r->radar_on_ms[1] / 1000.0,
             r->listen_ms[1] / 1000.0, (unsigned)r->frames_sent);
    close_run(s, o);
}

/* ---- running ---- */

typedef struct {
    void (*go)(uint64_t, int, run_t *);
    int n, next;
    uint64_t seed;
    run_t *out;
    pthread_mutex_t lock;
} job_t;

static void *worker(void *arg)
{
    job_t *j = arg;
    for (;;) {
        pthread_mutex_lock(&j->lock);
        const int i = j->next++;
        pthread_mutex_unlock(&j->lock);
        if (i >= j->n) {
            return NULL;
        }
        j->go(j->seed + (uint64_t)i, i, &j->out[i]);
    }
}

static run_t *run_all(void (*go)(uint64_t, int, run_t *), int n, uint64_t seed, int threads)
{
    job_t j = { .go = go, .n = n, .seed = seed, .out = calloc((size_t)n, sizeof(run_t)) };
    pthread_t t[64];
    if (j.out == NULL) {
        abort();
    }
    pthread_mutex_init(&j.lock, NULL);
    for (int i = 0; i < threads; i++) {
        pthread_create(&t[i], NULL, worker, &j);
    }
    for (int i = 0; i < threads; i++) {
        pthread_join(t[i], NULL);
    }
    pthread_mutex_destroy(&j.lock);
    return j.out;
}

static int by_size(const void *a, const void *b)
{
    double x = *(const double *)a, y = *(const double *)b;
    return x < y ? -1 : x > y;
}

int main(int argc, char **argv)
{
    uint64_t seed = 1;
    int percent = 100, threads = (int)sysconf(_SC_NPROCESSORS_ONLN), opt, bad = 0;
    bool verbose = false, table = false;
    while ((opt = getopt(argc, argv, "s:n:j:vm")) != -1) {
        switch (opt) {
        case 's': seed = strtoull(optarg, NULL, 10); break;
        case 'n': percent = atoi(optarg); break;
        case 'j': threads = atoi(optarg); break;
        case 'v': verbose = true; break;
        case 'm': table = true; break;
        default: return 2;
        }
    }
    threads = threads < 1 ? 1 : threads > 64 ? 64 : threads;
    printf(table ? "| Test | Good runs | Pass mark | Median | 95 %% below | Largest | Units wrongly called silent | Result |\n"
                   "|---|---|---|---|---|---|---|---|\n"
                 : "%-17s %-10s %-28s %-45s %s\n", "test", "good", "pass mark", "median / 95 % / largest",
           "wrongly silent");
    for (int k = 0; k < N_LIST; k++) {
        const scenario_t *c = &LIST[k];
        bool wanted = optind >= argc;
        for (int a = optind; a < argc; a++) {
            wanted = wanted || strcmp(argv[a], c->name) == 0;
        }
        if (!wanted) {
            continue;
        }
        const int n = c->runs * percent / 100 > 0 ? c->runs * percent / 100 : 1;
        run_t *r = run_all(c->go, n, seed, threads);
        double *x = malloc((size_t)n * sizeof *x);
        int good = 0, nx = 0, alarms = 0, silent = 0;
        for (int i = 0; i < n; i++) {
            good += r[i].ok ? 1 : 0;
            alarms += r[i].alarm ? 1 : 0;
            silent += r[i].false_silent;
            if (x != NULL && !isnan(r[i].x)) {
                x[nx++] = r[i].x;
            }
            if (verbose && !r[i].ok) {
                printf("  %s seed %llu: %s\n", c->name, (unsigned long long)(seed + (uint64_t)i), r[i].note);
            }
        }
        bool pass = good >= c->need * n - 1e-9;
        if (strcmp(c->name, "two_dead_flow") == 0) {
            pass = pass && alarms == 0;
        }
        bad += c->judged && !pass ? 1 : 0;
        const char *verdict = !c->judged ? "measured" : pass ? "PASS" : "FAIL";
        char stats[80] = "| | ";
        if (nx > 0 && c->x_name != NULL && strcmp(c->x_name, "watch") != 0) {
            qsort(x, (size_t)nx, sizeof *x, by_size);
            snprintf(stats, sizeof stats, "%.1f %s | %.1f | %.1f", x[nx / 2], c->x_name,
                     x[(nx * 95 - 1) / 100], x[nx - 1]);
        } else if (c->x_name != NULL) {
            int w = 0;
            for (int i = 0; i < nx; i++) {
                w += x[i] > 0 ? 1 : 0;
            }
            snprintf(stats, sizeof stats, "WATCH in %d of %d | | ", w, n);
        }
        printf(table ? "| %s | %d of %d | %s | %s | %d | %s |\n" : "%-17s %4d/%-5d %-28s %-45s %3d  %s\n", c->name,
               good, n, c->mark, stats, silent, verdict);
        fflush(stdout);
        free(x);
        free(r);
    }
    bool sweep = false;
    for (int a = optind; a < argc; a++) {
        sweep = sweep || strcmp(argv[a], "misses") == 0;
    }
    if (optind < argc && strcmp(argv[optind], "radio") == 0) {
        run_t *r = run_all(radio_day, 4, seed, threads);
        printf("\n| Day | Unit 2 sends, s | radar on, s | receiver always on, s | frames by all units |\n|---|---|---|---|---|\n");
        for (int i = 0; i < 4; i++) {
            printf("%s\n", r[i].note);
        }
        free(r);
    }
    if (sweep || optind >= argc) {
        const int n = 4 * N_SWEEP * SWEEP_RUNS;
        run_t *r = run_all(sweep_run, n, seed + 5000, threads);
        printf("\nShare of flows that raise an alarm (in brackets: within 15 s of the front at the second unit)\n\n"
               "| Flow RMS at 15 m, um/s | all sensors good | radars dead | geophones dead | | Depth, m "
               "(300 um/s) | all sensors good |\n|---|---|---|---|---|---|---|\n");
        for (int a = 0; a < N_SWEEP; a++) {
            int share[4], timely[4];
            for (int k = 0; k < 4; k++) {
                int c = 0, d = 0;
                for (int i = 0; i < SWEEP_RUNS; i++) {
                    const run_t *q = &r[(k * N_SWEEP + a) * SWEEP_RUNS + i];
                    c += q->alarm;
                    d += q->ok;
                }
                share[k] = 100 * c / SWEEP_RUNS;
                timely[k] = 100 * d / SWEEP_RUNS;
            }
            printf("| %.0f | %d %% (%d) | %d %% (%d) | %d %% (%d) | | %.1f | %d %% (%d) |\n", SWEEP[a], share[0],
                   timely[0], share[1], timely[1], share[2], timely[2], DEPTH[a], share[3], timely[3]);
        }
        free(r);
    }
    printf("\n%s\n", bad == 0 ? "all judged scenarios passed" : "SOME SCENARIOS FAILED");
    return bad == 0 ? 0 : 1;
}
