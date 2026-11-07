#!/usr/bin/env python3
"""Feed MSP_ATTITUDE to a GS msposd (udp 127.0.0.1:14550) with a chosen arrival pattern.

Modes:
  clean   : perfect 30 Hz, no loss, no delay
  flight  : reproduces the 2026-10-09 air-unit measurement
            (30 Hz tick, ~13% unanswered requests, delay median 7 / p90 13 / p95 35 / p99 73 ms,
             once-per-second burst of ~6 late replies 35..93 ms after INAV's full OSD redraw)
Motion: roll sine +-25 deg / 3 s, pitch sine +-8 deg / 5 s, slow heading drift.
Logs every send (t_send_ms, tick_index, roll_cdeg, pitch_cdeg) to --log for later pairing.
"""
import argparse, math, random, socket, struct, time

MSP_ATTITUDE = 108

def frame(cmd, payload):
    body = bytes([len(payload), cmd]) + payload
    crc = 0
    for b in body:
        crc ^= b
    return b"$M>" + body + bytes([crc])

def attitude(roll_deg, pitch_deg, yaw_deg):
    return frame(MSP_ATTITUDE, struct.pack("<hhh", int(round(roll_deg * 10)), int(round(pitch_deg * 10)), int(yaw_deg) % 360))

def motion(t):
    roll = 25.0 * math.sin(2 * math.pi * t / 3.0)
    pitch = 8.0 * math.sin(2 * math.pi * t / 5.0)
    yaw = (t * 6.0) % 360
    return roll, pitch, yaw

def delay_ms(rng, tick_idx, rate):
    """Per-sample delay for 'flight' mode, built from the documented percentiles."""
    # once per second INAV's full OSD redraw delays ~6 consecutive replies by 35..93 ms
    if (tick_idx % rate) < 6:
        return rng.uniform(35, 93)
    u = rng.random()
    if u < 0.90:
        return rng.uniform(3, 13)
    if u < 0.95:
        return rng.uniform(13, 35)
    return rng.uniform(35, 73)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["clean", "flight"], default="flight")
    ap.add_argument("--rate", type=int, default=30)
    ap.add_argument("--loss", type=float, default=0.13, help="flight mode: fraction of unanswered ticks")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=14550)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--duration", type=float, default=0, help="seconds, 0 = forever")
    ap.add_argument("--log", default="")
    a = ap.parse_args()

    rng = random.Random(a.seed)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    dst = (a.host, a.port)
    log = open(a.log, "w") if a.log else None
    period = 1.0 / a.rate
    t0 = time.monotonic()
    pending = []  # (send_at, tick_idx, roll, pitch, yaw)
    tick = 0
    print(f"mode={a.mode} rate={a.rate} -> {dst}")
    while True:
        now = time.monotonic() - t0
        if a.duration and now > a.duration:
            break
        tick_time = tick * period
        if now >= tick_time:
            roll, pitch, yaw = motion(tick_time)  # FC samples attitude at the tick
            if a.mode == "clean":
                pending.append((tick_time, tick, roll, pitch, yaw))
            else:
                if rng.random() >= a.loss:
                    pending.append((tick_time + delay_ms(rng, tick, a.rate) / 1000.0, tick, roll, pitch, yaw))
            tick += 1
        pending.sort()
        while pending and pending[0][0] <= now:
            send_at, ti, roll, pitch, yaw = pending.pop(0)
            sock.sendto(attitude(roll, pitch, yaw), dst)
            if log:
                log.write(f"{(time.monotonic()-t0)*1000:.1f} {ti} {int(round(roll*10))} {int(round(pitch*10))}\n")
        nxt = min([tick_time + period] + [p[0] for p in pending])
        sl = nxt - (time.monotonic() - t0)
        if sl > 0:
            time.sleep(min(sl, 0.002))
    if log:
        log.close()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
