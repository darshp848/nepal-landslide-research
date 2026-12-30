> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# What the detector does

One vertical geophone, one loudness value a second, one decision a second. All numbers are in [`settings.json`](../settings.json); the small print is below. They were chosen by reasoning before any recording was tried ([PASS_MARKS.md](PASS_MARKS.md)). **The study `valleyhead` may replace them.**

| Step | Rule | Setting |
|---|---|---|
| 1. Loudness | Shaking between 1 and 12 Hz, RMS of each second. Below 1 Hz the geophone hears little; above 12 Hz it is mostly river, wind and people | `band` |
| 2. Usual noise | Median of the one-minute means of the past 30 days. A daily table goes to the flash memory, so a restart costs at most the running day | `background` |
| 3. Loud | At least 10 times the usual noise, **and** 5 times the last 5 minutes, **and** 0.5 um/s | `loud` |
| 4. Begins | 2 of 3 s loud. The first of them is the "onset" that is sent | `episode` |
| 5. Long enough | 15 of the last 20 s loud | `duration` |
| 6. Broad top | At least 12 of the last 40 s stay within 40 % of the loudest second. A near earthquake peaks and fades; a collapse keeps going | `shape.top_*` |
| 7. Not quake-shaped | **Sharp start:** the loudness rose 8 times or more within 2 s, to at least a tenth of the peak. **Two waves:** a rise of 3 times or more in the first 3 s and another 3 to 40 s later | `shape.*_jump`, `*_wave_*` |
| 8. Override | If the top lasts 30 s, the alarm goes out even if the start looks like an earthquake. A collapse set off by an earthquake is thus late, not lost. The price: long shaking of a large earthquake rings | `shape.override_top_s` |
| 9. Alarm | 5 and 6 and (7 or 8). One alarm per episode; within 10 min it counts as the same | `episode.merge_s` |

The loud limit is held while an episode runs, and an episode ends after 20 quiet seconds or 900 s at the latest. After that the last 5 minutes count as noise, so a new machine or a storm silences itself instead of ringing for ever.

**Earliest possible decision:** at the end of the 15th loud second, usually 15 to 25 s after the first. Loud seconds just before the onset count too.

**Small print.** A "jump" compares a second with the one two seconds before it, or with the usual noise or the last 5 minutes if those are louder; jumps below the loud limit are ignored. No alarm in the first 10 minutes without a noise history. An alarm is *counted* once in 10 minutes, but the station *votes* on every new episode that meets the rule, so a small fall does not swallow the big one after it.

**The um/s are those of the geophone, not of the ground.** Below its 4.5 Hz the geophone weakens the motion. Loudness divided by true motion: 0.04 at 1 Hz, 0.2 at 2 Hz, 0.9 from 4.5 Hz up. So the limit of 0.5 um/s means about 2.5 um/s of real motion at 2 Hz. Distances and volumes worked out with other sensors do not carry over.

## Two programs

- [`ref/detector.py`](../ref/detector.py): plain Python with floating point. Same author and same rules as the C code, so agreement shows that the arithmetic is right, **not** that the rule is.
- [`firmware/src/hs_detect.c`](../firmware/src/hs_detect.c): C, whole numbers only. Filter step, square root and bit count come from `sensornode/firmware/src/sn_fx.c`, unchanged. The river unit's detector `sn_seis` is not used: its 5 to 40 Hz band and its 20 um/s floor are made for a river bank.

The filter of `sn_fx` keeps whole numbers. At 1 Hz that rounding would add noise, so codes are multiplied by 16 first; the largest code still fits exactly.

## Changing a threshold

Edit `settings.json`, then `python3 headstation/tools/make_settings.py` and `make -C headstation/firmware test`. A rule with other steps needs changes in both programs and in this page.
