# mock_plc.py - optional stand-in for the CODESYS PLC while you build the Python side.
# Runs the same logic as PLC_PRG and a minimal Modbus TCP server (FC 3, 4, 6, 16).
# Usage:  python mock_plc.py      then set PLC_PORT = 5020 in config.py
import socket, struct, threading, time
from collections import deque

PORT = 5020
hr = [0] * 10     # holding registers (client writes)
ir = [0] * 10     # input registers (client reads)
lock = threading.Lock()

LANE_DIST = {1: 250, 2: 450, 3: 650}   # mm from camera to each outlet
SPEED = 150.0                           # belt speed, mm/s
CYCLE = 0.010                           # 10 ms task


def handle(conn):
    with conn:
        while True:
            head = conn.recv(7)
            if len(head) < 7:
                return
            tid, _, length, unit = struct.unpack(">HHHB", head)
            pdu = conn.recv(length - 1)
            fc = pdu[0]
            with lock:
                if fc in (3, 4):
                    addr, count = struct.unpack(">HH", pdu[1:5])
                    table = hr if fc == 3 else ir
                    data = table[addr:addr + count]
                    body = bytes([fc, 2 * count]) + struct.pack(f">{count}H", *data)
                elif fc == 6:
                    addr, val = struct.unpack(">HH", pdu[1:5])
                    hr[addr] = val
                    body = pdu[:5]
                elif fc == 16:
                    addr, count = struct.unpack(">HH", pdu[1:5])
                    vals = struct.unpack(f">{count}H", pdu[6:6 + 2 * count])
                    hr[addr:addr + count] = vals
                    body = pdu[:5]
                else:
                    body = bytes([fc | 0x80, 1])   # illegal function
            conn.sendall(struct.pack(">HHHB", tid, 0, len(body) + 1, unit) + body)


def server():
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", PORT))
    s.listen()
    print(f"Mock PLC listening on port {PORT}")
    while True:
        conn, _ = s.accept()
        threading.Thread(target=handle, args=(conn,), daemon=True).start()


def plc_loop():
    pos = 0.0
    last_seq = 0
    fifos = {lane: deque() for lane in (1, 2, 3)}
    pulse_end = {lane: 0.0 for lane in (1, 2, 3)}
    counts = {1: 0, 2: 0, 3: 0}
    while True:
        now = time.monotonic()
        with lock:
            seq, grade, cam_pos = hr[0], hr[1], hr[2]
            pos = (pos + SPEED * CYCLE) % 65536
            belt = int(pos)
            if seq != last_seq:                     # new apple graded
                last_seq = seq
                if grade in LANE_DIST:
                    fifos[grade].append((cam_pos + LANE_DIST[grade]) & 0xFFFF)
            div_bits = 0
            for lane, q in fifos.items():
                # wrap-safe "belt has reached target" test, same as the ST code
                if q and ((belt - q[0]) & 0xFFFF) < 0x8000:
                    q.popleft()
                    pulse_end[lane] = now + 0.3
                    counts[lane] += 1
                if now < pulse_end[lane]:
                    div_bits |= 1 << (lane - 1)
            ir[0:7] = [belt, div_bits, last_seq, 1, counts[1], counts[2], counts[3]]
        time.sleep(max(0.0, CYCLE - (time.monotonic() - now)))


threading.Thread(target=server, daemon=True).start()
plc_loop()
