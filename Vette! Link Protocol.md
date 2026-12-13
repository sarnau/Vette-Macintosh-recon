# VETTE! two-player link protocol

How two Macs race each other in VETTE! v1.0.1. This was read from the colour build's code: `CODE 3` (link layer), the
call sites in `CODE 1` and `CODE 6`, and the AppleTalk helper `COMM 0`. No real link was captured; see [Testing](#testing).

✅ is read directly from the code. 🟡 is a consequence or reading I inferred. All multi-byte values are big-endian.
A5 addresses are the colour build's.

## Overview

The Communications submenu (MENU 130) offers five items. Each one sets a global to 256 when checked.

| Item | Global | Transport |
|---|---|---|
| Single Player | A5−21280 | none |
| Mac To Mac | A5−21278 | turns on the link items below and asks for a player name (DLOG 128) |
| Direct Connect | A5−21274 | serial cable, 9,600 baud |
| Modem Connect | A5−21272 | Hayes modem, 1,200–19,200 baud |
| AppleTalk Connect | A5−21270 | ATP transactions through `COMM 0` |

The design is simple. Each machine runs its own race and sends its own car's position every frame. The other
machine shows that car in its opponent slot, in place of the computer driver. Nothing else is shared: traffic,
police and physics stay local to each Mac, so the two games can differ (🟡).

A5−31192 is the "link active" flag. A `_Status` error or a negative `_Read` result clears it and sets A5−31188 = −1, which ends
the link for the rest of the game. A `_Write` error instead calls the fatal-error routine (jump-table 1194, code 7) and
leaves both flags alone.

Serial and AppleTalk use the same message types and nearly the same payloads, but their framing differs.

## Message types

| Type | Name | Payload | Sent by | Effect on the receiver |
|---:|---|---|---|---|
| 1 | Car state | position and angles | every frame (`CODE 6 +0x4810`) | moves the opponent car |
| 3 | Menu in use | — | `CODE 2 +0x1862` | shows DLOG 506, "Opponent menu bar is in use!", and waits for type 8 |
| 4 | Quit | — | `CODE 1 +0xEF6`, `+0x110E`, `+0x2A5E` | shows DLOG 509, "Your opponent has quit!", ends the link |
| 5 | Dead | — | `CODE 6 +0x5AC0` (into the bay), `+0x4D72` (a fatal crash, 🟡) | shows DLOG 519, "Your opponent is dead!", ends the link |
| 6 | Finished | — | `CODE 6 +0x52BC`, if the opponent has not finished | ends the race. If A5−14202 ≠ 0 (default), shows PICT 135 + A5−21802, waits for a click, and the link stays up; if 0, takes the quit path: link down, PICT 141 |
| 7 | Start handshake | random number, course, name | `CODE 3 +0x1DCE` | see [Starting a race](#starting-a-race) |
| 8 | Resume | — | `CODE 1 +0x1DE6` | ends the wait after type 3 |
| 9 | Chat: stand by | — | `CODE 3 +0x2060` | shows DLOG 505, "Stand by for message.", and waits for type 10 |
| 10 | Chat: text | text | `CODE 3 +0x211A` | shows the text and replies with type 11 |
| 11 | Chat: received | — | `CODE 3 +0x18C4`, `+0x1B9A` | ends the sender's wait |
| 12 | Quit to garage | — | `CODE 1 +0x10F4` | ends the link, as for type 4 |

Types 3, 4, 5, 6, 8 and 9 are always sent three times, 10 ticks apart (`CODE 3 +0x22D2`–`+0x2390`, `+0x2060`). This
stands in for acknowledgement on an unchecked line. Types 11 and 12 follow the same three-send pattern.
Type 10 is sent nine times on a serial link (three rounds of three).

**Waiting states.** After type 3 or 9, the receiver blocks in a loop that reads only control messages. Types 4 and
12 end the link from there; types 5 and 6 leave without closing the dialog or adjusting the clock, and so does a `;` not followed by `>`, even from noise. The time spent waiting is added to the race start
time A5−13314 (`+0x18B6`, `+0x1A18`), so a pause doesn't count on the clock.

## Serial framing

Every serial message is exactly **34 bytes**, written with one synchronous `_Write` to `.AOut`. There is no checksum
or sequence number.

Two layouts exist, and they differ by a two-byte prefix. Car state is built with a word `';>'`; every other message
is built with the *long* `0x00003B3E`.

### Car state (type 1)

| Offset | Size | Contents | Car field |
|---:|---:|---|---|
| 0 | 2 | `;>` (0x3B 0x3E) | |
| 2 | 2 | Type = 1 | |
| 4 | 4 | x | +110 |
| 8 | 4 | y (height; points down) | +4 |
| 12 | 4 | z | +114 |
| 16 | 4 | Heading, degrees | +12 |
| 20 | 4 | Pitch, degrees | +16 |
| 24 | 4 | Roll, must be 0 | +20 |
| 28 | 2 | Freeway flag (A5−14173), twice; the receiver ignores it | |
| 30 | 4 | Zero | |

### Control messages (types 3, 4, 5, 6, 8, 9, 11, 12)

| Offset | Size | Contents |
|---:|---:|---|
| 0 | 2 | Zero |
| 2 | 2 | `;>` |
| 4 | 2 | Type |
| 6 | 28 | Zero |

### Start handshake (type 7)

| Offset | Size | Contents |
|---:|---:|---|
| 0 | 2 | Zero |
| 2 | 2 | `;>` |
| 4 | 2 | Type = 7 |
| 6 | 4 | Random number: `_Random` in the high word (`+0x1DE4`); the low word (A5−30900) is always 0 |
| 10 | 1 | Course 0–2, or 3 for course 4 (A5−20604 set) |
| 11 | 1 | Zero |
| 12 | 16 | First 16 bytes of the player's name, a Pascal string (length byte first) |
| 28 | 6 | Zero |

### Chat text (type 10)

| Offset | Size | Contents |
|---:|---:|---|
| 0 | 2 | Zero |
| 2 | 2 | `;>` |
| 4 | 2 | Type = 10 |
| 6 | 20 | Text from A5−30528 |
| 26 | 8 | Forced to zero (`+0x20D8`), so serial chat holds at most 20 characters and always ends in a NUL |

### Receiving

`CODE 3 +0x166C`, once per frame, from the object loop:

1. Ask `.AIn` how many bytes are waiting (`_Status`, csCode 2). Do nothing if fewer than 34.
2. Clear the first 100 bytes of the receive buffer, then read **everything** waiting. Only this per-frame path clears
   the buffer; the wait loops and the handshake do not.
3. Scan offsets 0–33 for `;`. The next byte must be `>`; if it isn't, drop the whole read.
4. Call the position after `;>` *T*. T is the type word; only its low byte is used.
5. **Validity check:** bytes T+22 to T+25 must all be zero, or the whole read is dropped.
6. Handle that one message.

Consequences:

- **Only one message per read is processed.** Anything else that was buffered is thrown away. A burst of messages
  loses all but the first, which is one reason control messages are sent three times (🟡).
- **The validity check is the only integrity test.** In a car-state message it covers the roll field, and I found
  no code that writes a player's roll, so it stays 0 (🟡). In a control message it covers zeros. In the handshake it
  covers name bytes 14 and 15 and two zero bytes.
- **Names longer than 13 characters break serial play.** The 14th character lands in the checked bytes, so the peer
  rejects every handshake and never times out. The Mac with the long name still receives the other's frames and starts
  its race; only its peer hangs. Both hang only if both names are long. The name dialog sets no length limit, and the
  name buffer is cleared at allocation (`_NewPtr`, A31E).
- The driver's default input buffer is used (no `SerSetBuf`), so the 150-byte receive buffer can't overflow (🟡).
- **Speed:** the write is synchronous, so each frame waits for 34 bytes to leave. That's 35 ms at 9,600 baud, about
  28 messages a second, above the game's 20 fps cap. At 1,200 baud it's 283 ms, which would hold the game to about
  3.5 fps (🟡).

## Serial setup

**Direct Connect** (`CODE 3 +0x1344`, MacsBug name `DODIRECT`): opens `.AOut` (refnum −7) and `.AIn` (−6), then sets
both to 9,600 baud (csCode 13).

**Modem Connect** (`+0x8B0`; settings from dialog DITL 27660, saved in `GNRL 900`):

| Step | Detail |
|---|---|
| Port setup (`+0x2A2`) | Opens both drivers. SerReset (csCode 8) 0x4C04 on both ports: 8 data bits, no parity, 1 stop bit; its baud field (19,200) is overridden at once by csCode 13 at 1,200 baud |
| Handshake (`+0x74C`) | csCode 10 with `00 00 11 13`: no XON/XOFF, no CTS, XON = 0x11, XOFF = 0x13 |
| Initialise | `AT&F`, wait 60 ticks, `AT&C0&J0E1B1QVX4&D`, wait 60. This runs at 1,200 baud *before* the setup dialog; the saved baud rate (2,400–19,200) is applied after OK with a second SerReset + csCode 13 |
| Writing | Every byte is a separate `_Write`, each preceded by a csCode 22 call |
| To call | `ATHS0=0`, `ATZ`, wait 90 ticks, `ATH0QVEF1`, wait 60, then `ATDT` + number + CR. With pulse dialling the `T` is replaced by a space (`ATD <number>`) |
| To answer | The same reset, then `ATH0QVEF1S7=25S0=1`, wait 60 |
| Hang up (`+0x162`, only if a call was made, A5−30898) | Wait 65 ticks, then three rounds of `+` (10 ticks) `+` (10) `+` (120) `ATHS0=0` (65) `ATZ` (125), then close both ports |

Result codes are numeric (`QV`), and only the first byte read counts:

- **Calling:** the deadline is 2,700 ticks (3,300 with pulse dialling). `0`, `1` or `5` connects, so OK, 10, 12 and 13
  do as well. `2` (RING) keeps waiting with the same deadline. Anything else fails with DLOG 500, whose Retry sends
  `A/` (no CR) and restarts the timer; Cancel returns to the setup dialog without hanging up.
- **Answering:** waits 2,400 ticks for a `2`, ignoring other results. After the RING there is no timeout, and the next
  result must be `0`, `1` or `5`. A failure hangs up, re-initialises and shows DLOG 500; Retry repeats the whole
  answer sequence.
- **Bug:** after the RING the code reads the waiting byte count + 1. If `2` CR was already fully buffered, that read
  swallows the first byte of the following `1` CR and the connection fails.

**`GNRL 900`** holds the modem settings: a word (bit 0 manual setup, bits 1–5 the baud choice, bit 6 auto-answer,
bit 7 an audio-checksum option that is saved but never used, bit 8 tone dialling), then the phone number as a Pascal
string of at most 20 characters. As shipped it is 0x0102.

**Synchronising the line** (`+0xB2`, `+0x5CC`, from `CODE 1 +0x2134`): flush the input, then send one NUL byte every
300 ticks until any byte arrives. Then the handshake starts.

## Starting a race

`CODE 3 +0x1DCE` (called from `CODE 1 +0x2166`) shows DLOG 521, "Waiting For Opponent", waits 60 ticks and picks a
random number. On serial, it then:

1. Sends type 7 and polls. It repeats this until a valid type 7 arrives; there is no timeout. The poll accepts any read
   of 1 byte or more, so a partial frame can pass: a 10-byte read gave course 0 and an empty name, and an 8-byte read
   would truncate the random number.
2. Compares the two numbers (`+0x1EFC`) as signed longs and copies the peer's name to A5−30688.
3. Sends three more type 7 messages, so a peer still waiting gets one.

**Who decides.** The comparison is local ≥ remote:

| Result | Course | A5−30904 | Start position |
|---|---|---|---|
| Local number is **higher or equal** | Takes the **peer's** course | −1 | Own car moves 64 units in −z (`CODE 1 +0x2174`) |
| Local number is **lower** | Keeps its own course | 0 | Unchanged |

So both Macs race the course chosen by the machine with the *lower* number. The cars start 64 units apart because
exactly one of them moves back. If both numbers are equal (about 1 in 65,536), the two machines swap courses and
both move back (confirmed in the test runs).

## Showing the remote car

In the object loop (`CODE 6 +0x186A`), the opponent's slot (A5−13934) skips its course program while the link is
active and calls the receiver instead. A car-state message is copied to the car's +0 to +23 (+0 and +8 are x and z),
then to +110 and +114, and the routine at `CODE 6 +0x69B4` is called on the car.

The remote car's speed isn't sent. The freeway flag is sent but not used, so a remote car on the other map layer is
placed at its coordinates on the local one (🟡).

## AppleTalk

### Finding an opponent

`CODE 3 +0x1512` first checks that port B is free for AppleTalk (DLOG 515 if it's in use, 517 if AppleTalk won't
open). It then loads `COMM 0` and calls it through one entry point, `COMM(selector, a, b)`:

| Selector | Routine | Use |
|---:|---|---|
| 1 | `+0x7C` | Open, register and run the opponent dialog (a = player name, b = type `Vette!`) |
| 3 | `+0x5A2` | Return the send buffer |
| 4 | `+0x5F4` | Return the current receive buffer |
| 5 | `+0x5AE` | Send the send buffer |
| 7 | `+0x606` | Close the ATP socket |
| 2, 6 | | Do nothing |

Selector 1:

1. Turns self-send off (`.MPP`, csCode 256) and opens an ATP socket on a dynamic number (`.ATP`, 254).
2. Registers the NBP name `playername:Vette!@*` (csCode 253, interval 10, count 2, with verification). A failure here,
   such as a duplicate name, gives DLOG 516.
3. Starts an asynchronous `GetRequest` (see below).
4. Shows DLOG 200, listing other players from an NBP lookup of `=:Vette!@*` (csCode 251, up to 10 names).
5. On leaving, removes the name (csCode 252).

| Dialog item | Button | Action |
|---:|---|---|
| 1 | Challenge | Sends a challenge to the displayed player |
| 2 | Next Player | Shows the next name, wrapping at the end |
| 3 | Accept | Answers the stored challenger; on success the dialog closes and the link is up |
| 4 | Cancel | Leaves; the selector returns −1 |

Two lobby messages are used, numbered separately from the race types:

| Offset | Size | Challenge (type 1) | Accept (type 2) |
|---:|---:|---|---|
| 0 | 2 | Length: name length + 12 | Length: 6 |
| 2 | 2 | 1 | 2 |
| 4 | 2 | Not set | Not set |
| 6 | 4 | `FF FF FF` + own ATP socket | |
| 10 | 1 | NBP enumerator | |
| 11 | n | Own name, Pascal string | |

A received challenge fills in the "You have been challenged by:" line and stores the sender's address, using the
socket from offset 9 rather than the request's source socket. A received accept closes the dialog (`+0x4D6`), but only
after you sent a challenge yourself; otherwise it gets no response and the sender's request fails.

More lobby behaviour:
- The lookup returns your own name too.
- A challenge that fails triggers a new lookup.
- A duplicate name (DLOG 516) leaves the ATP socket open.
- Cancel returns −1 and takes the link down.

### Race messages

Every message uses this header, then the same payload as serial:

| Offset | Size | Contents |
|---:|---:|---|
| 0 | 2 | Length = 34 |
| 2 | 2 | Type |
| 4 | 2 | Zero |
| 6 | | Payload |

| Type | Offset 6 onward |
|---|---|
| 1 | x, y, z, heading, pitch, roll (i32 each), freeway flag twice, zeros |
| 7 | Course (byte, no course-4 mapping), zero byte, random long at +8, name at +12 |
| 10 | Text |
| others | Zeros |

Only the 34 bytes the length field gives are sent. A name arrives as its length byte plus at most 21 characters (the
length byte is not changed), and chat text as 28 characters. AppleTalk has no `;>` marker and no validity check, so a
car message with a non-zero roll is accepted.

Differences from serial:

- **Delivery:** each message is one synchronous ATP `SendRequest` (csCode 255): 1 s timeout, 1 retry, not
  exactly-once. The sender then waits at most one tick for incoming data.
- **Reception:** an asynchronous `GetRequest` (csCode 253) runs on two 106-byte buffers in turn. Its completion
  routine answers each request with an empty `SendResponse` (csCode 252) and re-arms itself. The second buffer
  doesn't hold anything back: a message that arrives while the current one is still unread is lost. The handshake
  leaves its type 7 unread, so the first race message after it is always lost.
- **Lost peer:** a failed `SendRequest` is ignored and the link stays up. The handshake and the chat's wait for
  type 11 then wait forever.
- **Wait loops:** a car message, type 5 or type 6 silently leaves either wait; type 8 also leaves the chat wait, and
  type 7 in the chat wait switches to the menu-bar wait.
- **Polling:** a type word of zero means the buffer is empty; the game clears it after reading.
- **Repeats:** control messages still go out three times, through the same routine. Type 10 goes out three times rather than nine.
- **Handshake:** type 7 is re-sent on every pass of the wait loop until the peer's arrives (81 times against a slow
  peer in the test), then once more. The comparison and its outcome are the same as on serial.
- **Course 4:** the type 7 message carries A5−21844 directly, without the course-4 mapping. A course-4 player sends 0,
  so the peer races course 1.

## Testing

- **Tested by execution:** the real `CODE 3`, `CODE 6` and `COMM 0` routines were run under a 68020 CPU emulator with
  the Toolbox stubbed, on two emulated Macs. Serial used fake `.AIn`/`.AOut` drivers, the modem a scripted fake modem,
  and AppleTalk fake `.MPP`/`.ATP` drivers with an NBP registry.
  - **Serial:** framing, receiver rules, message dispatch, waits, the handshake and every sender's bytes matched
    (58 checks). A 400-case fuzz found no difference from `Tools/vette_link.py`.
  - **Modem and AppleTalk:** command sequences, result codes, the lobby and the race messages matched the Python
    implementation in 125 of 125 cross-checks.
- **Not tested:**
  - real modem and serial timing, and whether a 1,200-baud RING arrives alone;
  - real ATP timeout and retry timing (the test assumed 2 s);
  - NBP across zones;
  - the manual modem setup after CONNECT;
  - dialogs (stubbed) and the 64-unit start move (read only).

  No traffic between real Macs was captured.
- A5−14202 is probably the sound switch (its toggle calls `CODE 9`).
