#include "sim.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>

#include "sn_json.h"
#include "sn_site.h"

#define PI 3.14159265358979323846
#define GRID_M 10.0
#define GRID_N 2400 /* covers -12 km to +12 km around each unit */

/* ---- random numbers ---- */

typedef struct {
    uint64_t s;
    double spare;
    bool has;
} rng_t;

static uint64_t r64(rng_t *r)
{
    uint64_t z = (r->s += UINT64_C(0x9E3779B97F4A7C15));
    z = (z ^ (z >> 30)) * UINT64_C(0xBF58476D1CE4E5B9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94D049BB133111EB);
    return z ^ (z >> 31);
}

static double uni(rng_t *r)
{
    return (double)(r64(r) >> 11) * (1.0 / 9007199254740992.0);
}

static double gauss(rng_t *r)
{
    if (r->has) {
        r->has = false;
        return r->spare;
    }
    double u = 1.0 - uni(r), v = uni(r), k = sqrt(-2.0 * log(u));
    r->spare = k * sin(2.0 * PI * v);
    r->has = true;
    return k * cos(2.0 * PI * v);
}

/* ---- filters and coloured noise ---- */

typedef struct {
    double b0, b1, b2, a1, a2, x1, x2, y1, y2;
} bq_t;

static double bq_step(bq_t *f, double x)
{
    double y = f->b0 * x + f->b1 * f->x1 + f->b2 * f->x2 - f->a1 * f->y1 - f->a2 * f->y2;
    f->x2 = f->x1;
    f->x1 = x;
    f->y2 = f->y1;
    f->y1 = y;
    return y;
}

static bq_t bq_make(char kind, double f0, double q)
{
    bq_t f = { 0 };
    double w = 2.0 * PI * f0 / SIM_FS, al = sin(w) / (2.0 * q), c = cos(w), a0 = 1.0 + al;
    if (kind == 'h') {
        f.b0 = f.b2 = (1.0 + c) / 2.0 / a0;
        f.b1 = -(1.0 + c) / a0;
    } else { /* band pass, peak gain 1 */
        f.b0 = al / a0;
        f.b2 = -al / a0;
    }
    f.a1 = -2.0 * c / a0;
    f.a2 = (1.0 - al) / a0;
    return f;
}

/* Noise with unit RMS around f0. */
typedef struct {
    bq_t f;
    double scale;
} hiss_t;

static hiss_t hiss_make(double f0, double q)
{
    hiss_t h = { bq_make('b', f0, q), 1.0 };
    bq_t t = h.f;
    double e = 0.0, y = bq_step(&t, 1.0);
    for (int i = 0; i < 4000; i++) {
        e += y * y;
        y = bq_step(&t, 0.0);
    }
    h.scale = 1.0 / sqrt(e);
    return h;
}

static double hiss(hiss_t *h, rng_t *r)
{
    return h->scale * bq_step(&h->f, gauss(r));
}

/* ---- world state ---- */

typedef struct sim_unit {
    sim_t *sim;
    int id;
    sn_hal_t hal;
    sn_node_t node;
    rng_t rng;
    bool alive;

    hiss_t river, flow_lo, flow_hi, truck, quake, quake_lo;
    bq_t rain_ring, step_ring, geo;
    double river_mod;
    double next_step_s;
    double cum[GRID_N + 1]; /* integral of source strength along the channel */

    uint8_t reg[4];
    double adc_rate, adc_phase;  /* conversions per simulator step */
    double clock_ppm;
    uint32_t clock_offset;
    bool converting;
    int32_t code;
    double idac_a, idac_lead_ohm, mass_x, mass_v; /* coil test */
    int mass_active;

    bool radar_on;
    double radar_on_t, radar_next_t, radar_frozen_mm;
    double radar_smooth_m;       /* the LD2413 follows a new distance slowly; negative: just switched on */
    bool radar_asked;

    sn_rx_mode_t rx_mode;
    uint8_t nvm[64];
    bool nvm_ok;
    uint32_t flash_written;
    bool alarm_pin;
    FILE *wave;
} unit_t;

typedef struct {
    int src;
    uint32_t start, end;
    bool wake, spoiled;
    bool listening[SIM_UNITS + 1];
    uint8_t f[SN_FRAME_LEN];
} air_t;

struct sim {
    sim_world_t w;
    sim_result_t r;
    unit_t u[SIM_UNITS];
    rng_t rng;
    uint64_t k; /* sample counter */
    double t;
    uint32_t ms;

    air_t air[16];
    int n_air;

    sn_hal_t gw_hal;
    sn_link_t gw;
    uint8_t gw_nvm[64];
    bool gw_nvm_ok;
    sn_gate_t gate;
    FILE *json;
    uint32_t lines;
    sn_site_t site;
    FILE *site_file;
    uint8_t cap[16][SIM_UNITS + 1][SN_FRAME_LEN];
    bool has_cap[16][SIM_UNITS + 1];
};

void sim_world_default(sim_world_t *w)
{
    memset(w, 0, sizeof *w);
    for (int i = 0; i < SIM_UNITS; i++) {
        w->pos_m[i] = 1000.0 * i;
        w->batt_mv[i] = 3300.0;
        w->offset_m[i] = 30.0;
        w->site_gain[i] = 1.0;
        w->road_offset_m[i] = 40.0;
        w->dead_t[i] = -1.0;
    }
    w->river_ums = 3.0;
    w->water_m = 6.0;
    w->minutes = 20.0;
    w->flow_len_m = 400.0;
    w->flow_rise_s = 5.0;
    w->decay_n = 0.5;
    w->decay_m = 300.0;
    w->kill_h_m = 1e9;
    w->kill_after_s = 5.0;
    w->animal_unit = -1;
    w->river_noise_gain = 1.0;
}

/* ---- LoRa time on air: Semtech AN1200.13; SF9, 125 kHz, CR 4/5, header and CRC on ---- */

uint32_t sim_airtime_ms(size_t len, bool wake)
{
    const double sf = 9.0, tsym = 512.0 / 125.0;
    double pre = wake ? ceil(1100.0 / tsym) : 8.0;
    double n = ceil((8.0 * (double)len - 4.0 * sf + 28.0 + 16.0) / (4.0 * sf)) * 5.0;
    return (uint32_t)ceil((pre + 4.25 + 8.0 + (n > 0 ? n : 0)) * tsym);
}

/* ---- ground motion ---- */

static double strength(const sim_world_t *w, double r)
{
    return pow(r, -w->decay_n) * exp(-r / w->decay_m);
}

static void flow_prepare(unit_t *u)
{
    const sim_world_t *w = &u->sim->w;
    double ref = 0.0;
    u->cum[0] = 0.0;
    for (int i = 0; i < GRID_N; i++) {
        double x = (i + 0.5 - GRID_N / 2) * GRID_M;
        double g = strength(w, hypot(x, w->offset_m[u->id]));
        double q = strength(w, hypot(x, w->flow_ref_m > 0 ? w->flow_ref_m : 50.0));
        u->cum[i + 1] = u->cum[i] + g * g * GRID_M;
        ref += q * q * GRID_M;
    }
    for (int i = 0; i <= GRID_N; i++) {
        u->cum[i] /= ref;
    }
}

static double cum_at(const unit_t *u, double x)
{
    double p = x / GRID_M + GRID_N / 2;
    p = p < 0 ? 0 : p > GRID_N ? GRID_N : p;
    int i = (int)p;
    i = i >= GRID_N ? GRID_N - 1 : i;
    return u->cum[i] + (p - i) * (u->cum[i + 1] - u->cum[i]);
}

static double front_time(const sim_world_t *w, int i)
{
    return w->flow_t0 + (w->flow_upstream ? -1.0 : 1.0) * (w->pos_m[i] - w->flow_x0) / w->flow_v;
}

static double ground_ums(unit_t *u, double t)
{
    const sim_world_t *w = &u->sim->w;
    const int i = u->id;
    double g = 0.0;

    if (u->sim->k % (SIM_FS * 10) == 0) { /* the river's own noise wanders by about 20 % */
        u->river_mod += 0.1 * (-u->river_mod) + 0.08 * gauss(&u->rng);
    }
    double river = w->river_ums * exp(u->river_mod);
    if (w->rain) {
        double f = t / (w->minutes * 60.0);
        river *= 1.0 + (w->river_noise_gain - 1.0) * f;
    }
    g += river * hiss(&u->river, &u->rng);

    if (w->flow) {
        double xf = (w->flow_upstream ? -1.0 : 1.0) * (w->flow_x0 - w->pos_m[i]) + w->flow_v * (t - w->flow_t0);
        if (t > w->flow_t0) {
            double body = cum_at(u, xf) - cum_at(u, xf - w->flow_len_m);
            double snout = cum_at(u, xf) - cum_at(u, xf - 50.0);
            double a = w->flow_ref_ums * sqrt(body + 3.0 * snout);
            g += a * (0.8 * hiss(&u->flow_lo, &u->rng) + 0.6 * hiss(&u->flow_hi, &u->rng));
        }
    }
    if (w->n_trucks > 0) {
        double p = 0.0;
        for (int k = 0; k < w->n_trucks; k++) {
            double x0 = w->truck_v[k] > 0 ? -1500.0 : w->pos_m[SIM_UNITS - 1] + 1500.0;
            double x = x0 + w->truck_v[k] * (t - w->truck_t0[k]) - w->pos_m[i];
            double r = hypot(x, w->road_offset_m[i]);
            if (r < 600.0) {
                double a = w->truck_ref_ums * pow(10.0 / (r < 3.0 ? 3.0 : r), 1.1);
                p += a * a;
            }
        }
        g += sqrt(p) * hiss(&u->truck, &u->rng);
    }
    if (w->rain) {
        double hit = 0.0;
        if (uni(&u->rng) < w->rain_drops_per_s / SIM_FS) {
            hit = -log(1.0 - uni(&u->rng)) * w->rain_drop_ums * 6.0;
        }
        g += bq_step(&u->rain_ring, hit);
    }
    if (w->animals) {
        double hit = 0.0;
        if (t >= w->animal_t0 && t < w->animal_t1 && t >= u->next_step_s) {
            hit = w->step_peak_ums * (0.4 + 0.6 * uni(&u->rng)) * 9.0;
            if (w->herd_v != 0.0) { /* full strength within 10 m, then falling with distance */
                double x = (w->herd_v > 0 ? -100.0 : w->pos_m[SIM_UNITS - 1] + 100.0) +
                           w->herd_v * (t - w->animal_t0) - w->pos_m[i];
                hit *= 10.0 / fmax(10.0, fabs(x));
            }
            u->next_step_s = t + (0.5 + uni(&u->rng)) / w->steps_per_s;
        }
        g += bq_step(&u->step_ring, hit);
    }
    if (w->quake) {
        double s = t - w->quake_t0 - w->pos_m[i] / 3500.0; /* time after S arrival */
        double env = 0.0;
        if (s >= 0.0) {
            env = (s < 1.0 ? s : 1.0) * exp(-s / w->quake_dur_s);
        } else if (s >= -w->quake_sp_s) {
            env = 0.2;
        }
        /* peak is about 3 times RMS; half the motion is below the geophone's band */
        g += env * w->quake_pgv_ums / 3.0 *
             (0.7 * hiss(&u->quake, &u->rng) + 0.7 * hiss(&u->quake_lo, &u->rng));
    }
    return g * w->site_gain[i];
}

/* ---- geophone and converter ---- */

static bool broken(double since, double t)
{
    return t >= since;
}

static void convert(unit_t *u, double t)
{
    const sim_world_t *w = &u->sim->w;
    const double load = 1000.0 / 1375.0, sens = 28.8, w0 = 2.0 * PI * 10.0, zeta = 0.69, mass = 0.011;
    const sim_geo_fault_t fault = broken(w->geo_fault_t[u->id], t) ? w->geo_fault[u->id] : GEO_GOOD;
    double v_ground = ground_ums(u, t) * 1e-6;
    double volts = sens * load * bq_step(&u->geo, v_ground);

    double ohm = 375.0 * 1000.0 / 1375.0;
    if (fault == GEO_OPEN) {
        volts = 0.0;
        ohm = 1000.0;
    } else if (fault == GEO_SHORT) {
        volts = 0.0;
        ohm = 0.0;
    } else if (fault == GEO_JAMMED) {
        volts = 0.0;
    } else if (fault == GEO_NOISY_CABLE) {
        volts += 4e-3 * gauss(&u->rng);
    }
    if (u->mass_active > 0) {
        u->mass_active--;
        double force = sens * u->idac_a * load / mass;
        for (int k = 0; k < 20; k++) {
            double dt = 1.0 / SIM_FS / 20.0;
            u->mass_v += dt * (force - 2.0 * zeta * w0 * u->mass_v - w0 * w0 * u->mass_x);
            u->mass_x += dt * u->mass_v;
        }
        volts += fault == GEO_GOOD || fault == GEO_NOISY_CABLE ? sens * load * u->mass_v : 0.0;
        volts += u->idac_a * (ohm + u->idac_lead_ohm);
    }
    volts += 1.82e-6 * gauss(&u->rng); /* ADS1220 table 7-1: gain 8, 175 SPS */
    double gain = (double)(1u << ((u->reg[0] >> 1) & 7u));
    double code = volts / (2.048 / gain) * 8388608.0;
    code = code > 8388607.0 ? 8388607.0 : code < -8388608.0 ? -8388608.0 : code;
    u->code = fault == ADC_FROZEN ? 0x1234 : (int32_t)lround(code);

    const bool right_rate = (u->reg[1] & 0xFCu) == 0x64u; /* 175 SPS, normal, continuous */
    if (u->converting && right_rate && fault != ADC_SILENT) {
        /* The converter runs on its own, slower clock: now and then a step passes without a sample. */
        u->adc_phase += u->adc_rate;
        if (u->adc_phase >= 1.0) {
            u->adc_phase -= 1.0;
            sn_node_on_sample(&u->node);
        }
    }
}

static void hal_adc_spi(void *ctx, const uint8_t *tx, uint8_t *rx, size_t n)
{
    unit_t *u = ctx;
    memset(rx, 0, n);
    const double t = u->sim->t;
    if (broken(u->sim->w.geo_fault_t[u->id], t) && u->sim->w.geo_fault[u->id] == ADC_SILENT) {
        return; /* a dead chip answers nothing */
    }
    uint8_t c = tx[0];
    if ((c & 0xFEu) == 0x06u && n == 1) {
        memset(u->reg, 0, sizeof u->reg);
        u->converting = false;
    } else if ((c & 0xFEu) == 0x08u && n == 1) {
        u->converting = true;
    } else if ((c & 0xFEu) == 0x02u && n == 1) {
        u->converting = false; /* power down */
    } else if ((c & 0xF0u) == 0x40u) {
        unsigned at = (c >> 2) & 3u, cnt = (c & 3u) + 1u;
        for (unsigned i = 0; i < cnt && i + 1 < n && at + i < 4; i++) {
            u->reg[at + i] = tx[1 + i];
        }
        static const double amps[8] = { 0, 10e-6, 50e-6, 100e-6, 250e-6, 500e-6, 1000e-6, 1500e-6 };
        /* Each input has 1 kohm in series against surges. Current that leaves through the
         * measuring input AIN0 also drops its voltage there; through AIN2 it does not. */
        const unsigned route = u->reg[3] >> 5;
        u->idac_a = route == 1u || route == 3u ? amps[u->reg[2] & 7u] : 0.0;
        u->idac_lead_ohm = route == 1u ? 1000.0 : 0.0;
        u->mass_active = SIM_FS * 2;
    } else if ((c & 0xF0u) == 0x20u) {
        unsigned at = (c >> 2) & 3u, cnt = (c & 3u) + 1u;
        for (unsigned i = 0; i < cnt && i + 1 < n && at + i < 4; i++) {
            rx[1 + i] = u->reg[at + i];
        }
    } else if (n == 3) {
        uint32_t v = (uint32_t)u->code & 0xffffffu;
        rx[0] = (uint8_t)(v >> 16);
        rx[1] = (uint8_t)(v >> 8);
        rx[2] = (uint8_t)v;
    }
}

/* ---- radar ---- */

static double surface_m(unit_t *u, double t) /* radar to surface */
{
    const sim_world_t *w = &u->sim->w;
    double d = w->water_m;
    if (w->rain) {
        d -= w->river_rise_m_per_h * t / 3600.0;
    }
    if (w->flow && !w->flow_upstream) {
        double s = t - front_time(w, u->id);
        if (s > 0.0) {
            double up = s < w->flow_rise_s ? s / w->flow_rise_s : 1.0;
            double fall = 0.5 + 0.5 * exp(-(s - w->flow_rise_s > 0 ? s - w->flow_rise_s : 0) / 600.0);
            d -= w->flow_h_m * up * fall;
        }
    }
    if (w->animals && w->animal_unit == u->id && t >= w->animal_t0 && t < w->animal_t1 &&
        fmod(t - w->animal_t0, 90.0) < 60.0) {
        d = w->water_m - w->animal_height_m;
    }
    return d;
}

static void radar_step(unit_t *u, double t)
{
    const sim_world_t *w = &u->sim->w;
    const sim_radar_fault_t fault = broken(w->radar_fault_t[u->id], t) ? w->radar_fault[u->id] : RAD_GOOD;
    if (!u->radar_on || t - u->radar_on_t < 0.3 || fault == RAD_SILENT) {
        return;
    }
    if (w->radar_kind == SN_RADAR_LD2413 ? t < u->radar_next_t : !u->radar_asked) {
        return;
    }
    u->radar_next_t = t + 0.16;
    u->radar_asked = false;
    double m = surface_m(u, t);
    if (w->radar_kind == SN_RADAR_LD2413) { /* manual 9.4: 90 % after 2.4 s at one report in 160 ms */
        u->radar_smooth_m = u->radar_smooth_m < -1e8 ? m : u->radar_smooth_m + (m - u->radar_smooth_m) * (1.0 - pow(0.1, 0.16 / 2.4));
        m = u->radar_smooth_m;
    }
    double mm = m * 1000.0 + 20.0 * gauss(&u->rng) + 3.0 * (2.0 * uni(&u->rng) - 1.0);
    if (fault == RAD_FROZEN) {
        mm = u->radar_frozen_mm;
    }
    bool echo = fault != RAD_NO_ECHO && mm > 150.0 && mm < sn_radar_max_mm(w->radar_kind);
    uint8_t f[14];
    int n;
    if (w->radar_kind == SN_RADAR_LD2413) {
        float v = echo ? (float)mm : 0.0f;
        uint32_t bits;
        memcpy(&bits, &v, 4);
        const uint8_t out[14] = { 0xF4, 0xF3, 0xF2, 0xF1, 4, 0, (uint8_t)bits, (uint8_t)(bits >> 8),
                                  (uint8_t)(bits >> 16), (uint8_t)(bits >> 24), 0xF8, 0xF7, 0xF6, 0xF5 };
        memcpy(f, out, 14);
        n = 14;
    } else {
        unsigned v = echo ? (unsigned)mm : 0;
        const uint8_t out[5] = { 1, 3, 2, (uint8_t)(v >> 8), (uint8_t)v };
        memcpy(f, out, 5);
        uint16_t c = 0xffff;
        for (int i = 0; i < 5; i++) {
            c ^= out[i];
            for (int b = 0; b < 8; b++) {
                c = (uint16_t)((c & 1u) ? (c >> 1) ^ 0xA001u : c >> 1);
            }
        }
        f[5] = (uint8_t)c;
        f[6] = (uint8_t)(c >> 8);
        n = 7;
    }
    for (int i = 0; i < n; i++) {
        sn_node_on_radar_byte(&u->node, f[i]);
    }
}

static void hal_radar_send(void *ctx, const uint8_t *buf, size_t n)
{
    static const uint8_t q[8] = { 1, 3, 0, 1, 0, 1, 0xD5, 0xCA }; /* as printed in the DFRobot wiki */
    unit_t *u = ctx;
    u->radar_asked = n == 8 && memcmp(buf, q, 8) == 0;
}

/* ---- radio ---- */

static bool audible(const sim_t *s, int from, int to)
{
    return from != to && !s->w.no_link[from][to];
}

static bool radio_busy_at(const sim_t *s, int who)
{
    for (int i = 0; i < s->n_air; i++) {
        const air_t *a = &s->air[i];
        if (a->src == who || (audible(s, a->src, who) && s->ms >= a->start + 12u)) {
            return true;
        }
    }
    return false;
}

static bool transmit(sim_t *s, int src, const uint8_t *buf, size_t len, bool wake)
{
    if (s->n_air >= 16 || len != SN_FRAME_LEN) {
        return false;
    }
    air_t *a = &s->air[s->n_air++];
    memset(a, 0, sizeof *a);
    a->src = src;
    a->start = s->ms;
    a->end = s->ms + sim_airtime_ms(len, wake);
    a->wake = wake;
    memcpy(a->f, buf, len);
    for (int r = 0; r < SIM_UNITS; r++) {
        a->listening[r] = s->u[r].rx_mode == SN_RX_CONTINUOUS || (wake && s->u[r].rx_mode == SN_RX_DUTY);
    }
    a->listening[SIM_GW] = true;
    s->r.frames_sent++;
    uint8_t type = buf[0] & 0x0f;
    memcpy(s->cap[type][src], buf, len);
    s->has_cap[type][src] = true;
    return true;
}

static void utc(double t, char out[32])
{
    long ms = lround(t * 1000.0);
    snprintf(out, 32, "2026-01-01T%02ld:%02ld:%02ld.%03ldZ", (ms / 3600000L) % 24, (ms / 60000L) % 60,
             (ms / 1000L) % 60, ms % 1000L);
}

/* A public example key, as in docs/message.md. */
static const char LINE_KEY[] = "EXAMPLE-LINE-KEY";

/* Write one line: about message m, or, if m is NULL, about a unit going silent or coming back. */
static void line_out(sim_t *s, const sn_msg_t *m, uint8_t unit, uint32_t silent_s, int rssi)
{
    char text[1024], when[32];
    if (s->json == NULL) {
        return;
    }
    utc(s->t, when);
    const sn_line_t l = { .time = when, .time_ok = true, .line = ++s->lines, .rssi_dbm = rssi, .snr_db = 5,
                          .key = (const uint8_t *)LINE_KEY, .key_len = sizeof LINE_KEY - 1 };
    int n = m != NULL ? sn_json_message(m, &s->gate, &l, text, sizeof text)
                      : sn_json_link(s->gw.net, unit, &s->gate, &l, silent_s, text, sizeof text);
    if (n <= 0) {
        abort();
    }
    fprintf(s->json, "%s\n", text);
}

/* The same news in the short format of the alarm software. */
static void site_out(sim_t *s, const sn_msg_t *m)
{
    char text[SN_SITE_MAX + 1];
    const sn_site_clock_t c = { .utc_s = 1767225600u + (uint32_t)s->t, .time_ok = true, /* 2026-01-01 */
                                .key = (const uint8_t *)LINE_KEY, .key_len = sizeof LINE_KEY - 1 };
    if (s->site_file == NULL) {
        return;
    }
    const int n = sn_site_line(&s->site, &s->gate, m, &c, text, sizeof text);
    if (n < 0) {
        abort();
    }
    if (n > 0) {
        fprintf(s->site_file, "%s\n", text);
    }
}

static void gateway_receive(sim_t *s, const uint8_t *f, int rssi)
{
    sn_msg_t m;
    if (!sn_link_receive(&s->gw, f, SN_FRAME_LEN, &m, s->ms)) {
        return;
    }
    s->r.gw_frames++;
    const bool back = sn_gate_on_msg(&s->gate, &m, s->ms);
    line_out(s, &m, 0, 0, rssi);
    site_out(s, &m);
    int i = m.src - 1;
    if (i < 0 || i >= SIM_UNITS) {
        return;
    }
    if (back) {
        line_out(s, NULL, m.src, 0, rssi);
    }
    if (m.type == SN_T_STATE) {
        if ((m.flags & SN_F_TEST) != 0) {
            s->r.t_gw_drill = s->r.t_gw_drill < 0 ? s->t : s->r.t_gw_drill;
            return;
        }
        s->r.reasons_seen |= 1 << m.u.state.reason;
        if (m.u.state.state == SN_ALARM) {
            s->r.t_gw_alarm = s->r.t_gw_alarm < 0 ? s->t : s->r.t_gw_alarm;
            if (m.u.state.speed_dmps != SN_NONE_U16) {
                s->r.speed_mps = m.u.state.speed_dmps / 10.0;
                s->r.first_speed_mps = s->r.first_speed_mps < 0 ? s->r.speed_mps : s->r.first_speed_mps;
            }
            s->r.direction = m.u.state.direction;
        } else if (m.u.state.state == SN_WATCH) {
            s->r.t_gw_watch = s->r.t_gw_watch < 0 ? s->t : s->r.t_gw_watch;
        }
    }
    if (m.type == SN_T_HEALTH && m.u.health.faults != 0 && s->r.t_fault_gw[i] < 0) {
        s->r.t_fault_gw[i] = s->t;
    }
    if (m.type == SN_T_HEALTH && (m.flags & SN_F_SHUTDOWN) != 0 && s->r.t_goodbye[i] < 0) {
        s->r.t_goodbye[i] = s->t;
    }
    if (m.type == SN_T_TEST) {
        s->r.test_passed[i] = m.u.test.passed;
    }
}

static void radio_step(sim_t *s)
{
    for (int i = 0; i < s->n_air;) {
        if ((int32_t)(s->ms - s->air[i].end) < 0) {
            i++;
            continue;
        }
        air_t a = s->air[i];
        s->air[i] = s->air[--s->n_air];
        for (int r = 0; r <= SIM_UNITS; r++) {
            bool lost = !audible(s, a.src, r) || !a.listening[r];
            if (lost) {
                continue;
            }
            /* No capture effect: any audible overlap kills both frames. Pessimistic. */
            for (int j = 0; j < s->n_air; j++) {
                const air_t *b = &s->air[j];
                if (b->src == r || audible(s, b->src, r)) {
                    lost = true;
                    s->r.collisions++;
                    s->air[j].spoiled = true;
                    break;
                }
            }
            if (lost || a.spoiled || uni(&s->rng) < s->w.loss) {
                continue;
            }
            if (r == SIM_GW) {
                gateway_receive(s, a.f, -95);
            } else if (s->u[r].alive) {
                sn_node_on_rx(&s->u[r].node, a.f, SN_FRAME_LEN);
            }
        }
    }
}

/* ---- the rest of the hardware layer ---- */

/* Every unit was switched on at another time and has its own crystal. */
static uint32_t hal_millis(void *ctx)
{
    const unit_t *u = ctx;
    return u->clock_offset + (uint32_t)((double)u->sim->ms * (1.0 + u->clock_ppm * 1e-6));
}
static void hal_delay(void *ctx, uint32_t us) { (void)ctx; (void)us; }
static void hal_kick(void *ctx) { (void)ctx; }
static uint32_t hal_airtime(void *ctx, size_t len, bool wake) { (void)ctx; return sim_airtime_ms(len, wake); }
static uint16_t hal_batt(void *ctx)
{
    const unit_t *u = ctx;
    double mv = u->sim->w.batt_mv[u->id] - u->sim->w.batt_fall_mv_per_min[u->id] * u->sim->t / 60.0;
    return (uint16_t)(mv > 0.0 ? mv : 0.0);
}
static int8_t hal_temp(void *ctx) { (void)ctx; return 4; }

static void hal_pin(void *ctx, sn_pin_t pin, bool on)
{
    unit_t *u = ctx;
    if (pin == SN_PIN_RADAR_POWER) {
        u->radar_on = on;
        u->radar_on_t = u->sim->t;
        u->radar_smooth_m = -1e9;
        u->radar_asked = false;
    } else if (pin == SN_PIN_ALARM_OUT) {
        u->sim->r.alarm_out += on && !u->alarm_pin ? 1 : 0;
        u->alarm_pin = on;
    }
}

static bool hal_busy(void *ctx)
{
    unit_t *u = ctx;
    return radio_busy_at(u->sim, u->id);
}

static bool hal_send(void *ctx, const uint8_t *buf, size_t len, bool wake)
{
    unit_t *u = ctx;
    return transmit(u->sim, u->id, buf, len, wake);
}

static void hal_mode(void *ctx, sn_rx_mode_t mode) { ((unit_t *)ctx)->rx_mode = mode; }

static bool hal_flash(void *ctx, uint32_t page, const uint8_t *data)
{
    (void)page;
    (void)data;
    ((unit_t *)ctx)->flash_written++;
    return true;
}

static bool hal_nvm_read(void *ctx, void *buf, size_t n)
{
    unit_t *u = ctx;
    memcpy(buf, u->nvm, n);
    return u->nvm_ok;
}

static bool hal_nvm_write(void *ctx, const void *buf, size_t n)
{
    unit_t *u = ctx;
    memcpy(u->nvm, buf, n);
    u->nvm_ok = true;
    return true;
}

static bool gw_busy(void *ctx) { return radio_busy_at(ctx, SIM_GW); }
static bool gw_send(void *ctx, const uint8_t *buf, size_t len, bool wake) { return transmit(ctx, SIM_GW, buf, len, wake); }

static bool gw_nvm_read(void *ctx, void *buf, size_t n)
{
    sim_t *s = ctx;
    memcpy(buf, s->gw_nvm, n);
    return s->gw_nvm_ok;
}

static bool gw_nvm_write(void *ctx, const void *buf, size_t n)
{
    sim_t *s = ctx;
    memcpy(s->gw_nvm, buf, n);
    s->gw_nvm_ok = true;
    return true;
}

/* ---- set up and run ---- */

static void unit_config(const sim_t *s, int i, sn_cfg_t *cfg)
{
    sn_cfg_default(cfg, (uint8_t)(i + 1));
    cfg->radar = s->w.radar_kind;
    cfg->level.max_mm = sn_radar_max_mm(cfg->radar);
    for (int j = 0; j < SIM_UNITS; j++) {
        cfg->vote.pos_m[j] = (uint16_t)s->w.pos_m[j];
    }
}

sim_t *sim_new(const sim_world_t *w, uint64_t seed)
{
    sim_t *s = calloc(1, sizeof *s);
    if (s == NULL) {
        abort();
    }
    s->w = *w;
    s->rng.s = seed * 1000003u + 17u;
    memset(&s->r, 0, sizeof s->r);
    s->r.t_gw_alarm = s->r.t_gw_watch = s->r.t_gw_drill = s->r.speed_mps = s->r.first_speed_mps = -1.0;
    s->r.direction = -1;
    sn_gate_init(&s->gate);
    sn_site_init(&s->site);
    for (int i = 0; i < SIM_UNITS; i++) {
        unit_t *u = &s->u[i];
        u->sim = s;
        u->id = i;
        u->alive = true;
        u->rng.s = seed * 7919u + (uint64_t)i * 104729u + 5u;
        rng_t parts = { .s = seed * 104729u + (uint64_t)i * 7919u + 11u };
        u->adc_rate = 0.969 + 0.031 * uni(&parts); /* 169.6 to 175 per second: 173.1 with 2 % either way, cut at 175 */
        u->clock_ppm = 100.0 * (2.0 * uni(&parts) - 1.0);
        u->clock_offset = (uint32_t)(4294967295.0 * uni(&parts));
        u->river = hiss_make(12.0, 0.6);
        u->flow_lo = hiss_make(12.0, 0.8);
        u->flow_hi = hiss_make(28.0, 0.8);
        u->truck = hiss_make(14.0, 2.0);
        u->quake = hiss_make(8.0, 0.8);
        u->quake_lo = hiss_make(2.5, 0.8);
        u->rain_ring = bq_make('b', 45.0, 2.0);
        u->step_ring = bq_make('b', 25.0, 2.0);
        u->geo = bq_make('h', 10.0, 1.0 / (2.0 * 0.69));
        u->next_step_s = 0.0;
        u->radar_frozen_mm = w->water_m * 1000.0;
        flow_prepare(u);
        u->hal = (sn_hal_t){ .ctx = u, .millis = hal_millis, .adc_spi = hal_adc_spi,
            .radar_uart_send = hal_radar_send, .delay_us = hal_delay, .pin_set = hal_pin,
            .radio_airtime_ms = hal_airtime, .radio_busy = hal_busy, .radio_send = hal_send,
            .radio_rx_mode = hal_mode, .battery_mv = hal_batt, .temp_c = hal_temp,
            .flash_write_page = hal_flash, .flash_pages = 65536, .nvm_read = hal_nvm_read,
            .nvm_write = hal_nvm_write, .watchdog_kick = hal_kick };
        sn_cfg_t cfg;
        unit_config(s, i, &cfg);
        sn_node_init(&u->node, &u->hal, &cfg);
        s->r.t_first_vote[i] = s->r.t_flow_vote[i] = s->r.t_alarm[i] = s->r.t_fault_gw[i] = -1.0;
        s->r.t_goodbye[i] = s->r.t_silent[i] = s->r.t_dead[i] = -1.0;
        s->r.t_front[i] = w->flow ? front_time(w, i) : -1.0;
        s->r.test_passed[i] = -1;
    }
    s->gw_hal = (sn_hal_t){ .ctx = s, .radio_airtime_ms = hal_airtime, .radio_busy = gw_busy,
        .radio_send = gw_send, .nvm_read = gw_nvm_read, .nvm_write = gw_nvm_write };
    sn_link_init(&s->gw, &s->gw_hal, s->u[0].node.cfg.net, SN_GATEWAY_ID, s->u[0].node.cfg.key,
                 s->u[0].node.cfg.hops, false);
    return s;
}

void sim_free(sim_t *s)
{
    free(s);
}

static void watch_unit(sim_t *s, unit_t *u)
{
    const int i = u->id;
    const sn_node_t *n = &u->node;
    const uint8_t bit = (uint8_t)(1u << i);
    if (n->evidence != 0 && s->r.t_first_vote[i] < 0) {
        s->r.t_first_vote[i] = s->t;
    }
    if ((n->net.flow_mask & bit) != 0 && s->r.t_flow_vote[i] < 0) {
        s->r.t_flow_vote[i] = s->t;
    }
    if (n->net.state == SN_ALARM && s->r.t_alarm[i] < 0) {
        s->r.t_alarm[i] = s->t;
    }
    double rms = n->seis.rms_nm / 1000.0;
    s->r.max_rms_ums[i] = rms > s->r.max_rms_ums[i] ? rms : s->r.max_rms_ums[i];
    s->r.airtime_ms[i] = n->link.airtime_ms;
}

static void step(sim_t *s)
{
    s->t = (double)s->k / SIM_FS;
    s->ms = (uint32_t)(s->k * 1000u / SIM_FS);
    radio_step(s);
    for (int i = 0; i < SIM_UNITS; i++) {
        unit_t *u = &s->u[i];
        if (u->alive && s->w.dead_t[i] >= 0.0 && s->t >= s->w.dead_t[i]) {
            u->alive = false;
            s->r.t_dead[i] = s->t;
        }
        if (u->alive && s->w.flow && s->w.flow_h_m >= s->w.kill_h_m &&
            s->t >= s->r.t_front[i] + s->w.kill_after_s) {
            u->alive = false;
            s->r.t_dead[i] = s->t;
        }
        if (u->alive && hal_batt(u) < 3000) { /* the charger BQ25185 cuts the battery off */
            u->alive = false;
            s->r.t_dead[i] = s->t;
        }
        if (!u->alive) {
            continue;
        }
        convert(u, s->t);
        radar_step(u, s->t);
        if (s->k % 4 == (uint64_t)i) {
            sn_node_poll(&u->node);
        }
        if (s->k % 35 == 0) {
            watch_unit(s, u);
            s->r.radar_on_ms[i] += u->radar_on ? 200 : 0;
            s->r.fast_ms[i] += u->node.fast ? 200 : 0;
            s->r.listen_ms[i] += u->rx_mode == SN_RX_CONTINUOUS ? 200 : 0;
        }
        if (u->wave != NULL && s->k % SIM_FS == 0) {
            fprintf(u->wave, "%.0f,%.2f,%.2f,%.2f,%.3f,%d,%d\n", s->t, u->node.seis.rms_nm / 1000.0,
                    u->node.seis.threshold_nm / 1000.0, sn_seis_background_nm(&u->node.seis) / 1000.0,
                    u->node.level.distance_mm / 1000.0, u->node.evidence, (int)u->node.net.state);
        }
    }
    if (s->k % 20 == 7) {
        sn_link_poll(&s->gw, s->ms);
        for (uint8_t unit; (unit = sn_gate_poll(&s->gate, s->ms)) != 0;) {
            const sn_unit_view_t *v = &s->gate.u[unit - 1];
            line_out(s, NULL, unit, (s->ms - v->heard_ms) / 1000u, 0);
            s->r.false_silent += unit <= SIM_UNITS && s->u[unit - 1].alive && !v->shutdown ? 1 : 0;
            if (unit <= SIM_UNITS && s->r.t_silent[unit - 1] < 0) {
                s->r.t_silent[unit - 1] = s->t;
                s->r.gone[unit - 1] = v->gone;
            }
        }
    }
    s->r.rejected = s->gw.rejected;
    s->k++;
}

void sim_run_until(sim_t *s, double t_s)
{
    while ((double)s->k / SIM_FS < t_s) {
        step(s);
    }
}

const sim_result_t *sim_result(const sim_t *s) { return &s->r; }
void sim_log_json(sim_t *s, FILE *f) { s->json = f; }
void sim_log_site(sim_t *s, FILE *f) { s->site_file = f; }
const sn_node_t *sim_node(const sim_t *s, int unit) { return &s->u[unit].node; }
void sim_wave_log(sim_t *s, int unit, FILE *f) { s->u[unit].wave = f; }
uint32_t sim_flash_pages(const sim_t *s, int unit) { return s->u[unit].flash_written; }

void sim_command(sim_t *s, uint8_t cmd, uint8_t dst)
{
    sn_msg_t m;
    memset(&m, 0, sizeof m);
    m.type = SN_T_COMMAND;
    m.u.command.cmd = cmd;
    m.u.command.dst = dst;
    sn_link_send(&s->gw, &m, true, NULL, s->ms);
}

void sim_inject(sim_t *s, const uint8_t *frame, int len)
{
    for (int i = 0; i < SIM_UNITS; i++) {
        if (s->u[i].alive) {
            sn_node_on_rx(&s->u[i].node, frame, len);
        }
    }
    if (len == SN_FRAME_LEN) {
        gateway_receive(s, frame, -60);
    }
}

bool sim_capture(const sim_t *s, uint8_t type, uint8_t src, uint8_t frame[SN_FRAME_LEN])
{
    int slot = src == SN_GATEWAY_ID ? SIM_GW : src - 1;
    memcpy(frame, s->cap[type & 15][slot], SN_FRAME_LEN);
    return s->has_cap[type & 15][slot];
}

void sim_restart(sim_t *s, int unit)
{
    unit_t *u = &s->u[unit];
    sn_cfg_t cfg;
    unit_config(s, unit, &cfg);
    sn_node_init(&u->node, &u->hal, &cfg);
}
