# What was verified

## Reference run

The tester used the combined World 12 changes on an iPad Pro M2. See [the launch path](STARTUP.md) and [the measured session](measurements/MEASUREMENTS.md). The original binary verification record in [world12/verification.txt](world12/verification.txt) was produced before the device test. The additional checks here used the archived 225.12 package as a read-only reference.

## Source and binary comparisons

| Component | Check | Result |
|---|---|---|
| D3D9 guest | Apply 14 changes to 225, compare all files | All 32 files match. |
| i386 D3D9 DLL | Recompile using the reference Wine import libraries and LLVM-MinGW 20260421 | Both copies in the IPA match after excluding the PE and debug timestamps. [Build details](integration/guest-build.md) |
| Native receiver | Rebuild from the archived C and assembly with the original 225 OG input | The entire resulting ARM64 executable matched the one in World 12 byte for byte. |
| FEX | Apply 7, 11 and 12 in sequence and build clean control and modified trees | All 11 changed files match. Both DLLs reproduce the respective IPA contents after timestamp normalization. 225 imports and 24 exports preserved. [FEX verification](fex/verification.txt) |
| Integration 0015 and 0016 | Regenerate, compile C and exercise the texture method with mock services | All seven generated files match. Native host and texture checks passed. |

The full executable SHA-256 from the reference run is `9130593cfd274814b7d6ffaa6b35eed02c8a3c7ccc969484921d529644c1ffde`. The unsigned World 12 IPA SHA-256 is `aec5a98d1931752ffb2524d17782b2de913904f147c5e948a0d512aaca5089b0`. Re-signing changes package bytes.

## Additional checks

* The exact 225 receiver passed 82 legacy, 223 streaming and 166 indexed-draw scenarios. The texture layer passed 6,369 ARM64 test cases at three image slides.
* The paired i386 and ARM64 tests covered ordered dispatch, transient geometry, constants, stale state, recording, unlock failures and prevention of draw replay. In a synthetic run with 96 uploads, the number of native vertex buffer calls went from 192 to 2 with lock reuse. The input and the resulting draw packets were checked.
* The clean FEX rebuild repeated the original code generation and selector tests, including 16,384 cached-L1 probes. See the [register review](world12/fex12-review.txt) for assumptions about callbacks and exception handling.
* During source integration, an optimized C test detected a stale handshake response when different struct types were used for the same storage. Patch 0016 now uses the generated init type. It passed GCC at O2, at O3 with LTO and with address and undefined behavior sanitizers. Leak detection was disabled in the sanitizer run.
* The Apple SDK was unavailable on the Linux host. The full texture translation unit needs Apple's `pthread/qos.h`. The modified method was compiled separately in C++17 with test doubles. These checks do not replace an iOS build or a gameplay test of the additional integration patches.

The [summary script](measurements/summarize.py) emits aggregate numbers only. The original device log and account details are deliberately excluded.
