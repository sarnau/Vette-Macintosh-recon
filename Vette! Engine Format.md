# VETTE! v1.01 — Engine Data Format Specification

This document describes the data the VETTE! engine loads, in enough detail to write an independent viewer or engine
that reads an original `VETTE!.Data` file. It is a description of formats and behaviour, not a reconstruction of the
program code.

## Conventions

- All values are **big-endian** (68000). `i16`/`u16` = 16-bit words, `i32` = 32-bit longs, `u8` = byte.
- Resources are standard Mac resource-fork entries, named here as `TYPE id ("name")`.
- **Confidence levels**:
  - ✅ **Verified**: parsed for every instance and/or confirmed in the code that reads it.
  - 🟡 **Structural**: layout fits all data exactly, but the meaning of some fields is inferred.
  - 🔴 **Partial**: identified but not fully decoded.
- Code locations refer to the color build `ColorVette!` (the B&W build has the same layout unless noted), in the form
  `CODE n +offset`. The offset excludes the 4-byte segment header.

## Files

| File | Role |
|---|---|
| `VETTE!` (APPL/VETT) | B&W application, 1-bit display |
| `ColorVette!` (APPL/VETT) | Color application, 16-color display (inside the `Color VETTE! Install` StuffIt archive) |
| `Start VETTE!` (APPL/SVET) | Launcher for 68000 Macs (requests the alternate screen and sound buffers) |
| `VETTE!.Data` (DATA/VETT) | **All shared world data**: models, maps, courses, cars, sounds, tables |

The applications look for the data file by the name `Vette!.DATA`. Both builds share it. The only
display-dependent resource in it is `PATN` (1 = B&W patterns, 2 = color patterns).

## Resource index (`VETTE!.Data`)

| Type | IDs | Size | Contents | Status |
|---|---|---:|---|---|
| `OBJS` | 160 | 95 KB | 3D models | ✅ |
| `PATN` | 1, 2 | 2 × 1024 | Fill patterns for the 32 polygon colors (1 = B&W, 2 = color) | ✅ |
| `MAPS` | 1000, 1100, 3333, 4444, 4445 | 39 KB | City grid layers | ✅ (1000/1100) / 🟡 |
| `QUAD` | 1000 | 11366 | City block descriptors (ground shapes + placed models) | ✅ |
| `CLST` | 14 | 7 KB | Race courses (12 used, 2 unused prototypes) | ✅ |
| `FREE` | 1 | 2880 | Steering scripts for freeway traffic | ✅ |
| `FWTM`, `FWTP`, `JHPF` | 100 | — | Freeway traffic: script per block, spawn table, spawn offsets | ✅ |
| `STRT` | 200 | 2222 | Street names | ✅ |
| `PERF` | 100–800 | 8 × 110 | Car performance (gear count, gearbox) | ✅ |
| `TIME` | 128–131 | 4 × 300 | High-score tables, 10 × 30-byte records (empty as shipped) | ✅ |
| `SINE`, `COSS`, `HEXS` | — | — | Trigonometry tables | ✅ |
| `TURN`, `CURV` | 1, 100 | — | Steering tables | 🟡 |
| `COLL` | 100–105 | 6 × 364 | Rotated collision rectangles per vehicle class | ✅ |
| `PHAZ` | 128 | 40 | Sound-buffer offsets for the Bogas driver | 🟡 |
| `INST` | 16 | 373 KB | Sampled sounds | 🟡 |
| `BGAS` | 128 | 15066 | Bogas Driver v2.1 (68k code resource) | code |
| `COMM` | 0 | 2490 | AppleTalk helper for two-player games (68k code resource; NBP type "Vette!", ATP) | code |
| `COPY` | 1 | 1991 | Copy-protection questions, see `Vette! Copy Protection.md` | ✅ |

The palettes (`pltt`) live in the **applications**, not in the data file.

---

## 1. World coordinate system ✅

- **Left-handed**: +x east (right), **+y down**, +z forward. Heights are negative (a building spans y = −3200 … 0).
- **Units**: the city grid cell is **2048 units**, and the city is 52 × 47 cells (≈ 106 k × 96 k units).
  - World z grows **northward**; map grids store row 0 as the **south** edge. Draw them flipped for a north-up map.
  - A car model is about 1080 units long.
- **Headings** are divided into **8 octants** for model draw ordering (see `OBJS`).
- **Converting to a right-handed, Y-up system**: use `(x, −y, −z)`. This keeps text on signs readable.

## 2. `OBJS`: 3D models ✅

Every model is one resource. The loader (`CODE 2 +0x648`) walks a list of model IDs in the globals, reads each
resource and builds a runtime descriptor holding:

- the vertex count minus 4,
- a pointer to the vertex data,
- a table of per-polygon pointers,
- 8 per-octant pointers to draw-order lists.

```text
u16  sizeWords        resource length = (sizeWords + 1) * 2
u16  nv               vertex count − 1
repeat nv+1:          vertex, 8 bytes
    i16 flag          always −1
    i16 x, y, z
u16  np               polygon count − 1
repeat np+1:          polygon
    u16 flags
    u16 color         0..31, index into PATN
    u16 n             vertex count of this polygon
    u16 offset[n+1]   vertex index × 16; the last repeats the first (closed loop)
    u16 0xFFFF        terminator
u16  nl               draw-order list count − 1  (1, 2, 3, 4, 6 or 8 lists)
repeat nl+1:
    u16 count − 1
    u16 polyIndex[count]     back-to-front order for one viewing direction
u16  octantMap[8]     for heading octant k, use draw-order list octantMap[k]
… zero padding
```

**Notes**

- **Vertices 0–3 are a reference frame**: origin, (−1000,0,0), (0,0,1000), (0,−1000,0). No polygon references them;
  presumably the engine transforms them to get the object's axes.
- **Vertex offsets** are `index × 16` because the engine transforms vertices into a 16-byte-per-vertex screen buffer.
  Divide by 16 to get the vertex index.
- **Draw-order lists** are pre-sorted painter's-algorithm orders. A list may omit polygons that can never face the
  camera from that octant. There is no z-buffer.
- **Typical octant maps**: symmetric cars `7 6 5 4 3 2 1 0`; flat signs `1 0 1 0 1 0 1 0`; single-sided scenery
  `0 0 0 0 0 0 0 0`.

**Polygon flags**

| Bit / value | Meaning | Status |
|---|---|---|
| bit 0 (`0x0001`) | One-sided: run the back-face test (screen-space cross product) before drawing; skip if facing away | ✅ `CODE 1 +0x2B02` |
| bit 2 (`0x0004`) | Draw as **line/point** (n = 1 or 2): sign lettering, outlines, poles | ✅ `CODE 1 +0x475C` |
| bit 1 (`0x0002`) | Rare (43 polygons); a filled variant | 🔴 |
| bit 13 (`0x2000`) | 188 polygons on cars and buildings | 🔴 |

**Statistics**: 160 models with 4,294 vertices (excluding reference frames) and 2,193 polygons. The largest is
`NuVette`, the player's Corvette: 80 vertices, 43 polygons.

## 3. `PATN`: polygon color patterns ✅

There are 32 colors. Each is an **8 × 8 pixel pattern of 32 bytes**, so `PATN` = 32 × 32 = 1024 bytes.

| ID | Build | Pixel format |
|---|---|---|
| `PATN 1` | B&W | Same 32 × 32-byte layout; the exact 1-bit row packing is not decoded 🔴 |
| `PATN 2` | Color | **4 bits per pixel**, 4 bytes per row, high nibble = left pixel |

**How it is used (color)**

1. `CODE 4 +0x388` loads `PATN 2` and keeps the pointer in the globals.
2. The span filler (`CODE 1 +0x55E6`) takes `pattern = PATN + color × 32` and copies row `(y mod 8)` of the
   pattern straight into the 4-bit offscreen buffer.
3. Nibbles are **raw device color-table indices**.

Colors 0–15 are mostly solid. Colors 16–31 are two-color dithers (shades and black-mixed dark variants). The full
table is in `Vette! Objects and Tracks.md`.

### Palettes (`pltt`, color application) 🟡

All palettes have 16 entries of 16 bytes: RGB (3 × u16), usage = `pmTolerant`, tolerance 0.

| `pltt` | Used for |
|---|---|
| 131 (= 128, 129) | **Driving view** (state 4); also the dashboard and cockpit art |
| 140 | Intro / title screens (state 1) |
| 150 | Course-selection map (state 3) |
| 160, 170 | Other menu screens |

The game activates the palette with `SetPalette`/`ActivatePalette`. The Palette Manager then places the 14
non-white/black colors on device slots at run time. For `pltt 131`, the placement that matches the art is:

```text
slot  0 ffffff   1 ffc200   2 b04f00   3 ff0000   4 78b5ff   5 473d47   6 0014d1   7 eb8763
slot  8 5cd100   9 006600  10 662300  11 706b75  12 ffae9c  13 b8b0bd  14 1e1926  15 000000
```

This was found by matching each color to the standard Mac 16-color slots and checking it against objects whose real
colors are obvious; see the objects document. An engine reimplementation should use this table, or reproduce the
Palette Manager's slot placement.

## 4. `MAPS`: city grid layers 🟡

All layers are grids of **52 columns × 47 rows** (one cell = 2048 units), stored row-major, row 0 = south.

| ID | Name | Layout | Contents |
|---|---|---|---|
| 1000 | Main_Map | `u16` header (`0x1318`) + 52×47 × 4 bytes | Street layer. Per cell: `i16` **`QUAD` descriptor index**, `u8` class byte (name selectors, see below), `i8` **elevation level** (× 224 units). ✅ |
| 1100 | Freeway_Map | same as 1000 | Same cell layout. The engine swaps it in as the active block grid (A5−9478) while the car is on the freeway; its descriptor indices point into the same `QUAD 1000` table. Its layout is not an overlay of the streets: it is a separate network of winding freeways, with roadside lots and a few small districts at the off-ramps. ✅ |
| 3333 | NavigationMap | 52×47 × 4 bytes, **no header** | **Street names** per cell: word 0 low byte = `STRT` index of the north–south street on the cell's west edge, word 1 low byte = the east–west street on its north edge (`CODE 6 +0x5FE2`). The dashboard picks street and cross street from these by heading (`+0x5FFE`). ✅ |
| 4444 | Real_world_Map_Data | 52×47 × 2 bytes | Pixel position of each cell on the in-dash map picture `PICT 25346` (160 × 128), drawn at (A5−13288, 214) on screen. The car is plotted there as a 2 × 2 dot (`CODE 6 +0x48BC`). Overlaid on the picture, the cells fall exactly on the drawn bridges and streets. ✅ |
| 4445 | Freeway_Map_Data | 52×**46** × 2 bytes | Freeway counterpart of 4444 ✅ |

**Class byte (high byte of word 1)** holds street-name selectors:

- **Street grid (1000):** bits 13–15 = k ≠ 0 name a street running *through* the cell rather than along its
  edges: `STRT 168 + k` (Cervantes, Columbus, Embarcadero, Market, Ocean, tunnel) (`CODE 6 +0x641C`).
- **Freeway grid (1100):** the road's name is `STRT 149 + (bits 13–15) + 8 × (bits 8–9)`: Hwy 101, 280, 80,
  480 and 1, the Golden Gate and Bay Bridges, and the exit names (`+0x6544`).
- With bit 9 set on the street grid, the dashboard shows `STRT 175 + (bits 13–15)` instead (Marina, Oak, Lombard,
  Sloat, Cliffhouse).

`Tools/vette_streets.py` decodes all of this. The viewer labels the streets and shows the street and cross street
under the car.

`PATN`-style resources named `Main_Map` (`PATN 1`, `PATN 2`) are the patterns, not map data.

## 5. `QUAD`: city block descriptors ✅

`QUAD 1000` ("Quad Descriptor Data") describes what stands on one 2048 × 2048 map cell (a "quad"). Each `MAPS` cell
names one descriptor; many cells share the same descriptor (257 descriptors serve 2,392 cells). The debug menu item
"Jump To Quads…" refers to these.

**Loading** (`CODE 1 +0x2C50`): the engine skips the leading `u16` (the descriptor area's length in words) and fills a
300-entry pointer table (A5−19924) with the start of each descriptor. A descriptor is two lists, each ended by
`0xFFFF`; a lone `0xFFFF` after the last descriptor ends the resource.

```text
QUAD 1000:
  u16  length of the descriptor area in words
  descriptor × n:
     i16 heightProfile, i16 hdr1                   ground list header
     { i16 type, i16 a, i16 b, i16 c } …   0xFFFF  ground entries
     { i16 type, i16 dx, i16 dz, i16 dy } … 0xFFFF object entries
  0xFFFF
```

- `heightProfile` (0–8) gives the road height h above the block's level for the car physics (`CODE 6 +0x3D72`). Here
  x and z are the car's position inside the block (0–2047) and 224 is one level. Each ramp also sets the car's pitch
  from a heading-indexed table (`A5−13128`, `−13092`, `−13056`, `−13020`). ✅

  | Profile | Height |
  |---|---|
  | 0 | flat |
  | 2 | rises north: h = z / 8 up to z = 1792, then 224 |
  | 4 | rises east: 0 up to x = 256, then (x − 256) / 8 |
  | 6 | falls east: 224 up to x = 256, then 224 − (x − 256) / 8 |
  | 8 | falls north: (1792 − z) / 8 up to z = 1792, then 0 |
  | 1, 3, 5, 7 | corner pieces: one of the ramps above, chosen by the block's diagonal (x + z against 2048, or x against z), with flat strips along the edges |
  | 9 | not tested by the code, so it takes profile 5's path (10 street blocks use it) |

  Exact corner rules (x, z inside the block):
  - **1:** flat if x ≤ 256; else profile 4 if z ≥ 1792 or z > x, otherwise 2.
  - **3:** profile 2 if x < 256; else 6 if z > 1792; else 2 if x + z < 2048, otherwise 6.
  - **5 / 9:** flat if z > 1792; else 8 if x < 256; else 6 if z < x − 256, otherwise 8.
  - **7:** flat if x < 256 or z > 1792; else 4 if x + z < 2048, otherwise 8.

  The pitch (in degrees) on a ramp is `table[heading° / 11]`: ±7 driving straight up or down, falling off with
  the angle (33-byte tables at A5−13128 for profile 2, −13092 for 4, −13056 for 6, −13020 for 8). The flat parts give
  pitch 0. The freeway grid uses only profile 0, so its level changes are steps.
- `hdr1` selects the block's **trigger-zone list**: pointer table at A5−16968, each list of rectangles `{i16 z0, x0, z1, x1}` (z first: `+0x405A` makes the column from d2 and the row from d3, and `+0x40BC` compares words 0 and 2 with d3; inclusive, and the first match wins) ✅. Checked against data the convention doesn't touch: each of the three finish rectangles contains its course's last CLST point and the next course's start, which the swapped reading misses by 160–2,068 units, and the Bay Bridge and portal rectangles lie on road surfaces only as read (swapped, 48 of 84 bridge samples fall off the map). Water and grass rectangles are square within their blocks, so the order doesn't change them in cell coordinates, ended by −1. The car-position check (`CODE 6 +0x405A`) finds the rectangle the car is in. When that rectangle is in the portal list (A5−12474), the matching routine runs (A5−12294, `CODE 6 +0x532E`–`+0x5B46`). See [Streets and freeway: portals](#streets-and-freeway-portals).
- Descriptor 191 has one stray word in its ground list, so its lists do not split into 4-word entries. No `MAPS`
  cell uses it.

**Drawing a cell** (`CODE 1 +0x4366`). The cell origin is `(column × 2048, row × 2048)` and its base altitude is
`level × 224`, with `level` taken from the `MAPS` cell.

- **Ground entries:** each `type` indexes a handler table in the application globals (A5−16536, 4-byte jump-table
  offsets; all handlers are in `CODE 7`). The drawer loads the entry's `a`, `b` and `c` into d0 (z offset), d1
  (x offset) and d2 (variant). Many handlers overwrite d0/d1 with fixed offsets, but others keep them. A ground
  handler draws one or more flat **ground shapes**:
  - it sets a shape number (A5−9496) and a color (A5−9498), then calls the polygon (+826) or line (+834) routine;
  - the offset inside the cell is fixed by the handler; the entry's `c` word picks a variant (for example, road
    edge versus kerb).
- **Big shapes:** types 17/18 (Golden Gate approach) and 41/46 (the north-shore road) set the drawing origin
  (A5−9512/−9508/−9504) to absolute world coordinates. They draw long multi-cell shapes once per frame (guarded by
  A5−14958), then restore the cell origin. Drawing variants +842 and +850 place shapes exactly like +826 but in
  depth-sorted slots, and +850 also redraws in colour 10.
- **Ground shape table:** pointers at A5−2344 (shapes 0–179 are used). Each shape is `u16 cacheSlot` followed by points
  `{ −1, x, y, z }`, and ends at the first word that is not −1. Coordinates are 0–2048 cell-local; y is negative
  upward, so ramps carry y = −224.
- **Object entries:** the same handler table is used. An object handler returns a pointer to an **object record**,
  and may also:
  - write the instance's yaw (`+12`) and roll (`+16`), in units of 16384 per turn;
  - add a fixed offset to its position;
  - choose between records by game state.
- **Object entry position:** world x = column × 2048 + `dx`, z = row × 2048 + `dz`, altitude = level × 224 + `dy`
  (+ the handler's offset). Objects carry no rotation of their own; the handler supplies it. For example, the four
  lamp-post types differ only in yaw and in the 60-unit kerb offset.

**Object record** (A5 globals):

| Offset | Type | Meaning |
|---:|---|---|
| +0 | `i16` | Bounding radius (world units), used for culling |
| +2 | `i16` | **Scale divisor**: model units per world unit (1, 10 or 20; the global shift at A5−936 is 0) |
| +4 | `ptr` | Distance-level list |
| +8 | `u16` | Flags (bit 0: alternative clip path; bit 2: draw-order hint) |

Each distance-level entry is 12 bytes: `u16 maxDistance`, `u16 flags`, a pointer to the draw routine (a jump-table entry:
`+0x2A8A` the model renderer, `+0x4616` an alternative, `+0x2CB0` an `rts`, which draws nothing), then a pointer to the
loaded model. The last entry has `maxDistance = 0xFFFF`. The first level whose `maxDistance` is at least the distance is
drawn (`CODE 1 +0x4DEC`).

The distance (`+0x4C1C`) is the object's **view depth**. With Δ = object − camera, the code shifts Δ right by s, the number
of bits that brings max(|Δx|, |Δy|, |Δz|) under 15 bits (0 below 16,384, 2 up to 0x1FFFF, …). It rotates Δ into view
space, and the depth it stores is also shifted by s. So the distance is true depth up to 16,384 units and compressed
beyond (probably unintended).

Buildings, signs and landmarks have a single level, so no level of detail. These have more:

| Records | Levels |
|---|---|
| Cars, taxis, ambulance, police, the opponents | near model ≤ 1,500, `…S` model ≤ 2,500, `Simplecar` 6600 beyond |
| Bus, fire engine, tanker, truck | near ≤ 2,000, middle ≤ 3,000, `Simpletruck` 6630 beyond |
| Pick-up, LoveBug | near ≤ 2,500, `Simplecar` beyond |
| Motorbike | near ≤ 1,500, `Simplecycle` 6620 beyond |
| Player (NuVette) | always the near model |
| Pedestrians (radius 50) | own model ≤ 1,024, `Simpleman` 6610 ≤ 3,072, nothing beyond |
| Lamp post | model ≤ 4,096, nothing beyond | Models are loaded at start-up in the order of the ID list at A5−30222 (`CODE 2 +0x636`), and
that order maps the pointers back to `OBJS` IDs.

**Special handlers**

| Types | Behaviour |
|---|---|
| 48, 94, 260 | Finish flag (`OBJS −25356`), shown only when the byte at A5−21844 (apparently the selected course) is 0, 2 or 1 respectively; otherwise an empty record |
| 65, 67, 75, 77 | 8-vertex `Bldg1200`/`Bldg1200s` (`OBJS 13001/13011`), replaced by the 24-vertex versions (`13000/13010`) when A5−22840 ≥ 3, apparently a detail setting |
| 39 | Tree, yaw taken from A5−20454 every frame (a camera-facing billboard) |
| 9 | Rotating gas-station sign `G_Sign` (`OBJS 9980`), yaw advanced 10° per frame |

The type-by-type table is in [`City/quad_types.md`](City/quad_types.md) and all 257 descriptors are in
[`City/city_blocks.md`](City/city_blocks.md). Assembled with `MAPS 1000`, the city has 4,602 ground shapes and 6,152
placed models (`City/VETTE_city.obj`, `City/City_top.png`, `City/City_oblique.png`). The freeway grid `MAPS 1100` uses 94
descriptors and gives 1,188 ground shapes and 1,087 models (`City/VETTE_freeway.obj`, `City/Freeway_top.png`,
`City/Freeway_oblique.png`).

**Yaw sense (verified):** `x' = x·cos θ + z·sin θ`, `z' = −x·sin θ + z·cos θ`. The lamp-post model (`OBJS 2500`)
has its head at the origin and its pole at local z = +60 (after the ÷20 scale). For all eight lamp-post types,
including the 45° and 225° diagonals, the pole lands exactly on the entry point under this rule once the handler's
offset is added. The opposite rotation sense would put it 120 units away. Roll (`+16`) is still inferred as a
rotation about the model's z axis.

### Streets and freeway: portals ✅

The street grid (`MAPS 1000`) and the freeway grid (`MAPS 1100`) share world coordinates but are separate places.
The only connections are **portals**: trigger rectangles in a block's zone list (see `hdr1`). A portal routine moves
the car to fixed world coordinates, or shifts it by a fixed amount, usually keeping its offset across the lane. It
also sets the active grid (A5−9478 ← A5−9464 streets or A5−9460 freeway) and the freeway flag (A5−14174). The
opponent car does the same through course section types 0 and 2.

| From | To | Notes |
|---|---|---|
| streets (2,6) | freeway (5120, 88064) | on-ramp; course 2 start |
| streets (3,44) | freeway (100352, 80640) | on-ramp; course 3 start |
| streets (6,32) | freeway (4096, 43136) | course 1 on-ramp |
| streets (19,17) | freeway (22528, 30720) | ramp rectangle shared with freeway (11,15) |
| streets (44,27) | freeway (92160, 47104) | ramp rectangle shared with freeway (45,23) |
| streets (47,23) | freeway (96256, 30720) | ramp rectangle shared with freeway (47,15) |
| streets (27,5) | freeway (67584, 55296) | ramp rectangle shared with freeway (33,27) |
| streets (29,14) | freeway, shifted by (+14336, +47104) | ramp rectangle shared with freeway (36,37) |
| streets (13,31) | freeway (62976, 63488) | |
| streets (7–9,39) | freeway (59520, 73728) | |
| streets (24,1) | freeway (18560, 16384) | |
| freeway (2,44) | streets (4096, 12918) | off-ramp; course 1 re-entry |
| freeway (2,20) | streets (12288, 65436) | |
| freeway (30,36) | streets (24704, 79872) | off-ramp; course 2 re-entry |
| freeway (30,31) | streets (28800, 63488) | off-ramp; course 2e re-entry |
| freeway (50,39) | streets (8192, 90112) | off-ramp to the north shore |
| freeway (8,8) | streets (47232, 2048) | off-ramp; course 3 re-entry |
| freeway (46,43) ↔ freeway (43,2) | (88064, 6144) / (94208, 86016) | the freeway wraps between its north and south edges |
| streets (32,26), (38,26) ↔ streets (44–51,40) | shift by ±(24576, 28672) | the Bay Bridge is a detached part of the street grid, 12 columns east and 14 rows north |
| streets (50,17) ↔ streets (49,44) | (100204, 90336) heading 270 / (102496, 36352) heading 180 | a paired east-side link |

**Other trigger zones** (routines that don't move the car, `Tools/vette_portals.py` `zones()`):

| Kind | Count | Routine | Effect |
|---|---:|---|---|
| Finish line | 3 | `+0x5998`, `+0x55F8`, `+0x59BE` | Ends course 1 at (2,24), course 2 at (29,44) and course 3 at (6,2). Each checks the course byte (A5−21844). In course 4 the first two advance the course number instead, which is how course 4 chains the others. |
| Into the bay | 430 | `+0x5AB8`, `+0x5A94` | Map-edge and waterfront cells. On the north-east waterfront the test is the cell diagonal (x + z > 2048). Ends the drive. |
| Repair stop | 19 | `+0x567E` | Rings the cable-car bell once per entry. Stopping here (speed 0) with damage holds the car for 120 + 60 × total damage ticks, then clears all damage and the steering pull |
| Guard rail / wall | 149 | `+0x584C`, `+0x5864`, `+0x532E` | Pushes the car back: fixed vectors on ramps, or a per-block vector table (A5−12848) |
| Bay Bridge | 28 | `+0x5A6E`, `+0x5A84` | Holds the chase camera at most 60 units above the car. A5−9864 is the external camera's height: −40 by default, moved by ±15 with the keys between −1500 and +10, and added to the camera position at `CODE 6 +0x6AB6`. |
| Grass | 105 | `+0x54E6` | Sets A5−13452 (cleared every frame). While it is set, the car's speed threshold drops by 50 (`+0x3894`) and its traction value is halved (`+0x3A56`). All 105 zones lie on green (colour 8) ground. |

## 6. `CLST`: race courses ✅

`CLST 100–102, 200–204, 300–301, 400–401` (12 courses) use this format. All values are `i32`; `-1` ends each group.

The list is the **opponent car's driving program**, read by `CODE 6 +0x109E`. The car steers straight at each target
point in turn, so the straight lines between consecutive points are its path.

```text
start:    x z [x z …]                    -1      first target points
section:  type data…                     -1      (repeated until type 3)
  type 4  waypoint   x z [x z …]         more target points
  type 0  freeway    x z  id id …        teleport to the entry point, switch to the freeway grid (MAPS 1100),
                                         then run the listed FREE steering scripts (IDs 90–129)
  type 2  street     x1 z1  x2 z2        teleport to (x1, z1) on the street grid, then drive to (x2, z2)
  type 1             x1 z1  x2 z2        teleport to (x1, z1) and drive to (x2, z2) on the current grid (no grid
                                         switch; prototype CLST 104 only)
  type 5             —                   run FREE script 134 (a small loop)
  type 3  finish
```

| ID | Name | Notes |
|---|---|---|
| 100 / 101 / 102 | Course 1a / 1b / 1c | Same freeway run, different starts |
| 200 / 202 / 203 / 204 / 201 | Course 2a / 2b / 2c / 2d / 2e | Downtown street variants |
| 300 / 301 | Course 3a / 3b | 67-piece freeway run |
| 400 / 401 | Course 4a / 4b | Courses 1 + 2 + 3 chained, with linking waypoints instead of the intermediate finishes |

**Audit against the map data** (all 12 courses, 200 driven legs):

- **Freeway legs:** 98.2% of the 28,796 traced frames lie on a freeway lane or road deck. On straights the car
  holds a constant 43 units from the centre line, which is the `JHPF` lane offset (1,067 or 981 against a centre of
  1,024). The remaining 515 frames fall in a few clusters at junction ramps (sloped `Split` model faces) and
  district on-ramps. Close-up renders show them on the road too.
- **Street legs:** 97% of samples land on road surface. Six segments were inspected individually, and all follow a
  road:
  - tile-built roads near freeway ramps;
  - a grey plaza;
  - Market Street's diagonal, where the opponent clips building corners;
  - in course 2e, an out-and-back run onto the Bay Bridge deck, followed by a type-2 teleport.
- **Teleports:** type 0 and type 2 sections reposition the car, so a leg ends there and is not joined to the next
  one. A freeway leg ends 30,000–90,000 units from the next street point because the freeway is a separate space.
- **Tile-built roads:** straight freeway and some street blocks build their road from short dark tiles (shapes
  166/167) over the renderer's ground fill.
- **How the game fills the ground:** the fill is chosen per frame, not per block (`CODE 7 +0x152`). On the freeway
  (flag A5−14174) it is always grey (device colour 11). On the streets it is water (colour 6) whenever a water block
  (descriptors 1 and 123) is drawn, and grey otherwise. The freeway map therefore never shows water.
- **How the exports approximate it:** the freeway map gets grey ground under every cell. On the street map, grey
  ground goes only under blocks that draw ground shapes of their own, and water is left under empty and water
  blocks. The same goes for the bridge blocks (Golden Gate types
  17/18, Bay Bridge types 41/46), which only add the long bridge shapes, so the bridges now cross open water.
- **Where to see the routes:** `Tracks/Course_*.png` show street legs on the street grid,
  `Tracks/Freeway_Course_*.png` show freeway legs on the freeway grid, and the viewer shows each on its own map.

**Which file is loaded** (`CODE 6 +0x738`): `CLST (course + 1) × 100 + variant`, where course is the byte at A5−21844
and the variant is `Random()` mod 3 for course 1, mod 5 for course 2 and mod 2 for courses 3 and 4. The start
positions come from a 4 × 30-byte table in the globals (A5−20600, `i32` opponent x, z, player x, z, …, by course
byte), not from the course file.
- **Each start is the previous course's finish:** course 1 starts at (6,2), where course 3 ends; course 2 at (2,24),
  where course 1 ends; course 3 at (29,44), where course 2 ends. Course 4 uses course 1's.
- **The course's "start" points are targets:** they're the first places the opponent drives to.
- **Openings checked:** course 1 opens up the Great Highway, course 2 across the Golden Gate Bridge to its freeway
  portal, and course 3 west along the Bay Bridge to its portal. All three openings run along those roads (70–100% of
  samples on road surface).
- The route exports now include these openings.

`CLST 104` and `CLST 1200` (also named "Course1a") are **never loaded**. They are prototypes: a 30-byte header
(`i32 x1, z1, heading1, x2, z2, heading2` with heading 270, then three `i16`) followed by an ordinary course list. The
header has the same shape as the start table that replaced it, and `CLST 104`'s start equals course 1's. `CLST 104`
also uses a section type 1 (point pairs) that no shipped course has. Both are plotted in `Tracks/Unused_prototypes.png`. ✅

## 7. `FREE`: freeway traffic steering scripts ✅

`FREE 1` holds **45 scripts × 64 bytes** (IDs 90–134; index = id − 90). Each script is 32 signed
`(i8 dx, i8 dz)` steps. Each step is the car's next target: position + step (`CODE 6 +0x155A`), so a script *is* its
path. The car drives to each target at its own speed and stops on it; it takes the next step the frame after
(`+0xB9A`). Speed decides how long a step takes: traffic covers speed / fps units per frame (`+0xB6E`), the
opponent its physics speed (see [Driving physics](#16-driving-physics-)).

| IDs | Shape |
|---|---|
| 123 / 124 / 125 / 126 | Straight in 64-unit steps east / west / north / south: exactly one cell (2048 units) per script |
| 90–105 | Clockwise circle of radius ≈ 7,125 units, as 4 quarter turns × 4 scripts (`BigCurve` model geometry) |
| 106–121 | Counter-clockwise circle of radius ≈ 7,210 (the other lane) |
| 122, 127, 128, 129 | Tight 90° turns of ≈ 1,060 units (ramps) |
| 130–133 | Identical filler data, not referenced |
| 134 | A tiny closed loop, not referenced |

Course freeway sections (`CLST` type 0) list the same IDs, so a course's freeway leg is a chain of these scripts.

## 8. Freeway traffic tables ✅

| Resource | Layout | Use |
|---|---|---|
| `FWTM 100` | `u16 count` (48), then `{u16 descriptor, u8 script[4]}` | For a car on a freeway block (`MAPS 1100` descriptor), the script to run for heading N/E/S/W. Headings are binned at 45°/135°/225°/315° (`CODE 6 +0xCF6`). 0 means the car leaves (is removed). Scripts 90–121 put the car in "follow script" state 9, others in "cruise" state 10. |
| `FWTP 100` | `u16 count` (224), then `{u8 col, u8 row, (u8 col, u8 row, u8 script) × 2}` | Spawn table, keyed by the player's freeway cell (`CODE 6 +0x22D6`). It gives the cell and script for a new car: the first triple when the player heads north-ish (yaw outside 6144–14336 of 16384), the second otherwise. |
| `JHPF 100` | 39 × `{i16 alternateScript, u16 x, u16 z, i8 heading/90, u8 0}` | Per script 90–128: the spawned car's offset inside its cell and its initial heading. Every second spawn switches to `alternateScript` (the opposite lane), so traffic alternates direction. |

`City/freeway_traffic.md` has the full tables and `City/Freeway_traffic.png` plots the scripts and spawn cells.
Every spawn cell lies on a freeway road of `MAPS 1100`.

**Traffic speed** (`CODE 6 +0x1D04`): 120 + 32 × (bits 10–12 of the block's nav word) + the car's field +40, in units
per second. On the freeway the bits are forced to 7, so freeway traffic runs at 344 units/s, about 57 mph at the
player's 6 units per second per mph.

## 9. `STRT 200`: street names ✅

`u16 count` (185), then `count` × 12-byte Pascal strings (length byte + 11 characters, space-padded). Index 0 is
blank. These are the names shown in the navigation and status displays ("37th avenue", "gough", … and
"course 1"–"course 4").

## 10. `PERF`: car performance ✅

There are 8 records (IDs 100–800: Stock, ZR1, Twin Turbo, Sledgehammer, Porsche 928, Testarossa, Countach, F40) of
**55 `i16` words**. `CODE 6 +0x6BA` copies **words 1–37** into the car record at offsets 0–72 (car offset = 2 × (word − 1)):
the player's car from `PERF` 100 × (A5−21804 + 1), the opponent's from 400 + 100 × (A5−21802 + 1). Only two
copied words are non-zero:

| Word | Car field | Meaning | Values |
|---|---|---|---|
| 0 | — | Record size − 1 (always 54), not copied | 54 |
| 16 | +30 | Number of gears | 4 (Stock), 6 (ZR1, Twin Turbo), 5 (others) |
| 24 | +46 | **Automatic gearbox** (1) or manual (0). An automatic shifts by itself at the shift points; a manual gearbox only lights the shift hint (+48) and the player shifts (`+0x37D4`). The player's automatic also loses 2 from its drive value (`+0x3A6A`). | 1 for Stock and the four imports |
| 30 | +58 | Constant 4 | 4 |
| 40–54 | — | Per-gear values ending in a negative sentinel (15 7 3 2 −10 …, 137 287 480 583 −10 …). **Never read:** they lie past the 37 copied words. A dead branch at `+0x6F0` would copy 32 words. Probably left over from an earlier model. | — |

Everything else that makes the cars differ is in per-car tables in the application's globals; see
[Driving physics](#16-driving-physics-). The car chart (`Cars/car_performance.png`) and table (`Cars/cars.md`)
come from the game's physics.

The handling constants (braking, turn rates, skid) are globals as well. The game loads them from `pref 1` at start-up;
the hidden `CNTL` sliders 1111–1120 edit them, and `SavePrefs` writes them back.

## 11. `TIME`: high scores ✅

`TIME 128 + course` (course = A5−21844, 0–3) holds the top ten for that course: 10 records × 30 bytes, fastest first,
all zero as shipped.

| Offset | Type | Contents |
|---:|---|---|
| 0 | Str15 | Driver's name (DLOG 140 item 3, cut to 15 characters) |
| 16 | Pascal string, length 9 | `HH:MM:SS` plus a level letter: `T` (easy, A5−21542 = 0), `R` (medium), `P` (hard) |
| 26 | i32 | Time in **seconds** (3600 h + 60 m + s); 0 = empty slot |

- **`CHECKHISCORE`** (`CODE 5 +0x282`): ignores times ≤ 0, finds the first slot that is empty or slower (ties go
  after existing entries), shifts the rest down with `BlockMove` and writes the resource back
  (`ChangedResource`/`WriteResource`).
- **`CHIGH_SCORE`** (`+0x4F4`): shows the table in window 800 over PICT 134.
- `CODE 5 +0x0` clears all four tables after Alert 141.

**Race timing:**
- The start time A5−13314 is set from `Ticks` at `CODE 1 +0x2642`. Paused time is added back to it.
- A police ticket moves it back (see police below).
- The clock is updated once a second: seconds = (Ticks − start) / 60 (`CODE 6 +0x34E8`), so the recorded time has a
  1-second resolution.
- The player's finish (`CODE 6 +0x529C`) runs `CHECKHISCORE`. Times count even when the opponent won: its finish
  (`+0x11DA`) stores its own ticks in A5−14150, and a nonzero value there means the player lost (result PICT
  135 + opponent).

## 12. Math tables ✅

| Resource | Entries | Contents | Fixed point |
|---|---:|---|---|
| `SINE 100` ("Sine Table 360") | `u16 n = 257`, then 257 × i16 | sin(θ) for θ = 0…45° in 256 steps | Q14 (16384 = 1.0) |
| `COSS 100` ("Cosine Table 360") | 257 × i16 | cos(θ) for θ = 0…45° | Q14 |
| `SINE 1000` ("Tangent Table") | `u16 n = 4097`, then 4097 × i16 | **cos(θ) for θ = 0…90° in 4096 steps** (despite the name) | Q15 |
| `HEXS 100` ("HexSinCos Table") | `u16 1`, then 361 × (cos, sin) | Whole degrees 0…360° | Q15 |
| `TURN 1` ("slowing table") | 29 × i16 | Linear 0, 600, 1200, … 16800 | — |
| `CURV 100` ("rw curve") | 4 headings × 2 turns × 16 `(i16 dx, i16 dz)` steps at byte offset heading/90 × 256 + turn × 128 + 64 | Street traffic turn paths: right turns sum to (96, 96), left to (−160, 160), rotated per heading. The southbound right turn sums to (−50, −78), a data bug. | ✅ |

The 0–45° tables give a full circle through octant symmetry.

## 13. `INST`: sounds ✅

All 16 are exported as WAV files in `Sounds/` (looped sounds also get a `_loop` version), listed in `Sounds/sounds.md`.

There are 16 resources of 8-bit **unsigned** PCM (silence = `0x80`), played through the Bogas driver (`BGAS`). Two
layouts are used:

- **With an 8-byte header** (most effects):
  `u16 loopStart, u16 loopEnd, u16 rateCode, u16 sampleCount`, then samples.
  `sampleCount` equals the resource length − 8. `loopStart`/`loopEnd` are 0 for one-shots. For example `horn`
  (3523) loops 0x0594–0x137D.
  - **Header rewrite:** when the first long is 0, the driver treats bytes 4–7 as a 32-bit length for samples over 64 KB
    (`BGAS +0x1406`), and pads every sample with 1,480 bytes of silence.
  - **Mix rate (✅):** in effects mode the mixer (`BGAS +0x1F4A`, installed by call 17) runs 185 steps per 60 Hz tick
    (`PHAZ` records 3 and 4: 165 + 20) and writes each value to two output samples, so it mixes at **11,127 Hz**, half the
    Mac's 22,254 Hz output. Voice 0 has a 16.16 phase (65536 = one sample per step); voices 1 and 2 step by a whole number
    of samples.
  - **Playback rate (✅):** the game passes it with each `BogasPlay`. Heli (131072, voice 0) and horn (2, voice 1) play at
    22,254 Hz, everything else at 11,127 Hz. Beep2 is loaded but never played.
  - **rateCode (✅):** `Play` ignores it. Only sequencer command 0xB9 reads it, as a base note (default 37), so 0x19 and
    0x25 have no effect at run time.
  - **Play arguments:** sound index, rate, duration in 1/120 s, and a voice mode (0–2 force a voice; 4–6 that voice if free;
    8 steal the oldest; 9 steal by lowest duration; 10 fail if full; others first free).
- **Headerless** (long recordings: "Opening song" 1425, "Signature", "mic", "splash"): raw samples from byte 0.
- **Engine pitch** (`CODE 6 +0x3704`): while driving, the game calls `BogasPitch` (driver call 28), which stores the value
  directly as voice 0's 16.16 rate: rpm/100 × 1000 + 15000, at most 85,000, and 27,000 at 1,200 rpm or less. That is
  4,584 Hz at idle, 4,754 Hz at 1,300 rpm and 14,432 Hz at the cap (value / 65536 × 11,127).
- **Music:** the driver also has a 6-voice sequencer (music mode; events below 0xB0 are notes, B0 end of track, B1/B2
  repeat, B3 tempo, B9 instrument, C0 volta, C1+ callback). The game has no glue for its song calls (4, 6, 16) and no
  song resources exist, so all music in the game is sampled.
- **Driver calls used** (`CODE 9` glue): 0 Open, 1 Act, 2 Close, 3 Dea, 8 Set (volume), 17 Start (effects mixer), 19 Stop,
  22 Load, 24 Play, 26 Kill, 28 Pitch, 30 Purge. Names are cut to the 8 characters MacsBug shows.

| ID | Name | ID | Name |
|---:|---|---:|---|
| 1425 | Opening song | 22909 | beep2 |
| 12083 | Signature | 24157 | beep1 |
| 28215 | mic | 17804 | heli |
| 5403 | splash | 17399 | joel |
| 28441 | kill | 3523 | horn |
| 27989 | police | 2585 | crash |
| 11584 | Engine | 2052 | skid |
| 19354 | cable car bell | 56 | thud |

## 14. Small resources 🟡

| Resource | Size | Notes |
|---|---:|---|
| `COLL 100–105` | 364 each | Collision rectangles for 6 vehicle size classes (names give the footprint: "4*11" … "22*92"). 91 entries, one per 4° of heading, each holding two `(i8, i8)` half-diagonal vectors. The four corners are position ± each vector (`CODE 6 +0x2B2`), and contact is tested with cross products against those edges (`CODE 6 +0x336`). ✅ |
| `PHAZ 128` | 40 | Loaded by the sound driver (`BGAS` +0x1388), not the game: 5 × 8 bytes copied into the driver state. The driver adds the low-memory `SoundBase` to each record's first long (412, 0, 208, 80, 0), so these are byte offsets into the hardware sound buffer, probably the start phase of each voice. 🟡 |
| `COMM 0` | 2490 | 68k code resource (communications helper) |
| `BGAS 128` | 15066 | "Bogas Driver v2.1" 68k code resource (sound) |

---

## 15. Runtime behaviour relevant to a reimplementation

**Startup**

- Loads `Vette!.DATA`, then the `OBJS` models and the trig and map tables (`CODE 4`).
- Loads the sound driver and samples (`CODE 9`).
- Runs the manual-lookup protection.

**Rendering, per frame**

1. Walk the visible map cells around the car. For each cell, draw its `QUAD` descriptor's ground shapes, then queue
   its objects (up to 30 per frame, otherwise "More than 30 objects").
2. For each object, transform its vertices into the 16-byte screen-vertex buffer.
3. Pick the draw-order list from the object's octant map, using the heading relative to the camera.
4. For each polygon in that order:
   - if flag bit 0 is set, run the back-face test;
   - if flag bit 2 is set, draw a line;
   - otherwise span-fill with `PATN[color]`, pattern aligned to screen coordinates mod 8.
5. Objects themselves are painter-sorted. There is no depth buffer.

**Display**

- The color build draws into a 4-bit offscreen GWorld whose color table is the device's (`pltt 131` while driving).
  It then copies the result to the window.
- **Sky and ground:** each frame starts with `EraseRect` (default white background, never changed). The horizon row
  (`CODE 1 +0x4800`, stored at A5−14964) splits the view: `CODE 7 +0xF8` fills the sky above it with device colour 4.
  It fills the ground below with device colour **11**, or colour **6** (water) when the camera's block is water
  (blocks 1 and 123, flag A5−14952).
- **Colour check:** colour 11 is the grey the exports place under every non-empty block, which confirms it. The sky in
  device colour 4 fixed the slot placement for `pltt 131`: slot 4 is the light blue `78b5ff` (also the cars' window
  colour) and slot 7 the salmon `eb8763` (pier, brick buildings, mixed with red for the red car bodies).
- The B&W build uses 1-bit patterns. On 68000 Macs it page-flips using the alternate screen buffer.

**View states** (global "game state"): 1 intro, 2 garage, 3 course map, 4 driving. The palette switches with the
state.

**Vehicles and police** (`CODE 6 +0x25E8`):
- **The pool:** start-up builds a fixed pool of 32 vehicle records (200 bytes each). Each gets a tag from A5−13606
  and two bytes from A5−13670: its collision class (car field +109, `COLL` 100 + class) and its ride height (+88,
  subtracted from the road height). Slot 0 is the player (`VETT`), slot 1 the opponent (`OPPO`) and slot 2 the only
  police car (`COP!`). Slots 3–31 are traffic (`GGRY`, `TAXI`, `FIRE`, `AMBU`, `TANK`, `BUSS`, `PICK`, `LOVE`, `CYCL`,
  `SEMI`, generic colours, `RX7C`, …), and spawned traffic is taken from the pool's free list.
- **Scale:** vehicle models use object records with scale divisor 20 (the LoveBug 40), so the Corvette is about
  26 × 57 units. That is exactly `COLL` class 2 ("13*29", half-width × half-length).
- **Models** (car field +96 points to a stub that returns the vehicle's object record; `CODE 6 +0x261E`, drawn at
  `CODE 1 +0x3968`). Each record lists models by distance; the near model is given here, and far away every car
  becomes `Simplecar` 6600 (trucks `Simpletruck` 6630, cycles `Simplecycle` 6620):

  | Slots / tags | Near model (OBJS) | Middle |
  |---|---|---|
  | 0 `VETT`, all four Corvettes | NuVette 2000 (always) | — |
  | 2 `COP!` | Police 3300 | PoliceS 3400 |
  | `GGRY`, `2GRY`, `3GRY` / `*GRN` / `*RED` / `*BRN` / `*BLU` | GenericC 2900 / 9100 / 9300 / 9500 / 9700 | the matching `…S` model |
  | `TAXI`, `TAX2`, `TAX3` | Taxi 4000 | TaxiS 4100 |
  | `FIRE`, `AMBU`, `TANK`, `BUSS`/`BUS2`, `SEMI` | FireC 4500, Ambulanc 2100, Tanker 3800, Bus 2300, Truck 4200 | Fires1, Ambulas, Tankers1, Buss, Truck |
  | `PICK`, `LOVE` (scale 1/40), `CYCL`/`CYC2`, `RX7C` | PickUp 12100, LoveBug 12200, motor 6500, rx7 9000 | —, —, —, RossaS 3500 |

  The opponent's record is picked by its car at the race start (`+0x9EE`, stub `0x1E1E + 6 × A5−21802`): Porsche →
  `Porche` 100, Testarossa → **`Lambo` 300**, Countach → **`Testa` 200**, F40 → `F40` 400. The Testarossa and
  Countach models are swapped. Three more records (pedestrian, lawyer, nun) exist but nothing points at them.
- **The free list:** start-up puts all 32 records in a FIFO ring (`+0x2606`) and takes slots 0 and 1, so slot 2 (the
  police car) is simply the first traffic car spawned, and it comes back round like any other.

**Police** (✅ unless marked):
- **Wanted:** car field +50 is a bitmask of offences.
  - **Bit 0, speeding** (`CODE 1 +0x39C2`, every frame, both racers): speed above `[25, 35, 40, 45, 50, 55, 70, 75]`
    mph (A5−9654). The index is the player's forward nav word bits 10–12, updated only where bit 15 is set; it is
    7 on the freeway. The opponent is judged against the player's limit.
  - **Bit 1:** hitting scenery (`+0x46C8`).
  - **Bit 4:** hitting another vehicle (`+0x202`).
  - **Bit 5:** hitting a pedestrian (`CODE 1 +0x3FC2`, player only). Each block type not on the exclusion list (A5−9442)
    gets one figure from a round-robin pool of 19 (nuns, lawyers, old ladies, traffic police, a juggler, a jogger, …), at a
    block-local position. Within 15 units on both axes the figure is knocked flat (tilt 90°, sound "kill"). The bit is set
    every frame you are that close, even when the figure is already down. Figures in other blocks stand up again.
- **Pursuit** (`+0x183A`, `+0xDD4`):
  - Any `COP!` car within 2,048 units of a wanted racer runs its siren.
  - Within 200 units (136 on the freeway or near the north and west edges), it pulls the racer over: the car is
    stopped (speed, gear and engine zeroed) and the police car freezes.
- **The player's stop** (+51 states, `+0xF68`):
  - 3 s wait, then the officer dialog.
  - The officer dialog is PICT 139, "List of Excuses": 8 lines with a highlight bar, and the text is ignored. A counter
    (A5−14196) is reset when it opens and goes up by 1 for *each* bar movement, up or down (the up case looks like a bug).
    Moving down from row 8 wraps to row 1 with the counter at 0; moving up from row 1 goes to row 8 with the counter at 6.
  - You are let off when a random 0–6 equals the counter (`CODE 1 +0x3014`): 1 in 7 while the counter is 0–6, never above
    that. Bit 5 is never let off.
  - Otherwise the ticket moves the race start back by 5 s for speeding, 10 s for scenery, 10 s for a vehicle and 30 s
    for a pedestrian (table at `+0x107E`: 300, 600, −, −, 600, 1800 ticks).
  - Then 3 s more, and the wanted bits are cleared.
- **The opponent's stop:** it is caught only on medium and hard. It stands for 900 ticks (15 s) and gets no time
  penalty.
- **Stolen car** (see `Vette! Copy Protection.md`): after 7,200 ticks, the catch check runs for every car with the
  distance forced to 100. The first check therefore catches the player and ends the game (`CODE 1 +0xEAC`). It is
  an instant bust, not a chase.

**Street traffic:**
- **Spawning** (`CODE 6 +0x2584`, every 35 ticks while fewer than TRAFFIC_DENSITY = 15 cars, player and opponent
  included, are active). The game alternates two placements relative to the player, whose heading is snapped to 90°:
  - **Same street:** 4,096 units ahead, heading the same way or the opposite way.
  - **Cross street:** to the side, heading toward the player's line. The offset (ahead, side) depends on the
    player's speed: (0, ±4096) below 20 mph, (2048, ±4096) below 55 mph, (4096, ±2048) above.
- **Lanes:** the spawn point snaps to the block corner, plus a lane offset by heading: N (160, 1792),
  E (−1, 1888), S (96, 2048), W (256, 1952).
- **Spawn checks:** the point must lie inside the map, on a two-way road (forward nav word bit 15 set, bit 14
  clear), and more than 100 units from any other car.
- **Speed:** 120 + 32 × limit index + `Random & 31` units/s, about 20–60 mph.
- **Despawning:** cars are removed beyond 5,120 units (Manhattan) from the player.
- **Driving** (state +59, `+0x1354`):
  - **State 2:** drive straight to the stop point 128 units before the next cross street.
  - **At the stop point:** turn toward the player. Within ±45° of the bearing it goes straight, otherwise right (0)
    or left (1). If the nav words don't allow that, it tries straight, then right, then left, and despawns if none
    is allowed.
  - **Turns** follow the 16 `CURV 100` steps.
- **Nav word** (`MAPS 3333`):
  - Bit 15: road present.
  - Bit 14: one-way. With it set, bit 13 = 1 allows only +z and +x, bit 13 = 0 only −z and −x.
  - Bits 10–12: speed-limit index.
  - Bits 8–9: the dashboard's intersection indicator only (`+0x61A6`, drawn at (408, 221)): 0 live traffic signal, 1 and 2
    fixed tiles, 3 none. The driving code ignores them.
  - Bits 0–7: street name.
  - The forward, straight, right and left words come from the car's cell and its neighbours (`+0x5FFE`).
- **Traffic lights** (`+0x65D6`): a 1,024-tick cycle. North–south has green until tick 460 and yellow to 512; then
  east–west has green to 972 and yellow to 1023. A car at a junction stops within 60 units of its stop point
  unless its axis has green.

## 16. Driving physics ✅

`Tools/vette_physics.py` re-implements this with the game's integer arithmetic. The viewer runs the same code, so
its simulated drives, races and Drive camera behave like the game.

**Time base.** A5−20424 holds the measured frame rate: 60 / ticks per frame, clamped to 4–29 (`CODE 1 +0x2982`). The
main loop waits while the rate would be 30 or more, so the game runs at **at most 20 fps**. Every per-frame
change is divided by this value, with the remainder carried in a fraction field. The table values are
therefore **per second**, and the results don't depend on the frame rate except for rounding. The only exception
is how far the opponent can move per frame (see below).

**Units.** Speed is in **mph**, and rpm is in hundreds. The player moves speed × 6 / fps units per frame
(`CODE 6 +0x447C`), which is 6 units per second per mph, so 1 unit ≈ 0.24 ft. The Corvette model is 57 units long,
about 14 ft, and a block (2,048 units) is about 500 ft.

**Car record fields:** +26 speed, +28 gear (0 = neutral), +30 gear count, +32 throttle, +34 brake, +46 automatic,
+48 shift hint, +66 engine accumulator, +68 rpm/100, +70 / +80 fractions, +104 slide, +12 heading (14 bits per turn,
0 north, clockwise), +100 travel direction, +84 tag.

**Per-car tables** (initialised data). A5−21804 is the car index: 0–3 for the player's cars, 4–7 for the opponent
(A5−21802 + 4, swapped in around the call at `+0xB26`).

| Global | Meaning | Player 0–3 | Opponent 4–7 |
|---|---|---|---|
| A5−13280 | Drive: accumulator gain per second at full throttle | 8 16 32 24 | 8 16 32 24 |
| A5−13264 | Rev limit (rpm/100) | 55 65 60 60 | 55 55 60 60 |
| A5−13232 | Idle rpm | 11 9 8 7 | 11 9 8 7 |
| A5−13216 | Upshift above | 40 45 50 50 | 40 45 50 50 |
| A5−13200 | Downshift below | 18 18 19 20 | 18 18 19 20 |
| A5−12976 | Gear ratios [car][gear 0–7], speed = rpm × ratio / 10 | see `Cars/cars.md` | |
| A5−13248 | Accumulator divisor per gear: 0 1 2 3 4 5 6 6 (rpm = accumulator / gear) | | |

**One frame** (`CODE 6 +0x3982`; player from `+0x4462`, opponent from `+0xB34`):

- **Brake:** speed −= BRAKEPERSEC / s; rpm and the accumulator are set back from the speed. Braking stops at 0.
- **Throttle:** accumulator += drive / s (33 in neutral). For the player only, drive is halved on grass and loses 2
  with an automatic. Then rpm = accumulator / gear (never below idle). Then the shift logic runs (`+0x375C`): up
  while rpm > the upshift point, down while rpm < the downshift point. At the rev limit, the frame's gain is
  taken back (`+0x3B08`).
- **Coasting:** accumulator −= 6 / s (8 with a manual gearbox, 30 in neutral).
- **Speed** = rpm × ratio[car][gear] / 10. Because rpm is accumulator / gear, speed dips on each upshift.

Top speed is the rev limit × top ratio / 10. That gives Stock 151, ZR-1 179 (in 5th; its 6th is an overdrive
topping out at 156), Twin Turbo 194, Sledgehammer 253, Porsche 928 162, Testarossa 178, Countach 182 and F40 200 mph.
These are close to the real cars.

**Handling constants.** `LOADPREFS` (`CODE 5 +0xA04`, called at start-up from `CODE 1 +0x1EF6`) overwrites eleven
globals from `pref 1`. The `CNTL` sliders give their names. The shipped values replace the initialised data:

| Global | `CNTL` name | `pref 1` | Initialised | Use |
|---|---|---:|---:|---|
| A5−13468 | SKID_SENS | 65 | 30 | Added to the skid speed thresholds |
| A5−13466 | BRAKEPERSEC | 53 | 30 | Braking, mph per second |
| A5−20450 | MINTURNRATE | 10 | 4 | Wheel step base |
| A5−20448 | MAXTURNRATE | 304 | 200 | Wheel limit |
| A5−13464 | SKID_RATE | 1575 | 2730 | Initial slide |
| A5−13970 | TRAFFIC_DENSITY | 15 | — | |
| A5−13460 | SKID_SCRUB | 49 | 48 | Engine loss per second while sliding |
| A5−13356 | GRAVITY_RATE (probably) | 95 | — | |
| A5−13456 | TURNCORRECTION | 2077 | 1200 | Travel direction catching up with the heading during a slide |
| A5−21282, A5−9482 | — | 0, 1 | — | |

`MOVE_RATE` (58) is the opponent's movement factor, a literal in the code.

**Steering** (keyboard, `CODE 1 +0x27AA`):

- While a key is held, the wheel (A5−20452) changes by 4 × (MINTURNRATE >> speed / 20, at least 1) per frame, up
  to ±MAXTURNRATE. So it is quick when slow and fine at speed.
- Releasing the keys hands the wheel back to the mouse.
- The heading changes by the wheel value every frame while the car moves. This step is *not* divided by the frame
  rate, so turning is faster on a faster Mac.

**Skid** (`+0x3854`):

- The car skids above SKID_SENS + [1000, 120, 100, 75, 60, 50, 40, 30][7 / (200 / |wheel|) − 1] mph (50 less on
  grass). With the shipped values: 105 mph at 101–200 of lock, 165 mph at 67–100, 185 mph at 51–66, and never
  below 51.
- Above 200 of lock, 200 / |wheel| is 0 and the test is skipped, so full keyboard lock never skids.
- A skid sets the slide to ±SKID_RATE and plays the skid sound. The view heading then turns by slide / s while the
  slide decays by 1200 / s (it stops under 200). The engine loses SKID_SCRUB / s.

**Hills and jumps** (`+0x3D72` road, `+0x426C` vertical; y points down, car field +4, pitch +16 in degrees):
- **Road:** each frame the road routine puts the car at level × 224 + the height profile (minus its ride height)
  and sets the pitch from the ramp tables (see `QUAD`). Ramps rise 1 in 8, about 7°.
- **Lift-off:** happens when the pitch drops by more than 2° from one frame to the next: over a crest, or onto a
  down-ramp. The car is launched at vy = 2 × speed / fps units per frame upwards. Gravity adds
  GRAVITY_RATE / fps (95 from `pref 1`) to the fall each frame.
- **Landing:** the car bounces at half the launch speed until that speed is 6 or less. A hard landing plays two
  sounds, but never crashes the car.
- **In the air:** no drive, no braking, no steering, no trigger zones. The nose drops by 24° per second.
- **Bug:** on the take-off frame the code copies only the high word of the pitch (`+0x42D6`).
- **Kerbs** (`+0x41E4`, `+0x412E`): a block not in the exempt list (42 `QUAD` ids at A5−12560) has a raised interior. Leaving
  the street strips (x < 256 and z > 1792, where the nav map marks a street on that edge) adds 2° of pitch, plays a thud and
  jolts the heading by ±(1 + difficulty)° at random; coming back reverses it. That these are kerbs is inferred from the
  geometry.
- **Who is affected:** opponents and traffic use only the road routine, so they never leave the ground.
- **Examples** at 20 fps: a crest launches the car from about 60 mph; at 160 mph it flies for about 17 frames.

**Opponent** (`+0xAFC`, `+0x1C06`):

- At the start it gets gear 1 and full throttle (`+0x8DA`), and runs the same engine code with its car index.
- Each frame it moves (speed scaled by difficulty) × 58 / 10 / fps units toward its current target, and stops on
  reaching it. The difficulty is A5−21542, applied at `+0xADA`: easy ¾, medium ⅞, hard full speed.
- Its targets are the course points on the street grid and one `FREE` step each on the freeway. So on the
  freeway it covers at most one step (median 88 units) per frame, a cap that only binds on a slow Mac.
- It brakes only for vehicles ahead of it: within 700, 550 or 370 units, depending on speed, and inside a narrow
  bearing window. It never slows for corners.

Course times for the opponent from a standing start, at 20 fps on hard, are in `Cars/physics.json`. Examples:
course 1a 206 s (F40) to 239 s (Porsche 928); course 4a 837–923 s.

## 17. Dashboard ✅

`Tools/export_dash.py` reassembles it (`Cars/dashboard.png`).

**Layout:**
- PICT 24055 (512 × 146) is drawn at screen row 197.
- The gauges are Corvette-style LED arcs with no needles. They are byte blits from an unlit and a lit picture
  (`CODE 6 +0x679A`). All positions below are screen (x, y).

| Item | Code | Drawing |
|---|---|---|
| MPH | `+0x29A6` | Unlit PICT 16939, lit PICT 16972 (56 × 61) at (120, 272). The lit part covers the bottom n rows: n = 0 below 5 mph, ((mph − 5) >> 2 + 1) × 3 below 85, else 60. Three digits (PICT 18439, 8 px wide) at x 144/152/160, y 310 |
| RPM | `+0x2762` | Unlit PICT 28429, lit PICT 4612 (72 × 61) at (272, 272), lit for rpm/100 pixels from the left. From 6,500 rpm it shows only 18 px, a quirk the ZR-1 reaches. Two digits at x 316/324, y 310 |
| Gear | `+0x50A4` | Shifter gate PICT 9999 at (392, 278), and the gear PICT at (424, 291). The gear PICT is 10000 + g for 4 gears, 10006 + g for 5 and 10013 + g for 6 |
| Lamps | | Auto/manual (+46) at (232, 267), A5−14204 at (184, 267), shift hint (+48, PICT 21439 / 10353) at (272, 257) |
| Clock | `+0x3520` | 8 × 8 digits (PICT 3726) at y 240, x 192 (h), 208/216 (min), 232/240 (s). In Tour mode it reads "TOUR" |
| Map | `+0x48BC` | PICT 25346, with the car's dot from `MAPS 4444/4445` |

The compact view (A5−9488 set) shows only numbers: speed at (64–80, 288), rpm at (72–80, 304) and gear at (80, 320).

## 18. Options menu: Tour mode, communications, steering

**Options menu** (MENU 444, handled at `CODE 1 +0x1170`): Tour Mode (⌘T), Communications, High Score, Steering and
Preferences… (the `CNTL` slider dialog 1111).

**Tour mode:**
- Tour Mode toggles A5−21266, which enables the Tour menu (MENU 777).
- A Tour item (`CODE 1 +0x3442`) teleports the player onto the street grid at one of 26 sights (table A5−19916:
  x, z, y; headings at A5−19604). Examples: the Golden Gate (4224, 47688) heading 180; the Bay Bridge
  (53376, 90240) heading 270.
- It also sets A5−21846. From then on the dash clock reads "TOUR", the finish lines no longer end the race, and no
  high score is recorded.
- Driving into the bay still ends the drive. The opponent, police and traffic carry on (inferred).
- A key combination at `CODE 1 +0x33CA` sets the same flag.

**Communications:** two-player racing over a serial cable (9,600 baud), a Hayes modem or AppleTalk. Each Mac sends its
own car's position every frame and shows the other in the opponent slot. The framing, message types, handshake and
AppleTalk lobby are in [`Vette! Link Protocol.md`](Vette!%20Link%20Protocol.md).

**Steering** (menu 126): Keypad, Keyboard, Mouse or Joystick. Each choice installs a different VBL task that reads
the input (A5−19942).

## 19. Keys ✅

The static key table at A5−14720 holds one handler per KeyMap code (4 bytes each). Codes from 8 up use entry code − 1, so
X and C share an entry. Keyboard and keypad work at the same time, with no mode switch here.

| Keys | Action |
|---|---|
| I / keypad 8 | Throttle |
| M, Space / keypad 2 | Brake |
| J / keypad 4, L / keypad 6, K / keypad 5 | Steer left, right, centre |
| U / KP7, O / KP9 | Throttle + left / right |
| N / KP1, `,` / KP3 | Brake + left / right |
| 1–6, 0, R | Select a gear, neutral, reverse (only standing still) |
| `=` / `-` | Shift up / down. In the officer's excuse list they also move the bar, as do ↓ / ↑ |
| Return, Enter | OK in the excuse list (keypad Enter is not mapped) |
| A | Automatic gearbox on/off |
| Z | Horn (held) |
| S, E | Sound, engine noise |
| V | Toggles A5−958: the horizon is 20 lines shorter and an extra panel is drawn |
| X / C | A flag that is never read (probably a cruise-control stub) |
| B, G, D, H | Display and status flags, not traced |
| Q, P, Esc | Pause |
| F1–F6 (or ⌘1–⌘6) | Views: left window, front, right window, chase, instrument panel on/off, mirrors on/off (see [Views](#20-views-and-pedestrians-)) |
| F7/F8, F9/F10 (⌘7–⌘0), ⌥F4 | Chase camera height ±15, pitch ±2° (limit ±70), reset |
| T | Next of the 26 Tour sights, when Tour mode is on |
| ⌘⌥⌃`]` | Toggles A5−14208 (probably a debug flag) |

The arrow keys use ADB key codes, so on a Mac Plus keyboard only `=` and `-` move the excuse bar.

## 20. Views and pedestrians ✅

**Camera** (`CODE 6 +0x6A78`, record at A5−694):
- **Eye:** at the car's centre, 12 above the car's origin, which sits its ride height (6 for the player) above the road. So
  the eye is 18 above the road.
- **Angles:** heading from A5−20454; pitch is the car's. Above 30 mph the roll is replaced by −steering / 4.
- **Projection:** every view uses a focal length of 512 on the 512-pixel screen, 53.1° across, with the centre at (256, 100).
  Only the bottom of the viewport changes with the panel: front 196, F1 165, F3 185, chase 277, or 342 with the panel off
  (F5).

| View | Key | Detail |
|---|---|---|
| Front | F2 | Straight ahead, with a rear-view mirror: heading + 180°, pitch negated, mirrored, in screen pixels 352–504 × 7–69 |
| Left / right window | F1 / F3 | Heading ∓ 4095 (90°), each with its own interior picture and a side mirror at ∓7800 |
| Chase | F4 | 150 units behind the car along its heading. Height H (A5−9864, default −40 = 58 above the road): F7 raises it by 15 (to −1500), F8 lowers it (at 0 or above it becomes +10, 8 above the road). Pitch A5−9862, default −6°, F9/F10 ±2° up to ±70°. ⌥F4 resets both. The camera keeps the car's heading; there is no orbit. Only this view draws the player's car |
| Mirrors | F6 | Turns the mirrors off (A5−14176) |

**Pedestrians** (`CODE 1 +0x41AE`, `+0x4002`, `+0x4112`, `+0x3FC2`; data in `Viewer/pedestrians.json`):
- **Which blocks:** every frame the world walk visits 6, 9 or 12 street blocks around the car (A5−9482; default 6, two wide
  and three deep ahead, rotated by heading octant).
- **Assignment:** each block whose `QUAD` descriptor is not on the exclusion list (45 types at A5−9442) gets one figure. It
  keeps last frame's figure if it had one; otherwise it takes the next of the 19-entry pool (A5−1256) round-robin. The
  pool holds nun, lawyer, Pedestrian3, oldlady, trafficp, juggler, jogger, DrugDeal and blindman; blindman appears twice.
- **Drawing:** a flat figure at the block's corner plus its (x, z), on the road surface, turned like the player. The near
  model is drawn below 1,024 units, `Simpleman` below 3,072, nothing beyond. There are none on the freeway.
- **Hits:** see Police, bit 5. A knocked-down figure lies flat facing the player. Figures stand up again on a frame without
  a hit, once they are outside the player's block.

## 21. Collisions ✅

**Scenery** (`CODE 6 +0x405A`). There is no geometry test: the solid parts of a block are the rectangles in its zone list
that are not triggers. That gives 6,440 rectangles on the street grid and 2,555 on the freeway grid: block interiors,
20 × 20 lamp posts, 200 × 200 building footprints, and whole water cells.
- **Test points:** the car's four COLL corners (front-left, rear-left, rear-right, front-right; `+0x2B2`), taken at its
  position from the previous frame. The nearest edge of the first rectangle that holds a corner is noted.
- **Wall routines** run for the front-left corner only:
  - `0x584C` pushes (0, −5) and `0x5864` pushes (+5, 0), on the street grid only.
  - `0x532E` handles the curved freeway walls, from a 36-entry table at A5−12848 by `QUAD` 208–240 and 254–256: push
    (px, pz) when nearer than 6,897 to the curve's centre, push the reverse beyond 7,402, nothing in the road band between.
- **Response:**
  - The wanted bit 1 is set, and the car takes damage (below).
  - From 15 mph, the crash sound plays, at most every 2 s.
  - The car backs up by about one frame of travel. It is pushed 3 units out of the nearest edge, or by the wall vector.
  - The engine accumulator is halved, which roughly halves the speed.

**Vehicles** (`+0x5FC`, `+0x4B2`, `+0x1FE`, `+0x126`):
- **Test:** the player's footprint is swept over the frame in min(speed >> 5, 8) + 1 steps, one step past the end. It hits
  when any corner of one car lies strictly inside the other's footprint. Only cars within 170 units (Manhattan) count.
- **Player:** wanted bit 4; back to where the frame started; the slide changes by ±5 × speed, which starts a skid; the
  engine accumulator is halved; damage; the crash sound.
- **Other car:** it takes the two cars' summed momentum. The player's momentum is speed × 6; the other car's is its speed
  shifted by 1, 2, 3 or 5 for collision classes 0–3+. Its new speed is (mx + mz) >> shift, a sum of the components rather
  than a length. It then loses 120 a frame (not scaled by the frame rate) and spins 2° a frame for 20 frames. It is left
  as a stationary wreck.
- **The opponent** never reacts.

**Damage** (`+0x4C7C`, by difficulty):

| Level | No damage below | Fatal above | Engine damage from |
|---|---|---|---|
| Easy | — (never) | — | — |
| Medium | 30 mph | 200 mph | 100 mph |
| Hard | 15 mph | 160 mph | 50 mph |

- **Engine counter:** engine damage increments D08 (wrapping at 4).
- **Front end:** on some frames (tick & 3 = 0 on medium, ≠ 0 on hard) the left or right front counter rises. That bends the
  steering: with the keys released the car pulls 1–3° per frame to that side. Once both front counters are full, the hit
  goes to D04, then D02.
- **Fatal:** the car is wrecked when the average of the front counters plus D08, D06 (transmission damage from missed
  shifts) and D02 reaches 8.
- **Effects:** drive gain is shifted down by D08 + D02, and braking by the average front damage.

**Water and fatal crashes:**
- **Driving into the bay** (`0x5AB8`; `0x5A94` only past the block's diagonal, x + z > 2048): from the front-left
  corner, once the race lights are green. The drive ends with the splash and PICT 140, the tow truck pulling the Vette
  out of the bay.
- **A fatal crash:** the crash sound and PICT 147, the tow truck with the wreck.
- **Afterwards:** after a click the game returns to its menus. The race is lost.

## Reference implementation

Readers for every ✅ format above are in `Tools/`:

| Script | Reads |
|---|---|
| `rsrc.py` | Resource forks |
| `vette_objs.py` | `OBJS` |
| `export_objs.py` | `OBJS` + `PATN` + palette → OBJ/MTL/PNG |
| `vette_tracks.py` | `CLST`, `MAPS` |
| `export_tracks.py` | Course maps |
| `mpw_a5init.py` | Rebuilds the initialised application globals from `%A5Init` (MPW `_DataInit` format) |
| `vette_quad.py` | `QUAD`, `MAPS` cells, type handlers, object records, ground shapes |
| `export_city.py` | Street and freeway grids → OBJ/MTL, plan and oblique renders, type and descriptor tables |
| `vette_freeway.py` | `FREE`, `FWTM`, `FWTP`, `JHPF` → tables and figure |
| `export_sounds.py` | `INST` → WAV (rates assumed, see open items) |
| `export_cars.py` | Cars as the game drives them → chart and table |
| `export_dash.py` | Dashboard PICTs → `Cars/dashboard.png` at a given speed, rpm, gear and time |
| `vette_link.py` | The two-player link: serial messages and receiver rules, the handshake, the modem command sequences and `GNRL 900`, AppleTalk lobby and race messages (`--selftest`, `--decode-at`) |
| `vette_physics.py` | Driving physics (engine, gears, braking, steering, skid, opponent) → `Cars/physics.json` |
| `vette_streets.py` | `STRT`, `MAPS 3333` and class-byte street names, label anchors |
| `vette_portals.py` | Trigger-zone lists and portal routines → portal list (`python3 Tools/vette_portals.py .`) |
| `export_viewer.py` | Data file for the interactive 3D viewer in `Viewer/` |
| `vette_copy.py` | `COPY` + answers |
| `pict2png.py` | `PICT` |

## Open items

- ~~How vehicle types choose their models~~ (resolved: car field +96 → object record, see Vehicles). The
  viewer uses the same mapping.
- ~~What sets a racer's "wanted" flag~~ (resolved: see Police).
- What the display flags toggled by G, D, H and B do (see Keys).

Resolved:
- **`pltt 131` slots 4 and 7:** the sky and the cars' windows fixed slot 4 as light blue, and slot 7 is the salmon.
  Every colour export was regenerated.
- **`CLST` section type 1:** a same-grid teleport.
- **B&W build code:** an instruction-level diff of all ten `CODE` pairs, with A5 offsets and branch targets normalised,
  found no difference in physics, AI, police, the frame limiter or packet code. All 949 mapped globals and `pref 1` match.
  - **Functions:** matching each colour jump-table entry to its B&W function, 476 of 509 are identical moved code. The other
    33 are drawing at 1 bit rather than 4 bits per pixel (row tables, pixel addressing, two extra dithered span fills),
    colour window and palette set-up, and memory thresholds (700,000 / 610,476 against 1,500,000 / 1,349,140 bytes).
  - **`CODE 10`:** only `%A5Init`, the identical `_DataInit` plus the packed globals.
  - **B&W only:** a W-key toggle (A5−736, whose effect is not traced) and small screen nudges in `CODE 8`.
- **B&W build:** it has the same tables as the colour build. All 241 `QUAD` types (except type 68, whose handler
  the decoder only knows at its colour-build address), all 180 ground shapes, the start table, and all 44 trigger
  rectangles and their destinations match once its shifted A5 addresses are used (`vette_quad.BW`). Its only content
  differences are two 1-bit sign models: `s55BW` (`OBJS −25471`) and `SignBoardBlack` (−25536).
- **Height profiles:** see `heightProfile`.
- **Zones:** the grass and Bay Bridge zones.
- **Background:** grey ground (colour 11), sky colour 4.
- **`PERF` word 24:** automatic (1) or manual gearbox. Words 40–54 are never read (see `PERF`).
- **Physics and handling:** see [Driving physics](#16-driving-physics-). The `CNTL` sliders edit globals that
  `pref 1` sets at start-up.
- **`OBJS` flag bits 1 and 13:** never tested by the renderer, which reads only bits 0 and 2. They mark the
  pedestrian figures and landmark buildings respectively, probably authoring tags.
- **Roll:** every handler uses exactly 180°, where the rotation sense doesn't matter.
- **Ground types:** 68 (`CODE 1 +0x3B96`, shape 18 at z + 1792) and 42 (moved one cell east when the view octant
  A5−11918 > 3, a painter's-order variant).
