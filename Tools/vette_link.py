#!/usr/bin/env python3
"""VETTE! link protocol: serial messages, the modem dialogue, and the AppleTalk lobby and race messages.

Serial: every message is 34 bytes, big-endian, unchecked. The car state starts ';>' at offset 0, every
other message at offset 2. The receiver scans for the marker, so T (the offset of the type word)
is all it knows. Behaviour follows CODE 3 of the colour build (+0x166C receiver, +0x1DCE handshake).
Modem: the Hayes strings and result-code rules of CODE 3 +0x8B0. AppleTalk: the COMM 0 lobby
messages, the 34-byte ATP race messages, the double receive buffer and the AppleTalk receiver rules.
usage: vette_link.py --selftest | --decode <hex> | --decode-at <hex>
"""
import struct, sys
from collections import namedtuple

FRAME = 34
BUFFER = 150
CAR, MENU, QUIT, DEAD, FINISHED, HANDSHAKE, RESUME, CHAT_WAIT, CHAT, CHAT_ACK, GARAGE = 1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12
NAMES = {CAR: 'car', MENU: 'menu', QUIT: 'quit', DEAD: 'dead', FINISHED: 'finished', HANDSHAKE: 'handshake',
         RESUME: 'resume', CHAT_WAIT: 'chat-wait', CHAT: 'chat', CHAT_ACK: 'chat-ack', GARAGE: 'garage'}
CONTROL = (MENU, QUIT, DEAD, FINISHED, RESUME, CHAT_WAIT, CHAT_ACK, GARAGE)
NAME_MAX, CHAT_MAX = 13, 20        # longer names are rejected by the peer; longer chat is cut

Car = namedtuple('Car', 'x y z heading pitch roll freeway')
Hello = namedtuple('Hello', 'random course name')
Message = namedtuple('Message', 'type data')

def encode_car(x, y, z, heading, pitch, roll=0, freeway=0):
    """Type 1. Values are the car's +110, +4, +114, +12, +16, +20; a non-zero roll is rejected by the peer."""
    return struct.pack('>2sH6iBB4x', b';>', CAR, x, y, z, heading, pitch, roll, freeway, freeway)

def encode_control(kind):
    """Types 3, 4, 5, 6, 8, 9, 11, 12."""
    return struct.pack('>2x2sH28x', b';>', kind)

def pascal(name):
    """Pascal string (length byte first) from str or bytes."""
    b = name.encode('mac_roman') if isinstance(name, str) else bytes(name)
    return bytes([len(b) & 255]) + b

def encode_hello(random, course, name):
    """Type 7. course 0-2, or 3 for course 4 (A5-20604). Only the first 16 bytes of the name go out."""
    return struct.pack('>2x2sHiBx16s6x', b';>', HANDSHAKE, random, course & 255, pascal(name)[:16])

def encode_chat(text):
    """Type 10. Offsets 26-33 are forced to zero, so 20 characters at most reach the peer."""
    b = text.encode('mac_roman') if isinstance(text, str) else bytes(text)
    return struct.pack('>2x2sH20s8x', b';>', CHAT, b[:CHAT_MAX])

def scan(buf):
    """Find the message in a read. Returns (status, T): 'ok', 'none' (no ';' in offsets 0-33),
    'bad' (';' not followed by '>'), or 'invalid' (bytes T+22..T+25 not all zero)."""
    i = bytes(buf[:FRAME]).find(b';')
    if i < 0:
        return 'none', None
    if buf[i + 1] != 0x3E:
        return 'bad', None
    t = i + 2
    return ('ok' if not any(buf[t + 22:t + 26]) else 'invalid'), t

def decode_at(buf, t):
    """Decode the message whose type word is at T. Only the type's low byte counts."""
    kind = buf[t + 1]
    if kind == CAR:
        v = struct.unpack_from('>6i', buf, t + 2)
        return Message(kind, Car(*v, freeway=buf[t + 26]))
    if kind == HANDSHAKE:
        random = struct.unpack_from('>i', buf, t + 2)[0]
        course = struct.unpack_from('>b', buf, t + 6)[0]
        raw = bytes(buf[t + 8:t + 32])       # the game copies 24 bytes to A5-30688
        return Message(kind, Hello(random, course, raw[1:1 + raw[0]]))
    if kind == CHAT:
        end = bytes(buf).find(0, t + 2)      # the game copies up to the first NUL
        end = len(buf) if end < 0 else end
        return Message(kind, bytes(buf[t + 2:end]))
    return Message(kind, None)

def decode(frame):
    """Decode one 34-byte frame by the receiver's rules; None if it would be dropped."""
    buf = bytes(frame).ljust(BUFFER, b'\0')
    status, t = scan(buf)
    return decode_at(buf, t) if status == 'ok' else None

def resolve(local, local_course, remote, remote_course, local_course4=False):
    """Handshake outcome as (course, course4, behind). Numbers compare as signed longs; on
    local >= remote this Mac takes the peer's course and starts behind (A5-30904 = -1)."""
    if local < remote:
        return local_course, local_course4, False
    if remote_course >= 3:
        return 0, True, True
    return remote_course, False, True

class Receiver:
    """The receiver's states. Call read() with the bytes of each _Read (or an empty b'' poll).

    State 'race' is the per-frame path: it needs 34 bytes and clears the buffer first.
    'menu' and 'chat' are the wait loops after type 3 and 9: they need 34 bytes and do NOT clear,
    and a ';' without '>' leaves the wait. 'handshake' accepts any read length and does not clear.
    'ended' means the link is down. Returns a list of event strings.
    results is A5-14202 (default 1): when 0, a finish message takes the quit path and drops the link."""

    def __init__(self, state='race', results=True):
        self.state, self.buf, self.car, self.peer, self.text = state, bytearray(BUFFER), None, None, None
        self.results = results

    def _load(self, data, clear):
        if clear:
            self.buf[:100] = bytes(100)
        data = data[:BUFFER]
        self.buf[:len(data)] = data

    def read(self, data):
        if self.state == 'handshake':
            return self._handshake(data)
        if len(data) < FRAME or self.state == 'ended':
            return []
        self._load(data, self.state == 'race')
        status, t = scan(self.buf)
        if self.state == 'race':
            return self._race(status, t)
        return self._wait(status, t)

    def _race(self, status, t):
        if status != 'ok':
            return []
        m = decode_at(self.buf, t)
        if m.type == CAR:
            self.car = m.data
            return ['car']
        if m.type == MENU:
            self.state = 'menu'
            return ['wait-menu']
        if m.type == CHAT_WAIT:
            self.state = 'chat'
            return ['wait-chat']
        if m.type in (QUIT, DEAD, GARAGE):
            self.state = 'ended'
            return [NAMES[m.type], 'link-down']
        if m.type == FINISHED:
            if not self.results:
                self.state = 'ended'
                return ['finished', 'link-down']
            return ['finished']
        return []                            # 7, 8, 10, 11 and anything else are ignored

    def _wait(self, status, t):
        if status == 'bad':                  # the game branches out of the wait, dialog left up
            self.state = 'race'
            return ['left-wait']
        if status != 'ok':
            return []
        m = decode_at(self.buf, t)
        if m.type in (QUIT, GARAGE):
            self.state = 'ended'
            return [NAMES[m.type], 'link-down']
        if m.type in (DEAD, FINISHED):
            self.state = 'race'
            return ['left-wait']
        if self.state == 'menu' and m.type == RESUME:
            self.state = 'race'
            return ['resume']
        if self.state == 'chat' and m.type == CHAT:
            self.state, self.text = 'race', m.data
            return ['chat', 'send-ack']
        return []

    def _handshake(self, data):
        if not data:
            return []
        self._load(data, False)
        status, t = scan(self.buf)
        if status != 'ok' or self.buf[t + 1] != HANDSHAKE:
            return []
        self.peer = decode_at(self.buf, t).data
        self.state = 'race'
        return ['hello']

# ---------------------------------------------------------------- modem (CODE 3 +0x8B0)

SERRESET = 0x4C04                    # 8 data bits, no parity, 1 stop bit; its baud field (19,200) is
BAUDS = (1200, 2400, 4800, 9600, 19200)  # overridden at once by csCode 13 with one of these
HSHAKE = bytes([0, 0, 0x11, 0x13])   # csCode 10: no XON/XOFF, no CTS, XON 0x11, XOFF 0x13
AT_FACTORY, AT_INIT = b'AT&F\r', b'AT&C0&J0E1B1QVX4&D\r'
AT_RESET = b'ATHS0=0\r', b'ATZ\r'   # sent before every call or answer, and after a failed answer
AT_PREFIX, AT_ANSWER, AT_REDIAL = b'ATH0QVEF1\r', b'ATH0QVEF1S7=25S0=1\r', b'A/'
DIAL_TIMEOUT, PULSE_EXTRA, RING_TIMEOUT = 2700, 600, 2400   # ticks

def dial_command(number, pulse=False):
    """ATDT + number + CR; pulse dialling overwrites the T with a space (+0x11DC)."""
    b = number.encode('ascii') if isinstance(number, str) else bytes(number)
    return (b'ATD ' if pulse else b'ATDT') + b + b'\r'

def modem_script(kind, number=b'', pulse=False):
    """What the game writes to .AOut, as (bytes, ticks waited afterwards).
    kind: 'init' (+0x74C, before the setup dialog), 'call', 'answer', 'hangup' (+0x162).
    Bytes in 'init' and in AT_RESET go out one per _Write, each after a csCode 22 Control call."""
    if kind == 'init':
        return [(AT_FACTORY, 60), (AT_INIT, 60)]
    if kind in ('call', 'answer'):
        head = [(AT_RESET[0], 0), (AT_RESET[1], 60 + 30)]
        if kind == 'answer':
            return head + [(AT_ANSWER, 60)]
        return head + [(AT_PREFIX, 60), (dial_command(number, pulse), 0)]
    if kind == 'hangup':                      # only if a call was made; starts after a 65-tick pause
        one = [(b'+', 10), (b'+', 10), (b'+', 120), (AT_RESET[0], 65), (AT_RESET[1], 125)]
        return one * 3
    raise ValueError(kind)

def dial_result(first):
    """Calling side: only the first byte the modem sends counts (numeric results, V0).
    '0' OK, '1' CONNECT (and 10, 11, 12...), '5' CONNECT 1200 connect; '2' RING keeps waiting with the
    same deadline; anything else, or nothing within DIAL_TIMEOUT (+ PULSE_EXTRA), fails."""
    if first in (b'0', b'1', b'5'):
        return 'connected'
    return 'wait' if first == b'2' else 'failed'

def answer_result(first, rang):
    """Answering side: before a RING ('2') every other result is skipped until RING_TIMEOUT;
    after it the wait has no timeout, and the next result must start with 0, 1 or 5."""
    if not rang:
        return 'ring' if first == b'2' else 'wait'
    return 'connected' if first in (b'0', b'1', b'5') else 'failed'

Settings = namedtuple('Settings', 'manual baud answer audio tone number')

def decode_settings(data):
    """GNRL 900: a word of flags, then the number as a Pascal string (21 bytes)."""
    w = struct.unpack_from('>H', data)[0]
    baud = [b for i, b in enumerate(BAUDS) if w >> (1 + i) & 1]
    return Settings(bool(w & 1), baud[0] if baud else 1200, bool(w & 64), bool(w & 128), bool(w >> 8),
                    bytes(data[3:3 + data[2]]))

def encode_settings(s):
    w = int(s.manual) | 1 << (1 + BAUDS.index(s.baud)) | int(s.answer) << 6 | int(s.audio) << 7 | int(s.tone) << 8
    return struct.pack('>H', w) + pascal(s.number[:20]).ljust(21, b'\0')

# ---------------------------------------------------------------- AppleTalk (COMM 0, CODE 3/6)

NBP_TYPE, LOOKUP = b'Vette!', (b'=', b'Vette!', b'*')
LOOKUP_MAX, LOOKUP_BUF = 10, 100           # LookupName: interval 12, count 2
REGISTER = dict(interval=10, count=2, verify=1)
CHALLENGE, ACCEPT = 1, 2                   # lobby types, separate from the race types
AT_FRAME, RX_BUF = 34, 106
ATP_REQUEST = dict(xo=False, timeout=1, retry=1, response_bds=1, response_size=106)
AT_NAME_MAX, AT_CHAT_MAX = 21, 28          # characters that fit in the 34 bytes sent

Challenge = namedtuple('Challenge', 'socket enumerator name')

def encode_challenge(socket, enumerator, name):
    """Lobby type 1, sent whole (length = name length + 12). Offset 6 holds the NBP entry's address,
    which the game builds by sign-extending the socket byte (0xFFFFFFxx for sockets 128-254)."""
    n = pascal(name)
    addr = struct.pack('>i', socket - 256 if socket > 127 else socket)
    return struct.pack('>HHH', len(n) + 11, CHALLENGE, 0) + addr + bytes([enumerator]) + n

def encode_accept():
    return struct.pack('>HHH', 6, ACCEPT, 0)

def decode_lobby(msg):
    """Challenge(socket from offset 9, enumerator, name) for type 1, 'accept' for type 2, else None."""
    kind = struct.unpack_from('>H', msg, 2)[0]
    if kind == CHALLENGE:
        return Challenge(msg[9], msg[10], bytes(msg[12:12 + msg[11]]))
    return 'accept' if kind == ACCEPT else None

def at_frame(kind, payload=b''):
    """Race message: length 34, type, 0, payload. Only the first 34 bytes go out."""
    return (struct.pack('>HHH', AT_FRAME, kind, 0) + bytes(payload)).ljust(AT_FRAME, b'\0')[:AT_FRAME]

def encode_at_car(x, y, z, heading, pitch, roll=0, freeway=0):
    return at_frame(CAR, struct.pack('>6iBB', x, y, z, heading, pitch, roll, freeway, freeway))

def encode_at_control(kind):
    return at_frame(kind)

def encode_at_hello(random, course, name):
    """Type 7. course is A5-21844 as it stands: no 3-for-course-4 mapping as on serial."""
    return at_frame(HANDSHAKE, struct.pack('>Bxi', course & 255, random) + pascal(name)[:24])

def encode_at_chat(text):
    b = text.encode('mac_roman') if isinstance(text, str) else bytes(text)
    return at_frame(CHAT, b[:31])

def decode_atalk(msg):
    """Decode a received ATP race message (the 106-byte buffer, or just the 34 bytes). No checks."""
    buf = bytes(msg).ljust(RX_BUF, b'\0')
    kind = struct.unpack_from('>H', buf, 2)[0]
    if kind == CAR:
        v = struct.unpack_from('>6i', buf, 6)
        return Message(kind, Car(*v, freeway=buf[30]))
    if kind == HANDSHAKE:
        raw = buf[12:36]                     # the game copies 24 bytes; 34 and 35 were never sent
        return Message(kind, Hello(struct.unpack_from('>i', buf, 8)[0], buf[6], raw[1:1 + raw[0]].rstrip(b'\0')))
    if kind == CHAT:
        return Message(kind, buf[6:buf.index(0, 6)])
    return Message(kind, None)

class AtpInbox:
    """The two 106-byte GetRequest buffers of COMM 0 (+0x67C, +0x6DE). The game only ever looks at
    the current one. An arrival goes into the other buffer; when the response completes, the buffers
    swap only if the current one is empty. So a message that arrives while the current one is unread
    stays invisible and is overwritten by the next arrival: it is lost."""

    def __init__(self):
        self.buf = [None, None]; self.cur = 1        # selector 1 arms buffer 0 and makes 1 current

    def deliver(self, msg):
        other = 1 - self.cur
        self.buf[other] = bytes(msg)
        if self.buf[self.cur] is None:
            self.cur = other

    def poll(self):
        """The current message (type word non-zero) or None; reading clears it, as the game does."""
        m, self.buf[self.cur] = self.buf[self.cur], None
        return m

class AtReceiver:
    """CODE 3 +0x1AB0, one poll per frame. Same outcomes as Receiver except in the wait loops:
    a car state, 5 or 6 leaves either wait silently (dialog left up), 8 does so in the chat wait,
    and a 7 in the chat wait switches to the menu wait. Nothing is validated."""

    def __init__(self, state='race', results=True):
        self.state, self.car, self.text, self.results = state, None, None, results

    def read(self, msg):
        if msg is None or self.state == 'ended':
            return []
        m = decode_atalk(msg)
        if self.state == 'race':
            if m.type == CAR:
                self.car = m.data
                return ['car']
            if m.type in (MENU, CHAT_WAIT):
                self.state = 'menu' if m.type == MENU else 'chat'
                return ['wait-' + self.state]
            if m.type in (QUIT, DEAD, GARAGE) or (m.type == FINISHED and not self.results):
                self.state = 'ended'
                return [NAMES[m.type], 'link-down']
            return ['finished'] if m.type == FINISHED else []
        if m.type in (QUIT, GARAGE):
            self.state = 'ended'
            return [NAMES[m.type], 'link-down']
        if m.type in (CAR, DEAD, FINISHED) or (self.state == 'chat' and m.type == RESUME):
            self.state = 'race'
            return ['left-wait']
        if self.state == 'menu' and m.type == RESUME:
            self.state = 'race'
            return ['resume']
        if self.state == 'chat' and m.type == HANDSHAKE:
            self.state = 'menu'
            return ['wait-menu']
        if self.state == 'chat' and m.type == CHAT:
            self.state, self.text = 'race', m.data
            return ['chat', 'send-ack']
        return []

def selftest():
    c = Car(1000, -4096, 70000, 90, -3, 0, 1)
    m = decode(encode_car(c.x, c.y, c.z, c.heading, c.pitch, freeway=1))
    assert m == Message(CAR, c), m
    f = encode_car(1, 2, 3, 4, 5, 7)
    assert decode(f) is None, 'roll must be rejected'
    for k in CONTROL:
        f = encode_control(k)
        assert len(f) == FRAME and f[:4] == b'\0\0;>' and decode(f) == Message(k, None)
    h = decode(encode_hello(-5, 3, 'Thirteen char'))
    assert h == Message(HANDSHAKE, Hello(-5, 3, b'Thirteen char')), h
    assert decode(encode_hello(1, 0, 'Fourteen chars')) is None
    assert decode(encode_chat('x' * 40)) == Message(CHAT, b'x' * 20)
    assert len(encode_hello(1, 1, 'a')) == len(encode_chat('a')) == FRAME
    assert resolve(5, 1, 4, 2) == (2, False, True) and resolve(4, 1, 5, 2) == (1, False, False)
    assert resolve(5, 1, 5, 3) == (0, True, True) and resolve(-1, 1, -2, 0) == (0, False, True)
    # receiver rules
    r = Receiver()
    assert r.read(encode_control(QUIT)[:33]) == [] and r.state == 'race'
    assert r.read(b'\x55' * 3 + encode_car(1, 2, 3, 4, 5)) == ['car'] and r.car.x == 1
    assert r.read(encode_car(9, 2, 3, 4, 5) + encode_control(QUIT)) == ['car'] and r.car.x == 9 and r.state == 'race'
    assert r.read(b';X' + bytes(32) + encode_car(8, 2, 3, 4, 5)) == [] and r.car.x == 9
    assert r.read(encode_control(MENU)) == ['wait-menu'] and r.read(encode_control(CHAT_WAIT)) == []
    assert r.read(encode_control(RESUME)) == ['resume'] and r.state == 'race'
    assert r.read(encode_control(CHAT_WAIT)) == ['wait-chat'] and r.read(encode_control(RESUME)) == []
    assert r.read(encode_chat('hello')) == ['chat', 'send-ack'] and r.text == b'hello'
    assert r.read(encode_control(MENU)) == ['wait-menu'] and r.read(encode_control(FINISHED)) == ['left-wait']
    assert r.read(encode_control(MENU)) == ['wait-menu'] and r.read(b';X' + bytes(32)) == ['left-wait']
    assert r.read(encode_control(FINISHED)) == ['finished'] and r.state == 'race'
    assert r.read(encode_control(GARAGE)) == ['garage', 'link-down'] and r.state == 'ended'
    r = Receiver(results=False)
    assert r.read(encode_control(FINISHED)) == ['finished', 'link-down'] and r.state == 'ended'
    r = Receiver('handshake')
    assert r.read(encode_control(MENU)) == [] and r.read(encode_hello(1, 0, 'Fourteen chars')) == []
    assert r.read(encode_hello(7, 2, 'Al')) == ['hello'] and r.peer == Hello(7, 2, b'Al')
    # modem
    assert dial_command('5551234') == b'ATDT5551234\r' and dial_command(b'1', pulse=True) == b'ATD 1\r'
    assert [b for b, _ in modem_script('call', '5')] == [b'ATHS0=0\r', b'ATZ\r', b'ATH0QVEF1\r', b'ATDT5\r']
    assert sum(t for _, t in modem_script('hangup')) == 3 * 330 and len(modem_script('hangup')) == 15
    assert [dial_result(c) for c in (b'0', b'1', b'5', b'2', b'3', b'7')] == ['connected'] * 3 + ['wait', 'failed', 'failed']
    assert answer_result(b'1', False) == 'wait' and answer_result(b'2', False) == 'ring' and answer_result(b'3', True) == 'failed'
    g = bytes.fromhex('0102') + bytes(21)                       # the GNRL 900 shipped with the game
    assert decode_settings(g) == Settings(False, 1200, False, False, True, b'') and encode_settings(decode_settings(g)) == g
    s = Settings(False, 4800, False, False, True, b'5551234')
    assert encode_settings(s).hex() == '0108073535353132333400000000000000000000000000' and decode_settings(encode_settings(s)) == s
    # AppleTalk lobby (bytes as sent by COMM 0 under emulation)
    assert encode_challenge(0x8B, 0, 'Alice').hex() == '001100010000ffffff8b0005416c696365'
    assert decode_lobby(encode_challenge(0x8B, 0, 'Alice')) == Challenge(0x8B, 0, b'Alice')
    assert encode_accept().hex() == '000600020000' and decode_lobby(encode_accept()) == 'accept'
    # AppleTalk race messages
    f = encode_at_car(0x11111111, -5, 0x11111112, 90, -3, freeway=1)
    assert f.hex() == '00220001000011111111fffffffb111111120000005afffffffd0000000001010000'
    assert decode_atalk(encode_at_car(1, 2, 3, 4, 5, 77)) == Message(CAR, Car(1, 2, 3, 4, 5, 77, 0))   # no roll check
    h = encode_at_hello(0x70000000, 1, 'Alice')
    assert h.hex() == '00220007000001007000000005416c69636500000000000000000000000000000000'
    assert decode_atalk(h) == Message(HANDSHAKE, Hello(0x70000000, 1, b'Alice'))
    assert decode_atalk(encode_at_hello(1, 0, 'A' * 25)).data.name == b'A' * AT_NAME_MAX
    assert encode_at_control(QUIT) == struct.pack('>HHH', 34, QUIT, 0) + bytes(28)
    assert decode_atalk(encode_at_chat('x' * 40)) == Message(CHAT, b'x' * AT_CHAT_MAX)
    # the double buffer: arrivals while the current message is unread are lost
    q = AtpInbox()
    for x in (1, 2, 3):
        q.deliver(encode_at_car(x, 0, 0, 0, 0))
    assert decode_atalk(q.poll()).data.x == 1 and q.poll() is None
    q.deliver(encode_at_car(4, 0, 0, 0, 0))
    assert decode_atalk(q.poll()).data.x == 4
    # AppleTalk receiver
    r = AtReceiver()
    assert r.read(encode_at_control(MENU)) == ['wait-menu'] and r.read(encode_at_car(1, 2, 3, 4, 5)) == ['left-wait']
    assert r.read(encode_at_control(CHAT_WAIT)) == ['wait-chat'] and r.read(encode_at_control(HANDSHAKE)) == ['wait-menu']
    assert r.read(encode_at_control(RESUME)) == ['resume'] and r.state == 'race'
    assert r.read(encode_at_control(CHAT_WAIT)) == ['wait-chat'] and r.read(encode_at_control(RESUME)) == ['left-wait']
    assert r.read(encode_at_control(CHAT_WAIT)) == ['wait-chat'] and r.read(encode_at_control(CHAT_ACK)) == []
    assert r.read(encode_at_chat('GOOD LUCK')) == ['chat', 'send-ack'] and r.text == b'GOOD LUCK'
    assert r.read(encode_at_control(MENU)) == ['wait-menu'] and r.read(encode_at_control(GARAGE)) == ['garage', 'link-down']
    print('vette_link selftest: ok')

if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
    elif len(sys.argv) == 3 and sys.argv[1] == '--decode':
        print(decode(bytes.fromhex(sys.argv[2])))
    elif len(sys.argv) == 3 and sys.argv[1] == '--decode-at':
        b = bytes.fromhex(sys.argv[2])
        print(decode_lobby(b) if len(b) != AT_FRAME else decode_atalk(b))
    else:
        sys.exit(__doc__)
