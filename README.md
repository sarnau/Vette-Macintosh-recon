# VETTE! v1.0.1 (Spectrum HoloByte, 1989–1991): analysis index

The original disks, everything extracted from them, the documents that describe the game, the tools that produced it
all, and an interactive viewer that drives the game's own data with the game's own rules.

## Start here

| If you want… | Read or open |
|---|---|
| An overview: disks, files, credits, release notes, how the extraction was done | [Vette! Analysis.md](Vette!%20Analysis.md) |
| Every data format, the engine's rules (physics, hills, collisions, traffic, police, pedestrians, views, dash, keys) and the open questions | [Vette! Engine Format.md](Vette!%20Engine%20Format.md) |
| The 3D models and the race courses | [Vette! Objects and Tracks.md](Vette!%20Objects%20and%20Tracks.md) |
| The manual-lookup copy protection and its 32 answers | [Vette! Copy Protection.md](Vette!%20Copy%20Protection.md) |
| The two-player link over serial, modem and AppleTalk | [Vette! Link Protocol.md](Vette!%20Link%20Protocol.md) |
| To drive around San Francisco in the game's own city | `Viewer/` (see [Running the viewer](#running-the-viewer)) |

## What's where

| Folder | Contents | Made by |
|---|---|---|
| `Vette! - Disk 1/2/3.moof` | The original flux-derived disk images (untouched) | — |
| `Disk Images/` | 800K sector images (`.dsk`) and sector tags (`.tags`) | `moof2dsk.py` |
| `Extracted Files/` | Every file as MacBinary, the release notes, the unstuffed colour application | `hfsutils`, `unar`, `macbinary.py`, `mactext.py` |
| `Resources/` | Every resource dumped raw as `TYPE_ID`, per file | `rsrc.py --dump` |
| `Vette! PICT renders/` | All pictures as PNG, B&W and colour | `pict2png.py` |
| `3D Objects/` | All 160 models as OBJ/MTL, previews, contact sheet, table | `export_objs.py` |
| `Tracks/` | The 12 courses (and 2 unused prototypes) on the street and freeway maps | `export_tracks.py` |
| `City/` | The city and freeway network as OBJ, plan and oblique renders, block and type tables, freeway traffic | `export_city.py`, `vette_freeway.py` |
| `Sounds/` | All 16 sounds as WAV at the rates the game plays them | `export_sounds.py` |
| `Cars/` | Car performance chart and table, `physics.json`, the reassembled dashboard | `export_cars.py`, `vette_physics.py`, `export_dash.py` |
| `Viewer/` | The interactive viewer: `index.html`, `vette_data.js`, pictures, sounds, pedestrians | `export_viewer.py`, `vette_pedestrians.py` |
| `Tools/` | The Python scripts below | — |

## Tools

| Script | Does |
|---|---|
| `moof2dsk.py` | Applesauce MOOF → raw 800K sector image and tags |
| `macbinary.py` | Wraps an unpacked macOS file (both forks, type and creator) as MacBinary |
| `mactext.py` | Classic Mac text (Mac Roman, CR) → UTF-8 text |
| `rsrc.py` | Lists or dumps (`--dump`) the resources of MacBinary files |
| `pict2png.py` | Renders QuickDraw PICT bitmaps to PNG |
| `mpw_a5init.py` | Rebuilds the application's initialised globals from its `%A5Init` segment; used by most tools |
| `vette_copy.py` | Decodes the copy-protection questions and answers |
| `vette_objs.py`, `export_objs.py` | Parse and export the `OBJS` models |
| `vette_tracks.py`, `export_tracks.py` | Parse and render the `CLST` courses |
| `vette_quad.py`, `export_city.py` | Decode the city blocks (`QUAD`, `MAPS`) and export the city |
| `vette_freeway.py` | Freeway traffic scripts and tables |
| `vette_portals.py` | Street↔freeway portals and the other trigger zones |
| `vette_streets.py` | Street names and the navigation map |
| `vette_physics.py` | The driving physics with the game's integer arithmetic; opponent course times |
| `vette_link.py` | The two-player protocol (serial, modem, AppleTalk), with `--selftest` |
| `vette_pedestrians.py` | The pedestrian pool and the block types without pedestrians, for the viewer |
| `export_sounds.py`, `export_cars.py`, `export_dash.py`, `export_viewer.py` | The exports listed above |

## Rebuilding everything

From this folder, in order. Run Python with `-I` as below; folder names contain spaces and `!`, so keep the quotes. The
steps were checked by running them into an empty folder: the result matches every file here byte for byte, apart from
the hand-written `Viewer/index.html`. Besides Python 3 they need `hfsutils`, `unar` and `rsvg-convert` (`librsvg`).

**1. Disk images.** Note the swap: `Vette! - Disk 2.moof` holds the volume "VETTE! Disk 3", and `Disk 3.moof` holds
"VETTE! Disk 2". The images here are named after their volumes.

```bash
python3 -I Tools/moof2dsk.py "Vette! - Disk 1.moof" "Disk Images/VETTE! Disk 1.dsk"
```

```bash
python3 -I Tools/moof2dsk.py "Vette! - Disk 3.moof" "Disk Images/VETTE! Disk 2.dsk"
```

```bash
python3 -I Tools/moof2dsk.py "Vette! - Disk 2.moof" "Disk Images/VETTE! Disk 3.dsk"
```

The script writes the sector tags as `<image>.tags` (`VETTE! Disk 1.dsk.tags`); rename them to `VETTE! Disk n.tags`.

**2. Files.** Copy every file out as MacBinary, once per disk. `hcopy` writes spaces as underscores: rename
`Color_VETTE!_Install.bin`, `Read_me_first.bin`, `Start_VETTE!.bin` and `VETTE!_MouseStick_Sets.bin` back to spaces.

```bash
for n in 1 2 3; do hmount "Disk Images/VETTE! Disk $n.dsk" && hcopy -m ':*' "Extracted Files/MacBinary/"; humount; done
```

**3. The colour application** is inside the colour installer, a StuffIt self-extracting archive. Write its data fork
out as `Extracted Files/Color VETTE! (unstuffed)/Color VETTE! Install (data fork).sit` (the `_datafork` file of the
next step), then unpack it twice: once with real resource forks, which `macbinary.py` wraps as `ColorVette!.bin`, and
once with an AppleDouble file, kept as `ColorVette! (AppleDouble rsrc)`.

```bash
unar -q -o /tmp/vette "Extracted Files/Color VETTE! (unstuffed)/Color VETTE! Install (data fork).sit"
```

```bash
python3 -I Tools/macbinary.py "/tmp/vette/ColorVette!" "Extracted Files/Color VETTE! (unstuffed)/ColorVette!.bin"
```

```bash
unar -q -k visible -o /tmp/vette-ad "Extracted Files/Color VETTE! (unstuffed)/Color VETTE! Install (data fork).sit"
```

The last command writes `ColorVette!.rsrc`; rename it to `ColorVette! (AppleDouble rsrc)`.

**4. Resources.** `rsrc.py --dump` writes one folder per file into an `rsrc` folder next to the input. Move them
into `Resources/` and rename `VETTE!` to `VETTE! (B&W)`. In the dumps, `_datafork` is the data fork: delete the empty
ones, and rename the installer's to `_datafork.sit`.

```bash
python3 -I Tools/rsrc.py --dump "Extracted Files/MacBinary/"*.bin "Extracted Files/Color VETTE! (unstuffed)/ColorVette!.bin"
```

The text of the read-me file and the decoded copy-protection questions:

```bash
python3 -I Tools/mactext.py "Extracted Files/MacBinary/rsrc/Read me first/_datafork" "Extracted Files/Read me first.txt"
```

```bash
python3 -I Tools/vette_copy.py "Resources/VETTE!.Data/COPY_1" "Resources/ColorVette!/CODE_10" > "Resources/VETTE!.Data/COPY_1 (decoded).txt"
```

**5. Pictures.** Two colour pictures (PICT 6482 and 16709) don't render; the script reports them and goes on.

```bash
python3 -I Tools/pict2png.py "Resources/ColorVette!/"PICT_* "Vette! PICT renders/Color"
```

```bash
python3 -I Tools/pict2png.py "Resources/VETTE! (B&W)/"PICT_* "Vette! PICT renders/B&W"
```

**6. Models, city and courses.** The city comes before the courses: `export_tracks.py` draws the freeway legs on
`City/Freeway_top.png`, and leaves those pictures out if it isn't there.

```bash
python3 -I Tools/export_objs.py "Extracted Files/MacBinary/VETTE!.Data.bin" "3D Objects"
```

```bash
python3 -I Tools/export_city.py . City
```

```bash
python3 -I Tools/vette_freeway.py "Resources/VETTE!.Data" City
```

```bash
python3 -I Tools/export_tracks.py "Resources/VETTE!.Data" Tracks
```

**7. Sounds and cars.**

```bash
python3 -I Tools/export_sounds.py "Extracted Files/MacBinary/VETTE!.Data.bin" Sounds
```

```bash
python3 -I Tools/vette_physics.py . Cars
```

```bash
python3 -I Tools/export_cars.py . Cars
```

```bash
python3 -I Tools/export_dash.py . Cars/dashboard.png
```

**8. The viewer.** `export_viewer.py` writes `vette_data.js` and copies the dash pictures, the in-dash map
(`navmap.png`, PICT 25346) and the sounds it plays from the folders above. `index.html` is written by hand.

```bash
python3 -I Tools/export_viewer.py . Viewer
```

```bash
python3 -I Tools/vette_pedestrians.py . Viewer/pedestrians.json
```

**9. The link protocol's self-test** (no output files):

```bash
python3 -I Tools/vette_link.py --selftest
```

## Running the viewer

The viewer loads its data over HTTP, so serve the folder rather than opening the file directly:

```bash
python3 -m http.server 8765 --bind 127.0.0.1 --directory Viewer
```

Then open <http://127.0.0.1:8765/>. It needs a browser with WebGL and loads three.js 0.160 from unpkg. The keys and
controls are listed in its panel; the game's own driving keys (I, M, J, L, 1–6, `-`/`=`, Z) work as well.

## How much is verified

The documents mark each finding as read from code (✅) or inferred (🟡). The driving physics, the link protocol and the
sound driver were checked beyond reading: the physics against the game's own tables and expected top speeds, the link
by running the game's real 68k routines under a CPU emulator against `vette_link.py`, and the sound rates from the
driver's mixer code. Each document's open-items section lists what is still unknown.
