# VETTE! v1.01 — Copy Protection

VETTE! uses **manual-lookup protection only**. All 4,800 sectors on the three original floppies are standard Mac
GCR with valid checksums. There are no extra sectors, bad sectors or timing tricks, so the disks copy normally.

When the game starts, it asks one random question whose answer is printed in the manual. If you answer wrong twice,
the game does not refuse to run. Instead it quietly marks your car as **stolen**. About two minutes into every race
after that, the police catch you at once, and being stopped ends the race with *"Sorry! You have been caught
driving a stolen Vette!"*.

## Where the pieces are

| Piece | Location |
|---|---|
| Questions | `VETTE!.Data` resource `COPY` 1 "Protect" (1,991 bytes) |
| Answers | Application globals: an 11-byte-per-entry table at **A5 − 22130**, initialised from the `%A5Init` data in `CODE` 10 (file offset 7702 in B&W `VETTE!`, 7703 in `ColorVette!`) |
| Check routine | `CODE` 1 offset `0x23A` (jump-table slot A5+0x32), called once from `CODE` 2 "Initialize" at `0x1252` |
| Question dialog | `DLOG`/`DITL` 920: item 1 = OK, items 2–3 = the two question lines, item 4 = answer field |
| Penalty dialog | `DLOG`/`DITL` 159: "Sorry! You have been caught driving a stolen Vette!" (shown by `CODE` 1 `0xAEC`) |
| Penalty logic | `CODE` 1 `0x2104` (race setup) and `CODE` 6 "Traffic" `0x1680`, `0x171A`, `0x20D6` (police AI) |

Both builds (B&W and color) use identical questions, answers and logic.

## Encoding

**Questions (`COPY` 1)**

- The resource starts with a 2-byte header (`07 C5`), which the code skips.
- Then come records separated by `0xFF`. Each question uses two records, one per dialog line.
- Each record is a **Pascal string with every byte (including the length byte) stored minus 0x14**. To decode,
  add 0x14 (mod 256) to every byte. For example, `05 34 5B 63 …` → length 0x19 (25), "How …".
- The loader reads up to 48 question pairs, but only indices 0–31 are ever chosen.

**Answers (A5 − 22130)**

- There are 32 entries of 11 bytes each, in the same order as the questions.
- Each entry is a Pascal string, again stored with every byte minus 0x14 and zero-padded.
- Answers are stored in upper case.

## Check algorithm (`CODE` 1 `0x23A`)

```text
if alreadyChecked (A5-22708) != 0: return
COPY = GetResource('COPY', 1); HLock; p = *COPY + 2
build line1[] / line2[] pointer tables from 0xFF-separated records (max 48 pairs)
failedOnce (A5-22712) = 0
repeat:
    q = Random() until 0 <= q <= 31
  ask:
    dlg = GetNewDialog(920)
    SetIText(item 2, decode(line1[q]));  SetIText(item 3, decode(line2[q]))
    alreadyChecked = -1
    ModalDialog until item == 1 (OK)
    input = GetIText(item 4)
    answer = decode(answerTable[q])          # 11-byte stride
    match = len(input) == len(answer) and
            all(upcase(input[i]) == answer[i])   # upcase: subtract 0x20 if char >= 0x60
    if match:  failedOnce = 0; done
    elif not failedOnce: failedOnce = 1; DisposDialog; goto ask   # same question again
    else:      stolen (A5-22710) = -1; done      # no error shown!
```

Notes:

- Input is matched case-insensitively ("daytona" works), but otherwise exactly: no trimming, and decimals must be
  typed as printed ("46.7").
- A second try re-asks the **same** question. It does not pick a new one.
- A failed check gives no visible feedback at that point.

## The "stolen Vette" penalty

The `stolen` flag (A5 − 22710) is never cleared during the session. It changes behaviour in these places:

- **Race setup** (`CODE` 1 `0x2104`): the player car record field `+30` is set to 2.
- **Police AI** (`CODE` 6 `0x1680` and `0x20D6`): once `Ticks − raceStart ≥ 7200` (2 minutes at 60 Hz), the
  `'COP!'` test in the pursuit loop is skipped. Normally only the game's single police car (vehicle slot 2) runs the
  pursuit check. After that point every car in the active vehicle list runs it, with the distance forced to 100.
  That is inside the 200-unit catch radius, so the first check catches you and the game ends (`CODE 1 +0xEAC`):
  an instant bust rather than a chase. See `Vette! Engine Format.md`, "Police".
- **Traffic stop** (`CODE` 6 `0x171A`): when you are pulled over, the excuse dialog is skipped and the code jumps to
  the "stolen" handler. That handler shows DLOG 159, waits 480 ticks (8 s) and aborts the race.

## Questions and answers

The page numbers refer to the printed VETTE! manual.

| # | Question | Answer |
|---:|---|---|
| 0 | How many square blocks is Chinatown? (p. 30) | `16` |
| 1 | What year was the first Corvette exhibited? (p. 40) | `1953` |
| 2 | In 1956, where was the Corvette/Thunderbird challenge? (p. 41) | `DAYTONA` |
| 3 | Fuel injection was added in what model year? (p. 41) | `1957` |
| 4 | What model year was the Stingray Corvette introduced? (p. 42) | `1963` |
| 5 | What year was Golden Gate Park started? (p. 29) | `1887` |
| 6 | What year was the Presidio established? (p. 29) | `1776` |
| 7 | What year was Coit Tower built? (p. 30) | `1933` |
| 8 | What year was the Golden Gate International Expo? (p. 31) | `1939` |
| 9 | What year was the Moscone Center built? (p. 32) | `1981` |
| 10 | At what rpm will the stock Corvette reach 245 bhp? (p. 50) | `4300` |
| 11 | What is the curb weight (lbs) of the stock Corvette? (p. 50) | `3313` |
| 12 | In inches, what is the height of the ZR1? (p. 51) | `46.7` |
| 13 | What is the length of the Sledgehammer in inches? (p. 53) | `176.5` |
| 14 | In inches, how long is the wheelbase of the Twin Turbo? (p. 52) | `96.2` |
| 15 | What is the curb weight (lbs) of the Twin Turbo? (p. 52) | `3500` |
| 16 | What is the displacement of the Countach engine in ccs? (p. 55) | `5167` |
| 17 | What is the displacement of the Porsche engine in ccs? (p. 54) | `4957` |
| 18 | Number of feet it takes the Testarossa to stop from 80? (p. 56) | `242` |
| 19 | What is the total number of acres in the Presidio? (p. 29) | `1500` |
| 20 | What is the nickname of the south of Market area? (p. 31) | `SOMA` |
| 21 | What year did the fastback shape of the Corvette return? (p. 43) | `1978` |
| 22 | What year did the Corvette join the horsepower race? (p. 42) | `1964` |
| 23 | What is the standing 1/4 mi speed (mph) of the stock Vette? (p. 50) | `95` |
| 24 | What top speed (mph) was recorded at Bonneville in 1967? (p. 43) | `192` |
| 25 | What is the fuel capacity of the Countach in gallons? (p. 55) | `31.7` |
| 26 | What is the fuel capacity of the Porsche in gallons? (p. 54) | `22.7` |
| 27 | What is the standing 1/4 mi speed (mph) of the Twin Turbo? (p. 52) | `111` |
| 28 | What is the curb weight of the F40 in pounds? (p. 57) | `2650` |
| 29 | In inches, what is the length of the Porsche 928? (p. 54) | `178.1` |
| 30 | The length of the Testarossa wheelbase in inches? (p. 56) | `100.4` |
| 31 | In inches, what is the height of the Ferrari F40? (p. 57) | `44.5` |

## Reproducing

```bash
python3 -I Tools/vette_copy.py "Resources/VETTE!.Data/COPY_1" "Resources/VETTE! (B&W)/CODE_10"
```

The output (index, answer, question) is saved as `Resources/VETTE!.Data/COPY_1 (decoded).txt`.
