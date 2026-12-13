# VETTE! QUAD entry types

Decoded from the handler table at A5−16536 in ColorVette! (handlers live in CODE 7). Yaw/roll are in game angle units (16384 = 360°); offsets are added to the entry position (x east, z north, altitude up). The last columns count instances on the street grid (MAPS 1000) and the freeway grid (MAPS 1100).

## Object types (second list)

| Type | Handler | Record | Model(s) by distance | Yaw | Roll | Offset x/z/alt | MAPS 1000 | MAPS 1100 | Notes |
|---:|---|---:|---|---:|---:|---|---:|---:|---|
| 5 | CODE 7 +0xB1C | -27892 | 9900 Pyramid |  |  |  | 1 | 0 |  |
| 9 | CODE 7 +0x96E | -28614 | 9980 G_Sign |  |  |  | 14 | 5 | computed handler (op 2e2d at +0x96e) |
| 10 | CODE 7 +0x9A0 | -28538 | 10010 G_Sta2 |  |  |  | 14 | 3 |  |
| 11 | CODE 7 +0x9A6 | -28576 | 9990 G_Sta1 |  |  |  | 14 | 3 |  |
| 12 | CODE 7 +0x195C | -28766 | 10200 G_Pole |  |  |  | 14 | 5 |  |
| 13 | CODE 7 +0xA00 | -25254 | 2500 lamppost (≤4096), nothing | 12288 |  | 60/0/200 | 681 | 143 |  |
| 14 | CODE 7 +0xA74 | -25254 | 2500 lamppost (≤4096), nothing | 4096 |  | -60/0/200 | 487 | 142 |  |
| 15 | CODE 7 +0x9C4 | -25254 | 2500 lamppost (≤4096), nothing | 8192 |  | 0/60/200 | 219 | 73 |  |
| 16 | CODE 7 +0xA3E | -25254 | 2500 lamppost (≤4096), nothing |  |  | 0/-60/200 | 159 | 71 |  |
| 21 | CODE 7 +0x1570 | -27854 | 14100 booth | 8192 |  |  | 3 | 0 |  |
| 27 | CODE 7 +0x17B6 | -29032 | 11900 Lmbrd3 |  |  |  | 1 | 0 |  |
| 28 | CODE 7 +0x1554 | -29070 | 11850 Lmbrd2 |  |  |  | 3 | 0 |  |
| 29 | CODE 7 +0x154E | -29108 | 11800 Lmbrd1 |  |  |  | 2 | 0 |  |
| 30 | CODE 7 +0x17BC | -29032 | 11900 Lmbrd3 |  | 8192 |  | 1 | 0 |  |
| 31 | CODE 7 +0x17DA | -25406 | 13150 Hedge |  |  |  | 5 | 0 |  |
| 32 | CODE 7 +0x17E0 | -25482 | 13120 LombardBldg |  |  |  | 3 | 0 |  |
| 33 | CODE 7 +0x17E6 | -25444 | 13130 LombardBldg2 |  |  |  | 2 | 0 |  |
| 36 | CODE 7 +0x153C | -25368 | 14000 BTunnel1 |  |  |  | 3 | 0 |  |
| 39 | CODE 7 +0x1530 | -28804 | 10600 Tree |  |  |  | 1352 | 36 | angle +12 animated from A5-20454 |
| 40 | CODE 7 +0x952 | -27800 | -25386 building400x400x600 |  |  |  | 482 | 4 |  |
| 48 | CODE 7 +0x190E | -24102 | -25356 FinishFlag |  |  |  | 1 | 0 | tests A5-21844 against 0 |
| 50 | CODE 7 +0x1740 | -25558 | 13100 Bldg600 |  |  | 256/-256/0 | 154 | 4 |  |
| 51 | CODE 7 +0x1734 | -28158 | 8000 barri256 | 4096 |  |  | 49 | 8 |  |
| 52 | CODE 7 +0x172E | -28158 | 8000 barri256 |  |  |  | 2 | 0 |  |
| 55 | CODE 7 +0x157C | -24140 | -25366 sign | 4096 |  |  | 3 | 2 |  |
| 56 | CODE 7 +0xFA4 | -29184 | 12300 QuadSplit | 12287 | 8192 |  | 1 | 0 |  |
| 59 | CODE 7 +0x1594 | -24254 | -25346 Wall896 | 4096 |  |  | 8 | 8 |  |
| 60 | CODE 7 +0x15B4 | -24216 | -25336 SpecialWall1 | 4096 |  |  | 3 | 3 |  |
| 61 | CODE 7 +0xFB6 | -29184 | 12300 QuadSplit | 12288 |  |  | 1 | 1 |  |
| 63 | CODE 7 +0xF74 | -29184 | 12300 QuadSplit |  | 8192 |  | 5 | 4 |  |
| 64 | CODE 7 +0x18E4 | -25786 | 600 Palace |  |  |  | 1 | 0 |  |
| 65 | CODE 7 +0xAFA | -25710 | 13001 Bldg1200 |  |  | 256/-256/0 | 416 | 53 | tests A5-22840 against 3 |
| 66 | CODE 7 +0x1902 | -25520 | 13110 Bldg600s | 12287 |  |  | 18 | 0 |  |
| 67 | CODE 7 +0xAB2 | -25634 | 13011 Bldg1200s | 12287 |  |  | 0 | 0 | tests A5-22840 against 3 |
| 75 | CODE 7 +0xACC | -25634 | 13011 Bldg1200s |  |  |  | 31 | 0 | tests A5-22840 against 3 |
| 76 | CODE 7 +0x17EC | -25558 | 13100 Bldg600 |  |  |  | 156 | 198 |  |
| 77 | CODE 7 +0xAE0 | -25634 | 13011 Bldg1200s | 8192 |  |  | 33 | 0 | tests A5-22840 against 3 |
| 80 | CODE 7 +0x18F6 | -25520 | 13110 Bldg600s | 4096 |  |  | 18 | 0 |  |
| 86 | CODE 7 +0x18D8 | -25748 | 8700 JapanTwn | 8192 |  |  | 1 | 0 |  |
| 87 | CODE 7 +0x17F2 | -26576 | 800 Chinatown | 4096 |  |  | 1 | 0 |  |
| 88 | CODE 7 +0x1828 | -28196 | 7900 Coithill |  |  |  | 1 | 0 |  |
| 90 | CODE 7 +0x181C | -26348 | 1500 Pier | 6075 |  |  | 8 | 0 |  |
| 91 | CODE 7 +0x182E | -28006 | 8500 pier392 | 6144 |  |  | 1 | 0 |  |
| 92 | CODE 7 +0x183A | -26500 | 1000 FerrBldg |  |  |  | 1 | 0 |  |
| 94 | CODE 7 +0x193A | -29928 | nothing |  |  |  | 1 | 0 | tests A5-21844 against 2 |
| 95 | CODE 7 +0x1846 | -26272 | 1700 Zoo | 12287 |  |  | 2 | 0 |  |
| 96 | CODE 7 +0x1876 | -26272 | 1700 Zoo | 8192 |  |  | 2 | 0 |  |
| 97 | CODE 7 +0x1852 | -29928 | nothing |  |  |  | 1 | 0 |  |
| 98 | CODE 7 +0x1840 | -26310 | 1600 Windmill |  |  |  | 2 | 0 |  |
| 99 | CODE 7 +0x188E | -28424 | 7300 Block3 |  |  |  | 11 | 2 |  |
| 100 | CODE 7 +0x1858 | -26462 | 1100 Gherdeli |  |  |  | 1 | 0 |  |
| 101 | CODE 7 +0x1882 | -28500 | 7100 Block1 |  |  |  | 32 | 0 |  |
| 102 | CODE 7 +0x186A | -26538 | 900 Cliffhouse | 4096 |  |  | 1 | 0 |  |
| 107 | CODE 7 +0x185E | -28044 | 8400 fishwhrf | 4096 |  |  | 1 | 0 |  |
| 108 | CODE 7 +0x1894 | -27930 | 10000 Hiatt |  |  |  | 1 | 1 |  |
| 109 | CODE 7 +0x18EA | -27968 | 8600 holidprk | 4096 |  |  | 1 | 0 |  |
| 110 | CODE 7 +0x1754 | -28348 | 7500 Godess | 4096 |  |  | 1 | 0 |  |
| 111 | CODE 7 +0x189A | -26386 | 1400 HolidInn |  |  |  | 1 | 0 |  |
| 112 | CODE 7 +0x18A0 | -25824 | 500 Doda |  |  |  | 2 | 0 |  |
| 113 | CODE 7 +0x18A6 | -28082 | 8200 fairmont | 12287 |  | 0/0/10 | 1 | 0 |  |
| 114 | CODE 7 +0x18BA | -26234 | 1800 StMar |  |  |  | 1 | 1 |  |
| 115 | CODE 7 +0x18C0 | -26196 | 1900 BofA |  |  |  | 1 | 0 |  |
| 116 | CODE 7 +0x18C6 | -28234 | 7800 StPeter | 12287 |  |  | 1 | 0 |  |
| 117 | CODE 7 +0x198 | -28310 | 7600 Blockall | 4096 |  |  | 114 | 0 |  |
| 118 | CODE 7 +0x186 | -28310 | 7600 Blockall |  |  |  | 116 | 8 |  |
| 119 | CODE 7 +0x1950 | -28690 | 9960 BHall1 |  |  |  | 1 | 0 |  |
| 120 | CODE 7 +0x1956 | -28652 | 9970 CityHall |  |  |  | 1 | 0 |  |
| 121 | CODE 7 +0x1962 | -28728 | 10500 CityPark |  |  |  | 1 | 0 |  |
| 122 | CODE 7 +0x1114 | -26424 | 8900 sphere |  |  |  | 1 | 0 |  |
| 123 | CODE 7 +0x111A | -26424 | 8900 sphere | 4096 |  |  | 1 | 0 |  |
| 124 | CODE 7 +0x1126 | -26424 | 8900 sphere | 8192 |  |  | 1 | 0 |  |
| 130 | CODE 7 +0xF62 | -29146 | 12000 Split | 4096 |  |  | 0 | 3 |  |
| 131 | CODE 7 +0xF92 | -29146 | 12000 Split | 4096 | 8192 |  | 0 | 3 |  |
| 132 | CODE 7 +0xF6E | -29184 | 12300 QuadSplit |  |  |  | 2 | 0 |  |
| 133 | CODE 7 +0xF80 | -29146 | 12000 Split |  |  |  | 0 | 2 |  |
| 134 | CODE 7 +0xF86 | -29146 | 12000 Split |  | 8192 |  | 0 | 2 |  |
| 135 | CODE 7 +0x9AC | -28538 | 10010 G_Sta2 | 8192 |  |  | 0 | 2 |  |
| 136 | CODE 7 +0x9B8 | -28576 | 9990 G_Sta1 | 8192 |  |  | 0 | 2 |  |
| 137 | CODE 7 +0x114A | -24330 | 12020 OPseg3 | 12288 |  |  | 0 | 0 |  |
| 138 | CODE 7 +0x1156 | -24368 | 12010 OPseg2 | 4096 |  |  | 0 | 0 |  |
| 139 | CODE 7 +0x1162 | -24330 | 12020 OPseg3 | 4096 |  |  | 0 | 0 |  |
| 140 | CODE 7 +0x14E6 | -25052 | -25476 s55 | 4096 |  | 0/0/60 | 0 | 1 |  |
| 141 | CODE 7 +0x14FA | -25052 | -25476 s55 | 12288 |  | 0/0/60 | 0 | 1 |  |
| 142 | CODE 7 +0x17FE | -29146 | 12000 Split | 8192 |  |  | 0 | 2 |  |
| 143 | CODE 7 +0x180A | -29146 | 12000 Split | 8192 | 8192 |  | 0 | 2 |  |
| 151 | CODE 7 +0x1888 | -28462 | 7200 Block2 |  |  |  | 11 | 0 |  |
| 162 | CODE 7 +0x1588 | -24140 | -25366 sign |  |  |  | 3 | 3 |  |
| 163 | CODE 7 +0x158E | -24254 | -25346 Wall896 |  |  |  | 2 | 2 |  |
| 164 | CODE 7 +0x15A0 | -24216 | -25336 SpecialWall1 |  |  |  | 1 | 1 |  |
| 165 | CODE 7 +0x1A4 | -24292 | -25376 fwstraig | 8192 |  |  | 4 | 0 |  |
| 168 | CODE 7 +0x150E | -25052 | -25476 s55 | 8192 |  | 0/0/60 | 0 | 5 |  |
| 169 | CODE 7 +0x1522 | -25052 | -25476 s55 |  |  | 0/0/60 | 0 | 5 |  |
| 170 | CODE 7 +0x116E | -25014 | -25535 SignBoard | 4096 |  | 0/200/96 | 0 | 5 |  |
| 171 | CODE 7 +0x11D4 | -24976 | -25534 GoldGate | 4096 |  | 0/0/96 | 0 | 2 |  |
| 172 | CODE 7 +0x11F6 | -24938 | -25533 Marina | 4096 |  | 0/0/96 | 0 | 2 |  |
| 174 | CODE 7 +0x1452 | -24824 | -25531 RightArrow | 4096 |  | 0/0/96 | 0 | 2 |  |
| 176 | CODE 7 +0x121E | -24900 | -25529 Lombard | 8192 |  | 0/0/96 | 0 | 1 |  |
| 180 | CODE 7 +0x127C | -24710 | -25527 SunsetBlvd | 8192 |  | 0/0/96 | 0 | 1 |  |
| 182 | CODE 7 +0x1430 | -24862 | -25532 LeftArrow | 8192 |  | 0/0/96 | 0 | 5 |  |
| 184 | CODE 7 +0x1188 | -25014 | -25535 SignBoard | 12288 |  | 0/-200/96 | 0 | 5 |  |
| 185 | CODE 7 +0x1254 | -24748 | -25528 GreatHighway | 12288 |  | 0/0/96 | 0 | 1 |  |
| 186 | CODE 7 +0x1268 | -24710 | -25527 SunsetBlvd | 12288 |  | 0/0/96 | 0 | 1 |  |
| 187 | CODE 7 +0x14B0 | -24786 | -25530 StraightArrow | 12288 |  | 0/0/96 | 0 | 3 |  |
| 188 | CODE 7 +0x1466 | -24824 | -25531 RightArrow | 12288 |  | 0/0/96 | 0 | 5 |  |
| 189 | CODE 7 +0x1240 | -24748 | -25528 GreatHighway | 4096 |  | 0/0/96 | 0 | 1 |  |
| 190 | CODE 7 +0x1290 | -24672 | -25526 Hwy1 | 4096 |  | 0/0/96 | 0 | 1 |  |
| 191 | CODE 7 +0x11BE | -25014 | -25535 SignBoard |  |  | -200/0/96 | 0 | 4 |  |
| 192 | CODE 7 +0x12B8 | -24672 | -25526 Hwy1 |  |  | 0/0/96 | 0 | 1 |  |
| 193 | CODE 7 +0x1408 | -24862 | -25532 LeftArrow | 4096 |  | 0/0/96 | 0 | 5 |  |
| 194 | CODE 7 +0x149C | -24786 | -25530 StraightArrow | 4096 |  | 0/0/96 | 0 | 3 |  |
| 195 | CODE 7 +0x14D8 | -24786 | -25530 StraightArrow |  |  | 0/0/96 | 0 | 4 |  |
| 196 | CODE 7 +0x1444 | -24862 | -25532 LeftArrow |  |  | 0/0/96 | 0 | 2 |  |
| 197 | CODE 7 +0x11A2 | -25014 | -25535 SignBoard | 8192 |  | 200/0/96 | 0 | 7 |  |
| 198 | CODE 7 +0x12A4 | -24672 | -25526 Hwy1 | 8192 |  | 0/0/96 | 0 | 2 |  |
| 199 | CODE 7 +0x120A | -24938 | -25533 Marina | 8192 |  | 0/0/96 | 0 | 2 |  |
| 200 | CODE 7 +0x14C4 | -24786 | -25530 StraightArrow | 8192 |  | 0/0/96 | 0 | 4 |  |
| 201 | CODE 7 +0x147A | -24824 | -25531 RightArrow | 8192 |  | 0/0/96 | 0 | 5 |  |
| 202 | CODE 7 +0x1232 | -24900 | -25529 Lombard |  |  | 0/0/96 | 0 | 1 |  |
| 203 | CODE 7 +0x11E8 | -24976 | -25534 GoldGate |  |  | 0/0/96 | 0 | 2 |  |
| 207 | CODE 7 +0x12EE | -24634 | -25525 Hwy480 |  |  | 0/0/96 | 0 | 1 |  |
| 209 | CODE 7 +0x12FC | -24596 | -25524 BayBridge | 12288 |  | 0/0/96 | 0 | 2 |  |
| 210 | CODE 7 +0x1382 | -24482 | -25521 Clay | 4096 |  | 0/0/96 | 0 | 1 |  |
| 211 | CODE 7 +0x135A | -24520 | -25522 Broadway | 4096 |  | 0/0/96 | 0 | 1 |  |
| 212 | CODE 7 +0x1396 | -24482 | -25521 Clay | 12288 |  | 0/0/96 | 0 | 1 |  |
| 213 | CODE 7 +0x12C6 | -24634 | -25525 Hwy480 | 12288 |  | 0/0/96 | 0 | 1 |  |
| 214 | CODE 7 +0x12DA | -24634 | -25525 Hwy480 | 8192 |  | 0/0/96 | 0 | 2 |  |
| 215 | CODE 7 +0x136E | -24520 | -25522 Broadway | 8192 |  | 0/0/96 | 0 | 1 |  |
| 216 | CODE 7 +0x13E0 | -24406 | -25519 Oak | 4096 |  | 0/0/96 | 0 | 1 |  |
| 217 | CODE 7 +0x13AA | -24444 | -25520 Gough | 4096 |  | 0/0/96 | 0 | 1 |  |
| 218 | CODE 7 +0x13F4 | -24406 | -25519 Oak | 12288 |  | 0/0/96 | 0 | 1 |  |
| 219 | CODE 7 +0x1324 | -24558 | -25523 Hwy280 | 12288 |  | 0/0/96 | 0 | 3 |  |
| 220 | CODE 7 +0x1338 | -24558 | -25523 Hwy280 | 8192 |  | 0/0/96 | 0 | 1 |  |
| 222 | CODE 7 +0x1310 | -24596 | -25524 BayBridge | 8192 |  | 0/0/96 | 0 | 2 |  |
| 223 | CODE 7 +0x13BE | -24444 | -25520 Gough | 8192 |  | 0/0/96 | 0 | 2 |  |
| 224 | CODE 7 +0x134C | -24558 | -25523 Hwy280 |  |  | 0/0/96 | 0 | 2 |  |
| 225 | CODE 7 +0x13D2 | -24444 | -25520 Gough |  |  | 0/0/96 | 0 | 1 |  |
| 226 | CODE 7 +0xE90 | -28994 | 11300 BigCurve1 |  |  |  | 0 | 3 |  |
| 227 | CODE 7 +0xE96 | -28956 | 11400 BigCurve2 |  |  |  | 0 | 3 |  |
| 228 | CODE 7 +0x9DE | -25254 | 2500 lamppost (≤4096), nothing | 10240 |  | 42/42/200 | 0 | 14 |  |
| 229 | CODE 7 +0xA52 | -25254 | 2500 lamppost (≤4096), nothing | 2048 |  | -42/-42/200 | 1 | 14 |  |
| 230 | CODE 7 +0xE9C | -28918 | 11500 BigCurve3 |  |  |  | 0 | 3 |  |
| 231 | CODE 7 +0xEA2 | -28880 | 11600 BigCurve4 |  |  |  | 0 | 3 |  |
| 232 | CODE 7 +0xEA8 | -28842 | 11700 BigCurve5 |  |  |  | 0 | 3 |  |
| 233 | CODE 7 +0xEAE | -28994 | 11300 BigCurve1 | 4096 |  |  | 0 | 4 |  |
| 234 | CODE 7 +0xEBA | -28956 | 11400 BigCurve2 | 4096 |  |  | 0 | 4 |  |
| 235 | CODE 7 +0xEC6 | -28918 | 11500 BigCurve3 | 4096 |  |  | 0 | 4 |  |
| 236 | CODE 7 +0xA90 | -25254 | 2500 lamppost (≤4096), nothing | 6144 |  | -42/42/200 | 2 | 16 |  |
| 237 | CODE 7 +0xA1C | -25254 | 2500 lamppost (≤4096), nothing | 14336 |  | 42/-42/200 | 1 | 16 |  |
| 238 | CODE 7 +0xED2 | -28880 | 11600 BigCurve4 | 4096 |  |  | 0 | 4 |  |
| 239 | CODE 7 +0xEDE | -28842 | 11700 BigCurve5 | 4096 |  |  | 0 | 4 |  |
| 240 | CODE 7 +0xEEA | -28994 | 11300 BigCurve1 | 8192 |  |  | 1 | 4 |  |
| 241 | CODE 7 +0xEF6 | -28956 | 11400 BigCurve2 | 8192 |  |  | 1 | 4 |  |
| 242 | CODE 7 +0xF02 | -28918 | 11500 BigCurve3 | 8192 |  |  | 0 | 4 |  |
| 243 | CODE 7 +0xF0E | -28880 | 11600 BigCurve4 | 8192 |  |  | 0 | 4 |  |
| 244 | CODE 7 +0xF1A | -28842 | 11700 BigCurve5 | 8192 |  |  | 0 | 4 |  |
| 245 | CODE 7 +0xF26 | -28994 | 11300 BigCurve1 | 12288 |  |  | 1 | 4 |  |
| 246 | CODE 7 +0xF32 | -28956 | 11400 BigCurve2 | 12288 |  |  | 1 | 4 |  |
| 247 | CODE 7 +0xF3E | -28918 | 11500 BigCurve3 | 12288 |  |  | 1 | 4 |  |
| 248 | CODE 7 +0xF4A | -28880 | 11600 BigCurve4 | 12288 |  |  | 0 | 4 |  |
| 251 | CODE 7 +0x1548 | -25292 | 14075 BTunnel3 |  |  |  | 6 | 0 |  |
| 252 | CODE 7 +0xF56 | -28842 | 11700 BigCurve5 | 12288 |  |  | 0 | 4 |  |
| 253 | CODE 7 +0x1542 | -25330 | 14050 BTunnel2 |  |  |  | 1 | 0 |  |
| 254 | CODE 7 +0x94C | -27800 | -25386 building400x400x600 |  |  |  | 958 | 8 |  |
| 255 | CODE 7 +0x946 | -27800 | -25386 building400x400x600 |  |  |  | 482 | 4 |  |
| 260 | CODE 7 +0x1924 | -29928 | nothing |  |  |  | 1 | 0 | tests A5-21844 against 1 |
| 263 | CODE 7 +0x1132 | -24330 | 12020 OPseg3 | 8192 |  |  | 0 | 7 |  |
| 264 | CODE 7 +0x113E | -24368 | 12010 OPseg2 |  |  |  | 0 | 7 |  |
| 265 | CODE 7 +0x1144 | -24330 | 12020 OPseg3 |  |  |  | 0 | 7 |  |
| 266 | CODE 7 +0x148E | -24824 | -25531 RightArrow |  |  | 0/0/96 | 0 | 2 |  |
| 267 | CODE 7 +0x141C | -24862 | -25532 LeftArrow | 12288 |  | 0/0/96 | 0 | 2 |  |
| 269 | CODE 7 +0x18C | -28272 | 7650 Blockall | 4096 |  |  | 2 | 0 |  |

## Ground types (first list)

Each call draws ground shape *n* (table at A5−2344) in colour *c* at the given offset inside the block; `line` marks the line-drawing variant (jump-table +834). Variants depend on the entry's last word (d2).

| Type | Handler | d2 = 0 | d2 ≠ 0 | MAPS 1000 | MAPS 1100 |
|---:|---|---|---|---:|---:|
| 0 | CODE 7 +0x1108 | nothing | same | 402 | 19 |
| 1 | CODE 7 +0xBBA | shape 4 colour 11 @(0,0) | same | 1129 | 74 |
| 2 | CODE 7 +0x1088 | shape 10 colour 14 @(0,0) | shape 17 colour 14 @(0,0) | 25 | 4 |
| 3 | CODE 7 +0x10B0 | shape 11 colour 14 @(0,1792) | shape 13 colour 14 @(0,1792) | 30 | 2 |
| 4 | CODE 7 +0xD9A | nothing | same | 1248 | 69 |
| 6 | CODE 7 +0xFC2 | shape 10 colour 14 @(0,0) | shape 17 colour 14 @(0,0) | 1098 | 61 |
| 7 | CODE 7 +0xFF6 | shape 11 colour 14 @(0,1792) | shape 13 colour 14 @(0,1792) | 1148 | 70 |
| 8 | CODE 7 +0x958 | shape 156 colour 14 @(0,0) | same | 14 | 1 |
| 17 | CODE 7 +0x918 | shape 20 colour 14 @(0,0); shape 20 colour 14 @(0,8192); shape 65 colour 28 @(0,0) line; shape 65 colour 28 @(0,8192) line; shape 64 colour 3 @(0,0) line; shape 63 colour 3 @(0,0) line; shape 62 colour 3 @(0,0) line; shape 61 colour 3 @(0,0) line; shape 60 colour 3 @(0,0) line; shape 59 colour 3 @(0,0) line; shape 58 colour 3 @(0,0) line; shape 57 colour 3 @(0,0) line; shape 56 colour 3 @(0,0) line; shape 55 colour 3 @(0,0) line; shape 54 colour 3 @(0,0) line; shape 53 colour 3 @(0,0) line; shape 52 colour 3 @(0,0) line; shape 51 colour 3 @(0,0) line; shape 50 colour 3 @(0,0) line; shape 49 colour 3 @(0,0) line; shape 48 colour 3 @(0,0) line; shape 47 colour 3 @(0,0) line; shape 46 colour 3 @(0,0) line; shape 45 colour 3 @(0,0) line; shape 44 colour 3 @(0,0) line; shape 43 colour 3 @(0,0) line; shape 42 colour 3 @(0,0) line; shape 41 colour 3 @(0,0) line; shape 40 colour 3 @(0,0) line; shape 39 colour 3 @(0,0) line; shape 38 colour 3 @(0,0) line; shape 37 colour 3 @(0,0) line; shape 31 colour 3 @(0,0) line; shape 30 colour 3 @(0,0) line; shape 29 colour 3 @(0,0) line; shape 27 colour 3 @(0,0) line; shape 26 colour 3 @(0,0) line; shape 25 colour 3 @(0,0) line; shape 24 colour 3 @(0,0) line; shape 23 colour 3 @(0,0) line; shape 32 colour 3 @(0,0); shape 33 colour 3 @(0,0); shape 34 colour 3 @(0,0); shape 35 colour 3 @(0,0); shape 36 colour 3 @(0,0); shape 67 colour 3 @(0,0); shape 21 colour 3 @(0,0); shape 21 colour 3 @(0,8192); shape 22 colour 3 @(0,0); shape 22 colour 3 @(0,8192) | same | 8 | 0 | calls CODE 7 +0x718
| 18 | CODE 7 +0x92E | shape 20 colour 14 @(0,16384); shape 20 colour 14 @(0,24576); shape 65 colour 28 @(0,16384) line; shape 65 colour 28 @(0,24576) line; shape 64 colour 3 @(0,16384) line; shape 63 colour 3 @(0,16384) line; shape 62 colour 3 @(0,16384) line; shape 61 colour 3 @(0,16384) line; shape 60 colour 3 @(0,16384) line; shape 59 colour 3 @(0,16384) line; shape 58 colour 3 @(0,16384) line; shape 57 colour 3 @(0,16384) line; shape 56 colour 3 @(0,16384) line; shape 55 colour 3 @(0,16384) line; shape 54 colour 3 @(0,16384) line; shape 53 colour 3 @(0,16384) line; shape 52 colour 3 @(0,16384) line; shape 51 colour 3 @(0,16384) line; shape 50 colour 3 @(0,16384) line; shape 49 colour 3 @(0,16384) line; shape 48 colour 3 @(0,16384) line; shape 47 colour 3 @(0,16384) line; shape 46 colour 3 @(0,16384) line; shape 45 colour 3 @(0,16384) line; shape 44 colour 3 @(0,16384) line; shape 43 colour 3 @(0,16384) line; shape 42 colour 3 @(0,16384) line; shape 41 colour 3 @(0,16384) line; shape 40 colour 3 @(0,16384) line; shape 39 colour 3 @(0,16384) line; shape 38 colour 3 @(0,16384) line; shape 37 colour 3 @(0,16384) line; shape 31 colour 3 @(0,16384) line; shape 30 colour 3 @(0,16384) line; shape 29 colour 3 @(0,16384) line; shape 27 colour 3 @(0,16384) line; shape 26 colour 3 @(0,16384) line; shape 25 colour 3 @(0,16384) line; shape 24 colour 3 @(0,16384) line; shape 23 colour 3 @(0,16384) line; shape 32 colour 3 @(0,16384); shape 33 colour 3 @(0,16384); shape 34 colour 3 @(0,16384); shape 35 colour 3 @(0,16384); shape 36 colour 3 @(0,16384); shape 67 colour 3 @(0,16384); shape 21 colour 3 @(0,16384); shape 21 colour 3 @(0,24576); shape 22 colour 3 @(0,16384); shape 22 colour 3 @(0,24576) | same | 8 | 0 | calls CODE 7 +0x718
| 19 | CODE 7 +0x10F2 | shape 28 colour 14 @(0,0) | same | 18 | 0 |
| 20 | CODE 7 +0x167E | nothing | same | 0 | 0 |
| 22 | CODE 7 +0x110E | nothing | same | 0 | 0 |
| 23 | CODE 7 +0x14 | shape 169 colour 0 @(0,0) | same | 1 | 0 |
| 25 | CODE 7 +0xD84 | shape 15 colour 11 @(0,0) | same | 1 | 0 |
| 26 | CODE 7 +0x17C8 | shape 165 colour 21 @(0,0) | same | 1 | 0 |
| 35 | CODE 7 +0x105A | shape 15 colour 14 @(0,1792) | same | 44 | 0 |
| 37 | CODE 7 +0x6EE | shape 10 colour 14 @(0,0); shape 179 colour 23 @(0,0) | same | 57 | 2 |
| 41 | CODE 7 +0x502 | shape 68 colour 14 @(0,0); shape 68 colour 14 @(8192,0); shape 111 colour 12 @(0,0); shape 112 colour 12 @(0,0); shape 113 colour 12 @(0,0); shape 114 colour 12 @(0,0); shape 115 colour 12 @(0,0); shape 116 colour 12 @(0,0); shape 117 colour 12 @(0,0); shape 118 colour 12 @(0,0); shape 119 colour 12 @(0,0); shape 135 colour 15 @(0,0) line; shape 134 colour 15 @(0,0) line; shape 133 colour 15 @(0,0) line; shape 132 colour 15 @(0,0) line; shape 131 colour 15 @(0,0) line; shape 130 colour 15 @(0,0) line; shape 129 colour 15 @(0,0) line; shape 128 colour 15 @(0,0) line; shape 127 colour 15 @(0,0) line; shape 126 colour 15 @(0,0) line; shape 125 colour 15 @(0,0) line; shape 124 colour 15 @(0,0) line; shape 123 colour 15 @(0,0) line; shape 122 colour 15 @(0,0) line; shape 121 colour 15 @(0,0) line; shape 120 colour 15 @(0,0) line; shape 111 colour 12 @(4096,0); shape 112 colour 12 @(4096,0); shape 113 colour 12 @(4096,0); shape 114 colour 12 @(4096,0); shape 115 colour 12 @(4096,0); shape 116 colour 12 @(4096,0); shape 117 colour 12 @(4096,0); shape 118 colour 12 @(4096,0); shape 119 colour 12 @(4096,0); shape 135 colour 15 @(4096,0) line; shape 134 colour 15 @(4096,0) line; shape 133 colour 15 @(4096,0) line; shape 132 colour 15 @(4096,0) line; shape 131 colour 15 @(4096,0) line; shape 130 colour 15 @(4096,0) line; shape 129 colour 15 @(4096,0) line; shape 128 colour 15 @(4096,0) line; shape 127 colour 15 @(4096,0) line; shape 126 colour 15 @(4096,0) line; shape 125 colour 15 @(4096,0) line; shape 124 colour 15 @(4096,0) line; shape 123 colour 15 @(4096,0) line; shape 122 colour 15 @(4096,0) line; shape 121 colour 15 @(4096,0) line; shape 120 colour 15 @(4096,0) line; shape 111 colour 12 @(8192,0); shape 112 colour 12 @(8192,0); shape 113 colour 12 @(8192,0); shape 114 colour 12 @(8192,0); shape 115 colour 12 @(8192,0); shape 116 colour 12 @(8192,0); shape 117 colour 12 @(8192,0); shape 118 colour 12 @(8192,0); shape 119 colour 12 @(8192,0); shape 135 colour 15 @(8192,0) line; shape 134 colour 15 @(8192,0) line; shape 133 colour 15 @(8192,0) line; shape 132 colour 15 @(8192,0) line; shape 131 colour 15 @(8192,0) line; shape 130 colour 15 @(8192,0) line; shape 129 colour 15 @(8192,0) line; shape 128 colour 15 @(8192,0) line; shape 127 colour 15 @(8192,0) line; shape 126 colour 15 @(8192,0) line; shape 125 colour 15 @(8192,0) line; shape 124 colour 15 @(8192,0) line; shape 123 colour 15 @(8192,0) line; shape 122 colour 15 @(8192,0) line; shape 121 colour 15 @(8192,0) line; shape 120 colour 15 @(8192,0) line; shape 111 colour 12 @(12288,0); shape 112 colour 12 @(12288,0); shape 113 colour 12 @(12288,0); shape 114 colour 12 @(12288,0); shape 115 colour 12 @(12288,0); shape 116 colour 12 @(12288,0); shape 117 colour 12 @(12288,0); shape 118 colour 12 @(12288,0); shape 119 colour 12 @(12288,0); shape 135 colour 15 @(12288,0) line; shape 134 colour 15 @(12288,0) line; shape 133 colour 15 @(12288,0) line; shape 132 colour 15 @(12288,0) line; shape 131 colour 15 @(12288,0) line; shape 130 colour 15 @(12288,0) line; shape 129 colour 15 @(12288,0) line; shape 128 colour 15 @(12288,0) line; shape 127 colour 15 @(12288,0) line; shape 126 colour 15 @(12288,0) line; shape 125 colour 15 @(12288,0) line; shape 124 colour 15 @(12288,0) line; shape 123 colour 15 @(12288,0) line; shape 122 colour 15 @(12288,0) line; shape 121 colour 15 @(12288,0) line; shape 120 colour 15 @(12288,0) line; shape 71 colour 11 @(0,0); shape 71 colour 11 @(8192,0); shape 72 colour 11 @(0,0); shape 72 colour 11 @(8192,0) | same | 8 | 0 | tests A5-14958 against 0
| 42 | CODE 7 +0x15CE | shape 109 colour 2 @(0,0); shape 180 colour 2 @(0,0); shape 181 colour 2 @(0,0); shape 108 colour 14 @(0,0); shape 106 colour 7 @(0,0); shape 107 colour 7 @(0,0) | same | 4 | 0 | tests A5-11918 against 3
| 43 | CODE 7 +0x3F0 | shape 70 colour 14 @(0,0) | same | 33 | 0 |
| 44 | CODE 7 +0x1658 | shape 110 colour 0 @(0,0) line; shape 110 colour 0 @(0,64) line; shape 110 colour 0 @(0,128) line; shape 110 colour 0 @(0,192) line; shape 110 colour 0 @(0,256) line | same | 4 | 0 |
| 45 | CODE 7 +0x155A | shape 4 colour 8 @(0,0) | same | 323 | 9 |
| 46 | CODE 7 +0x406 | shape 68 colour 14 @(0,0); shape 68 colour 14 @(8192,0); shape 71 colour 11 @(0,0); shape 71 colour 11 @(8192,0); shape 72 colour 11 @(0,0); shape 72 colour 11 @(8192,0); shape 105 colour 0 @(0,0) line; shape 104 colour 0 @(0,0) line; shape 103 colour 0 @(0,0) line; shape 102 colour 0 @(0,0) line; shape 101 colour 0 @(0,0) line; shape 100 colour 0 @(0,0) line; shape 99 colour 0 @(0,0) line; shape 98 colour 0 @(0,0) line; shape 97 colour 0 @(0,0) line; shape 96 colour 0 @(0,0) line; shape 95 colour 0 @(0,0) line; shape 94 colour 0 @(0,0) line; shape 93 colour 0 @(0,0) line; shape 92 colour 0 @(0,0) line; shape 91 colour 0 @(0,0) line; shape 90 colour 0 @(0,0) line; shape 89 colour 0 @(0,0) line; shape 88 colour 0 @(0,0) line; shape 87 colour 0 @(0,0) line; shape 86 colour 0 @(0,0) line; shape 85 colour 0 @(0,0) line; shape 84 colour 0 @(0,0) line; shape 83 colour 0 @(0,0) line; shape 82 colour 0 @(0,0) line; shape 81 colour 0 @(0,0) line; shape 80 colour 0 @(0,0) line; shape 79 colour 0 @(0,0) line; shape 78 colour 0 @(0,0) line; shape 77 colour 0 @(0,0) line; shape 76 colour 0 @(0,0) line; shape 75 colour 0 @(0,0) line; shape 74 colour 0 @(0,0) line; shape 73 colour 0 @(0,0) line | same | 8 | 0 | tests A5-14958 against 0
| 47 | CODE 7 +0x28 | shape 170 colour 0 @(0,0) | same | 1 | 0 |
| 49 | CODE 7 +0xD32 | shape 10 colour 11 @(0,0) | shape 17 colour 11 @(0,0) | 19 | 5 |
| 54 | CODE 7 +0xE48 | shape 158 colour 1 @(0,0) | same | 10 | 159 |
| 68 | CODE 1 +0x3B96 | shape 18 colour 14 @(0,1792) | same | 10 | 0 |
| 69 | CODE 7 +0xC10 | shape 3 colour 11 @(0,0) | same | 31 | 0 |
| 71 | CODE 7 +0xC26 | shape 5 colour 11 @(0,0) | same | 37 | 0 |
| 72 | CODE 7 +0xBFA | shape 2 colour 11 @(0,0) | same | 10 | 0 |
| 73 | CODE 7 +0xBE4 | shape 1 colour 11 @(0,0) | same | 21 | 0 |
| 74 | CODE 7 +0xBD0 | shape 0 colour 11 @(0,0) | same | 9 | 0 |
| 78 | CODE 7 +0xC52 | shape 7 colour 11 @(0,0) | same | 18 | 0 |
| 79 | CODE 7 +0xC3C | shape 6 colour 11 @(0,0) | same | 9 | 0 |
| 81 | CODE 7 +0xC68 | shape 8 colour 11 @(0,0) | same | 9 | 0 |
| 82 | CODE 7 +0x1684 | shape 146 colour 14 @(0,0); shape 149 colour 14 @(0,0) | same | 19 | 1 |
| 83 | CODE 7 +0x1704 | shape 151 colour 14 @(0,0); shape 152 colour 14 @(0,0) | same | 13 | 0 |
| 84 | CODE 7 +0x16DA | shape 148 colour 14 @(0,0); shape 150 colour 14 @(0,0) | same | 13 | 0 |
| 89 | CODE 7 +0x1760 | shape 19 colour 11 @(0,0); shape 155 colour 14 @(0,0) | same | 9 | 0 |
| 93 | CODE 7 +0x0 | shape 168 colour 0 @(0,0) | same | 2 | 0 |
| 126 | CODE 7 +0xE6C | shape 160 colour 1 @(0,0) | same | 75 | 142 |
| 127 | CODE 7 +0xD9C | shape 159 colour 14 @(0,0); shape 163 colour 14 @(0,512); shape 159 colour 14 @(0,1792); shape 162 colour 28 @(0,0) line | same | 2 | 81 |
| 128 | CODE 7 +0xE7E | shape 164 colour 1 @(0,0) | same | 8 | 24 |
| 129 | CODE 7 +0xE5A | shape 157 colour 1 @(0,0) | same | 2 | 14 |
| 145 | CODE 7 +0xB38 | shape 0 colour 2 @(0,0) | same | 2 | 0 |
| 146 | CODE 7 +0xC7E | shape 10 colour 2 @(0,0) | shape 17 colour 2 @(0,0) | 20 | 0 |
| 147 | CODE 7 +0xCBC | shape 14 colour 2 @(0,1792) | same | 16 | 0 |
| 148 | CODE 7 +0xD02 | shape 177 colour 2 @(0,0) | same | 15 | 0 |
| 149 | CODE 7 +0xB62 | shape 3 colour 2 @(0,0) | same | 14 | 0 |
| 150 | CODE 7 +0x178A | shape 177 colour 14 @(0,0) | same | 6 | 1 |
| 152 | CODE 7 +0xB4C | shape 2 colour 2 @(0,0) | same | 1 | 0 |
| 153 | CODE 7 +0xCA6 | shape 12 colour 2 @(0,0) | same | 1 | 0 |
| 154 | CODE 7 +0xCD4 | shape 15 colour 2 @(0,1792) | same | 4 | 0 |
| 155 | CODE 7 +0xD18 | shape 18 colour 2 @(0,1792) | same | 1 | 0 |
| 156 | CODE 7 +0xB78 | shape 5 colour 2 @(0,0) | same | 3 | 0 |
| 157 | CODE 7 +0xB8E | shape 6 colour 2 @(0,0) | same | 1 | 0 |
| 158 | CODE 7 +0xBA4 | shape 8 colour 2 @(0,0) | same | 1 | 0 |
| 159 | CODE 7 +0xCEC | shape 16 colour 2 @(0,0) | same | 1 | 0 |
| 160 | CODE 7 +0xB22 | shape 4 colour 2 @(0,0) | same | 5 | 0 |
| 161 | CODE 7 +0xDF2 | shape 166 colour 14 @(0,0); shape 167 colour 14 @(512,0); shape 166 colour 14 @(1792,0); shape 161 colour 28 @(0,0) line | same | 23 | 73 |
| 166 | CODE 7 +0x16AE | shape 153 colour 14 @(0,0); shape 154 colour 14 @(0,0) | same | 14 | 0 |
| 167 | CODE 7 +0x16D8 | nothing | same | 0 | 0 |
| 256 | CODE 7 +0xD5A | shape 11 colour 11 @(0,1792) | shape 13 colour 11 @(0,1792) | 0 | 0 |
| 257 | CODE 7 +0x1042 | shape 14 colour 14 @(0,1792) | same | 40 | 0 |
| 258 | CODE 7 +0x102C | shape 12 colour 14 @(0,0) | same | 31 | 0 |
| 259 | CODE 7 +0x1072 | shape 16 colour 14 @(0,0) | same | 27 | 0 |
| 261 | CODE 7 +0xD30 | nothing | same | 6 | 0 |
| 262 | CODE 7 +0x10DA | shape 15 colour 14 @(0,1792) | same | 1 | 0 |
| 268 | CODE 7 +0x17A0 | shape 176 colour 14 @(0,0) | same | 19 | 0 |
