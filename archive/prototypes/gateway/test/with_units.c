/* The gateway fed by the real firmware of three simulated river units (pull request 1): a quiet
 * time, a drill, then a flood wave of 12 m/s that destroys the units one after the other.
 *   with_units PACKETS      writes every packet the gateway sends, one hexadecimal line each */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "gw_core.h"
#include "sim.h"

static uint8_t flash[16 * GW_SECTOR];
static double t;
static double siren_at = -1, first_alarm = -1;
static FILE *out;
static gw_t g;
static gw_cfg_t cfg;
static sim_t *s;
static uint8_t answer[GW_PKT_MAX];
static size_t answer_n;

static uint64_t f_ms(void *c) { (void)c; return (uint64_t)(t * 1000.0); }
static bool f_clock(void *c, uint32_t *u) { (void)c; *u = 1798000000u + (uint32_t)t; return true; }
static void f_set(void *c, uint32_t u) { (void)c; (void)u; }
static uint32_t f_rand(void *c) { (void)c; return 77; }
static uint16_t f_mv(void *c) { (void)c; return 13100; }
static int8_t f_temp(void *c) { (void)c; return 4; }
static void f_siren(void *c, bool on) { (void)c; siren_at = on && siren_at < 0 ? t : siren_at; }
static bool f_read(void *c, uint32_t a, void *p, size_t n) { (void)c; memcpy(p, flash + a, n); return true; }
static bool f_prog(void *c, uint32_t a, const void *p, size_t n)
{
    (void)c;
    for (size_t i = 0; i < n; i++) { flash[a + i] &= ((const uint8_t *)p)[i]; }
    return true;
}
static bool f_erase(void *c, uint32_t k) { (void)c; memset(flash + k * GW_SECTOR, 0xFF, GW_SECTOR); return true; }
static uint32_t f_air(void *c, size_t n, bool w) { (void)c; return sim_airtime_ms(n, w); }
static bool f_busy(void *c) { (void)c; return false; }
static bool f_send(void *c, const uint8_t *p, size_t n, bool w)
{
    sn_msg_t m;
    (void)c; (void)w;
    if (sn_msg_decode(p, (int)n, cfg.radio_key, &m) && m.type == SN_T_COMMAND) {
        sim_command(s, m.u.command.cmd, m.u.command.dst); /* so a question reaches the real units */
    }
    return true;
}
static void f_power(void *c, int l, bool on) { (void)c; (void)l; (void)on; }
static gw_link_state_t f_state(void *c, int l) { (void)c; (void)l; return GW_LS_READY; }
static bool f_link(void *c, int l, const uint8_t *p, size_t n)
{
    (void)c; (void)l;
    for (size_t i = 0; i < n; i++) { fprintf(out, "%02x", p[i]); }
    fputc('\n', out);
    answer_n = gw_pkt_begin(answer, GW_P_ACK, cfg.gateway, g.kb.journal);
    for (const uint8_t *q = p + GW_PKT_HEAD; q + GW_ITEM_HEAD <= p + n - GW_PKT_TAG; q += GW_ITEM_HEAD + q[5]) {
        if (gw_g32(q) != 0) {
            memcpy(answer + answer_n, q, 4);
            answer_n += 4;
            first_alarm = first_alarm < 0 && (q[4] & 15) == GW_C_FLOW ? t : first_alarm;
        }
    }
    answer_n = gw_pkt_end(answer, answer_n, cfg.packet_key, cfg.packet_key_len);
    return true;
}

int main(int argc, char **argv)
{
    static const char text[] = "line_key=\"EXAMPLE-LINE-KEY\"\npacket_key=\"EXAMPLE-PACKET-KEY\"\n"
        "unit1=river\nunit2=river\nunit3=river\nsiren_rule=off\nlink1=mobile\n";
    static uint8_t last[8][4][SN_FRAME_LEN];
    if (argc != 2 || (out = fopen(argv[1], "w")) == NULL) {
        return 2;
    }
    sim_world_t w;
    sim_world_default(&w);
    w.flow = true; w.flow_t0 = 2400.0; w.flow_x0 = -1500.0; w.flow_v = 12.0; w.flow_h_m = 6.0;
    w.flow_ref_ums = 1500.0; w.flow_ref_m = 15.0; w.kill_h_m = 5.0; w.kill_after_s = 5.0;
    s = sim_new(&w, 42);
    gw_cfg_default(&cfg);
    if (gw_cfg_parse(&cfg, text, sizeof text - 1) != 0) {
        return 2;
    }
    cfg.net = sim_node(s, 0)->cfg.net;
    memcpy(cfg.radio_key, sim_node(s, 0)->cfg.key, 16);
    memset(flash, 0xFF, sizeof flash);
    const gw_hal_t hal = { .millis = f_ms, .clock_get = f_clock, .clock_set = f_set, .random32 = f_rand, .battery_mv = f_mv,
        .temp_c = f_temp, .siren = f_siren, .flash_sectors = 16, .flash_read = f_read, .flash_program = f_prog, .flash_erase = f_erase,
        .radio_airtime_ms = f_air, .radio_busy = f_busy, .radio_send = f_send, .link_power = f_power, .link_state = f_state, .link_send = f_link };
    if (!gw_init(&g, &cfg, &hal)) {
        return 2;
    }
    gw_on_time(&g, 1798000000u);
    double silent[3] = { -1, -1, -1 };
    bool drilled = false;
    for (t = 0.01; t < 4200.0; t += 0.01) {
        sim_run_until(s, t);
        if (!drilled && t > 1500.0) {
            drilled = true;
            sim_command(s, SN_CMD_DRILL, SN_UNIT_ALL);
        }
        for (uint8_t u = 1; u <= 3; u++) {
            for (uint8_t k = 1; k <= 4; k++) {
                uint8_t f[SN_FRAME_LEN];
                if (sim_capture(s, k, u, f) && memcmp(f, last[k][u], sizeof f) != 0) {
                    memcpy(last[k][u], f, sizeof f);
                    gw_on_radio(&g, f, sizeof f);
                }
            }
            silent[u - 1] = silent[u - 1] < 0 && g.gate.u[u - 1].silent ? t : silent[u - 1];
        }
        gw_poll(&g);
        if (answer_n > 0) {
            gw_on_packet(&g, 0, answer, answer_n);
            answer_n = 0;
        }
    }
    const sim_result_t *r = sim_result(s);
    printf("front at the units %.0f, %.0f, %.0f s; first alarm sent %.1f s; siren %.1f s\n", r->t_front[0], r->t_front[1], r->t_front[2],
           first_alarm, siren_at);
    printf("units destroyed %.0f, %.0f, %.0f s; called silent %.0f, %.0f, %.0f s\n", r->t_dead[0], r->t_dead[1], r->t_dead[2],
           silent[0], silent[1], silent[2]);
    printf("frames %u, refused %u, waiting %u\n", g.frames, g.refused, g.n_pend);
    const bool good = siren_at > w.flow_t0 && siren_at < r->t_front[2] && first_alarm > w.flow_t0 && g.n_pend == 0 && silent[0] > r->t_dead[0] &&
                      silent[1] > r->t_dead[1] && silent[2] > r->t_dead[2];
    printf("%s\n", good ? "good" : "WRONG");
    sim_free(s);
    return fclose(out) != 0 || !good;
}
