# AHI Flicker: ToDo Plan

As of 2026-11-07. Background and the air-unit measurements are in
[ahi-refresh-jitter-analysis.md](ahi-refresh-jitter-analysis.md).

## Finding

The AHI flicker reproduces on the desk, and it comes from timing, not from drawing. Every frame
msposd presents is clean and complete. The eye reads flicker because the horizon line stays on the
screen for an unpredictable number of refreshes and then jumps.

The test replayed a random recording (`vid2906_1616_39.mov`, 1080p30 HEVC) through the normal GS setup:
`replay_stream.py`, then `render_direct.py msposd`, with AHI mode 4. A script fed attitude with the
arrival pattern measured in flight: 30 Hz requests, 13% unanswered, the measured delay tail, and the
once-per-second serial burst. The OSD window was recorded at 60 fps. Every presented frame was also
timestamped through msposd's shared-memory frame buffer.

How long each ladder position stays on the 60 Hz screen:

| Hold time | In-flight pattern | Clean 30 Hz | Clean 60 Hz |
| --- | --- | --- | --- |
| 1 refresh (17 ms) | 26% | 4% | 71% |
| 2 refreshes (33 ms) | 40% | 91% | 28% |
| 3 refreshes (50 ms) | 18% | 4% | 1% |
| 4 or more (67 to 200 ms) | 16% | 0.3% | 0% |

With the in-flight pattern, one position in six is held for 67 ms or longer. The next position then
jumps by up to 44 px. The clean stream at the same 30 Hz is an even staircase.

msposd adds no jitter of its own. Presented-frame intervals matched the feed intervals to the
millisecond. With 60 Hz input it kept up, at a median of 16.4 ms per frame.

A secondary effect: the sublines are 1 px antialiased hairlines, and they shimmer while rotated. This
is much smaller than the judder.

## ToDo

Ordered by recommendation. Items 1 and 2 together are the recommended fix. Re-run the bench test
after each item.

- [ ] **1. Fix the source on the air unit (config only).** Raise the FC serial link to 230400 baud or
  higher on both INAV and the camera. Disable INAV's own horizon and crosshair in its OSD layout. This
  removes the once-per-second serial stall and should reduce the unanswered requests. Then re-measure
  with the relay recipe in the analysis doc. No GS code change and no added latency. The GS cannot
  fully hide a 13% hole in the stream, whatever it does.

- [ ] **2. Extrapolate on the GS at screen rate (dead reckoning).** Redraw the ladder every refresh
  at 60 Hz. Use the last sample plus the angular rate taken from the previous sample, capped at one or
  two sample periods. Holds disappear and a missing sample is bridged by the trend. No latency is
  added; the effect is slightly negative. The risk is a small overshoot at the end of a fast roll
  reversal, bounded by the cap. This is the best fit for the minimum-latency goal. It needs a 60 Hz
  redraw timer in the GS build and about 40 lines in `draw_Ladder` (`osd.c`).

- [ ] **3. Phase-locked fixed display slot.** This is the scheme already described in the analysis
  doc. Present at 30 or 20 fps with a 20 ms margin, locked to the arrival phase. It turns the irregular
  staircase into a regular one. It costs the margin in latency and still repeats a frame for every
  missing sample, so it only pays off after item 1.

- [ ] **4. Rendering polish, independent of timing.** Draw sublines at 1.5 to 2 px with round caps,
  or snap unrotated lines to half-pixel positions. This stops thin lines from shimmering as they
  rotate. Cheap and cosmetic; it does not touch the judder. Code is in `drawLineGS`
  (`osd/util/Render_gs.c`).

Considered and not recommended:

- **Interpolate between the last two samples.** Motion is perfectly smooth at 60 Hz, but it adds one
  sample period (33 ms) of latency by design.
- **Enable the existing low-pass filter in `draw_Ladder`.** It hides holds by smearing them, at the
  cost of lag on every manoeuvre.

Items 2 to 4 change GS code. Per `AGENTS.md`, each needs an approved plan before implementation.

## Bench test

The test lives in [`tests/ahi_flicker/`](../tests/ahi_flicker/); its README has the commands to rerun
it. Results from 2026-11-07 are in `tests/ahi_flicker/results/`:

- `ahi_flicker_sidebyside_4xslow.mp4`: in-flight pattern on the left, clean stream on the right, 4x
  slow motion.
- `ahi_flicker_sidebyside_realtime.mp4`: the same in real time.
- `ahi_holds_plot.png`: horizon line position per screen refresh for both streams.
- `zoom_lines.png`: 3x zoom of the rendered lines.
