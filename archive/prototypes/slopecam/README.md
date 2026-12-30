> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# slopecam: a camera that measures slow movement of the slope opposite

**Research prototype. Not a warning system; nobody may rely on it for safety. It is never the live alarm: cloud blinds it for weeks.**

A camera stands on the stable side of a valley. Once an hour in daylight it takes 8 pictures. This program compares small patches of the slope with still rock in the same picture and with pictures from earlier days at the same hour. It then writes one message of 28 bytes, or this line of text:

`c1 122410 MOVED z5 R+12 D+49 E4 T6 S87 N9 U2`

Camera c1, 24 December, 10 h: zone 5 moved 12 mm right and 49 mm down, give or take 4 mm; 6 cm since the start; 87 % of the picture seen; 9 pictures used; 2 zones not recognised. It can also say STILL, LEARN or BLIND.

## Does it work?
**Good enough to try at 2 km, not yet at 3 km: there it raises too many false alarms. No camera has been built and no slope in Nepal measured.**

| Mark, made-up pictures, last frozen version | 2 km | 3 km |
|---|---|---|
| 5 cm shift found within 24 h (9 of 10 needed) | **pass**, 16 of 16 | **pass**, 18 of 18 |
| At most 1 false "moved" in 30 days | **pass**, 0 in each of 4 runs | **FAIL**: 0, 2, 1 and 2 |
| "Cannot see" when more than half hidden (95 % needed) | **pass**, 589 of 589 | **pass**, 618 of 618 |
| Stop if a still target scatters more than 5 cm | **no stop**, 0.7 cm | 1.4 cm |

**On real pictures** of an Italian mountain (one openly licensed series, four summers), the program followed a slow glacier under rubble while the rock beside it stood still. In the last test, on pictures nobody had looked at, it found 17 of 21 shifts planted by computer, called one of four still rock areas "moved" in 4 pictures over ten weeks, and found its way again after the camera had been turned. Three earlier tests on real pictures failed and led to repairs.

## What we learned
- **Snow is the hard part, not distance.** Version 1 passed every mark on made-up pictures and then called still rock "moved" after a snowfall in real ones. The cure: rock moves together, so a zone counts only if its patches agree.
- **Comparing with the same hour of earlier days** removes most false movement from shadows. The simple method with one fixed reference picture missed more shifts and was blind in 16 to 25 % of clear pictures.
- **It sees only sideways and up-down movement**, not movement towards the camera.
- **Slow creep is reported only once it adds up to about 5 cm.**

## Try it
- **With a phone, about one hour:** [phonetest/INSTRUCTIONS.md](phonetest/INSTRUCTIONS.md) and the printable [target generator](phonetest/make_board.py).
- **One hour of camera work:** `python -m slopecam.station example_site.json --burst FOLDER --time 2026-12-24T04:00:00Z`
- **Tests:** `pip install -r requirements.txt pytest`, then `python -m pytest tests`

## More
[STATUS.md](STATUS.md): what is proven and what is missing. [docs/PASS_MARKS.md](docs/PASS_MARKS.md): rules set beforehand. [THIRD_PARTY.md](THIRD_PARTY.md): the matching steps come from PyTrx (MIT) and ImGRAFT (MIT); we did not invent them.
