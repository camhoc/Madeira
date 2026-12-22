# Reproducing the online run

The tester launched the 32-bit NFS World client through **SBRW Launcher 2.2.4 (Unix)** on an M2 iPad Pro running iPadOS 27.3. The run reached the garage, free roam and an online race on **NightRiderz Horizon**. The build was World 12, based on Nightly 0.2.225 OG.

## Launch path

1. Use a JIT-enabled Madeira installation with Wine Mono available. Use your own game files. The tested Wine prefix contained the complete launcher folder at `C:\SBRW-Unix` and the game at `C:\NFSW`.
2. Edit the global `madeira.cfg` beside the `wine` directory. Add `mono-bridge = 0`. Wine Mono itself remains installed. This resolved a freeze at the launcher's Languages / Mods step in the earlier setup.
3. Add `C:\SBRW-Unix\SBRW.Launcher.exe` to Madeira. Apply the per-game settings below to that launcher entry. This lets the child process inherit them.
4. Fully close Madeira, reopen it with JIT and start the launcher. Set the game directory to `C:\NFSW`, the folder containing `nfsw.exe`.
5. **Select NightRiderz Horizon from the launcher's server list.** Sign in with your own NightRiderz account. New testers can [register with NightRiderz](https://nightriderz.world/download) first.
6. Start the game, enter free roam and drive an online race. For a race-only measurement, mark the start and finish separately. Inspect cars, scenery, texture updates and the transition back to free roam.

## Settings recorded in the successful run

Merge these entries into the appropriate configuration. The complete blocks reproduce the recorded setup. Some lines control diagnostics. Their individual effects on launch were not isolated.

**Global** `madeira.cfg`, beside `wine/`

```ini
desktop-size = 1720x1200
env.MADEIRA_PROMOTE = 1
mono-bridge = 0
```

**SBRW.Launcher.exe** in Madeira → Advanced → This game's config

```ini
env.MADEIRA_D3D9 = native
env.MADEIRA_DX_NATIVES = 0
env.MADEIRA_ALERT_RECHECK_MS = 100
env.DXMT_D9_READBACK_STATS = 1
env.DXMT_D9_SUBMIT_STATS = 1
env.MADEIRA_EC_HOOK_TRACE = 0
```

The saved launcher settings had `InstallationDirectory = C:\NFSW` and `DisableProxy = 1` under `[GameLauncher]`. These are reference values. Configure the directory through the launcher. The proxy setting was not tested independently.

The World 12 profile enables its eligible features by default for `nfsw.exe`. The first run used the default. The repeat run explicitly set `env.MADEIRA_NFSW_BATCH = 1`. Both logs confirm batching was active. The game requested 4× MSAA at quality 0. World 12 selected 2× and the actual back buffer had two samples at 1720 × 1200. Check the sample count when comparing builds.

## The earlier System32 workaround

An earlier Wine prefix had a C++ error which cleared after placing `c_1251.nls` in `wine/drive_c/windows/system32/`. The tested World 12 log already reports the line below. **Skip the manual copy when this line is present.**

```text
[nls-extra] c_1251.nls comes from nls/extra (MADEIRA_NLS_EXTRA=auto)
```

If code page 1251 is missing, the copy available inside both the original 225 OG and World 12 packages at `Payload/Madeira.app/nls/extra/c_1251.nls` matches the file used in that workaround. Its size is 66,082 bytes and SHA-256 is `0a290fd64ff2f5176ff0582b2dad396bbf6636d408e061fae7158dd89606928b`. Avoid overwriting an existing file without checking it. The later server error was a separate symptom.

## What to look for

The following fragments identify the tested code paths. Standard builds without the changes will not emit the World 12 markers.

```text
[nfsw-fex12] app=nfsw.exe cached_l1=1
[nfsw-fex11] app=nfsw.exe hot=1 telemetry_off=1 disk=0
[d3d9-native] ready
[nfsw-arm12] negotiated=1
[nfsw-10] cpu=1 textures=1 requested=3 host=3
[nfsw-batch] host=3 enabled=1 protocol=1 commands=128 bytes=16384
[nfsw-stream8] host=1 enabled=1
[nfsw-draw9] host=1 enabled=1 limit=8
[nfsw-vb11] enabled=1
[nfsw-native6] create requested=4 sent=2 bbSamples=2 ex=0 stream=2 mt=0 cache=1 mirror=1
```

Keep full logs private. Launcher arguments can contain login data. Use the [numeric summary tool](measurements/summarize.py) for a captured World 12 session.
