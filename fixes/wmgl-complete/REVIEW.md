# Outside-code read-through (rule 5), wmgl-complete, Dec 7 2026
- Licence and credit: picker Swift code is from BOR1NG's PR 8 to camhoc/Madeira (same GPL-3.0-or-later project, offered to us as a PR); credited in a code comment and README. WineMetalGL 4.6.0: LGPL-3.0-or-later, unmodified, separate dylib, licence texts copied by fetch.sh. Not BCD code. No AGPL.
- Safety: download pinned by SHA-256 and the package's own SHA256SUMS; picker only writes gl-backend to madeira.cfg.
- Conflicts: touches only GraphicsSettings in Library.swift, fetch.sh, notices/docs, one host test. No BO3, Overwatch, pool, Zink path or Wine code touched. Default backend unchanged (Zink when bundled).
