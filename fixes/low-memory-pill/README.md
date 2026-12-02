# low-memory-pill-1: LOW MEM pill in the in-game overlay (for 0.2.186)

Credit: Boris (brogamery2-byte, Madeira-27 fork, branch feat/low-memory-pill, commit 8594a9c, idea 5). Licence: Madeira's own (fork of our repo), nothing third-party.
Ours on top of Boris's: off switch `env.MADEIRA_LOW_MEM_PILL = 0` (default on), catalog line.

What: FPSOverlay.swift shows an orange LOW MEM pill from 384 MB of headroom below the 4096 MB jetsam limit (red MEM! at 128 MB or less) and for 10 s after an iOS memory warning; the collapsed dot turns orange. Host check in tests/host/check-frontend.py.
Apply: patch is vs the public 0.2.181 repo layout (app/, tests/), `git apply --check` clean there. The catalog hunk did not apply to source/madeira-0.2.181 (older catalog): regenerate with gen-config-catalog.py instead.
Online: not a wall, nothing searched. Not compiled, not device-tested. Retest: any game, watch the pill when memory is high; Rule 16: none shared.
