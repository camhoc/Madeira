# NFS World on Madeira World 12

Two mixed sessions on an M2 iPad Pro running iPadOS 27.3. The custom build used Madeira 0.2.225 OG, 32-bit D3D9, native DXMT, 1720 × 1200 and 2× MSAA.

## First session

The CPU recorded 17,560 intervals between successful Present calls across 148 completed windows. The weighted duration was approximately 348 seconds, giving **50.46 FPS** and **19.82 ms per interval**. Fourteen windows averaged at least 60 FPS.

| Interval | Count | Share |
|---|---:|---:|
| Within 1/60 s | 3,896 | 22.19% |
| Over 20 ms | 7,545 | 42.97% |
| Over 1/30 s | 381 | 2.17% |
| Over 50 ms | 40 | 0.23% |

The thresholds overlap. Timing includes menus and gameplay. Gaps over two seconds restart timing. The log does not identify race boundaries or measure display refreshes.

## D3D9 work in the first session

The following counters cover 146 separate 120-frame windows, or 17,520 frames. All three reported zero errors.

* **Draw9** grouped 31,601,032 of 31,806,895 candidate indexed draws into 4,380,606 packets. Per frame, 1,803.7 draws crossed from x86 to ARM64 in 250.0 packets, averaging 7.21 draws per packet. Compared with one trip per grouped draw, that saves 27,220,426 trips. ARM64 still executes each draw in order. Streaming draws are excluded.
* **VB11** reused 3,007,344 of 4,346,819 vertex buffer lock attempts. Each reuse avoids a native Unlock and Lock pair, giving 6,014,688 avoided calls.
* **ARM12** identified 14,725,732 duplicate shader constant writes in 51,210,978 checks (28.76%).

Sampling 87,635 of 11,253,946 packet calls across the timing windows gives an estimated 3.02 ms per interval inside dispatch after subtracting clock cost. This includes native work, scheduling and waits. Direct calls are excluded.

The session combined D3D9 and FEX changes. Isolating any FPS benefit requires a controlled repeat with one feature toggled.

## Repeat session with the same package

The second run recorded **6,958 intervals** in 74 timing windows over about 216.55 s. That gives **32.13 FPS**, or **31.12 ms** per interval. Of these, 1,774 (25.50%) exceeded 1/30 s and 505 (7.26%) exceeded 50 ms.

The two logs have matching module identifiers for NFSW and D3D9, the same native D3D9 and FEX feature markers, and the same effective sample count and resolution. Setting `MADEIRA_NFSW_BATCH=1` explicitly in the repeat run left the feature enabled as before. The separate 6,960-frame counter sample recorded 12,540,644 grouped indexed draws in 1,854,321 packets, with zero reported errors from Draw9, VB11 and ARM12.

## What changed during play

| Metric | First run, final 100 s | Repeat, 40 s dip | Repeat, final 100 s |
|---|---:|---:|---:|
| Game presents | 4,940 | 697 | 3,943 |
| Approximate FPS | 49.4 | 17.4 | 39.4 |
| Game thread CPU time on performance cores | 98.9% | 26.9% | 98.7% |
| Game thread CPU ms per present | 18.80 | 35.76 | 23.03 |
| Million host instructions on game thread per present | 87.6 | 112.9 | 106.6 |
| GPU busy fraction | 54.6% | 14.1% | 51.4% |
| GPU ms per frame | 11.05 | 7.95 | 13.04 |
| Draws per frame in batch counters | 2,077 | 2,727 | 2,272 |
| Total batch packets per frame | 636 | 759 | 719 |

The dip coincided with less time on performance cores and more draws per frame. GPU utilization was low during the dip. The game thread spent about 22% more CPU time per present in the final stretch of the repeat than in the first run. The scenes were not synchronized. The data cannot explain the scheduling change or isolate the contribution of scene complexity. Both logs start with low power mode off and nominal thermal state, with no reported thermal transition.

Use the final ten complete ten-second `[promote]` intervals for each final segment. The dip covers four earlier intervals selected after inspecting the slowdown, ending 120 seconds before the last complete report. FPS comes from game presents, independent of display refresh. Thread totals sum P and E milliseconds from raw `[xp-t]` records using the Wine thread that loaded nfsw.exe. The thread appears in every sample in these intervals. The calculations use rounded counters. GPU and draw summaries cover complete counter blocks ending within each segment, so boundaries can differ slightly. The indexed draw packets above are a subset of all batch packets.

Run `python3 segments.py LOG` for the final segment or `python3 segments.py SECOND_LOG --count 4 --skip 12` for the dip in this repeat. Run `python3 summarize.py LOG` locally for session totals. The script divides interval count by summed window durations estimated from integer microsecond means. Share only the numeric summary.
