# VETTE! cars as the game drives them

![chart](car_performance.png)

From the game's per-car tables in the application globals (CODE 6 +0x3982; `Tools/vette_physics.py`). Speed = rpm × ratio / 10; the accumulator gains *Drive* per second at full throttle and rpm = accumulator / gear. Times are from a standing start at full throttle; the player's manual gearboxes shift at the game's shift hint and skip the ZR-1's 6th gear, an overdrive that tops out below 5th. The player's automatic loses 2 from *Drive*.

| PERF | Car | Gearbox | Rev limit | Shift up / down | Drive | Ratios | Top speed | 0–60 | 0–100 |
|---:|---|---|---:|---|---:|---|---:|---:|---:|
| 100 | Stock Corvette | 4-speed automatic | 5500 rpm | 4000 / 1800 rpm | 8 | 8 15 24 28 | 151 mph | 11.5 s | 22.2 s |
| 200 | Callaway ZR-1 | 6-speed manual | 6500 rpm | 4500 / 1800 rpm | 16 | 9 13 18 24 28 24 | 179 mph | 5.8 s | 9.9 s |
| 300 | Callaway Twin Turbo | 6-speed manual | 6000 rpm | 5000 / 1900 rpm | 32 | 7 11 15 20 26 33 | 194 mph | 3.5 s | 6.0 s |
| 400 | Callaway Sledgehammer | 5-speed manual | 6000 rpm | 5000 / 2000 rpm | 24 | 9 14 18 30 43 | 253 mph | 3.4 s | 6.2 s |
| 500 | Porsche 928 | 5-speed automatic | 5500 rpm | 4000 / 1800 rpm | 8 | 8 13 17 23 30 | 162 mph | 12.2 s | 19.9 s |
| 600 | Ferrari Testarossa | 5-speed automatic | 5500 rpm | 4500 / 1800 rpm | 16 | 8 13 17 24 33 | 178 mph | 6.2 s | 9.9 s |
| 700 | Lamborghini Countach | 5-speed automatic | 6000 rpm | 5000 / 1900 rpm | 32 | 8 13 17 26 31 | 182 mph | 2.8 s | 4.7 s |
| 800 | Ferrari F40 | 5-speed automatic | 6000 rpm | 5000 / 2000 rpm | 24 | 8 13 17 29 34 | 200 mph | 3.7 s | 6.2 s |
