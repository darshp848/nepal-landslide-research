> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Pass marks

Written and committed on 2026-12-24 before any gateway code existed. The five marks come from the task; this page says how each is counted. Later changes are listed at the end with their reason.

**What these runs can show:** that the program does what the design says when links, power and radio fail in the ways listed here.
**What they cannot show:** how often real links fail in a Nepali valley. The failure rates are assumptions, in `sim/settings.h`, committed before the first judged run.

## The simulated world

- 200 separate worlds with 50 alarms each: 10,000 alarms. Seeds 1 to 50 are for development; the judged run uses seeds from 1001 up, not looked at before.
- Two head stations (units 1, 2) and three river units (3, 4, 5) talk in the frames of `sensornode/docs/message.md`.
- The real gateway code runs, with a simulated flash memory, clock chip, radio and link modems. The receiver is simulated in the same program; a second one, in Python, reads what arrived and must agree.
- Each world draws one set of links: mobile only; mobile + fixed satellite; mobile + Iridium; mobile + both; all four with Starlink. And one siren rule.
- Links fail at random, all at once at times, and mobile often fails just after an alarm. Modems hang without saying so. Messages and acknowledgements get lost, doubled, damaged and late.
- The power fails at random moments, and more often just after an alarm. A cut during a write to flash leaves a half-written, partly random page or sector.
- Radio frames get lost, damaged and doubled. A stranger replays old frames and sends frames with wrong signatures, also straight after a restart.

## Marks

| No | Mark | How it is counted |
|---|---|---|
| 1 | At least 99 % delivered within 60 s whenever at least one link is up | An alarm counts if the box had power and the **network** of at least one fitted link was up without a break from the alarm to 60 s later. **No allowance** for a modem that is still starting, hung, or switched off, Starlink included. The clock starts at the end of the first alarm frame on the air, even if the box misses that frame. Delivered: the receiver holds an authentic alarm item of this event. |
| 2a | None lost after a power cut: random cuts | Every alarm item that the box has stored, and every one of the 10,000 alarms, is at the receiver at the end of its world. The last 3 h of a world have power and links. |
| 2b | None lost after a power cut: every moment | A short scene with an alarm is repeated with the power cut at **every single byte written and every erase**. After the restart each alarm item stored before the cut must arrive, nothing may be sent twice under another number, and the box must work on. 0 failures. |
| 3 | No siren from a repeated, broken or wrongly signed message | 0 siren starts that are not explained by true frames which satisfy the owner's rule. Drills must not ring it either. Checked by a separate judge in the simulator, not by the gateway's own opinion. |
| 4 | Thirty simulated days without a crash or growing memory | 30 days in 8 worlds with memory and overflow checks switched on: no error. 30 days in one normal process: resident memory after day 30 not above that after day 1 by more than 64 kB. The core must not call malloc. |
| 5 | A dead unit is reported within 25 minutes | 1,000 units die at a random moment, with 10 % of radio frames lost. Counted like mark 1: box powered and one link network up from the death to 25 min later. The report must be **at the receiver** within 25 min in every counted case. |

## Extra marks, chosen here

| No | Mark | Reason |
|---|---|---|
| 6 | When true frames satisfy the rule and the box has power, the siren is on within 2 s, in 100 %, with no link up at all | A siren that never rings would pass mark 3 |
| 7 | Living units wrongly called dead: at most 1 per unit and month at 10 % frame loss | Mark 5 could be met by calling everybody dead early |
| 8 | The gateway core fits the processor of the river unit (256 kB flash, 64 kB memory) with 20 % of each free, and its unit tests pass on an emulated Cortex-M4 | "smallest processor that does the job" |
| 9 | The program on a PC, killed with SIGKILL at random moments, delivers every alarm to the Python receiver | the same claim for the running program, not only the simulator |

## Reported without a mark

Delay after a power cut; delay by link set and by which single link was up; number of doubles; bytes per link; flash wear; alarms not within 60 s, each with its cause.

## Changes after this page was committed

All made on development seeds, before the judged run, on 2026-12-24.

1. **Mark 2a, alarms that nobody could hear.** Units speak by radio and nobody keeps their words. An alarm that begins and ends while the box has no power is never heard. Such alarms are counted and shown separately; they are not called delivered, and they are not hidden.
2. **Mark 6 is weaker than first written.** First: siren within 2 s of the first true frame that meets the rule, in 100 %. This clashes with mark 3: a frame that was sent while the box was off, recorded by a stranger and played back after the restart cannot be told from a true one, because the radio format has no time of day. Mark 3 comes from the task, mark 6 from me, so mark 6 gave way: after a pause with missed messages the box waits for a second vote of the same unit that fits in time (about 5 s; up to three votes if a recording came in between). Now judged: within 2 s once the box has heard two earlier votes of that unit in this event. The share within 2 s of the **first** frame is printed too.
3. **Mobile network after an alarm** fails in 15 % of alarms for 1 to 8 h, first 50 % for 1 to 24 h. With one alarm an hour the first setting kept the mobile network away nearly always, so that link was hardly tested. This makes the average delay look better and the mix less harsh.
4. **The judge of the siren** first took a recorded frame for a true one if the box had missed the original. It is now a repeat if it is older than 30 s: stricter.
5. Mended in the simulator to act like the real unit: three "it stopped" messages at the end of an event, and the group alarm repeated once a minute.
6. **After a skeptical review by a second agent (13 faults in the program, 8 in the judge), still before the judged run:**
   - The judge would have passed a siren that never stops. New: ringing beyond the siren time after the last true reason must be 0 s. Exception: after a restart with a lost clock the box rings its full time again.
   - The scene for mark 2b never made the journal move items. It does now, and the run fails if it does not.
   - The world got harsher: writes that the flash refuses, clock chips that lose the time, wrong network times, units that restart, batteries that run down.
   - Arrivals are matched to alarms by the moment the box made the item, not by its clock.
   - Mark 6: copies played by the stranger do not count as calls; the edges of the time windows are left out by 8 s (a vote may come late and out of order). Calls cut off by a power cut are shown.
   - Mark 4: a short world runs first, so that the program itself is loaded before memory is measured.
   - New run without a mark: a stranger who knows how the box thinks. **Mark 3 is not claimed against him.**
7. Delays of the satellite links raised to the makers' figures (docs/LINKS.md).

## After the first judged run (seeds from 1001), which FAILED marks 3, 4 and 5

Its output is kept: [`results/judged_run1_failed.txt`](../results/judged_run1_failed.txt). Those seeds are used up. The marks stay as they were; the second run uses seeds from 10001.

| Failed | Cause | Mended |
|---|---|---|
| 3: 2 wrong siren starts in 11,094, and 140 s of ringing too long | After a restart with a lost clock the box took up an old siren again. A played-back message that the box had missed prolonged the ringing | No taking up without a clock. Every vote must follow in time from one of the last three; a group alarm must name the same beginning. The exception that the judge made for lost clocks is gone |
| 5: 2 of 906 dead units reported late, worst 41 min | A stranger played back the last sign of life of a dead unit, which the box had missed | A message that comes late or after a gap proves life only if the unit then answers a question. A unit known to answer is called dead after one interval and 8 questions |
| 4: memory grew by 96 kB from day 1 to day 2, then not at all for 28 days | The system loaded more of the program when it was first used | All of the program is loaded before measuring (`mlockall`), in place of the short world run first |

Judge: copies that the stranger sent, and messages overtaken by a newer one, no longer count as votes that the box must believe.
