/* Writes what the gateway says during a drill and one flow, then during a battery running empty:
 * example input for the alarm software. Everything in it is simulated.
 *   sample LINES SITES    detailed lines, and the short format of the alarm software */
#include <stdio.h>

#include "sim.h"

int main(int argc, char **argv)
{
    FILE *lines = argc == 3 ? fopen(argv[1], "w") : NULL;
    FILE *sites = argc == 3 ? fopen(argv[2], "w") : NULL;
    if (lines == NULL || sites == NULL) {
        fprintf(stderr, "usage: sample LINES SITES\n");
        return 2;
    }
    sim_world_t w;
    sim_world_default(&w);
    w.flow = true;
    w.flow_t0 = 400.0;
    w.flow_x0 = -1500.0;
    w.flow_v = 12.0;
    w.flow_h_m = 6.0;
    w.flow_ref_ums = 1500.0;
    w.flow_ref_m = 15.0;
    w.kill_h_m = 5.0;
    w.kill_after_s = 5.0;
    sim_t *s = sim_new(&w, 42);
    sim_log_json(s, lines);
    sim_log_site(s, sites);
    sim_run_until(s, 100.0);
    sim_command(s, SN_CMD_SELFTEST, SN_UNIT_ALL);
    sim_run_until(s, 130.0);
    sim_command(s, SN_CMD_DRILL, SN_UNIT_ALL);
    sim_run_until(s, 160.0);
    sim_command(s, SN_CMD_WATCH, SN_UNIT_ALL);
    sim_run_until(s, 900.0);
    sim_free(s);

    /* a second, separate simulation: unit 2 runs out of battery */
    sim_world_default(&w);
    w.batt_mv[1] = 3120.0;
    w.batt_fall_mv_per_min[1] = 10.0;
    s = sim_new(&w, 43);
    sim_log_json(s, lines);
    sim_run_until(s, 900.0);
    sim_free(s);
    return fclose(lines) != 0 || fclose(sites) != 0;
}
