# Research prototypes and their test results

[Research guide](../) · [Coverage and omissions](../coverage.md) · [Where development could help](../../#further-development)

**None of this equipment is field qualified.** These are snapshots from ten development branches covering eight components, a review of alarm faults and a camera revision. They were developed separately. Some components disagree about messages, units and timing. Passing a software check does not demonstrate that a physical device works or that a community would receive a warning.

## What was built and why

| Component | Purpose | What the recorded tests establish |
| --- | --- | --- |
| [Collapse database](collapsedb/) | Join event lists so that warnings, station coverage and duplicates can be examined together. | The [export](collapsedb/out/collapses.csv) contains 1,172 collapse entries and three false warnings. The import checks test structure and attribution. Records still need scientific review. [Status](collapsedb/STATUS.md) |
| [Slope watcher](slopewatch/) | Decide when to request or inspect a satellite observation for a known slope. | The [original status](slopewatch/STATUS.md) covered simulated files. A [later test](../notes/slopewatch_real.md) read five real files but rejected the crucial Langtang pair. |
| [Slope camera](slopecam/) | Check whether apparent motion comes from the slope or the camera. | In eight additional simulated scenes the earlier and revised versions each found 17 of 18 five-centimeter shifts at 2 km and 16 of 19 at 3 km. The latter missed the 90% target. [Earlier run](../notes/camorig.md) · [Revised run](../notes/camjudge.md) |
| [River sensor node](sensornode/) | Combine water-level and shaking measurements with local communications. | The [host tests](sensornode/docs/STATUS.md) passed 25 constructed scenarios. A separate fault review identified problems the initial tests missed. No field performance was measured. |
| [Head station](headstation/) | Evaluate a shaking detector close to the source. | Two implementations agreed in [recording replays](headstation/docs/STATUS.md). That checks their arithmetic. The [event test](../notes/valleyhead.md) found poor detection. |
| [Electronics board](board/) | Explore the physical interface for sensors, processing, power and radio. | The archived [design checks](board/STATUS.md) report schematic and layout results. No hardware was built or measured. [KiCad design](board/kicad/) · [Firmware](board/firmware/) |
| [Gateway](gateway/) | Relay observations across unreliable communication links. | The [simulator](gateway/STATUS.md) exposed timing failures, including an overlong siren in a later run. Modems, links and field power remain unverified. |
| [Valley alarm](valleyalarm/) | Decide whether multiple observations identify a collapse after it starts. | The [initial evaluation](valleyalarm/RESULTS.md) met nine of fifteen marks. The [later network study](../notes/netalarm.md) tested additional events and still missed the target. |

![Unbuilt sensor board rendered from the archived design](board/pictures/board_3d.png)

## Which version is here?

The node and gateway use the later review branch. The board and head station retain their separate design versions. Reviewers reproduced twelve faults across components and tests, including missed alarms, unwanted alarms, state after restart, clock handling, incompatible interfaces and tests that could hide failures. Several changes were tried. The evidence does not show that every issue was fixed or that the entire chain works. The release omits detailed fault-triggering tools and unapproved changes.

The main camera folder contains the revised version. [Selected earlier files that changed](../earlier-versions/slopecam/) are provided for comparison. In [six additional difficult simulations](../notes/hardnew.md) both versions met expectations in five. The 75 cm jump was estimated at 69 cm. The camera needs independent calibration, stable references and testing on measured real movement.

## Limits on reuse

Read each component’s status before its instructions. Several archived references point to the original workspace. Rebuilding the database requires external inputs including a historical station snapshot. The web bundle, third-party validation schema, waveform arrays and camera calibration PDF are excluded. The [database credits](collapsedb/SOURCES.md), [camera notices](slopecam/THIRD_PARTY.md) and other upstream terms still apply. No equipment should be connected to an operational warning system on the strength of these results.
