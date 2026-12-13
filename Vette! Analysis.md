# VETTE! v1.01 for Macintosh — Analysis

Spectrum HoloByte / Sphere, Inc., 1989–1991. Release notes dated 5/1/91.

## Folder layout

| Path | Contents |
|---|---|
| `Vette! - Disk 1/2/3.moof` | Original Applesauce v1.73a2 flux-derived bitstream images (untouched) |
| `Disk Images/` | Decoded 800K raw sector images (`.dsk`, HFS) plus 12-byte-per-sector tag data (`.tags`), named by HFS volume name |
| `Extracted Files/MacBinary/` | Every file from the three volumes as MacBinary (data + resource fork + Finder info) |
| `Extracted Files/Read me first.txt` | The release notes, converted to UTF-8 |
| `Extracted Files/Color VETTE! (unstuffed)/` | The StuffIt archive from the color installer and the extracted `ColorVette!` application (MacBinary and AppleDouble) |
| `Resources/<file>/` | Every resource dumped raw as `TYPE_ID` (CODE, PICT, OBJS, INST, …) |
| `Resources/VETTE!.Data/COPY_1 (decoded).txt` | Decoded copy-protection questions |
| `Vette! PICT renders/B&W`, `/Color` | PNG renders of all PICT resources (192 B&W, 190 of 192 color) |
| `3D Objects/` | All 160 `OBJS` models as OBJ/MTL, previews and a labelled contact sheet (see [Vette! Objects and Tracks.md](Vette!%20Objects%20and%20Tracks.md)) |
| `Tracks/` | The 12 race courses: checkpoint legs on the street grid (`Course_*.png`) and traced freeway legs on the freeway grid (`Freeway_Course_*.png`), plus the 2 unused prototype courses |
| `City/` | The city (`MAPS 1000`) and the separate freeway network (`MAPS 1100`) assembled with `QUAD 1000`: `VETTE_city.obj` / `VETTE_freeway.obj`, plan and bird's-eye renders, type and block tables |
| `Sounds/` | All 16 `INST` sounds as WAV, at the rates the game plays them (from the sound driver and its call sites) |
| `Cars/` | Car performance chart and table from the game's physics, `physics.json` (tables and opponent course times), and `dashboard.png` (the dash reassembled as the game draws it) |
| `Vette! Link Protocol.md` | The two-player link: serial and AppleTalk framing, message types, race handshake; tested by running the game's own routines |
| `Viewer/` | Interactive 3D viewer of the city, freeway network and course routes, with a 2D map and a 3D view (top, orbit and drive cameras), zoom buttons, the street↔freeway portals, street names, trigger zones (finish lines, water, walls), a simulated drive along any course with a live street readout, freeway traffic spawned and steered as in the game, the game's own vehicle models, the in-dash map with the car plotted as the game does it, and a race mode against the opponent. The opponent, the Drive camera's car and the traffic use the game's own driving physics (engine, gears, braking, keyboard steering, skid, difficulty), so drive and race times match the game's at 20 fps. You pick your car, the opponent's car and the difficulty. It also has the game's hills and jumps, street traffic (spawned, steered and stopped at traffic lights as in the game), speed limits and the police pull-over with its time penalty, the engine and skid sounds at the game's pitch, and the opponent's own model. Racing now ends at your own finish line (the street/freeway portals work for your car too), with the game's result pictures and a top-ten table per course kept in the browser. Grass slows you as in the game, the live dashboard is drawn the way the game draws it, and Tour mode jumps to the game's 26 sights. Your car now collides with buildings, walls and other cars as in the game (damage, wrecks, the bay and the repair stops), pedestrians stand in the streets, and the game's views are there: front with rear mirror, left and right windows, and the chase camera. Serve the folder over HTTP (for example `python3 -m http.server --directory Viewer`) and open `index.html` |
| `README.md` | Index: where everything is, which document answers what, and the commands to rebuild every output |
| `Vette! Engine Format.md` | Specification of every data format the engine loads, with confidence levels and open items |
| `Vette! Copy Protection.md` | The manual-lookup protection: algorithm, penalty and all 32 questions and answers |
| `Tools/` | The Python scripts used: `moof2dsk.py`, `rsrc.py`, `pict2png.py`, `vette_copy.py`, `vette_objs.py`, `export_objs.py`, `vette_tracks.py`, `export_tracks.py`, `mpw_a5init.py`, `vette_quad.py`, `export_city.py`, `vette_freeway.py`, `export_sounds.py`, `export_cars.py`, `vette_portals.py`, `vette_streets.py`, `export_viewer.py` |

## Disk images

All three are 800K double-sided GCR disks (MOOF disk type 2). Every one of the 4,800 sectors decoded with a valid
checksum: no bad sectors, no extra or malformed sectors, and no disk-based copy protection.

**The MOOF file names for disks 2 and 3 are swapped** compared with the HFS volume names:

| MOOF file | HFS volume | Files |
|---|---|---|
| `Vette! - Disk 1.moof` | VETTE! Disk 1 | `Start VETTE!` (APPL/SVET), `VETTE!` (APPL/VETT, 523K rsrc), `Read me first` (TEXT/ttxt), `VETTE! MouseStick Sets` (MSet/MSmv) |
| `Vette! - Disk 2.moof` | **VETTE! Disk 3** | `Color VETTE! Install` (APPL/aust, StuffIt 2.0 self-extractor, 592K data fork) |
| `Vette! - Disk 3.moof` | **VETTE! Disk 2** | `VETTE!.Data` (DATA/VETT, 577K rsrc) |

This matches the readme: Disk 2 holds "VETTE! Data" and Disk 3 holds the color installer.

## Programs

- **`Start VETTE!`** (v1.0) is a 60-byte launcher. It calls `_SysEnvirons`. If the processor is a 68000 (Plus, SE,
  Classic), it `_Launch`es `Vette!` with a negative launch flag, which requests the **alternate screen and alternate
  sound buffers** for page-flipped animation. That explains the readme's limits: no MultiFinder on those models, and
  the RAM cache must be off.
- **`VETTE!`** (v1.01) is the black-and-white build. It has 11 CODE segments (124K): Main, Initialize, Communication,
  load, Score, Traffic, FRED, Intro, sound and %A5Init. MacsBug symbols mix C-style names (`SavePrefs`, `MakeUserBox`,
  `Time2Str`) with upper-case `pascal` callbacks (`CHECKHISCORE`, `DRAWUSERBOX`, `SCROLLFILTER`); see
  [Development tools](#development-tools). Its SIZE resource asks for about 900K preferred and 750K minimum.
- **`ColorVette!`** (v1.01) is the color build, packed inside `Color VETTE! Install` (StuffIt 2.0, Aladdin Systems and
  Raymond Lau, LZAH, 1,587,095 → about 592K). It has the same 11-segment layout (including %A5Init), 16-color PICTs and
  8 `pltt` palettes. It needs 32-bit QuickDraw, a 16-color display and 2 MB of RAM.
- **`VETTE! MouseStick Sets`** has four Gravis MouseStick profiles, for 512×342, 512×384, 640×400 and 640×480 screens.

## Development tools

VETTE! was built with **Apple MPW (Macintosh Programmer's Workshop), most likely 3.x**. Most of the game is
hand-written **68000 assembly**, and the user-interface code is **MPW C**. Both the B&W and color builds show the same
picture.

**Linker: MPW Link (certain)**

- The last CODE segment is `%A5Init`. It starts with MPW's `_DataInit` routine, which unpacks run-length-encoded
  initial data into the A5 globals. This segment and its packed format are specific to the MPW linker.
- The entry point (jump-table slot 0 → `CODE` 1 `0x1A74`) is the standard MPW sequence `JSR _DataInit` /
  `PEA _DataInit` / `_UnloadSeg`, followed directly by the game's own initialisation. No C runtime startup
  (`%__MAIN` / `_RTInit`) runs first.
- `Start VETTE!` also has a `%A5Init` segment, so it was linked with MPW too.
- For contrast, the StuffIt self-extractor on the color disk was built with **THINK C**. It carries THINK C's
  `DATA` / `ZERO` / `DREL` resources, which VETTE! does not have.
- The surviving MacsBug symbols include the variable-length format (`0x80 + length`) introduced with MPW 3.0
  (1988–89), alongside older fixed 8-character names.

**Languages per segment (inferred from code patterns; most symbols are stripped)**

| Segment | Content | Evidence | Language |
|---|---|---|---|
| 1 Main, 7 FRED | 3D pipeline, polygon/span filler, dashboard | Few stack frames, bulk `MOVEM` register saves, direct A5-global access, hand-tuned loops | Assembly |
| 6 Traffic | Traffic and police AI, `Calc_RPM` | 112 tiny `LINK`/`UNLK`/`RTS` routines with the object pointer passed in A3, and A6 reused as a data pointer (no compiler does this) | Assembly |
| 3 Communication | Modem, serial and AppleTalk play | Upper-case fixed 8-character symbols (`SETABR`, `SENDBACK`, `DODIRECT`, `FAILED`), the MPW Asm default | Assembly |
| 9 sound | Bogas Driver glue (`BogasOpe`, `BogasPla`, …) | Every routine uses Pascal-style callee-pops returns (`MOVE.L (SP)+,A0 / ADDA / JMP (A0)`) | Assembly library with a Pascal interface |
| 5 Score | Dialogs, high scores, preferences | 58 caller-side stack cleanups after `JSR` (C, never Pascal); case-preserved names (`SavePrefs`, `MakeUserBox`, `Time2Str`, `GetDlogCntl`); its `pascal` Toolbox callbacks (`MESSAGEFILTER`, `SCROLLFILTER`, `DRAWUSERBOX`) have upper-cased names and Pascal returns, which is how MPW C emits `pascal` functions | MPW C |
| 2 Initialize | Startup, object and sound loading | Mix of C-style and Pascal-style epilogues; case-preserved names (`SetUpObj`, `Load_Sou`) | MPW C / assembly |

String constants in the globals are Pascal strings (length byte first), as Toolbox code in C needs (`"\p…"`).

- **Menus:** File (Restart Race was new in 1.01), Options (Tour Mode, Communications, High Score, Steering,
  Preferences), Steering (Numeric keypad / Keyboard / Mouse / Joystick), High Screen (Course 1–4, Clear High Scores).
- **Leftover developer menus:** "ß BETA ß" (Offscreen Bitmaps, Jump To Quads…), an "Offscreen Bitmaps" menu
  (Screen 1–7) and an empty "VETTE! Demo" menu.
- **Multiplayer:** Single Player or Mac To Mac over Direct Connect, Modem Connect or AppleTalk Connect. It has Hayes AT
  init strings, an auto-answer option, an opponent chat ("Message to send:") and a `GNRL` MODEMSETUP resource.
- **Physics tuning:** `CNTL` sliders for Movement Rate, Skid Traction, Braking Rate, Min/Max Turn Rate, Skid Spin
  Rate, Traffic Density, Skid Speed Reduction, Gravity and Turn Correction.
- **Tour mode** has 26 SF destinations: Golden Gate Bridge, S.F. Zoo, Windmills, Cliff House, Palace of Fine Arts,
  Japantown, Saint Mary's, Ghirardelli, City Hall, Lombard & Hyde, Broadway Tunnel, Fairmont, Fisherman's Wharf,
  Chinatown, Goddess, Carol Doda's, Pier 39, Bank of America, Holiday Inn, Coit Tower, Transamerica, Hyatt, Ferry
  Building, Piers and Bay Bridge.
- **Penalty error message:** "You have been caught driving a stolen Vette!" (shown when the copy-protection check fails).

## Game data (`VETTE!.Data`, 231 resources)

| Type | Count | Meaning |
|---|---|---|
| `OBJS` | 160 | 3D models: cars (Porsche, Testarossa, Countach, F40, NuVette, RX-7, VW "LoveBug"), traffic (taxi, bus, tanker, cable car, police, ambulance), pedestrians (nun, juggler, lawyer, wino, jogger, blind man, crossing guard, "DrugDeal"), landmarks (Golden Gate, Bay Bridge, Pyramid, Coit Hill, Ferry Building, City Hall, Lombard curves), freeway signs |
| `INST` | 16 | Sampled sounds: Opening song (118K), Signature, mic, joel, engine, skid, crash, thud, horn, police, heli, kill, splash, cable car bell, beep1/2 |
| `BGAS` | 1 | Bogas Driver v2.1 (Ed Bogas sound driver code) |
| `PERF` | 8 | Car performance: Stock, ZR1, TwinTurbo, Sledge(hammer), Porsche 928, Testarossa, Lamborghini Countach, Ferrari F40. The game reads only the gear count and the automatic-gearbox flag; ratios, shift points and rev limits are per-car tables in the application (see *Driving physics* in `Vette! Engine Format.md`) |
| `CLST` | 14 | Course checkpoint lists, Course 1a–4b |
| `TIME` | 4 | Per-course time tables |
| `MAPS` | 5 | NavigationMap, Main_Map, Freeway_Map, real-world and freeway map data |
| `QUAD` | 1 | Quad descriptor data (spatial index for the city) |
| `STRT` | 1 | SF street names (avenues, Divisadero, Broadway, …) |
| `FREE`/`FWTM`/`FWTP`/`JHPF` | 4 | Freeway deltas, traffic movement and placement |
| `COLL` | 6 | Collision tables (4×11 … 22×92) |
| `SINE`/`COSS`/`HEXS`/`CURV`/`TURN` | 6 | Math tables: sine/cosine/tangent, curve and turn-slowing tables |
| `COMM` | 1 | Communications data |
| `COPY` | 1 | Copy-protection questions (see below) |

## Copy protection

Protection is a **manual lookup only**; the disks are not protected. Resource `COPY 1` ("Protect") holds 32
two-line questions. Each line is a Pascal string with every byte stored minus 0x14, and records are separated by
`0xFF`. The answers are stored the same way in the application's `%A5Init` globals. Two wrong answers silently mark
the car as stolen, and the police then hunt you down mid-race. The full write-up, with every question and answer, is
in [Vette! Copy Protection.md](Vette!%20Copy%20Protection.md).

## Graphics

Both builds have 192 PICTs. The B&W build uses 1-bit images at 512×342 and similar sizes. The color build uses
4-bit indexed images with matching palettes. They include the Lombard Street "Victory Party" title screen, the garage
and car-selection screen, the SF aerial course map, the Golden Gate high-score screen, crash and tow-truck cutscenes,
the dashboard and cockpit art, and UI pieces. Two color PICTs (6482, 16709) use opcodes the bundled renderer does not
handle, so they have no PNG.

## Release notes highlights (v1.01)

- Police are less aggressive on freeways and bridges, and now also ticket the opponent car.
- Ticket penalties: Speeding +5 s, Reckless driving and Hit-and-run +10 s, Vehicular manslaughter +30 s.
- Additional programming by Esteban Ahn.

## How the extraction was done

1. `Tools/moof2dsk.py` parses the MOOF `INFO`, `TMAP` and `TRKS` chunks. It converts each track bitstream to nibbles,
   finds the `D5 AA 96` address and `D5 AA AD` data fields, decodes the 6-and-2 GCR, and checks the three-byte
   rolling checksum (175 groups → 524 bytes = 12 tag + 512 data). Sectors are written in zone order (12/11/10/9/8
   sectors per track, side 0 then side 1).
2. `hfsutils` (`hmount`, `hls`, `hcopy -m`) extracted the files as MacBinary.
3. `unar` unpacked the StuffIt archive in the color installer's data fork.
4. `Tools/rsrc.py` parses resource forks and dumps them (`--dump`).
5. `Tools/pict2png.py` renders the QuickDraw PICT v1/v2 bitmap opcodes (0x90/0x91/0x98/0x99/0x9A) to PNG.

Run the scripts with `python3 -I Tools/<script>.py …`.
