/* How often things fail in the simulated world. These are ASSUMPTIONS, chosen to be harsher than
 * hoped for, not measurements: see docs/PASS_MARKS.md. Delays follow docs/LINKS.md where a source exists. */
#ifndef SIM_SETTINGS_H
#define SIM_SETTINGS_H

typedef struct {
    double up_h, down_h;       /* mean time the network works, and is away */
    double silent_share;       /* outages in which the modem still says "ready" */
    double reg_s, reg_spread;  /* from power-on to ready: middle value, spread (log-normal) */
    double notice_s;           /* mean time until the modem notices that the network has gone */
    double busy_s;             /* the modem is busy with one message so long */
    double delay_s, delay_spread; /* one way: middle value, spread (log-normal) */
    double loss;               /* one message, each way */
    double hang_h;             /* mean time until a modem hangs while saying "ready" */
} link_world_t;

/*                               up    down  silent reg  spread notice busy delay spread loss  hang */
static const link_world_t LINK_WORLD[] = {
    [0] = { 0 },
    [1] = /* mobile    */ {      12.0, 2.0,  0.3,   20,  0.5,   20,    0.3, 0.5,  0.8,   0.03, 120 },
    [2] = /* nano      */ {      48.0, 1.0,  0.3,   180, 0.5,   30,    5.0, 12.0, 0.5,   0.03, 240 },
    [3] = /* iridium   */ {      0.40, 0.05, 0.1,   20,  0.5,   10,    5.0, 12.0, 0.5,   0.05, 240 },
    [4] = /* starlink  */ {      48.0, 2.0,  0.3,   180, 0.3,   10,    0.1, 0.1,  0.5,   0.01, 240 },
};

#define MOBILE_DIES_AFTER_ALARM 0.15  /* chance; within 10 min of the alarm; stays away 1 to 8 h */
#define PACKET_DOUBLED 0.03
#define PACKET_DAMAGED 0.02
#define PACKET_VERY_LATE 0.01         /* takes 10 to 100 times as long */

#define FRAME_LOST 0.10
#define FRAME_DAMAGED 0.02
#define FRAME_RELAYED 0.10            /* a second copy through a neighbour */
#define REPLAY_EVERY_S 300.0          /* a stranger sends an old frame */
#define FORGED_EVERY_S 300.0          /* or one with a wrong signature */

#define CUT_EVERY_H 12.0              /* power cuts at random */
#define CUT_MAX_S 600.0
#define CUT_AFTER_ALARM 0.2           /* chance of a cut within 60 s after an alarm, up to 120 s long */
#define CUT_IN_WRITE 0.5              /* share of cuts that fall into a write to flash */
#define CLOCK_PPM 3.5
#define CLOCK_LOST 0.02               /* share of power cuts after which the clock chip has lost the time */
#define CLOCK_WRONG 0.005             /* share of times from a network that are wrong, by up to 30 days */
#define FLASH_FAILS 1e-4              /* share of writes that the flash refuses */
#define UNIT_RESTART_H 200.0          /* mean time between restarts of a unit */
#define BATTERY_LOW 0.1               /* share of worlds in which the battery sinks to empty and back */

#define ALARMS_PER_WORLD 50
#define ALARM_GAP_MIN_S 1800.0
#define ALARM_GAP_MAX_S 5400.0
#define CALM_END_S 10800.0

#endif
