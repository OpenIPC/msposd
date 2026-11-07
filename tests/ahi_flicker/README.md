# AHI flicker bench test (ground station, no aircraft)

Reproduces the ladder judder seen in flight on the desk, using a replayed recording and a
fake attitude stream whose arrival pattern copies the 2026-10-09 air-unit measurement
(see `documentation/ahi-refresh-jitter-analysis.md`).

```bash
# terminal 1: replay any HEVC recording as the wfb-ng video stream
python3 ~/src/wfb-stabilizer/replay_stream.py ~/Video/vid2906_1616_39.mov
# terminal 2: fullscreen video + msposd OSD (same as in flight)
python3 ~/src/wfb-stabilizer/render_direct.py msposd
# terminal 3: feed attitude, record the OSD window for 12 s at 60 fps and analyze
./capture.sh flight flight30 30     # in-flight pattern: 30 Hz, 13 % lost, measured delays
./capture.sh clean  clean30  30     # perfect 30 Hz for comparison
./capture.sh clean  clean60  60
```

`ahi_feed.py` sends MSP_ATTITUDE to 127.0.0.1:14550 (roll ±25° / 3 s, pitch ±8° / 5 s).
`shmprobe.c` attaches to msposd's X11 shared-memory frame buffer and timestamps every
presented frame plus the main line's vertical position; `analyze.py` counts hold times in
the screen capture. Outputs land next to the scripts as `cap_<tag>.mkv`, `shm_<tag>.log`.
