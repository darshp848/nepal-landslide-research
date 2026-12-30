/* Two stations with real recordings of the same event, one radio channel between them.
 *   replay_pair A.i32 B.i32 FIRST_SECOND LAST_SECOND      codes of 175 a second, same start
 * Prints what the pair concluded within the window. The first station is unit 7, the other unit 8. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "hs_sim.h"

int main(int argc, char **argv)
{
    static sim_t sim[2];
    static hs_node_t node[2];
    uint32_t seen[2] = { 0, 0 };
    FILE *f[2];
    if (argc != 5 || (f[0] = fopen(argv[1], "rb")) == NULL || (f[1] = fopen(argv[2], "rb")) == NULL) {
        return 1;
    }
    const uint64_t from = strtoull(argv[3], NULL, 10) * 175u, to = strtoull(argv[4], NULL, 10) * 175u;
    for (int k = 0; k < 2; k++) {
        hs_cfg_t cfg = { .net = 1, .unit = (uint8_t)(7 + k), .partner = (uint8_t)(8 - k) };
        memcpy(cfg.key, "EXAMPLE-KEY-0000", 16);
        sim_init(&sim[k], 7u + (uint32_t)k);
        hs_node_init(&node[k], &sim[k].hal, &sim[k].store, &cfg);
    }
    int32_t code[2];
    uint64_t siren = 0, first = 0;
    for (uint64_t i = 0; fread(&code[0], 4, 1, f[0]) == 1 && fread(&code[1], 4, 1, f[1]) == 1; i++) {
        for (int k = 0; k < 2; k++) {
            sim[k].ms = 1000u + i * 1000u / 175u;
            sim[k].code = code[k];
            hs_node_on_sample(&node[k]);
            hs_node_poll(&node[k]);
        }
        for (int k = 0; k < 2; k++) {
            while (seen[k] != sim[k].frames && sim[k].frame[seen[k] % SIM_FRAMES].end_ms <= sim[k].ms) {
                const sim_frame_t *x = &sim[k].frame[seen[k]++ % SIM_FRAMES];
                if (x->wake || sim[1 - k].rx == SN_RX_CONTINUOUS) {
                    hs_node_on_rx(&node[1 - k], x->b, SN_FRAME_LEN);
                }
            }
        }
        if (i >= from && i <= to) {
            first = first == 0 && (node[0].voting || node[1].voting) ? i : first;
            siren = siren == 0 && (sim[0].siren || sim[1].siren) ? i : siren;
        }
    }
    printf("PAIR first %ld agreed %ld\n", first != 0 ? (long)(first / 175u) : -1L, siren != 0 ? (long)(siren / 175u) : -1L);
    return 0;
}
