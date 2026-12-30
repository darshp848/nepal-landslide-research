/* Runs the detector alone and the whole station on converter codes from standard input
 * (32-bit little endian, 175 a second). One line for each finding, a summary at the end.
 * Three more copies of the detector start a quarter, a half and three quarters of a second later: they
 * show which decisions hang on where the seconds happen to fall ("PHASE" lines).
 * The station's clock passes its 49-day overflow 15 days after the start. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "hs_sim.h"

#define HEALTH_LIMIT_MS (HS_HEALTH_MS + 5000u)

int main(int argc, char **argv)
{
    static sim_t sim;
    static hs_node_t node;
    static hs_detect_t det, late[3];
    static int32_t buf[65536];
    const bool list_seconds = argc > 1 && strcmp(argv[1], "-s") == 0; /* loudness of every second */
    const uint8_t key[] = "EXAMPLE-KEY-0000";
    hs_cfg_t cfg = { .net = 1, .unit = 7, .partner = 0, .listen_only = false };
    memcpy(cfg.key, key, 16);
    sim_init(&sim, 7);
    sim.busy_share = 0.2;
    sim.clock_offset = 0u - 15u * 86400u * 1000u;
    hs_detect_init(&det);
    for (int j = 0; j < 3; j++) {
        hs_detect_init(&late[j]);
    }
    hs_node_init(&node, &sim.hal, &sim.store, &cfg);

    uint64_t i = 0, last_health = 0, max_health_gap = 0, last_decision = 0, max_silence = 0, decided = 0;
    uint32_t last_t = 0, seen_frames = 0, healths = 0, alarms = 0, max_episode = 0, votes = 0;
    uint64_t worst_ms = 0;
    bool waiting = false;
    size_t n;
    while ((n = fread(buf, 4, 65536, stdin)) > 0) {
        for (size_t k = 0; k < n; k++, i++) {
            if (hs_detect_push(&det, buf[k])) {
                if (det.alarm) {
                    printf("DET %lu onset %lu peak %.3f bg %.4f top %lu quake %d\n", (unsigned long)(det.t - 1u),
                           (unsigned long)det.onset, hs_to_nm(det.peak) / 1000.0, hs_to_nm(det.background) / 1000.0,
                           (unsigned long)det.top_s, det.quake_shaped);
                }
                if (list_seconds) {
                    printf("S %lu %lu %lu\n", (unsigned long)(det.t - 1u), (unsigned long)hs_to_nm(det.rms),
                           (unsigned long)hs_to_nm(det.threshold));
                }
                const uint32_t age = det.running ? det.t - det.onset : 0;
                max_episode = age > max_episode ? age : max_episode;
            }
            for (uint32_t j = 0; j < 3; j++) {
                if (i >= 44u * (j + 1u) && hs_detect_push(&late[j], buf[k]) && late[j].alarm) {
                    printf("PHASE %lu %lu\n", (unsigned long)(j + 1u), (unsigned long)(late[j].t - 1u));
                }
            }
            sim.ms = 1000u + i * 1000u / 175u;
            sim.code = buf[k];
            hs_node_on_sample(&node);
            if (node.det.t != last_t) {
                last_t = node.det.t;
                last_decision = sim.ms;
            }
            max_silence = sim.ms - last_decision > max_silence ? sim.ms - last_decision : max_silence;
            if (node.alarms != alarms) {
                alarms = node.alarms;
                decided = sim.ms;
                waiting = true;
                printf("NODE %.3f\n", (double)(decided - 1000u) / 1000.0);
            }
            hs_node_poll(&node);
            while (seen_frames != sim.frames) {
                const sim_frame_t *f = &sim.frame[seen_frames++ % SIM_FRAMES];
                sn_msg_t m;
                if (!sn_msg_decode(f->b, SN_FRAME_LEN, key, &m)) {
                    printf("BAD frame\n");
                    return 2;
                }
                if (m.type == SN_T_HEALTH) {
                    if (healths++ > 0 && f->end_ms - last_health > max_health_gap) {
                        max_health_gap = f->end_ms - last_health;
                    }
                    last_health = f->end_ms;
                } else if (m.type == SN_T_VOTE) {
                    votes++;
                    if (waiting && m.u.vote.vote == SN_VOTE_FLOW) {
                        waiting = false;
                        const uint64_t took = f->end_ms - decided;
                        worst_ms = took > worst_ms ? took : worst_ms;
                        printf("SENT %lu ms after the decision\n", (unsigned long)took);
                    }
                }
            }
        }
    }
    if (healths > 0 && sim.ms - last_health > max_health_gap && sim.ms - last_health > HEALTH_LIMIT_MS) {
        max_health_gap = sim.ms - last_health;
    }
    printf("END seconds %lu alarms %lu health %lu max_health_gap_ms %lu max_silence_ms %lu max_episode_s %lu "
           "worst_send_ms %lu votes %lu airtime_ms %lu dropped %lu faults %u pages %lu history_min %lu bg_um_s %.4f waiting %d\n",
           (unsigned long)(i / 175u), (unsigned long)alarms, (unsigned long)healths, (unsigned long)max_health_gap,
           (unsigned long)max_silence, (unsigned long)max_episode, (unsigned long)worst_ms, (unsigned long)votes,
           (unsigned long)node.link.airtime_ms, (unsigned long)node.link.dropped, node.faults, (unsigned long)sim.pages,
           (unsigned long)node.det.history, hs_to_nm(node.det.background) / 1000.0, waiting);
    return 0;
}
