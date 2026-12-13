# VETTE! v1.01 — 3D Objects and Race Courses

All data comes from `VETTE!.Data` (shared by the B&W and color builds). The extraction scripts are in `Tools/`.

## Output

| Path | Contents |
|---|---|
| `3D Objects/OBJ/<id>_<name>.obj` + `.mtl` | All 160 `OBJS` models as Wavefront OBJ |
| `3D Objects/Previews/<id>_<name>.png` | 256×256 isometric preview of each model |
| `3D Objects/contact_sheet.png` | All 160 previews, labelled with name and resource ID |
| `3D Objects/objects_table.md` | Per-model vertex, polygon and line counts and extents |
| `Tracks/All_courses.png`, `Course_1…4.png` | Course routes drawn over the 52×47 city grid (north up) |
| `Tracks/courses.md` | Every course decoded section by section (coordinates, map cells, freeway pieces) |

Regenerate with:

```bash
python3 -I Tools/export_objs.py "Extracted Files/MacBinary/VETTE!.Data.bin" "3D Objects"
```

```bash
python3 -I Tools/export_tracks.py "Resources/VETTE!.Data" "Tracks"
```

---

## 3D objects (`OBJS`)

There are 160 models in total, about 95 KB. They are flat-shaded polygon meshes drawn by the game's own rasterizer
(`CODE` 7 "FRED"); QuickDraw is not used for them.

### Format

All values are big-endian 16-bit words.

| Field | Meaning |
|---|---|
| `size` | Resource length in words minus 1 |
| `nv` | Vertex count minus 1 |
| `nv+1` × `{flag, x, y, z}` | Vertices. `flag` is always `-1`. **Vertices 0–3 are a reference frame** (origin, −X, +Z, +Y at distance 1000) that no polygon uses |
| `np` | Polygon count minus 1 |
| `np+1` × `{flag, color, n, idx[n+1], 0xFFFF}` | Polygons. Indices are stored ×16 (the byte offset into a 16-byte transformed-vertex buffer), and the first vertex is repeated to close the loop |
| `nl` | Draw-order list count minus 1 (1, 2, 3, 4, 6 or 8 lists) |
| `nl` × `{count-1, polyIndex…}` | Precomputed painter's-algorithm polygon orders, one per view direction. Back-facing polygons are already left out |
| 8 words | **Octant map**: for each of the 8 viewing headings, which draw-order list to use (e.g. cars `7 6 5 4 3 2 1 0`, signs `1 0 1 0 …`) |
| zero padding | — |

All 160 resources parse to the byte with this layout. No polygon refers to vertices 0–3, and no index is out of range.

**Coordinates** are left-handed: x right, y **down** (buildings span y = −3200…0), z forward. The OBJ export writes
`(x, −y, −z)`, so models stand upright in a right-handed, Y-up viewer and sign text reads correctly. The units are
the game's world units; a car is about 1,080 long, and one city map cell is 2,048.

**Polygon flags** (observed values):

| Flag | Count | Notes |
|---|---:|---|
| `0` | 866 | Normal filled polygon |
| `1` | 548 | Filled, one-sided polygon (bit 0: back-face tested before drawing) |
| `2`, `3` | 45 | Rare filled variants |
| `4` | 546 | **Lines and points** (n = 1 or 2): street-sign lettering, window outlines, poles. Exported as OBJ `l`/`p` |
| `0x2000`, `0x2001` | 188 | Filled polygons with bit 13 set; used on cars and buildings, likely "always draw / no back-face cull" |

The draw code (color `CODE` 1 `0x2AF0` → `0x4748`) confirms two flag bits:

- **Bit 0:** run a back-face test first (`0x453C`), i.e. the polygon is one-sided.
- **Bit 2:** draw the outline as a line instead of filling it (`0x3B8C`).

### Colors

Each polygon's color word (0–31) selects an **8×8 fill pattern** from resource **`PATN` 2** in `VETTE!.Data`
(1,024 bytes = 32 × 32 bytes, 4 bits per pixel). Here is how the game uses it:

1. Color `CODE` 4 loads `PATN` 2 at startup and stores the pointer in global A5−23358.
2. The polygon draw routine stores the color in A5−9498.
3. The span filler (`CODE` 1 `0x55E6`) computes `color << 5` and copies the pattern's rows straight into the 4-bit
   offscreen buffer.

Colors 0–15 are mostly solid; 16–31 are two-color dithers (shades, and darker variants mixed with black).

**Palette**: the pattern nibbles are raw device color-table indices.

- On entering the driving view (`CODE` 1 `0x2F6`, view state 4), the game activates **`pltt` 131**. Its 14 non-white,
  non-black colors are placed by the Palette Manager onto the standard Mac 16-color slots: white 0, yellow 1,
  orange 2, red 3, … green 8, dark green 9, brown 10, tan 11, greys 12–14, black 15.
- `pltt` 140 is used by the intro screens and `pltt` 150 by the course-selection map.
- The slot assignment below was found by best-matching each `pltt` 131 color to the standard slot colors. It was
  then checked against objects whose real color is unambiguous:
  - the yellow taxi (color 28), the red F40 / Testarossa / Corvette (3), and green hedges and parks (9/23);
  - the colour-named generic cars `GenericCred`/`CGn`/`Cbr`/`Cvlb` (red/green/brown/blue);
  - black tyres (15, exactly four polygons on every vehicle), skin-coloured pedestrian faces (5), and the cop's
    white cap and the nun's veil (0).
- The two orderings taken from the `pltt` order itself scored 0/11 and 2/11 on these checks; this one scored 10/11.
- **Slots 4 and 7 come from the game itself.** The renderer fills the sky with slot 4 (`CODE 7 +0xF8`), and the cars'
  windows use pure slot 4, so slot 4 is the light blue. Slot 7 is the salmon: it appears on the pier and the brick
  buildings, and mixed with red it gives the red car bodies (colour 19). The earlier best-fit placement had these two
  swapped.

| Device slot | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RGB | ffffff | ffc200 | b04f00 | ff0000 | 78b5ff | 473d47 | 0014d1 | eb8763 | 5cd100 | 006600 | 662300 | 706b75 | ffae9c | b8b0bd | 1e1926 | 000000 |

| Color | `PATN` 2 pattern (device slots, share of 64 pixels) | Average RGB (OBJ `Kd`) |
|---:|---|---|
| 0 | 0 `#ffffff` | `#ffffff` |
| 1 | 0 `#ffffff` (16/64) + 1 `#ffc200` (48/64) | `#ffd140` |
| 2 | 2 `#b04f00` | `#b04f00` |
| 3 | 3 `#ff0000` | `#ff0000` |
| 4 | 4 `#78b5ff` | `#78b5ff` |
| 5 | 12 `#ffae9c` | `#ffae9c` |
| 6 | 6 `#0014d1` | `#0014d1` |
| 7 | 7 `#eb8763` | `#eb8763` |
| 8 | 8 `#5cd100` | `#5cd100` |
| 9 | 9 `#006600` | `#006600` |
| 10 | 10 `#662300` | `#662300` |
| 11 | 11 `#706b75` | `#706b75` |
| 12 | 5 `#473d47` | `#473d47` |
| 13 | 13 `#b8b0bd` | `#b8b0bd` |
| 14 | 14 `#1e1926` | `#1e1926` |
| 15 | 15 `#000000` | `#000000` |
| 16 | 3 `#ff0000` (48/64) + 12 `#ffae9c` (16/64) | `#ff2c27` |
| 17 | 1 `#ffc200` (32/64) + 3 `#ff0000` (32/64) | `#ff6100` |
| 18 | 0 `#ffffff` (32/64) + 4 `#78b5ff` (32/64) | `#bcdaff` |
| 19 | 3 `#ff0000` (32/64) + 7 `#eb8763` (32/64) | `#f54432` |
| 20 | 4 `#78b5ff` (32/64) + 6 `#0014d1` (32/64) | `#3c64e8` |
| 21 | 3 `#ff0000` (22/64) + 15 `#000000` (42/64) | `#580000` |
| 22 | 3 `#ff0000` (32/64) + 6 `#0014d1` (32/64) | `#800a68` |
| 23 | 8 `#5cd100` (32/64) + 9 `#006600` (32/64) | `#2e9c00` |
| 24 | 9 `#006600` (32/64) + 15 `#000000` (32/64) | `#003300` |
| 25 | 6 `#0014d1` | `#0014d1` |
| 26 | 0 `#ffffff` (32/64) + 1 `#ffc200` (32/64) | `#ffe080` |
| 27 | 3 `#ff0000` (32/64) + 4 `#78b5ff` (32/64) | `#bc5a80` |
| 28 | 1 `#ffc200` | `#ffc200` |
| 29 | 0 `#ffffff` (32/64) + 11 `#706b75` (32/64) | `#b8b5ba` |
| 30 | 10 `#662300` (32/64) + 15 `#000000` (32/64) | `#331200` |
| 31 | 6 `#0014d1` (32/64) + 15 `#000000` (32/64) | `#000a68` |

In the export:

- The OBJ materials keep the original index as the name (`c00`…`c31`) and use the pattern's average color as `Kd`.
  Each `.mtl` entry also carries a comment listing the pattern's device colors.
- The previews and contact sheet draw the real 8×8 dither patterns, with a little light shading added for
  readability. The game itself draws them flat.

### Catalogue (by group)

- **Player and rival cars:** `Porche` 100, `Testa` 200, `Lambo` 300, `F40` 400, `NuVette` 2000 (the Corvette),
  plus close (`…C`) and distant/simple (`…S`) level-of-detail versions: `P928C/S`, `RossaC/S`, `F40C/F40S1`,
  `CountacS`.
- **Traffic:** `GenericC/S` in green, red, brown and violet variants, `Taxi(S)`, `Police(S)`, `Ambulanc/Ambulas`,
  `Bus/Buss`, `Truck(S)`, `Tanker/Tankers1`, `FireC/Fires1`, `PickUp`, `LoveBug` (VW Beetle), `rx7`, `motor`,
  `CableS/cablec2` (cable car), and `Simplecar/cycle/truck/man`.
- **Pedestrians:** `Cop`, `Pedestrian3`, `Crossing`, `DrugDeal`, `jogger`, `juggler`, `lawyer`, `nun`, `blindman`,
  `Crossboy`, `crossgir`, `crossgua`, `oldlady`, `trafficp`, `wino`.
- **Landmarks:** `Doda` (Carol Doda's), `Palace` (Palace of Fine Arts), `Chinatown` gate, `Cliffhouse`, `FerrBldg`,
  `Gherdeli`, `HolidInn`/`HolidBril`/`HolidBri`/`Holidlwn`/`holidprk`, `Pier`/`pier392`, `Windmill`, `Zoo`,
  `StMar` (St Mary's), `BofA`, `Godess`, `StPeter`, `Coithill`, `fairmont`, `fishwhrf`, `JapanTwn`, `Pyramid`
  (Transamerica), `BHall1`, `CityHall`, `Hiatt`, `sphere`, `G_Sign`/`G_Sta1`/`G_Sta2`/`G_Pole`.
- **Road furniture:** street-name signs (`GoldGate`, `Marina`, `Lombard`, `GreatHighway`, `SunsetBlvd`, `Hwy1`,
  `Hwy480`, `Hwy280`, `BayBridge`, `Broadway`, `Clay`, `Gough`, `Oak`), route shields (`s1`, `s55`, `s80`, `s280`,
  `s480`), turn arrows, `SignBoard`, `FinishFlag`, `lamppost`, `booth`, `barri128/256`, `Tree`, `Hedge`, walls.
- **Road geometry:** `BigCurve1–5`, `Lmbrd1–3` (the crooked part of Lombard St), `Split`, `QuadSplit`, `OPseg2/3`,
  `BTunnel1–3` (Broadway Tunnel), `fwstraig`.
- **Generic buildings:** `Bldg1200(s)`, `Bldg600(s)`, `LombardBldg(2)`, `building400x400x600`, `Block1–4`,
  `Blockall`, `CityPark`.

The full numeric list is in `3D Objects/objects_table.md`.

---

## City map and courses

### World grid (`MAPS`)

- The city is a grid of **52 × 47 cells, each 2,048 world units** (about 106k × 96k units).
- Map data is stored **south-up**: row 0 is the southern edge and x runs west to east. The plots flip it to north-up.

| Resource | Layout | Contents |
|---|---|---|
| `MAPS 1000` Main_Map | 2-byte header + 52×47 × 4 bytes | Street map. Byte 2 is a district/road class (0 = water/outside, 6–20 = street blocks, 34+ = special areas, with Market Street's diagonal clearly visible) |
| `MAPS 1100` Freeway_Map | same | Freeway network cells |
| `MAPS 3333` NavigationMap | same | Navigation/routing data for the on-screen map |
| `MAPS 4444` Real_world_Map_Data | 52×47 × 2 bytes | Real-world address grid: the high byte rises with avenue/street number |
| `MAPS 4445` Freeway_Map_Data | 2 bytes per cell | Freeway counterpart of 4444 |
| `QUAD 1000` | — | "Quad Descriptor Data": spatial index of objects per map quad (the BETA menu's "Jump To Quads…") |
| `STRT 200` | 12-byte records | Street names (`37th avenue`, `divisadero`, `broadway`, …) |
| `FREE 1` | 40 × 72 bytes | "freeway deltas": geometry of the 40 freeway pieces (IDs 90–129 in the course lists, so index = ID − 90) |
| `FWTM`, `FWTP`, `JHPF` | — | Freeway traffic movement and placement tables |

### Course format (`CLST`)

The data is a stream of big-endian 32-bit longs. `-1` (`FFFFFFFF`) ends each group.

```text
start:      x z [x z …]                 -1
section:    type  data…                 -1      (repeated)
  type 4  waypoint   x z [x z …]        street route the car must drive through
  type 2  street     x z [x z …]        re-entry onto streets after a freeway run
  type 0  freeway    x z  id id id …    freeway entry point, then freeway piece IDs (90–129 → FREE)
  type 3  finish                         end of course
```

### The courses

| Course | CLST | Structure |
|---|---:|---|
| 1a | 100 | start → 2 waypoints → freeway (37 pieces) → Great Highway → finish |
| 1b | 101 | variant start (2-point line) → freeway (33) → … → finish |
| 1c | 102 | variant start (3-point line) → freeway (33) → … → finish |
| 2a | 200 | freeway (32) → 13-point street route through downtown → 2 freeway runs → finish |
| 2e | 201 | freeway (34) → longer downtown street route → 2 freeway runs → finish |
| 2b | 202 | freeway (31) → zig-zag street route → 2 freeway runs → finish |
| 2c | 203 | freeway (34) → short street route → freeway (40) → finish |
| 2d | 204 | freeway (31) → street route → freeway (46) → finish |
| 3a | 300 | freeway (67 pieces, the longest run) → street route → finish |
| 3b | 301 | as 3a, with a different final street route |
| 4a | 400 | **courses 1a + 2a + 3a joined** into one cross-city marathon |
| 4b | 401 | **courses 1b + 2b + 3a joined** |

The "a/b/c…" variants share their freeway runs and differ in the street routes between them. Course 4 is built from the
sections of courses 1, 2 and 3 in order, with a few linking waypoints in place of the intermediate finishes. `CLST 104` and `CLST 1200` (also named
"Course1a") use a different, 16-bit-packed format with a heading value of 270 (`0x10E`). They are probably the
opponent's or the attract-mode path, and were not decoded further.

Freeway runs are drawn as dashed straight lines from entry to exit in the plots. Their real shape is built from the
`FREE` piece geometry, which is not drawn.

---

## Limits of this extraction

- **Object colors:**
  - The 32 patterns (`PATN` 2) and the driving palette (`pltt` 131) come straight from the game data.
  - The placement of the palette onto device slots is inferred, not observed, because the Palette Manager does it at
    run time. It fits 10 of the 11 colour checks.
  - The one odd result is the street tree's trunk (color 7), which comes out light blue.
  - The B&W build uses 1-bit patterns (`PATN` 1) instead; these were not exported.
- **Polygon flags:** bits 0 (back-face test) and 2 (line) are confirmed from the draw code. The meaning of bits 1 and
  13 is inferred from where they appear.
- **Map background classes** (`MAPS` byte 2) are shown as water / street / park / freeway by value range, which is an
  approximation.
- **Freeway geometry** (`FREE`) and the alternate course format (`CLST 104/1200`) were identified but not decoded.
