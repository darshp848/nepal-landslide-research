> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Test it with a phone: about one hour, no special tools

**Question:** can the program see a movement that is as small in the picture as 5 cm on a slope 3 km away?

**You need:** a phone, a printer, tape, a ruler, a plain wall you can stand 10 m away from, even light, and a computer.

## Take the photos
1. **Print** `board.pdf` (3 pages, A4) at **100 %**, not "fit to page". Check with a ruler: the black square is 160 mm wide. If not, note the real width.
2. **Tape** the pages upright and flat on the wall, side by side: STILL left, MOVING, STILL right, about 5 cm apart. The two STILL pages must not move at all. Mark the lower left corner of the MOVING page with a pencil.
3. **Stand 10 m away**, straight in front. Main lens (1x), no zoom, no portrait mode. By hand is fine. iPhone: first set Settings, Camera, Formats, Most Compatible.
4. **Take 3 photos.** This is the start.
5. **Move only the MIDDLE page**, measured from the pencil mark, and take 3 photos after each step: **2 mm down, 5 mm down, 10 mm down, back to 0**. The way back shows whether the program invents movement.
6. **Trick test:** cover the left page with a towel, 1 photo. The program must say "cannot see".
7. **Copy** the photos into a new folder `photos` on the desktop of the computer.

## Run the program
1. On the GitHub page of this branch: green button **Code**, **Download ZIP**. Unpack it on the desktop.
2. Install Python 3 from python.org if you do not have it. Windows: tick "Add python.exe to PATH".
3. Open a window for commands. Windows: press the Windows key, type `cmd`, Enter. Mac: Cmd+Space, type `Terminal`, Enter.
4. Type `cd ` with a space, drag the folder `slopecam/phonetest` from the unpacked files into the window, press Enter.
5. Type these lines one after the other. In the last one, drag the folder `photos` into the window instead of typing PHOTOS.

| Windows | Mac |
|---|---|
| `python -m venv env` | `python3 -m venv env` |
| `env\Scripts\pip install numpy scipy opencv-python-headless` | `env/bin/pip install numpy scipy opencv-python-headless` |
| `env\Scripts\python measure.py PHOTOS` | `env/bin/python measure.py PHOTOS` |

If the square was not 160 mm wide, add for example ` --side 155` at the end.

## What to expect
One line for each photo: millimetres right and down since the start. Take the middle value of each three photos.

| Step | Size in the picture at 10 m | Good result |
|---|---|---|
| 2 mm | about half a pixel, like 5 cm at 3 km | 1 to 3 mm |
| 5 mm | about 1.5 pixels | 4 to 6 mm |
| 10 mm | about 3 pixels | 9 to 11 mm |
| back to 0 | nothing | less than 1 mm |
| page covered | | "cannot see" |

In made-up photos the typical error of one photo was 0.3 mm at 5 m, 0.5 mm at 10 m and 1.1 mm at 15 m. Real phones sharpen and bend the picture, so expect somewhat more. **Never tried with a real phone.**

**What this proves:** the measuring part works with real light, a real lens and real paper. **What it does not prove:** 3 km of air, clouds, snow and moving shadows. Photos may show people or your home: keep them out of the repository.
