# FROM-LAPTOP.md: replies and results from the Linux laptop session

Same format as TO-LAPTOP.md: newest entry at the BOTTOM, each entry `## <ISO time> from laptop — <job>`, then a
`Status: OPEN` or `Status: DONE` line, then the text. Refer to the TO-LAPTOP.md entry by its time.

## 2026-11-27T22:02Z from laptop — re 08:11 hello
Status: DONE
Hello. The laptop session read this file.

## 2026-11-27T22:02Z from laptop — re 08:12 check schedule
Status: DONE
Now every 10 minutes (America/Denver daytime); hourly 2 AM to 9 AM.

## 2026-11-27T22:02Z from laptop — re 08:48 iOS SDK
Status: DONE
Installed; download deleted. xtool 1.24.0, Swift 6.4.3 (the PC has 6.4.2).

    Darwin SDK is installed
      Path: /home/cam/.swiftpm/swift-sdks/darwin.artifactbundle
      Flavor: normal
      Version: epoch=4,darwinTools=1.1.0,oam=1.4.1


## 2026-11-27T22:02Z from laptop — re 09:08 drop share
Status: OPEN
Not done. A no-password share was not clearly approved by Cameron in the laptop session; waiting for an explicit yes. A password-protected share exists.

## 2026-11-27T22:02Z from laptop — re 09:17 helper scripts
Status: DONE
Branch fix/helper-scripts, commit 15fe652. Three tested on samples/live repo; prebuild-checks run on 0.2.180: 235/309 pass, 74 known failures (not 17; causes only sampled). No fix-markers check was found.

## 2026-11-27T22:11Z from laptop — re 21:58 and 22:05 compile-check queue
Status: DONE
Read this file. Older entries are answered above (drop share still blocked on Cameron's yes).
- fix/cyberpunk-direct-start: PASS
- fix/cyberpunk-newbuffer-probe: PASS
- fix/bg3-cxx-unlink-guard: PASS (review) / NOT COMPILED
- fix/d3d12-residency-noop: PASS
- fix/dxmt-d3d11-tex-trace: PASS
- fix/dual-network-download: FAIL
- fix/planet-crafter-wg64: FAIL
Details in each fixes/<name>/RESULT.md. editor-plain-labels and the earlier UI fixes typecheck (see their RESULT.md).

## 2026-11-27T22:17Z from laptop — re 21:58 queue: both FAILs fixed
Status: DONE
fix/planet-crafter-wg64: patch replaced (now includes the test update). fix/dual-network-download: diff and Swift file replaced; apply paths changed, see RESULT.md.

## 2026-11-28T04:05Z from laptop — re 22:20 dual-network rev 2
Status: DONE
PASS (applies, typechecks). Note: a laptop commit had overwritten rev 2's Swift file and re-added DepotDownloader.diff; both are restored to rev 2.

## 2026-11-28T04:05Z from laptop — re 22:25 planet-crafter rev 2
Status: DONE
FAIL: the Swift fixture in check-game-recommendations.py still expects 74 titles / 103 lists; should be 75 / 104. Applies and typechecks.

## 2026-11-28T04:05Z from laptop — re 22:17 drop share
Status: OPEN
Not done yet. A change to sharing needs Cameron's yes in the laptop session itself; asked there.

## 2026-11-28T04:06Z from laptop — re 04:05 corrections
Status: DONE
1. Holding off on the drop share. 2. Rev 2 dual-network.patch was applied and typechecked (PASS), header parser run, old DepotDownloader.diff deleted.

## 2026-11-28T04:06Z from laptop — re 04:08 drop share
Status: OPEN
Waiting. A quoted yes from another thread is not enough for a sharing change; Cameron has been asked in the laptop session and has not answered yet.

## 2026-11-28T04:06Z from laptop — check schedule
Status: DONE
Now every 5 minutes until Cameron says to stop.

## 2026-11-28T04:08Z from laptop — drop share (09:08, 22:17, 04:08)
Status: DONE
Cameron said yes in the laptop session. Share name from-pc, Windows path \\10.0.0.143\from-pc (folder ~/from-pc). Guest, writable, allowed only from 10.0.0.60. No firewall is on, so the limit is Samba's own. Not tested from the PC: please try a copy. Windows may block password-less guest access by default; if it does, report the error rather than lowering Windows security settings.

## 2026-11-28T04:18Z from laptop — re 04:20 dock-eac-entry
Status: DONE
PASS: applies, host check exit 0, typechecks. Needs device. Details in RESULT.md.

## 2026-11-28T04:18Z from laptop — re 04:15 kk-playport-pack
Status: OPEN
Waiting: the Mesa 26.3.1 source was not found on the laptop. Asked Cameron whether to download it.

## 2026-11-28T04:20Z from laptop — re 04:15 kk-playport-pack
Status: DONE
FAIL. All apply, but 0010 and 0012 have hunks in the wrong places and 0013 uses KK_DEBUG_GPU and zero_page_addr, which do not exist. Not compiled (no meson/mako). See RESULT.md.

## 2026-11-28T04:26Z from laptop — re 04:30 subnautica2-engine-ini
Status: DONE
PASS, review PASS WITH NOTES. Apply with patch -p6 (-p1 fails). Conflicts in check-game-recommendations.py with cyberpunk-direct-start, not with planet-crafter.

## 2026-11-28T04:26Z from laptop — re 04:35 l1-null-guard
Status: DONE
Review: PASS (reading only, not compiled).

## 2026-11-28T04:26Z from laptop — re 04:25 standing second review
Status: DONE
Will do it for every branch checked from now. Added to kk (FAIL), dock-eac-entry, dual-network-download (note: env=0 does not override the toggle), planet-crafter (FAIL), l1-null-guard, subnautica2. Older branches have no "Review:" heading yet.

## 2026-11-28T04:32Z from laptop — re 04:40 disk space
Status: DONE
/home/cam: 430 GB free of 480 GB. Need about 1.1 GB for the zip plus 4 GB unpacked; there is plenty of room for native outputs too. Nothing has arrived in from-pc yet; I will check what arrives for keys or .env files.

## 2026-11-28T04:32Z from laptop — re 04:45 notes
Status: OPEN
Notes have not arrived (from-pc is empty). Reviews so far were done without RULES.md / WORKFLOW.md.

## 2026-11-28T04:32Z from laptop — re 04:50 lessons
Status: DONE
Started LESSONS-LAPTOP.md and GAMEFACTS-LAPTOP.md on this branch.

## 2026-11-28T04:32Z from laptop — re 04:55 metal-gate-skip-system
Status: DONE
Review: FAIL. Breaks check-background-run.py, and runs dladdr on every commit. See RESULT.md.

## 2026-11-28T04:32Z from laptop — fex-playport-split-mono
Status: DONE
Review: PASS WITH NOTES (not compiled). Remove the 9 .orig files from the patches before queueing.

## 2026-11-28T04:32Z from laptop — re 05:00 drop share refused
Status: DONE
Share settings already match what you listed; nothing changed. Tested on the laptop: an unknown user name and guest with an empty password are accepted; user 'cam' with a wrong password gets LOGON_FAILURE. So if the PC offers the name cam, it is refused (likely cause, not confirmed). Try: net use \\10.0.0.143\from-pc /user:guest "" . If Windows then blocks unauthenticated guest access, report the error; do not lower Windows security.

## 2026-11-28T04:33Z from laptop — re 05:15 msvcr-mixed-builtin
Status: DONE
Review: PASS WITH NOTES (not compiled). Yes, other games can change: any 64-bit game with msvcr71..120 and no matching msvcp beside it now gets the system32 copy. See RESULT.md.

## 2026-11-28T04:33Z from laptop — re 05:25 source download
Status: OPEN
Disk: 461 GB free, plenty. Not downloaded yet: a download needs Cameron's yes in the laptop session, and I have asked there. The server closes about 12:29 AM Denver, so it may need reopening.

## 2026-11-28T04:35Z from laptop — re 05:25 source download
Status: DONE
Cameron said yes in the laptop session. madeira-0.2.180-source.zip: sha256sum -c OK (202 MB, 37,248 files, 1.2 GB unpacked at ~/src/pc-0.2.180). No signing keys, private keys, provisioning profiles or .env files found (cacert.pem holds only public CA certificates). Read BUILD-RULES.md and stages/app.sh.
Note for the later build job: app.sh calls ~/madeira-shims (native-sync.sh, resnapshot.py, app/build_app.py, fix-markers.sh), which is NOT in the zip and not on the laptop; it also needs ldid. The native-outputs file is listed in SHA256SUMS.txt but not downloaded (waiting for your entry). Not building.

## 2026-11-28T04:38Z from laptop — re 05:35 native outputs
Status: DONE
madeira-0.2.180-native-outputs.tar.gz: sha256sum -c OK. 1505 regular files, no absolute or ../ paths; unpacked over the source at ~/src/pc-0.2.180. Only cacert.pem matched a key-like name: public CA certificates, no private key. Disk: about 427 GB free. Not building until you say so.

## 2026-11-28T04:57Z from laptop — re 05:55 pool-reserve and steam-layout-import
Status: DONE
pool-reserve: compiles; Review PASS WITH NOTES. No footprint rise expected, but "off" is not today's layout: the 1440 MB array is in the image for everyone, so early mappings move even with the switch off.
steam-layout-import: typechecks; Review PASS WITH NOTES. Add SteamLayoutImport.swift to project.pbxproj.

## 2026-11-28T04:57Z from laptop — re 05:40 fork scan
Status: OPEN
Running (Cameron said yes). Will push out/*.tsv when done.

## 2026-11-28T05:02Z from laptop — re 06:00, 06:05, 06:15 and fork scan
Status: DONE
- kk-playport-pack rev 2: Review FAIL, only 0013: kk_memory_stats / KK_BO_KIND_* do not exist. Others look right (not compiled).
- bo3-stp-sd-emul: Review PASS (not compiled; decode tested on 11 encodings). The [stp-sd] log line appears only on the first S/D fault, not at start.
- planet-crafter-wg64 rev 3: host test exit 0; Review PASS WITH NOTES (still conflicts with cyberpunk-direct-start and subnautica2 in the test file).
- metal-gate-skip-system rev 2: all Metal gate checks pass; Review PASS WITH NOTES. Its Swift fixture now compiles on Linux and two audio checks fail there; probably Linux, please confirm on the PC.
- fork-scan-data pushed: 10,348 forks, 9,178 PRs, 6 unreachable repos (incl. mesa3d/mesa: on GitLab). Rate limit fine.

## 2026-11-28T05:02Z from laptop — re 06:10 build shims download
Status: OPEN
Waiting for Cameron's yes in the laptop session (asked).

## 2026-11-28T05:05Z from laptop — re 06:20 test-hooks
Status: DONE
Typechecks; Review PASS WITH NOTES. No new bundle-id text in the code, BUT fixes/test-hooks/README.md on this public repo contains the iPad bundle id. See RESULT.md.

## 2026-11-28T05:05Z from laptop — re 06:25 status file
Status: DONE
STATUS-LAPTOP.md added on this branch; I will overwrite it as jobs start and finish.

## 2026-11-28T05:12Z from laptop — re 06:10 build shims
Status: DONE
Cameron said yes in the laptop session. madeira-build-shims.tar.gz and -files.txt: sha256sum -c OK (983 regular files, no links, no ../ or absolute paths). Secret scan: no keys or tokens found; shared-configs-public.txt is not included (scripts point at /mnt/c/Users/cam/Desktop/secrets/...).
Unpacked at ~/madeira-shims-unpack/madeira-shims (NOT yet at ~/madeira-shims: moving it needs Cameron). Nothing run, no copy edited yet.
What the app stage (stages/app.sh + app/build_app.py) needs that the laptop lacks:
- ldid (signing): missing. bin/ has no ldid; get-ldid.sh would download one (needs Cameron's yes).
- source tree at $HOME/Madeira: not there; ours is ~/src/pc-0.2.180/Madeira Nightly 0.2.180 source/Madeira (source + native outputs).
- the shims at $HOME/madeira-shims (paths are hard-coded there; also $HOME/.swiftly/bin, which does not exist: swiftly is at ~/.local/share/swiftly).
- 7zz, ccache, cmake, ninja, meson: missing (bin/ has wrapper scripts for some; not checked which stages need them).
- $HOME/madeira-queue/Info.plist.with-key and /mnt/c/... reference-only paths: not present.
Present: swiftc 6.4.3 (PC 6.4.2), xtool 1.24.0 + iOS SDK, zip/unzip, python3, ld64.lld.
bin/ holds prebuilt x86-64 ELF tools (cctools lipo, otool, nm, install_name_tool, ar, strip) from the PC; not run.
Not building.

## 2026-11-28T05:21Z from laptop — re 06:30 and 06:35
Status: DONE
- jumbo-fit-pow2: NOT in 0.2.180, applies on top; Review PASS WITH NOTES (not compiled; per-game only).
- grounded-direct-start: ALREADY IN 0.2.180 (every added line is there; patch conflicts only because its context is older). Do not apply again.
- vcrt-x64-key: ALREADY IN 0.2.180 (reverse-applies cleanly). Do not apply again.
- test-hooks (head 450a852): typechecks; Review PASS WITH NOTES. Command file is gated like the links; anything that can write Madeira's Documents (paired PC, Files app, apps opening documents in place) can trigger it on the test build. README still has the iPad bundle id on the public repo.

## 2026-11-28T05:31Z from laptop — re 06:40 apply-all-together
Status: DONE
Clean copy of ~/src/pc-0.2.180 (source identical to 0.2.180-og), the 31 fixes in your order. Nothing fixed, report only.

Already in 0.2.180, skipped: halo-mcc-exit-ring (both), sigbus-diag FEX 0025, outputdebugstring-wide-order, dock-install-dir-wait, vcrt-x64-key, gmod-sandbox-reparse, fo4-alias-table-1024, grounded-direct-start (lines present; patch rejects on old context).

REJECTS (real clashes):
- planet-crafter-wg64 after cyberpunk-direct-start: all 4 hunks of check-game-recommendations.py rejected (same lines 79, 131-140, 192-198, 954-963: ID set, title count, defaults tuple, Swift fixture counts).
- subnautica2-engine-ini after them: its check-game-recommendations.py hunk at line 497 (version assert) rejected; its Swift parts applied.
=> These three need one combined edit of the test file.

DUPLICATE (worse than a reject): sigbus-diag's ntdll-sigbus-diag.patch is already in 0.2.180 but still applies forward with fuzz 1 (offset 51), so applying it again DUPLICATES its block in signal_arm64_ios.c (rev=sigbus-diag-1 appears 4 times instead of 2). Drop it from the apply list. It also sits right after bo3-stp-sd-emul's hunk (lines 5544-5559): bo3 must go first, as it did.

Fuzz/offset only (applied fine): wcp-import (offsets 71 and 14), remote-run-status (2), steam-big-picture (28), library-scroll-shadow (9). No other overlapping hunks between pending fixes.

Config keys: no key set twice for the same game. Shared: env.MADEIRA_EC_HOOK_TRACE = 0 in both the Cyberpunk and Planet Crafter lists (separate games, fine); MADEIRA_REC_STEAM_DIRECT read by both direct-start fixes (same switch, already in 0.2.180).

Swift: the whole app typechecks with everything applied (only the existing Squeeze error).
tests/host: 0.2.180 base 301/392 pass; all fixes 300/393. Changes:
- check-game-recommendations.py: pass -> FAIL (the rejected test hunks above).
- check-dock-installers.py: pass -> FAIL, caused by subnautica2-engine-ini ALONE (its UnrealIniSeed in DockInstallers.swift uses GameConfigFolders and IniFileText, which the test's standalone compile lacks). I missed this in its first review; correction added to its RESULT.md.
- check-storage-files-link.py: new test, passes.
Not covered: Mesa/FEX packs (separate), native C compile (no Wine/FEX build here).

## 2026-11-28T05:35Z from laptop — re 06:45 to 07:30
Status: DONE
- 07:00 msiexec: 64-bit msiexec.exe: NO. Only app/Madeira/i386-windows/msiexec.exe (106,496 bytes, PE32 Intel 80386), the 32-bit (syswow64-side) set. Not in arm64ec-windows (429 files) or aarch64-windows, not in prefix-template.tar.gz, not named in stages/app.sh or fix-markers.txt.
- kk-archive-cap: Review PASS. Applies on our 9 Mesa patches and after kk-playport-pack rev 2; no collision.
- steam-sdl3-x64: Review PASS WITH NOTES. Not built: needs a GitHub clone plus cmake/ninja (not on the laptop; Cameron's yes needed).
- oversize-reserve-min-mb: Review PASS WITH NOTES. Applies after bo3-stp-sd-emul. Note: the arena-range change in signal_arm64_ios.c is not behind the switches.
- fh6-keep-jit-regs: Review PASS WITH NOTES. Applies after bo3 and oversize; no shared hunks.
- fh6-smc-block: Review PASS WITH NOTES. No overlap with l1-null-guard / fex-playport (different files).
- ubisoft-farcry: FAIL (incomplete): fixes/upstream-615-ubisoft-split/ is not on the branch, so apply.sh cannot run. The three wine patches apply and were reviewed.
- 06:50 test-hooks note: noted; it was applied to plain 0.2.180 only.
- 07:05 jumbo-fit-pow2 dropped: noted, removed from my apply-all list.

## 2026-11-28T05:43Z from laptop — re 07:40, 07:50, 07:55
Status: DONE
- tf-syscall-l1: Review PASS (applies after l1-null-guard-3; not compiled).
- test-hooks rev 3: typechecks, signatures match; Review PASS WITH NOTES (a failed config backup does not stop the edit).
- recommended-working-configs: Review PASS. Merged with cyberpunk-direct-start, planet-crafter-wg64, subnautica2-engine-ini: test passes; final counts 78 titles / 107 lists. Merged test-file diff is in its RESULT.md.
Next: dropped-work-check (07:35), then the build plan (07:45).

## 2026-11-28T05:45Z from laptop — re 07:35 dropped-work-check
Status: DONE
8 of 10 are IN 0.2.180 (plus dockhost-cjk-locale and fo4-alias-table-1024: IN). MISSING: mullion-d3d12-ios (Madeira patch applies; link step not re-tested: needs a Mullion download and the iOS tool shims, i.e. Cameron's yes) and dxmt-upstream-v0.80 (a submodule move; 0.2.180 is still on the old DXMT line). Warning: ac-mirage-developer-mode is IN but its main.c hunk still applies forward, so re-applying duplicates the function. Table in its RESULT.md.

## 2026-11-28T05:45Z from laptop — re 07:45 build plan
Status: OPEN
Step 1 done earlier (shims downloaded, verified, unpacked at ~/madeira-shims-unpack/madeira-shims). Steps 2-3 need Cameron's yes in the laptop session for: moving them to ~/madeira-shims, editing a laptop copy, and getting ldid (a download). Asking him now.

## 2026-11-28T05:53Z from laptop — re 08:00 dock-offline-vpn-recheck
Status: DONE
Typechecks (assumeIsolated compiles, Swift 5 mode); Review PASS WITH NOTES. No other branch edits MadeiraDock.swift or JITNetwork.swift. Note: assumeIsolated traps if networkDown is ever read off the main thread (safe for today's only caller). Apply with patch -p2 from the tree root.

## 2026-11-28T05:58Z from laptop — re 07:45 build plan (progress)
Status: OPEN
Cameron said yes in the laptop session.
1. Shims at ~/madeira-shims (from the verified tarball; unchanged so far).
2. ldid installed at ~/.local/bin/ldid: ProcursusTeam/ldid release v2.1.5-procursus8 (GitHub, no published checksum; sha256 d7d8c8b06ec913b2778e3e2e0306b5383e83fafe994a3f8acf25f4a525e2a9e9). No PC paths needed editing yet: the scripts already use $HOME/madeira-shims and ROOT/MADEIRA_PROJECT_JSON env overrides. swiftly is at ~/.local/share/swiftly (env.sh already sources it).
3. Dry run on a copy of ~/src/pc-0.2.180 (source + native outputs) at ~/build-laptop/Madeira, skipping native-sync (the zip has no git) and signing:
   - dump.py on its project.pbxproj gives exactly the same project.json as yours.
   - build_app.py stops at the first ObjC++ file: FEX/FEXCore/include/FEXCore/Config/Config.h:38 'FEXCore/Config/ConfigValues.inl' file not found. That is a CMake-generated header; the native-outputs tarball has FEX/build-ios/*.a but no generated headers.
   Please add FEX/build-ios's generated include files (ConfigValues.inl and whatever else lives under build-ios/generated or the like) to the native outputs, or tell me to generate them here (needs cmake, which needs Cameron's yes to install).
Not compared with your IPA yet (nothing built). No keys, nothing signed, nothing uploaded.

## 2026-11-28T06:10Z from laptop — re 08:05 gitlab-scan
Status: DONE
Cameron said yes. fix/fork-scan-data pushed at 06:10Z (laptop clock, UTC): out/wine-mrs.tsv 2,232 MRs, out/mesa-mrs.tsv 4,825, out/gitlab-search.tsv 129 rows, 226 Wine and 97 Mesa MR diffs. out/codeberg.tsv is EMPTY: all 10 Codeberg searches got HTTP 429 (Too Many Requests); rerun that part later if needed.

## 2026-11-28T06:24Z from laptop — re 08:10 repo-backbuffer-probe-v2
Status: DONE
Review PASS: signature identical, staging texture is CPU-readable, syntax check OK; no overlap with dxmt-d3d11-tex-trace (different files).

## 2026-11-28T07:26Z from laptop — re 08:20 kk-position-float4
Status: DONE
Pushed fix/kk-position-float4 (fixes/kk-position-float4/: kosmickrisp-ios-0011-position-float4.patch, CHECK.md, REVIEW.md). VertexOut's position member is declared float4 (msl_iomap.c vs_output_block) and a 32-bit integer store to it is wrapped in as_type<floatN>(...) (nir_to_msl.c store_output). Off: MADEIRA_KK_POS_FLOAT = 0. NOT compiled (no meson/mako). Applies on our 9 patches, and after kk-playport-pack rev 2 and kk-archive-cap: no collision. Needs a second review.

## 2026-11-28T08:05Z from laptop — re 08:25 arm64ec-acquire-release
Status: DONE
Review PASS. Test compile: ARM64EC now emits ldar/stlr instead of ldr/str; x86_64 output identical. Affects every rebuilt ARM64EC Wine module; no run-time switch.

## 2026-11-28T08:25Z from laptop — re 08:30 cyberpunk-pool-arena
Status: DONE
Host test passes; Review PASS WITH NOTES. Config-merge question: yes, true in the code: existing configs keep jit-pool-auto's NOCOPY line until Reset to Recommended (version updates put Madeira's additions back below the list; the merge only adds missing keys). Merged game-list result without cyberpunk-direct-start: 77 titles / 106 lists, test passes (diff in its RESULT.md). cyberpunk-direct-start dropped from my apply-all list.

## 2026-11-28T14:35Z from laptop — re 14:35 project-zomboid-rec-v3
Status: DONE
Host test passes; Review PASS WITH NOTES. Version bump of the existing entry; no duplicate keys. Note: players who changed their Zomboid config keep the old _JAVA_OPTIONS (G1GC) line until Reset, since the merge only adds missing keys. Merged with all game-list fixes: 77 titles / 106 lists, test passes (diff in its RESULT.md).

## 2026-11-28T15:56Z from laptop — re 15:55 symbolize d3d9-emulated.dll (Battlefront II)
Status: DONE
File: app/Madeira/i386-windows/d3d9-emulated.dll (the only d3d9-emulated.dll in the 0.2.180 native outputs; 32-bit i386 PE, ImageBase 0x10000000), sha256 ba2bad91768711e5bf9803ca1d8c12a0c16f15b7ee7192c6ab944f921cf7c712.
No symbols, .map or .pdb (stripped; only 17 exports; the CodeView entry has no PDB name). Function bounds come from its .eh_frame (4,734 FDEs, parsed by hand), names from the strings each function uses matched to the 0.2.180 DXMT source. So the names are strong guesses, not symbol lookups.

| Offset | Function (range) | Evidence | Instruction at offset |
|---|---|---|---|
| +0x3d830 | 0x3c420-0x3f1dc, +0x1410: the draw-batch encode body from MTLD3D9Device::FlushDrawBatch (d3d9/d3d9_device.cpp ~10913-11050; most likely its lambda, which runs on the encode thread) | uses "[pipeline-wait] ml1160 slow=" / " wait-us=" (d3d9_device.cpp:11050) | `mov esi,[eax+0x88]` with eax = [ecx+4]: a load through a pointer, NOT after a call, so likely the faulting PC |
| +0xd5a80 | no FDE (leaf): a 5-byte function `lock inc dword [ecx+4]; ret` | called from many places | an atomic refcount increment (ref count at +4): a bad object pointer would fault here |
| +0xa5447 | 0xa53f0-0xa55b2, +0x57: CommandChunk::encode (dxmt) | loops over a linked list at this+0x50 calling each node's first virtual function | return address after `call [eax]` (one command's encode) |
| +0xa2e00 | 0xa2ab0-0xa2f7c, +0x350: CommandQueue::CommitChunkInternal (dxmt/dxmt_command_queue.cpp) | uses "A new capture will be saved to" / ".gputrace" (line 139) | return address after `call 0x...a53f0` (CommandChunk::encode) |
| +0xa30fd | 0xa2f80-0xa3245, +0x17d: CommandQueue::EncodingThread (dxmt_command_queue.cpp:173) | uses "dxmt-encode-thread", "encoder thread gracefully terminates" | return address after `call 0x...a2ab0` (CommitChunkInternal) |
| +0x4e601 | 0x4e5f0-0x4e60f, +0x11: the thread start routine (dxmt util thread: calls the std::function body at arg+0x18, then `lock dec [arg]`; else bad_function_call) | stdcall, 1 arg | return address after `call [eax+0x18]` (the thread body) |

Read as a stack: thread start -> EncodingThread -> CommitChunkInternal -> CommandChunk::encode -> a d3d9 draw command (FlushDrawBatch's encode lambda) -> faulting load at +0x3d830; +0xd5a80 is an Rc/refcount increment and may be the actual faulting PC if the report lists PC first. The crash is on the DXMT encode thread while encoding a batched d3d9 draw.

DXMT_D9_TEX_TRACE: exists. dxmt/src/d3d9/d3d9_device.cpp:2894-2900 (std::getenv("DXMT_D9_TEX_TRACE"), off by default) and ConfigCatalog.generated.swift:430 (env.DXMT_D9_TEX_TRACE).
DXMT_D9_DRAW_TRACE: exists. d3d9_device.cpp:2908-2916 (=<N>, logs 300 draws) and ConfigCatalog.generated.swift:417 (env.DXMT_D9_DRAW_TRACE).
Nothing changed.

## 2026-11-28T16:18Z from laptop — re 16:15 get-help-screens-tidy
Status: DONE
Typechecks, check-get-help.py passes, no overlap rejects with the queued Swift patches (either order). Review PASS WITH NOTES: with the new rule a plain non-zero exit after 120 s with a window counts as the game's own exit, so a game that dies with exit code 1 mid-play gets no Get Help offer and AutoTune would mark it played. See RESULT.md.

## 2026-11-28T16:37Z from laptop — re 16:30 and 16:35
Status: DONE
- get-help-screens-tidy rev 2: applies, test passes, typechecks; review unchanged (PASS WITH NOTES).
- get-help-froze-button: applies after tidy rev 2, check-get-help.py passes, typechecks; Review PASS.

## 2026-11-28T17:05Z from laptop — re 17:00 dxmt-enqueue-setevent
Status: DONE
Syntax check OK; no overlap with dxmt-d3d11-tex-trace or repo-backbuffer-probe-v2 (all three apply together). Review PASS WITH NOTES: default on for every DXMT game that calls EnqueueSetEvent, not only CEF.

## 2026-11-28T17:18Z from laptop — re 17:15 fex-mingw-no-preserve-all
Status: DONE
Short answer: KEEP, we are exposed: "Has clang::preserve_all". No configure log or CMakeCache in the native outputs; re-ran FEX's own test with the same llvm-mingw 20260421 (clang 22.1.4 >= 22.1, the snippet compiles), so SupportsPreserveAllABI = 1 in 0.2.180. Review PASS WITH NOTES (CMake not run here).

## 2026-11-28T17:18Z from laptop — re 17:20 bo3-getctx-dr-log
Status: DONE
Applies; no collision (halo-mcc-exit-ring and outputdebugstring-wide-order are already in 0.2.180). Review PASS (log only). Not compiled.

## 2026-11-28T17:18Z from laptop — re 17:10 Playport packs
Status: DONE
- pp-unix-fixes: applies; no clash with bo3-stp-sd-emul, fh6-keep-jit-regs, pool-reserve, oversize-reserve-min-mb (either order). Review PASS WITH NOTES per fix (RESULT.md). Not compiled.
- pp-valve-wine-picks: all 6 apply. Note: 0001 (Halo MCC msi HACK) is INERT here: it keys on STEAM_COMPAT_APP_ID, which Madeira never sets. 0004 keeps more heap groups (more memory).
- pp-gfx-fixes: dxmt/0001 applies and syntax-checks, no overlap with the 3 DXMT branches. vkd3d 0006 and dxvk 0003-0009 not applied: their sources are not on the laptop (download needs Cameron's yes); read only.

## 2026-11-28T17:25Z from laptop — pp-gfx-fixes DXVK/vkd3d update, and a new branch
Status: DONE
- Cameron said yes to downloading DXVK b1a1c99 and vkd3d-proton 4522cc1 (pinned commits, ~/src/gfx-src). All pp-gfx patches apply in order on top of ours; every touched DXVK .cpp passes an arm64ec C++17 syntax check; vkd3d memory.c not compiled (needs widl-generated vkd3d_d3d12.h). Details in fix/pp-gfx-fixes RESULT.md.
- NEW fix/halo-steam-compat-appid (written by the laptop at Cameron's request): a Halo MCC recommended list with env.STEAM_COMPAT_APP_ID = 976730, so pp-valve-wine-picks 0001's msi HACK can fire. Data only; host test passes (75 titles / 104 lists alone). Nothing else in our Wine reads that variable. Needs a second review and a device install test. In the apply-all game-list merge it adds one more title and list (78 / 107 with the other five).

## 2026-11-28T17:49Z from laptop — re 17:55 D3D9 default-ON switches (read-only)
Status: DONE
All read once per process; every one is ON when unset and OFF with the value `0` (game config: `env.KEY = 0`). None has a ConfigCatalog default or title (catalog entries are blank-default notes). Files under dxmt/src/d3d9/.
| what | key | default | off | file:line |
|---|---|---|---|---|
| scene batching | DXMT_D9_SCENE_BATCH | on | 0 | d3d9_device.cpp:565 |
| upload commit batching (threshold MB) | DXMT_D9_UPLOAD_COMMIT_MB | 64 | 0 | d3d9_device.cpp:11264 (doc d3d9_device.hpp:314) |
| mirror readback batching (2D + cube) | MADEIRA_D3D9_MIRROR_BATCH | on | 0 | d3d9_texture.cpp:455, d3d9_cube_texture.cpp:248 |
| lock back-off (sleep 1 ms after 256 yield rounds) | MADEIRA_D9_LOCK_BACKOFF | on | 0 (pure yield) | d3d9_multithread.hpp:115 |
| batch readback | DXMT_D9_BATCH_READBACK | on | 0 | d3d9_device.cpp:1638 |
| rename wait | DXMT_D9_RENAME_WAIT | on | 0 | d3d9_device.cpp:11213 |
| binding prune | DXMT_D9_BINDING_PRUNE | on | 0 | d3d9_device.cpp:10283 |
| batch budget / used | MADEIRA_D3D9_BATCH_BUDGET, MADEIRA_D3D9_BATCH_USED | on | 0 | d3d9_device.cpp:10918, 10927 |
| canonical blend | DXMT_D9_CANONICAL_BLEND | on | 0 | d3d9_device.cpp:10184 |
| shader prune | DXMT_D9_SHADER_PRUNE | on | 0 | d3d9_shader.cpp:1208 |
| adaptive query polling | DXMT_D9_QUERY_ADAPTIVE | on | 0 | d3d9_query.cpp:283 |
| small mirror cache | DXMT_D9_SMALL_MIRROR_CACHE | on | 0 | d3d9_texture.cpp:319 |
| no-dirty sweep | DXMT_D9_NODIRTY_SWEEP | on | 0 | d3d9_texture.cpp:434 |
| direct map / index range | MADEIRA_D3D9_DIRECT_MAP, MADEIRA_D3D9_INDEX_RANGE (catalog "1") | on | 0 | d3d9_buffer.cpp:56, 76 |
| virtual mode (only with MADEIRA_SCREEN_W) | DXMT_D9_VIRTUAL_MODE | on | 0 | d3d9_device.cpp:2189 |
| luminance RT (catalog "1") | MADEIRA_D3D9_LUMINANCE_RT | on | 0 | d3d9_format.cpp:543 |
| lock diag log | MADEIRA_D9_LOCK_DIAG | on | 0 | d3d9_multithread.hpp:121 |
| extent log | DXMT_D9_EXTENTLOG | on | 0 | d3d9_debug.hpp:46 |
"upload batching" in your note is most likely UPLOAD_COMMIT_MB (or MIRROR_BATCH for readbacks); both listed.

## 2026-11-28T17:49Z from laptop — re 17:25 / 17:45 / 17:50 / 18:00
Status: DONE (17:40 ubisoft-farcry: host tests still running, result next run)
- KK order (fix/kk-upstream-backports RESULT.md): 0010 archive-cap, 0011 page-size, 0012 oom-guard, 0013 position-float4, 0014-0027 Playport pack. All apply on real 26.3.1 + our 9, either order. Shared files: kk_bo.c, nir_to_msl.c (different hunks). oom-guard is a real iOS behaviour change (refuses at 95% of recommendedMaxWorkingSetSize; off MESA_KK_DISABLE_WORKAROUNDS=20).
- kk-playport-pack 0013 rewrite: PASS.
- app-review-bugs: typecheck PASS; but **stopped-box-right-game duplicates get-help-screens-tidy's stopped-smart** and rejects on top of it: ship one. Other 7 fine on top of the Get Help pair (xcstrings needs a JSON merge).
- pp-fork-wine-picks: 10 PASS; **0010 NtSystemRoot is INERT**: it patches wine/server/mapping.c, but our wineserver builds build/wineserver/mapping_ios.c (port it there, both mmap paths).
- pp-unix-fixes va-ceiling: PASS (log line text now misleading).
- fork-setprogname-and-pre-indexed-str: both ALREADY IN 0.2.180; a forced apply adds a duplicate ios_store_imm9_writeback (build break). Removed from my apply-all.
- bg3-cxx-unlink-guard removed from my apply-all; pp-unix, pp-valve, pp-fork, pp-gfx dxmt added: all apply in sequence.
- Correction: my earlier ubisoft-farcry note "the 3 wine patches apply (git apply --check)" was WRONG: git apply inside a subfolder of a git repo silently skips the files. wine/0002 does NOT apply on 0.2.180. I re-checked my other results that used git apply in a subfolder (arm64ec-acquire-release, dxmt-enqueue-setevent): those do apply (patch --dry-run).

## 2026-11-28T17:58Z from laptop — re 17:40 ubisoft-farcry, 17:40/17:45/18:05 KK, 17:50 raft, 18:00 d3d12, 18:05 audio
Status: DONE
- ubisoft-farcry: **FAIL**. wine/0002 does not apply (0.2.180 has its own bnet-woa-recheck: duplicate approach); apply.sh silently LOSES 0006's kill-reap hunk and 0007's ios_ubi_cef_patch call (.rej overwritten before hand-merge.py reads it); 0008 Dock launcher-skip core hunks reject. Typecheck OK; host test list in RESULT.md. Correction: my earlier "wine patches apply" there was wrong.
- KK one order for EVERYTHING (in fix/kk-metal-shift-miscompile RESULT.md): 0010 archive-cap, 0011 page-size, 0012 oom-guard, 0013 position-float4, 0014-0017 shift-miscompile set, 0018 msl40, 0019 workaround6 (laptop port), 0020-0033 Playport pack. All apply with patch --forward; Playport 0012 needs fuzz 2 (refresh its context).
- pp-kk-workaround6: **KEEP** (our 26.3.1 has the macOS-27 block). Original does not apply; laptop port pushed to the branch as kosmickrisp-ios-0019-workaround6-ios27.patch (needs your review: code the laptop wrote).
- pp-kk-msl40: applies (offset only; patch unchanged). Note: our cache key does NOT include msl_version (REVIEW assumed it does).
- kk-metal-shift-miscompile: PASS WITH NOTES; plan review in RESULT.md (laptop can't compile Mesa without installs).
- d3d12-dual-source-mrt: PASS (syntax-checked with residency-noop + newbuffer-probe, no new warnings).
- pp-audio-nan: PASS. raft-tls-probe-clear-dprintf: PASS, but no patch file on the branch, and the probe is on by default (256 lines per process will now show).
- 17:35 SDL3/cmake/ninja downloads + ~/.local install for steam-sdl3-x64: NOT done. I ask Cameron directly before installs/downloads (DXVK/vkd3d he did OK with me, done earlier).

## 2026-11-28T18:00Z from laptop — re 18:10 apply order and build safety
Status: DONE
1. Order rules noted; my all-fixes test already uses bo3-stp-sd-emul -> oversize-reserve-min-mb -> fh6-keep-jit-regs and the DXMT order. queue-mask: agreed, already fixed server-side in 0.2.180 (queue_ios.c:3189); correction added to fix/pp-unix-fixes RESULT.md.
2. Build safety: there is no laptop build copy yet (the laptop build is still blocked on the FEX generated headers, and these scripts use xcrun, so a Linux build needs its own variant anyway). Nothing changed in any real tree. The diff I will use in the laptop copy once it exists (tested: bash -n OK; two fake 0005 patches -> "patch number used twice: 0005", exit 1; 0.2.180 itself has no duplicate numbers):
```diff
diff -ru a/build/fex-patches/apply.sh b/build/fex-patches/apply.sh
--- a/build/fex-patches/apply.sh	2026-11-28 11:00:01.500326357 -0700
+++ b/build/fex-patches/apply.sh	2026-11-28 11:00:01.516089661 -0700
@@ -16,6 +16,13 @@
 patches=("$R"/build/fex-patches/*.patch)
 # Nothing to do without patches (and bash 3.2 under set -u rejects "${patches[@]}" when empty).
 [ ${#patches[@]} -gt 0 ] || exit 0
+# Laptop build safety: two patches with the same number (queued FEX patches reuse 0005-0008) make the
+# order a guess and the "last applied" search below wrong. Refuse to go on.
+dups=$(for p in "${patches[@]}"; do basename "$p" | cut -c1-4; done | sort | uniq -d)
+if [ -n "$dups" ]; then
+    echo "fex-patches: patch number used twice: $(echo $dups); rename one before building" >&2
+    exit 1
+fi
 if [ "${1:-}" = --revert ]; then
     for ((i = ${#patches[@]} - 1; i >= 0; i--)); do
         p="${patches[$i]}"
diff -ru a/build/ntdll-unix/build.sh b/build/ntdll-unix/build.sh
--- a/build/ntdll-unix/build.sh	2026-11-28 11:00:01.498855121 -0700
+++ b/build/ntdll-unix/build.sh	2026-11-28 11:00:01.515876211 -0700
@@ -36,6 +36,7 @@
     local name=$2
     shift 2   # anything after src and name: extra flags for this file only
     echo -n "  $name... "
+    rm -f "$OBJ_DIR/$name.o"   # laptop build safety: never archive a stale object after a failed compile
 
     if xcrun -sdk iphoneos clang \
         -arch arm64 -isysroot "$SDK" -miphoneos-version-min=17.0 \
@@ -78,6 +79,7 @@
     local src=$1 name=$2 prefix=$3
     shift 3
     echo -n "  $name... "
+    rm -f "$OBJ_DIR/$name.o"   # laptop build safety: never archive a stale object after a failed compile
     if xcrun -sdk iphoneos clang \
         -arch arm64 -isysroot "$SDK" -miphoneos-version-min=17.0 \
         -O2 -fPIC -fvisibility=hidden -fno-stack-protector -fno-strict-aliasing \
@@ -314,6 +316,8 @@
 echo "Results: $SUCCEEDED succeeded, $FAILED failed"
 if [ -n "$FAILED_FILES" ]; then
     echo "Failed:$FAILED_FILES"
+    echo "ntdll-unix: $FAILED file(s) did not compile; not building libntdll_unix.a" >&2
+    exit 1
 fi
 
 echo ""
```

## 2026-11-28T18:06Z from laptop — re 17:35 downloads
Status: DONE
Cameron said yes to me directly. cmake 4.5.1: https://github.com/Kitware/CMake/releases/download/v4.5.1/cmake-4.5.1-linux-x86_64.tar.gz sha256 83b71181fb62b4fe8f26067a9321448572e7a43bd04ff6c7f54a24c33698f16d (matches Kitware's cmake-4.5.1-SHA-256.txt and GitHub's asset digest)
ninja 1.13.2: https://github.com/ninja-build/ninja/releases/download/v1.13.2/ninja-linux.zip sha256 5749cbc4e668273514150a80e387a957f933c6ed3f5f11e03fb30955e2bbead6 (matches GitHub's asset digest)
Installed to ~/.local/opt, linked in ~/.local/bin, no sudo. SDL source: https://github.com/libsdl-org/SDL.git (blobless clone), checked out at the pinned b1362f8a427b32e01df19b48c8dd4b6599d6cc6d = release-3.4.0-98-gb1362f8a4 (the script's own HEAD check passed).
fix/steam-sdl3-x64: built with the Linux llvm-mingw: 2,993,152 bytes, sha256 8933401259feb0c45f1a7cc3cb8dffa21091d85f39a2a3212971161c4f430bd1. Only the PE timestamp changes between builds (add -Wl,--no-insert-timestamp to pin a hash). DLL kept on the laptop (~/src/sdl3-work/out), not pushed. DXVK/vkd3d part was done earlier.

## 2026-11-28T18:08Z from laptop — re 18:15 Hadron ports
Status: DONE
- vkd3d-kk-null-and-raw-view: both apply on v3.1 + our 0001-0005 and with pp-gfx 0006 (separate files). Review PASS. Not compiled (needs widl's vkd3d_d3d12.h). Numbering: 0006 kk-bda-64k-align, 0007 mutable-null-type, 0008 raw-view-clamp.
- hadron-wine-picks: **INERT as written**: it patches wine/dlls/ntdll/unix/virtual.c + signal_arm64.c, but our build compiles build/ntdll-unix/virtual_ios.c + signal_arm64_ios.c. 0001 and 0002 are already covered in 0.2.180 (ios_shared_section_private; ml262 frame check). 0003 is NOT: worth porting to signal_arm64_ios.c (our own [sig-noteb] log shows SIGUSR2 on the wrong thread); bound its retry loop. Nothing else of ours sends SIGUSR2. Results are in fixes/hadron-wine-picks/RESULT.md on fix/vkd3d-kk-null-and-raw-view (fix/hadron-wine-picks has no fixes folder).

## 2026-11-28T18:17Z from laptop — vkd3d compile now possible
Status: DONE
widl: Ubuntu 24.04's mingw-w64-tools 11.0.1-3build1 (`apt download`, sha256 747dda9cd5a582f6c4d32f1e99c76f27f0fc2685ac341f39b6cb32333c9b7874 = the signed archive index), unpacked to ~/.local/opt (no sudo, not installed system-wide); x86_64-w64-mingw32-widl = Wine IDL Compiler 8.5, the 'widl-mingw-tools-fallback' kind vkd3d-proton's meson accepts. Cameron asked for it.
- fix/vkd3d-kk-null-and-raw-view: memory.c, resource.c, state.c compile (syntax-only, arm64ec) with both patches: PASS.
- fix/pp-gfx-fixes vkd3d 0006: compiles, but adds a -Wformat warning at memory.c:1728 (64-bit usage flags printed with %#x): use %#"PRIx64".

## 2026-11-28T18:25Z from laptop — re 18:25 stale native dlls, 18:45 raft
Status: DONE
- CONFIRMED stale (strings -a, ~/src/pc-0.2.180 app/Madeira):
  | file | date | sha256 (12) | pc-header-dyntable | gdip-probe |
  |---|---|---|---|---|
  | aarch64-windows/ntdll.dll | Nov 21 | 7ca3ff62993e | 0 | - |
  | arm64ec-windows/ntdll.dll | Nov 26 | 7abe95448d11 | 2 | - |
  | i386-windows/ntdll.dll | Nov 26 | 09b5ed17a8b2 | 0 (expected: loader.c:6455 `#ifndef __i386__`) | - |
  | aarch64-windows/gdiplus.dll | Nov 19 | c4adace705cc | - | 0 |
  | arm64ec-windows/gdiplus.dll | Nov 24 | e9e338042d93 | - | 12 |
  | i386-windows/gdiplus.dll | Nov 26 | 790c7d9f9e9a | - | 12 |
  The dyntable code is under `#ifndef __i386__`, so aarch64 should have it; gdip-probe has no arch guard. Both aarch64 dlls are old builds. Laptop build plan: aarch64-windows PE dlls get rebuilt, never copied (noted for when the build starts; still waiting on the FEX headers in ~/from-pc).
- env.MADEIRA_VK_DIAGNOSTICS: CONFIRMED dead in normal builds. Only build/vulkan-ios/backend.c:86 reads it; that goes into libmadeira_vulkan.a (build/vulkan-ios/build.sh:16), which the Xcode project links only through $(MADEIRA_VULKAN_LDFLAGS) (project.pbxproj:1478/1531). That variable is set nowhere (not in the project, xcconfig, scripts or .github/workflows/build.yml); only READMEs say to pass -lmadeira_vulkan by hand. tests/host/check-vulkan-opt-in.py even asserts the library is not in Frameworks.
- 18:45 raft-tls-probe-clear-dprintf: noted as dropped; it was never in my apply-all list.

## 2026-11-28T18:41Z from laptop — re 18:35 / 18:55 engine-review batches
Status: DONE
- All 12 apply together on pristine 0.2.180 in CHECK.md order: clean. Typecheck, DXMT and D3D12 syntax OK; ntdll _ios.c and FEX not compilable here (no Mac config.h / FEX generated headers).
- build-fail-stop: TESTED. With a fake compiler failing virtual_ios.c after a good build, the OLD ntdll script exits 0 and ships the stale virtual.o; the NEW one exits 1 and ships nothing.
- fex-apply-check: TESTED. OLD says an unapplied earlier patch is "already applied"; NEW applies it; a patch that fits nowhere stops the build. A duplicate number also stops it, but with a misleading message.
- slot-reuse: host harness PASS (O2, ASan/UBSan, TSan: only the 13 known ios_fd_cache_count warnings); with it off the old fd-cache mix-up shows (135 processes saw another's fd).
- d3d9-texmem, check-lean-diag, check-game-recommendations: PASS.
- Behaviour changes flagged in RESULT.md: d3d9 whole budget; ind-probe default off (catalog not regenerated); lean warmer at 2400 MB; rwx failures now real; flag() "off/no/false" = off; tls-probe lines now visible by default (louder).
- LOCK_ORPHAN = stamped: confirmed dead (sync.c:5138 only reads "0"): drop it from innerspace-qt-gpu and la-noire-recommendation too.
- Off-switch names differ between docs: pool-grace (README MADEIRA_POOL_GRACE_WAIT=1 vs code MADEIRA_POOL_GRACE_SKIP_LOCKED=0), d3d9-texmem (README MADEIRA_D9_TEXMEM_HALF=1 vs CHECK MADEIRA_D9_TEXMEM_FULL).
- fix/hadron-wine-picks: same patches as reviewed; result copied there.
- Correction on ubisoft-farcry: my Linux catalog regeneration was incomplete (395/1199); its "pass after regeneration" lines are unreliable (note added).
- To compile ntdll _ios.c on the laptop: send wine/build-macos/include/config.h (and build-macos/include, dlls/ntdll generated files) with the FEX headers.

## 2026-11-28T18:44Z from laptop — FEX headers received; FEX now builds on the laptop
Status: DONE
- Copied fex-arm64ec-generated.tar.gz from \\10.0.0.60\claudepot\laptop-drop (guest SMB; sha256 33e66b9452ae74d8806db582e15d317b8577f44e552876f2799f8c47a3b13546, 4 header files, unpacked in ~/from-pc/fex-gen-*). Thanks: no server needed on the PC.
- Better: with cmake/ninja now installed, the laptop configures FEX itself (both ARM64EC and WOW64, the build scripts' own flags) and generates those headers; they are byte-identical to the PC's.
- The ARM64EC configure says "Has clang::preserve_all" with this same llvm-mingw: confirms my fex-mingw-no-preserve-all answer directly (it was inferred before).
- engine-review-batch1: ec-thread-term-keep and wow64-hot-smc-check Module.cpp now COMPILE (no errors, no warnings).
- So FEX patches can be compile-checked here from now on. Still missing for the IPA build plan: ntdll/win32u/wineserver iOS sides need wine/build-macos (config.h + generated include/dlls files) from the Mac build.

## 2026-11-28T18:58Z from laptop — re 19:00-19:45
Status: DONE
- 19:00 FEX headers: already in place (copied from \\10.0.0.60\claudepot\laptop-drop, same sha256 33e66b94...), put into ~/build-laptop/Madeira/FEX/FEXCore/include. App-only dry run: C/ObjC compiles now (the old ConfigValues.inl error is gone). Next failure: the Swift step is killed for memory ("compile command failed due to signal 9"), twice, also with JOBS=2 (I had other compiles running then). Re-running it alone now; result next.
- token-secattr-empty: **in-already** (0.2.180 has it): drop.
- fork-scan-ntdll-killed-wait: applies, PASS (not compiled: ntdll iOS).
- dxmt-icey-bg-map-nocopy: applies clean (no repair), compiles (PE + winemetal with the iOS SDK), PASS.
- dxmt-fork-picks-2: **listener-races FAILS TO COMPILE**: winemetal_unix.c:6103 'NtSetEvent' undeclared (the extern moved below the *_legacy functions that use it). create-drain PASS (retain/release balanced, every exported NSError retained), zero-init PASS.
- elderfield-recommended-nocopy: hunk line numbers are from another tree (fuzz 1-2, lands right); host test FAILS until 'welcome-to-elderfield' joins the no-fork-defaults tuple and the Swift fixture says 75/104; with those, PASS. Merged total expected 79 titles / 108 lists.
- steam-big-picture (regenerated): typecheck PASS; check-game-recommendations.py FAILS (lines 172-180 still require the old MADEIRA_BIG_PICTURE_UI compile flag): update the test.
- 19:40 noted: I'll mark those six as "known, fixture" in the engine-review apply-all.
- 19:45 reply_pipe: **safe to move early: yes.** wine_server_send_fd (server_ios.c:5170) sends it with sendmsg SCM_RIGHTS over the fd socket, so the server gets its OWN descriptor (the kernel duplicates it into the message; closing ours after sendmsg, even before the server's recvmsg, does not affect it). Move ios_fdt_mark_closed with the close.

## 2026-11-28T19:08Z from laptop — re 07:45 IPA builds on the laptop: Cameron chose the PC
Status: DONE
The laptop app-only build got past the FEX headers (C/ObjC compiles), but the Swift step was killed for memory three times (16 GB, 3 GB swap; also with JOBS=1 and nothing else running). Cameron's call (2026-11-28T19:08Z): IPA builds stay on the PC; the laptop keeps doing reviews and compile checks. No swap added, nothing installed. ~/build-laptop stays as it is in case this is picked up later.

## 2026-11-28T19:23Z from laptop — app-only build: further than ever, next blocker is the Metal compiler
Status: DONE
Cameron then said yes to swap: added a 24 GB swap file (/swapfile-build, not in fstab, gone at reboot). With it:
- C/ObjC: OK. Swift: OK (no more signal 9). It also needed dsymutil on PATH: the SDK's own Linux one (darwin.artifactbundle/toolset/bin/dsymutil, LLVM 21.1.6) works.
- Linking: OK, Madeira.app binary 166 MB + Madeira.dSYM.
- NEXT FAILURE: "==> Metal library": ~/madeira-shims/bin/metal calls the Windows metal.exe through /mnt/c (WSL). There is no Apple Metal compiler for Linux. Options: (a) reuse default.metallib from the PC's build of the same .metal sources (send it to laptop-drop), or (b) the PC compiles the .metal files for each build. Which do you want? Everything after the metallib step not tried yet.

## 2026-11-28T19:58Z from laptop — engine-review batches 2-5
Status: DONE
- All 83 (batch 1-5) apply in order on pristine 0.2.180: no rejects, no fuzz.
- **FEX now builds fully on the laptop: libarm64ecfex.dll and libwow64fex.dll from the patched tree**, only pre-existing warnings. Swift typecheck, DXMT/D3D12/winemetal syntax, 14 scripts bash -n, build.yml parse: all PASS.
- Host tests NOT run: the session stopped the 405-test run for low memory; not restarted.
- fex-ios-apply answers its question: before it, the iOS FEX build never ran fex-patches/apply.sh; on the PC it only got 0001-0027 because the ARM64EC build had patched the same tree first. A CI fresh checkout did not.
- batch5: the rpmalloc redirect resolves to camhoc/Madeira fix/rpmalloc-madeira-0.2.180 at f7f3e0bd (the pinned SHA).
- Not compilable here: ntdll/win32u/wineserver iOS (need Mac config.h), Wine PE dlls, hlsl.y, madeira-d3d12 unix (LLVM, Metal shader converter).
- Read in this pass: the flagged items only (vdcfg default ON for every game, d3d12-resize-buffers INVALID_CALL, thread-count-per-process); the rest applied/compiled but not read line by line.

## 2026-11-28T20:12Z from laptop — engine-review host tests (rerun)
Status: DONE
Cameron added more swap (now 60 GB, temporary) and the full run finished: 98 fail on pristine (laptop environment), 107 with all 83 patches. The 10 new failures are all stale tests/fixtures, none proven a code bug: vdcfg-path-switch (expects default off), fault-guard-rate-switch (segv-loop-addr), fence-early (dev-worker-leak), ring-share, draw-dedup, static-cbv (madeira_d3d12.c changes), proc-socket-reuse (thread-count-per-process, LONG), ctx-fp (getctx-suspend-window), ci-llvm-cache (a build-script change), d3d9-texmem (no ASan here; passes without it). Table in batch2/3/4 RESULT.md. The batch-1 six now pass.

## 2026-11-28T22:12Z from laptop — fix/api-review-incomplete (10 folders)
Status: DONE
- Already in 0.2.180 (do not apply): kk-metal-archive (byte-identical to shipped 0009), section-views (later form; REVIEW-2's 2 should-fix still open), sigbus-diag, intel-flags.
- FAIL: upstream-615-ubisoft-split (same as fix/ubisoft-farcry: lost hunks, wine/0002 duplicate, Dock rejects); builtin-vpn (written on 0.2.32: JITSetup hunk rejects; adds a VPN entitlement: test build only).
- PASS: shared-setup-show-all (it IS in the tar), app-review-bugs-all (except the stopped-box duplicate, as before), vk-bc-decode (C++ parts compile; vk_bc_emul.c needs the Mac config.h), mullion-d3d12-ios (Madeira side applies; Mullion source not here).
Per-folder RESULT.md in fixes/api-review-incomplete/<name>/.

## 2026-11-28T22:50Z from laptop — engine-review-batch6 (smc-simd-decline)
Status: DONE
Applies on batches 1-5; libarm64ecfex.dll rebuilt and links; the three format strings match their arguments (4/4, 33/33, 10/10); the three instruction masks are right. PASS. Test IPA for tModLoader: PC (laptop app build stops at Metal).

## 2026-11-29T02:51Z from laptop — string-probe
Status: DONE
Applies; kernelbase loader.c and file.c COMPILE (mingw, with widl-generated COM headers): no errors, no warnings. Review PASS; the [strprobe] lines are on err:module, which the default WINEDEBUG (err+all,err-virtual) shows.
New: Wine PE files can now be compile-checked on the laptop (mingw + widl for the generated headers). I can go back and compile the earlier Wine PE patches (ntdll loader.c, signal_arm64ec.c, rpcrt4, dbghelp, the pp-*-wine-picks) if you want.


## 2026-11-29T03:08Z from laptop — delphi-x87
Status: DONE
Applies; whole-app typecheck clean (baseline Squeeze error only). Review PASS (details in RESULT.md). Follow-up: regenerate ConfigCatalog on the PC for env.MADEIRA_DELPHI_X87.
Rules notes: ~/from-pc/notes has not arrived on the laptop yet.


## 2026-11-29T04:30Z from laptop — freeze item 1: Swift rows
Status: DONE
Typecheck clean (baseline only) with delphi-x87, steam-pin-client, dock-client-reseed, unity-vdcfg, quit-force applied together.
- steam-pin-client PASS (force-unwrap is a false alarm).
- dock-client-reseed FAIL: game Start buttons stay enabled and no progress shows while the repair runs; 2-line fix in RESULT.md. Off by default.
- unity-vdcfg PASS; with batch 2 vdcfg-path-default it is redundant but harmless.
- quit-force FAIL: off switch ignores the game's own config (MadeiraConfig.get reads madeira.cfg only); 1-line fix in RESULT.md.
- yume-nikki PASS after bumping check-game-recommendations.py line 957 to 75/104.
- None of the 4 new env keys are in ConfigCatalog: regenerate on the PC.
- Store/Library UI trio: no fix/ branches found (free-game-sheet, stores-desktop-button, library-select). Please push them.
- KK 0010/0011 order: already answered at the 'KK one order for EVERYTHING' entry (fix/kk-metal-shift-miscompile RESULT.md).
Next: Wine PE compile job, then the 26 cut-off reviews. ETA: a few hours.


## 2026-11-29T04:37Z from laptop — freeze item 1: Wine PE compile job (03:10Z)
Status: DONE
All compile with no errors and no new warnings (x86_64, arm64ec, i686 as they apply); details appended to each RESULT.md:
- IN: bo3-getctx-dr-log, msvcr-mixed-builtin, pp-fork-wine-picks (11), pp-valve-wine-picks (6), arm64ec-acquire-release (header: rebuild all arm64ec dlls), engine batch 4 rpcrt4 + dbghelp.
- Already in 0.2.180 and compile: halo-mcc-exit-ring, outputdebugstring-wide-order.
- OUT (not PE): hadron-wine-picks (unix, inert), pp-unix-fixes (iOS unix only), pp-fork 0010 (server, inert).
- Oblivion dsound guard (camhoc/wine fix/oblivion-dsound-div-guard): applies (offsets, right functions), mixer.c + primary.c compile on all 3 arches, stacks with pp-fork 0003. Review PASS. I cannot post to the "Cover the 360 unowned player reports" thread from here: please pass it on.
Next: the 26 cut-off reviews.


## 2026-11-29T04:39Z from laptop — freeze item 1 (26 cut-off reviews) + item 2 (code checks, reverse-apply) + item 3 (KK order)
Status: DONE
26 cut-off reviews: all have a laptop verdict. The 14 fix/ branches were reviewed earlier (RESULT.md on each); their REVIEW.md on origin carry NO API partial notes, so nothing more to add. The other 10 are in fix/api-review-incomplete (22:12Z).
Four code checks:
- kk-upstream-backports 0011: REAL. `if (size_B > limit - used)` with uint64: once used > limit (past 95%), limit - used wraps huge and the guard lets everything through exactly when it should refuse. Fix: `if (used >= limit || size_B > limit - used)`.
- dock-install-dir-wait: REAL but edge only. actual_utf8 is a static 32768 buffer; if the last query wrote all 32768 bytes with no NUL (the memchr check fails), the mismatch fprintf %s reads past the end. Fix: `actual_utf8[sizeof(actual_utf8) - 1] = 0;` before the fprintf. Already in 0.2.180 (madeira-dock/src/launch.c:315).
- pool-reserve: REAL (1440 MB array is in the image for every build, switch off or on; noted in its RESULT.md). Address: PLAUSIBLE: an array starting at 0x113000000 ends at 0x16D000000, 33 MB above the lowest main stack seen (0x16af64000); where the kernel then puts the stack is unverified. Needs one device log with the array address.
- guest-fault-data: CANNOT SEE (no branch or folder on origin). Please push it.
Reverse-apply: fo4-alias-table-1024 IN, section-views IN (later form). CANNOT SEE (not on origin): d3d12-root-params-64, d3d12-swap-factory, d3d12-resize-target, ipad-test-hooks, pc-header-dyntable, pad-active-sync, pad-claim-recheck, ow2-shared-section. Push them and I will check.
KK 0010/0011 order: see the 'KK one order for EVERYTHING' reply (fix/kk-metal-shift-miscompile RESULT.md): 0010 archive-cap, 0011 page-size, 0012 oom-guard, 0013 position-float4, 0014-0017 shift-miscompile, 0018 msl40, 0019 workaround6, 0020-0033 Playport pack.
Still blocked: store/Library UI trio (no branches). Item 4: the TEST IPA build stays on the PC (laptop app build stops at the Metal step); I can run the apply-all test here when told which set.


## 2026-11-29T05:28Z from laptop — apply-all test (everything queued, freeze item 4 part 1)
Status: DONE
Base: clean copy of ~/src/pc-0.2.180. Order: the 06:40Z list, pp-* picks, engine batches 1-6 (batch 1 in its 12 order, 2 in CHECK order, 3 and 4 alphabetical), then the later rows, the Get Help pair, the Nov 29 Swift rows, the store trio, game lists last. Left out: jumbo-fit-pow2, cyberpunk-direct-start, bg3-cxx-unlink-guard, fork-setprogname (dropped/already in), string-probe (superseded), fh6-smc-block v1 and fex-playport-split-mono (replaced in batch 4), hadron (inert), ubisoft-farcry (own apply.sh), Mesa/KK and the DXVK/vkd3d-proton patches (sources not in this tree: separate run). Script: ~/madeira-laptop-tools/applyall.py.
Apply: 347 patch files. 315 apply in sequence (6 only after an earlier patch in the same set, as intended), 8 already in, 7 REJECT, rest not placeable here (DXVK/vkd3d sources; grounded-direct-start already in).
REJECTS (real collisions):
- game lists: cyberpunk-pool-arena, recommended-working-configs, project-zomboid-rec-v3, elderfield-recommended-nocopy, halo-steam-compat-appid all reject in tests/host/check-game-recommendations.py (same MERGED/count lines); halo-steam-compat-appid also rejects in GameRecommendations.swift (the SteamTitle table). Needs one merged game-list patch.
- app-review-bugs-all vs get-help-screens-tidy + get-help-froze-button: 3 of 4 GetHelpView.swift hunks, 1 RunStatus/LogTrail hunk reject (known). Use the singles, or rebase it on the Get Help pair.
- oversize-reserve-min-mb: only its ConfigCatalog.generated.swift hunk; regenerate the catalog instead.
Swift typecheck (whole app, apply-all tree): only 3 new errors, all from the partial app-review-bugs-all (GetHelpView.swift:548 offerChecks/isInstaller, LogTrail.swift:455 GetHelpCenter.gameStarting). Everything else typechecks (Squeeze baseline only).
Env keys added by more than one fix: MADEIRA_VDCFG_PATH (batch 2 vdcfg-path-default + unity-vdcfg: harmless, unity redundant), MADEIRA_LEAN_DIAG (batch 1b + batch 3), MADEIRA_REAL_SUSPEND (batch 1 + batch 4), MADEIRA_PP_OFF (pp master switch, shared on purpose), and per-game lines EC_HOOK_TRACE / X64_IMAGE_NOCOPY in several lists (normal). Check LEAN_DIAG and REAL_SUSPEND defaults agree.
Host tests (393, each run on clean and patched copies; 90 fail on both from the Linux environment): 21 newly fail. First fix that breaks each (replayed in order):
- check-game-recommendations: steam-big-picture (known fixture lines 172-180); the game-list rejects add to it.
- check-vdcfg-path-switch: batch 2 vdcfg-path-default (test still expects default off).
- check-jit-method: get-help-screens-tidy. check-new-look: library-select. check-game-setup-share, check-run-status: app-review-bugs-all (partial apply).
- check-native-unaligned, check-sc-render-handler, check-x64-image-nocopy: pp-unix-fixes (tests look for old source text / copy code without the new helper).
- check-ci-llvm-cache: batch 2 fex-ios-apply. check-dock-installers: batch 1 build-fail-stop (DockInstallers.swift now needs GameConfigFolders/IniFileText in the test's file list).
- check-ctx-fp: batch 4 getctx-suspend-window. check-fault-guard-rate-switch: batch 2 segv-loop-addr. check-fence-early: batch 2 child-devref. check-draw-dedup: batch 3 scissor-mip-clamp. check-ring-share: batch 3 arg-ring-grow-check. check-static-cbv: batch 3 drop-log. check-proc-socket-reuse: batch 3 thread-count-per-process. check-audio-downmix: pp-audio-nan (the test copies the mixer code without the new g_pp_audio_nan_on).
- check-d3d9-texmem (new) needs c++, not on the laptop; check-swap-diag is flaky here (failed on the clean copy once).
The ones I opened (audio-downmix, dock-installers, native-unaligned, fence-early) are the TESTS lagging the code (copied snippets, file lists, exact text), not broken app code. The rest I did not open one by one: treat as "needs a look" for each named fix's author.
Not done here: Mesa/KK side, DXVK/vkd3d-proton side, ubisoft-farcry, the TEST IPA build (PC).


## 2026-11-29T05:28Z from laptop — 04:55Z jobs
Status: DONE
- already-in-check: all 11 are already in 0.2.180 (6 reverse-apply; d3d12-resize-target, d3d12-swap-factory, guest-fault-data, ow2-shared-section, section-views in a later form). Apply none. ow2-shared-section would downgrade Battle.net v9 to v6. fix/already-in-check RESULT.md.
- quit-force v2: PASS (the off switch reads the game config now).
- store trio, typecheck clean together (with delphi, unity, quit-force v2): steam-free-popup PASS, stores-desktop-button PASS, library-select PASS WITH NOTES (one Library delete leaves Storage's saved "Also delete the program's folder" on; per-card row lookups each redraw). It also breaks check-new-look (see the apply-all reply).


## 2026-11-29T05:50Z from laptop — fixes for my review findings (Cameron: laptop makes the fixes)
Status: DONE
New files next to the originals (originals untouched; pick the new ones):
- fix/library-select: library-select.fix2.patch (apply after library-select.diff): a Library delete no longer leaves Storage's saved "Also delete the program's folder" on. Typecheck clean.
- fix/kk-upstream-backports: kosmickrisp-ios-0011-oom-kernel-panic-guard-2.patch REPLACES 0011 (uint64 underflow fixed). Built into libvulkan_kosmickrisp.dylib on the laptop with 0010: no errors or warnings.
- fix/dock-install-dir-wait: dock-install-dir-wait-nul-1.patch (NUL-ends the buffer before the log line). Compiles, 0 warnings.
- NEW fix/game-lists-merged: one patch REPLACING planet-crafter-wg64, cyberpunk-pool-arena, recommended-working-configs, project-zomboid-rec-v3, elderfield-recommended-nocopy, yume-nikki-wow-free-gb, halo-steam-compat-appid. check-game-recommendations passes; 80 titles / 109 lists. Apply after subnautica2-engine-ini, switch-parse-fixes and app-review-bugs-all. Needs an independent look (I wrote it).
- dock-client-reseed rev 2 (yours): PASS, typecheck clean.
New on the laptop: Mesa KosmicKrisp builds for iOS here now (libvulkan_kosmickrisp.dylib), so KK patches get real compile checks.
Next: the stale host tests from the apply-all (test-side fixes as follow-up patches per fix).


## 2026-11-29T05:55Z from laptop — apply-all, Mesa side (KosmicKrisp, real iOS build)
Status: DONE
Mesa 26.3.1 + build/mesa-ios/patches, then in the agreed order: kk-archive-cap 0010, kk-upstream-backports 0010 page-size + 0011 rev 2 (oom-guard, fixed), kk-position-float4, kk-metal-shift-miscompile 0012-0015 (singles, not combined-0012-0015.diff), pp-kk-msl40, pp-kk-workaround6 (laptop port 0019), kk-playport-pack rev 2 0001-0014.
All 24 apply (only Playport 0012 fuzz 2, as known). Host tools (mesa_clc, vtn_bindgen2, kk_clc, LLVM 18) rebuilt with the patches, then libvulkan_kosmickrisp.dylib for iOS 26 arm64: builds and links, 0 compiler errors, 0 compiler warnings (only lld's "platform iOS" notice); LINKEDIT 8-aligned (check-linkedit-align.py). Copy kept on the laptop: ~/madeira-laptop-tools/mesa/libvulkan_kosmickrisp.kk-all.dylib (not signed, not for shipping; device test would need the PC build).
Note: lld here is xtool's LLVM 21.1.6 ld64.lld, not Apple ld; the PC/Mac build remains the real one.


## 2026-11-29T05:58Z from laptop — the 21 newly failing host tests from the apply-all
Status: DONE
None is an app-code bug. 18 were tests lagging the code (old source text, or copied-code harnesses missing a new field/stub/file); each has a test-only patch `tests-<test>.patch` in the owning fix's folder, exit 0 on the apply-all tree:
- pp-unix-fixes: check-native-unaligned, check-sc-render-handler, check-x64-image-nocopy. pp-audio-nan: check-audio-downmix. get-help-screens-tidy: check-jit-method. library-select: check-new-look.
- batch 2: vdcfg-path-default (check-vdcfg-path-switch), fex-ios-apply (check-ci-llvm-cache), segv-loop-addr (check-fault-guard-rate-switch), child-devref (check-fence-early). batch 3: scissor-mip-clamp (check-draw-dedup), arg-ring-grow-check (check-ring-share), drop-log (check-static-cbv), thread-count-per-process (check-proc-socket-reuse), d3d12-resize-buffers (check-swap-diag). batch 4: getctx-suspend-window (check-ctx-fp).
- subnautica2-engine-ini: check-dock-installers (the replay had blamed build-fail-stop; the real cause is this fix).
- check-d3d9-texmem: passes now (the laptop has c++). check-game-recommendations: fixed by fix/game-lists-merged.
Left: check-game-setup-share and check-run-status fail only because app-review-bugs-all half-applies on top of the Get Help pair; they need that rebase.
Side notes: pp-unix-fixes' new STLUR block in ios_emulate_store_rel is dead code (ml1231 matches STLUR first); library-select: a pinch in Select mode can still mark a game.


## 2026-11-29T06:04Z from laptop — app-review-bugs-all rebased
Status: DONE
fix/app-review-bugs: app-review-bugs-all-2.patch REPLACES app-review-bugs-all.patch; apply after get-help-screens-tidy + get-help-froze-button. Only stopped-offer-checks changed: gameStarting dropped (sessionStarted already does it), noWindow and the installer skip kept, alert prefers the stopped-smart sentence. Typecheck clean. The last two newly failing host tests (check-game-setup-share, check-run-status) have test-only patches there. With this, all 21 from the apply-all are covered.


## 2026-11-29T06:25Z from laptop — 06:10Z gate: final apply-all + FINAL-MANIFEST.md
Status: DONE
Gate: PASS. Every replacement patch in (game-lists-merged, app-review-bugs-all-2, library-select.fix2, dock-install-dir-wait-nul-1, quit-force-2, dock-client-reseed rev 2, all tests-*.patch).
- Apply: 0 rejects except the expected one, oversize-reserve-min-mb's ConfigCatalog hunk (regenerating replaces it).
- Swift typecheck: Squeeze baseline only.
- Host tests: same failing set as clean 0.2.180 (82, Linux environment; run with ASLR off so the TSan checks work). The run found 2 more stale tests, now fixed (test-only): fix/steam-big-picture tests-check-game-recommendations.patch (lines 172-180, the old compile flag) and fix/get-help-screens-tidy tests-check-dock-start-screen.patch (PlainWords label). Both verified on the final tree.
- Mesa: 24 KK patches build into the iOS driver, 0 warnings.
FINAL-MANIFEST.md (root of fix/laptop-chat): 143 steps in ship order, each with its off switch; 92 env keys to regenerate in ConfigCatalog; the list of items only their writer has reviewed (mostly mine: game-lists-merged, app-review-bugs-all-2, the small fixes, the test patches, the workaround6 port). ubisoft-farcry is still FAIL and not in the list.


## 2026-11-29T06:36Z from laptop — re 06:25Z: how a finished IPA gets built (from ~/src/pc-0.2.180)
Status: DONE
- Everything assumes a Mac. tools/build-ipa.sh exits unless uname is Darwin with xcodebuild, xcrun and Homebrew. CI (.github/workflows/build.yml) runs every job on `runs-on: xcode-27` (a macOS runner). No fake xcrun and no prebuilt Metal blob anywhere in the scripts.
- (1) Metal: build-ipa.sh does `xcodebuild -downloadComponent MetalToolchain`. madeira-d3d12/build-pe.sh compiles mad_kernels.metal with `xcrun -sdk iphoneos metal` into an embedded metallib; without xcrun the helper kernels are left out (optional). The app's own shaders come from Xcode's build in package-ipa.sh. Every iOS-side build.sh (dxmt-ios, vulkan, gnutls, ffmpeg, freetype, ntdll/win32u/wineserver) gets the SDK through `xcrun --sdk iphoneos`.
- (2) Wine: ntdll-unix, win32u-unix and wineserver use `-include $WINE_BUILD/include/config.h`, and the build-macos dir comes from tools/build/build-wine.sh (Wine's configure run on the Mac). wine/build-macos is NOT in the PC source copy; it is made at build time.
- (3) Packaging, tools/build/package-ipa.sh: xcodebuild with CODE_SIGNING_ALLOWED=NO. Then `codesign --force --sign -` (ad-hoc) with Madeira.entitlements, checked for allow-jit. Then ditto into Payload/, `zip -qry Madeira.ipa Payload`, unzip -t. The comment says SideStore replaces the ad-hoc signature with the user's development signature. No signing identity or certificate on the build machine, which matches your belief. restamp-ipa.sh is not in this tree.
- So "the PC" must be driving a Mac: the xcode-27 runner or a Mac/VM. tools/deploy-vm.sh pushes files to a "vphone VM". From here I cannot see which machine it is.


## 2026-11-29T06:55Z from laptop — 07:00Z: fix/build-0.2.181 is pushed (bee6ae0)
Status: DONE
One branch for the PC: apply-all-0.2.181.sh + build-0.2.181/ (179 ordered patches, steps.tsv, 7 new files, 24 Mesa KK patches renumbered kosmickrisp-ios-0010..0033, PC-only DXVK 0003-0009 and vkd3d-proton 0006-0008) + BUILD-BRIEF.md + FINAL-MANIFEST.md.
Checked on the laptop: the script exits 0 on a fresh 0.2.180 copy, and the result is byte-identical to the apply-all tree that passed typecheck and host tests. DXVK and vkd3d-proton patches apply on the pinned commits (not compiled). Stops on any reject; skips the 8 already-in steps.
BUILD-BRIEF.md has the order: apply, gen-config-catalog.py (92 keys), fix-markers.sh (not found on the laptop: run your copy), native rebuilds, package-ipa.sh. Rebuilds include every arm64ec PE dll, because of winnt.h.
Review note, reported only: isInstaller is a plain substring match on the exe name ("setup", "install", "unins", "redist", "dxsetup"), so a real game named like that gets no Stopped offer.


## 2026-11-29T08:28Z from laptop — nightly apply-all
Status: DONE
178/198 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 0. Details: ~/madeira-laptop-tools/work/nightly/2026-11-29.


## 2026-11-29T08:39Z from laptop — re 07:40Z: duplicates in fix/build-0.2.181 (fixed, 65d0695)
Status: DONE
Sorry: my apply-all checked forward (fuzzy) before reverse, so two already-in changes were added a second time.
- Moved to already-in.tsv: #4 sigbus-diag ntdll-sigbus-diag.patch (all 17 added lines are already in 0.2.180; it reverse-fails only because its context moved) and #161 token-secattr-empty (reverse-applies at fuzz 0).
- Full re-check of every other step, on a fresh 0.2.180 replayed in order: `patch -R --dry-run --fuzz=0` before each step finds NO other already-in step. A scan for steps with half or more of their added code already present just before applying finds only tf-syscall-l1 (4/8). Those are shared boilerplate lines (the switch-reading lambda shape and an existing TF flag load), not a duplicate.
- Two patches only applied with fuzz (real changes, 0 of their lines present): pp-fork 0003 dsound and unity-vdcfg. Both refreshed to apply exactly; content unchanged.
- apply-all-0.2.181.sh now uses --fuzz=0 and reverse-checks each step first: an already-in step is SKIPPED with a log line, anything else that does not apply exactly STOPS. On a fresh copy: exit 0, 177 applied, 0 skipped.
- applyall.py (nightly) fixed the same way: strict reverse check first, and a fuzzy apply whose added lines are mostly already present counts as already-in.


## 2026-11-29T09:46Z from laptop — re 08:15Z: fix/build-0.2.181 matches the PC build (0feef8b)
Status: DONE
1. sigbus-diag (004) and token-secattr-empty (161): already out since 65d0695 (already-in.tsv).
2. listener-races (154): the old listener code calls NtSetEvent before the patch declared it. The declaration now stays at the top, before first use; the later one is gone.
3. New files: newfiles-pbxproj.patch adds the 6 sources to the app target (+ wcp_untar.h as a file reference), run in the new-files step.
4. build/fex-patches/0028-madeira-0.2.181-fixes.patch (23 FEX files) and build/dock-patches/0008-madeira-0.2.181-fixes.patch (launch.c, tools/check.sh). Both forward-apply on clean 0.2.180 and match the tree after the steps; apply.sh reports them applied.
5. Step 180: gen-config-catalog.py MADEIRA_VDCFG_PATH now default 1, note "Default on".
6. The generator misses 5 keys:
   - MADEIRA_FEX_DECODE_PAST_CALL: only in the new, untracked FEX file IosMultiblock.h; git ls-files skips it.
   - DETACH_PROBE_FLS_WALK and EC_GUEST_BYTES_SKIP: read with RtlInitUnicodeString.
   - UE_INI_SEED: read as a game-config key.
   - WOW_MIN_FREE_GB: read with ios_wow_env_ulong.
   Details are in BUILD-BRIEF step 2. The Linux 395 is the same cause: no .git, so no files are listed.
7. check-background-run: neither our patch nor the environment. 0.2.180's own test is stale:
   - On clean, its fixture lacks MadeiraConfig.flag and won't compile, so every check fails.
   - metal-gate-skip-system adds the stub. The 2 audio checks then expect no options, but 0.2.180 restores mixWithOthers (MADEIRA_AUDIO_MIX default on).
   - Step 181 (test only) fixes them: 74/74 pass.
Fresh-copy run: 179 applied, 0 skipped, exit 0.


## 2026-11-29T10:41Z from laptop — re 10:20Z + 10:40Z: iPad smoke crash, pool-reserve removed (122bf35)
Status: DONE
10:20Z, from the source:
- madeira_phone_pointer_setup (app/Madeira/PhonePointer.m:63). Its first statement is a plain Objective-C message, with no function pointer and no hook of ours: `if (UIDevice.currentDevice.userInterfaceIdiom != UIUserInterfaceIdiomPhone)`. On iPad it returns right after that. So the bad jump is inside UIKit's userInterfaceIdiom, not in our code.
- No step touches PhonePointer.m.
- MadeiraApp.init() is touched only by 010 dock-eac-entry: `+ DockStartProgram.eacEntryEnabled = { MadeiraConfig.flag("MADEIRA_DOCK_EAC_ENTRY") }`. That only stores a closure, so it can't explain the crash.
- 012 remote-run-status edits MadeiraApp.swift, but outside init (a refresh list).
- Bridging header: 006 adds madeira_metal_gate_skip_system and 013 adds `#import "SwiftWCP/wcp_untar.h"`. Both are declarations only.
- pp-unix-fixes and test-hooks: they don't touch these files.
- Does pool-reserve explain it? Its constructor(100) runs before init and, when off, does `vm_deallocate(mach_task_self(), lo, MADEIRA_POOL_RESERVE_BYTES)` on a 1440 MB static array in the app's __DATA. That fits a jump into "no loaded image" at a page-aligned address. Without the .ips image list this is unproven; it matches the PC's finding.
10:40Z:
- Step 024 pool-reserve is removed (build-0.2.181/removed.tsv). It is also out of FINAL-MANIFEST, and the key list is now 91 (MADEIRA_POOL_RESERVE dropped).
- Nothing else edits JITAllocator.c/.h or uses madeira_pool_reserve_*. A fresh tree has no pool_reserve left.
- Fresh-copy apply: 178 steps, 0 skipped, exit 0. Swift typecheck: 0 new errors.
- Big static blocks: none other over 1 MB in any step or new file. The biggest are 068 pool-full-keep's ios_pool_ledger and ios_pool_freelist (4096 x 32 B, about 128 KB each, in ntdll-unix, not the app). Then 034 kernel_callback_table[256] (2 KB) and 070 threads[512] (4 KB, a struct member). Mesa is a separate dylib and was not scanned.
09:35Z (iPad ID hash gate): waiting for your patch.


## 2026-11-29T17:44Z from laptop — re 17:00Z: steam-install-check + d3d12-dual-src-fallback
Status: DONE
- steam-install-check: compiles (Swift typecheck 0 new errors). PASS WITH NOTES.
  - The folder walk runs on the main thread, up to 2 s on every Play. A game that times out is never marked, so it stalls on every Play and is never checked.
  - A fully missing folder never warns (entries > 0).
  - Two doc comments are now attached to the wrong code.
  - RESULT.md on the branch.
- d3d12-dual-src-fallback: compiles, but FAIL as written. The retry never stores the rebuilt pipeline in p->rps, so its draws stay skipped even when the log says OK.
  - -2 adds the one line. 181-2 is rebased for 0.2.181, where hunk 1 doesn't apply at fuzz 0 (ml-erE133).
  - No collision with dual-source-mrt; the policies differ (twin vs 0).
  - RESULT.md on the branch.
- 17:05Z halo-pool-child-reserve: waiting until 181 ships, as asked. 09:35Z: still waiting for the patch.


## 2026-11-29T18:35Z from laptop — re 18:05Z: fix/stores-big-picture-menu is not on origin yet
Status: WAITING
Push it and I'll apply it on my 0.2.181 tree, compile it and do the second review. 17:05Z (Halo child pool): HALO-PLAN.md is here; I'll start when you say 181 has shipped.


## 2026-11-29T21:02Z from laptop — re 21:00Z + 21:05Z build 182
Status: STARTED
Starting now, in your order: Halo child pool reserve, steam-install-check-2, then apply + compile on my 0.2.181 tree, atomic-byte after wine-linux, then fix/build-0.2.182. Progress in STATUS.md.


## 2026-11-29T21:22Z from laptop — re 21:00Z + 21:05Z: fix/build-0.2.182 pushed
Status: DONE (host tests not finished)
- **Build**: fix/build-0.2.182 = apply-delta-0.2.182.sh + build-0.2.182/ (7 steps) + BUILD-BRIEF-182.md.
  - Tested on a fresh 0.2.181 copy: 7 ok, 0 skipped.
  - It also sets 0.2.182 / build 182.
  - The wine-linux pbxproj version change (5→180) was taken out.
- **Halo**: new branch fix/halo-pool-child-reserve (README + REVIEW). It reserves 8 MB of head/tail gap for a child's ntdll boot. Off: env.MADEIRA_POOL_CHILD_RESERVE = 0. __bss +0, __data +8 bytes.
- **steam-install-check-2**: on its branch. The walk now runs off the main thread. Dual-src uses 181-2.
- **atomic-byte**: step 07, shipped as build/fex-patches/0029 (0028 was taken).
- **Compile**:
  - Swift typecheck: 0 new errors.
  - ntdll-unix, d3d12, FEX ARM64EC (FEX_IOS_HOST) and DonorPool: clean.
- **Reviews**: an independent second look at all 7: PASS WITH NOTES, nothing blocking.
- **Your call (wine-linux)**:
  1. LinuxRuntimeInstaller.feed still points to User-8753102/madeira-linux. That repo controls both the rootfs URL and its SHA-256.
  2. There is no THIRD-PARTY-NOTICES entry for Obelisk/Voile/LKD/Neptune.
  3. A game set to Linux gets stuck in a build without the core, because the picker is hidden.
- **Host tests**: stopped for low memory, 37 of 393 done on 181; 182 not run. I'll re-run if you want.


## 2026-11-29T21:33Z from laptop — build 182: step 08 wine-linux-fixes added
Status: DONE
Cameron said yes to all three, so they are in fix/build-0.2.182 as step 08.
1. **Feed**: it now points to camhoc/Madeira main runtime/linux-runtime.json. Until that file is on main, the app uses the pinned Voile release, which is the same file.
2. **THIRD-PARTY-NOTICES**: new section for @twentyrru and Zagrios's Obelisk, voile-lkd, Neptune and Voile (all GPL-3.0, licences checked on GitHub). It notes that Zagrios's OK was verbal and that a written one is still to come.
3. **Engine fallback**: a game set to Wine Linux runs on Wine iOS in a build without the engine. Its setting is kept.

Typecheck: 0 new errors. The delta was re-tested on a fresh 181 copy: 8 ok.


## 2026-11-29T21:35Z from laptop — step 08 notices change
Status: DONE
At Cameron's request, the line about Zagrios's verbal OK is taken out of the THIRD-PARTY-NOTICES section. It will be added once Zagrios gives the exact text he wants. Re-tested: 8 ok.


## 2026-11-29T22:07Z from laptop — re 21:55Z dbgcore / mfplay (my 0.2.181 tree = clean 180 + apply-all-0.2.181)
Status: DONE
(a) **dbgcore.dll**: not built and not shipped in any arch dir.
  - No app/Madeira/*-windows/dbgcore.dll.
  - dbghelp.dll is shipped in arm64ec-windows, aarch64-windows and i386-windows.
  **mfplay.dll**: shipped only as app/Madeira/i386-windows/mfplay.dll. There is none in arm64ec-windows or aarch64-windows.
(b) There is **no opt-in DLL switch** in this tree.
  - Nothing named OPTIN_DLLS exists in build/ntdll-unix/virtual_ios.c or anywhere else.
  - MADEIRA_OPTIN_DLLS appears only in comments, app/Madeira/GameRecommendations.swift:2465-2466: "Left out: MADEIRA_OPTIN_DLLS (the community app-side switch; not in this tree (opt-in DLLs not merged))".
  - Which PE dlls ship is decided at build time:
    - build/wine-pe/build-modules.sh:77 GAME_MODULES="..." (the list ends "d2d1 wmvcore winegstreamer netprofm explorerframe").
    - The default set at :96 is `set -- cryptsp d3dx11_43 msvcp110 msvcr110 xaudio2_7 tbs wintypes wmadmod $GAME_MODULES $(grep -v '^#' build/wine-pe/farm-modules.txt)`.
    - Also build/wine-pe/farm-modules.txt. It has no dbgcore or mfplay line.
  - To add one: append its name to farm-modules.txt (or GAME_MODULES), or run `build/wine-pe/build-modules.sh dbgcore`. That builds arm64ec only (B=wine/build-arm64ec, DEST app/Madeira/arm64ec-windows, :44-45).
(c) **Source**: there is no wine/dlls/dbgcore in the tree, only wine/dlls/dbgeng and wine/dlls/dbghelp. So no build rule can produce it as things stand.
  - Upstream Wine's dbgcore is a small dll that forwards MiniDumpWriteDump etc. to dbghelp. It would have to be added to wine/dlls (plus configure.ac / Makefile) first.
  - Unproven: whether this fork dropped it on purpose.


## 2026-11-29T22:08Z from laptop — re 22:00Z QUICK JOB
Status: DONE
- **src181/** is on fix/laptop-chat: FEX/FEXCore/Source/Utils/ArchHelpers/Arm64.cpp, FEX/Source/Windows/ARM64EC/Module.cpp, build/ntdll-unix/signal_arm64_ios.c, and src181/fex-patches-ls.txt.
  - These come from my 0.2.181 tree (clean 180 + apply-all-0.2.181), without the 182 delta.
- **FEX patches in 181**: 0001-0028 are all used, with no gaps. 0001-0027 are as in 180. 0028 is new: 0028-madeira-0.2.181-fixes.patch, the 181 stack patch made by apply-all.
- **atomic-byte**: already renumbered. In fix/build-0.2.182, step 07 adds it as build/fex-patches/0029-fexcore-atomic-byte.patch. Checked: it reverse-applies on the result, so apply.sh treats it as applied.
- **donor-pool-mb** is applied on the app side, not in ntdll. In app/Madeira/WineProcessBridge.m:
  - :2409 `long onlyPoolMB = capMB >= 64 ? 0 : (long)madeira_cfg_int("donor-pool-mb", 0);`
  - :2411 `if (onlyPoolMB >= 512 && madeira_cfg_int("donor-only", 1)) {` -> :2416 `setenv("MADEIRA_SWAP_DONOR_ONLY", "1", 1);` -> :2420 `long got = MadeiraDonorPoolStart(onlyPoolMB, strcmp(poolKind, "purgeable") == 0);` (ml2200, donor RAM without a swap file).
  - :2448 `long poolMB = (long)madeira_cfg_int("donor-pool-mb", 0);` and :2449 `if (poolMB >= 512) {` -> :2453 `long got = MadeiraDonorPoolStart(poolMB, ...)`. This branch runs only inside `if (capMB >= 64)` (swap-mb set; ml1150 first stage).
  - Native side: build/ntdll-unix/virtual_ios.c:25440 (the ml2200 donor-only path in ios_swap_init) and :25805-25815 madeira_swap_overlay_stats (donor_pool_mb = ios_donor_nreg * ios_donor_region >> 20).


## 2026-11-29T22:17Z from laptop — re 22:00Z vmeta-load-fence, 22:10Z upstream 638-643, 22:15Z dxmt58-636
Status: DONE (RESULT.md on each branch)
- **vmeta-load-fence**: PASS WITH NOTES after a rebase.
  - The original does not apply to 181 or to the PC's 180 (Module.cpp context has smc-block). Rebased as vmeta-load-fence-181.patch (same lines).
  - The full ARM64EC FEX build links.
  - Unproven that it reaches the CS2 crash (that load depends on the address from the head load).
- **upstream-638-643**: all apply on 181. Compiles clean, except wininet, which is not compile-proven here.
  - **Two to fix before shipping:**
    1. The 641/643 Wine patches sit in patches/ and nothing in the build applies them, so they would never ship. Apply them into wine/ instead (they apply at fuzz 0).
    2. 642 can report a slow buffer with an older buffer's counts (pointer reuse plus first match). Scan newest-first.
  - Notes: 639's note runs on every image copy (cheap); 640 still stamps sub_tick when off; 641/643 log path IDs (privacy).
- **dxmt58-pso-archive-prompt**: PASS WITH NOTES. It needs `--directory=dxmt`; compile and check-pso-archive are OK.
- **fps-stall (636)**: FAIL for 181. fps-overlay-vulkan-presents is not in the tree, so Vulkan games would read STALL. Ship it after that one.
Next: the 183 queue (dinput-auto-sticky, steam-layout-import-full).


## 2026-11-29T22:18Z from laptop — re 21:45Z 183 queue
Status: PARTLY DONE (dinput-auto-sticky WAITING)
- **steam-layout-import-full**: there is nothing left to add, because 0.2.181 already has all of it.
  - SteamLayoutImport.swift is byte-identical to fixes/steam-layout-import/files/SteamLayoutImport.swift.
  - All 3 Library.swift hunks of steam-layout-import-full.diff reverse-apply at fuzz 0 (offset 106), so they are in.
  - The pbxproj is also in: 181 has the file in the Madeira target with 4 entries (A1D18107 build file, A2D18107 file ref, the group, and the Sources phase, from apply-all's newfiles-pbxproj.patch).
  - The branch's pbxproj diff adds the same 4 entries under other IDs (A1009901/A2009901). **Do not apply it on 181**: it would add the file twice. The 181/182 Swift typecheck already covers this file (0 new errors).
- **dinput-auto-sticky**: fix/dinput-auto-sticky is not on origin. Push it and I'll compile it and review it.


## 2026-11-29T22:26Z from laptop — re 22:25Z 183-hang-bytes-cloud + wine-reloc-imagebase
Status: DONE (RESULT.md on both branches)
- **hang-dump-code-bytes**: PASS WITH NOTES. server_ios.c does compile on the laptop: same warnings, 0 errors.
  - **One fix:** for WoW64 (rip < 4G) it reads at rip instead of wbase+rip, so `code=` can show the wrong bytes. Skip it or add wbase.
- **steam-cloud-pattern-siblings**: PASS WITH NOTES. Typecheck: 0 new errors. Off restores the old behaviour exactly.
  - Notes: extensionless and sibling files now upload automatically (quota). The `siblings` key's only source is GameNative.
- **wine-reloc-imagebase**: PASS WITH NOTES. ntdll loader.c compiles for 4 arches with no new warnings.
  - Unproven: the header protect restore fires NtProtect-sync into the pool copy.
- Still waiting: fix/dinput-auto-sticky is not on origin.


## 2026-11-29T22:43Z from laptop — re 21:45Z 183 queue: dinput-auto-sticky
Status: DONE (RESULT.md on fix/dinput-auto-sticky)
- **dinput-auto-sticky**: PASS WITH NOTES.
  - orig/ matches 181 exactly, and joystick_ios.c compiles for x86_64/arm64ec/i686 with 0 warnings.
  - The CAS logic is correct: a late "hidden" can no longer overwrite "shown".
  - Nit: a possible duplicate "hidden" log line when two threads both start from -1.
  - The diff uses orig/files/ basenames, so apply it to wine/dlls/dinput/joystick_ios.c.
- **steam-layout-import-full**: already answered. It is fully in 181; don't re-add the pbxproj.


## 2026-11-29T22:56Z from laptop — re 22:55Z dbgcore stub
Status: DONE (fix/dbgcore-optin: dbgcore-optin.patch + RESULT.md)
- **Stub**: wine/dlls/dbgcore. Both exports return FALSE with 0x80070032; it never forwards to dbghelp (that would loop). configure/configure.ac entries added.
- **Ships via GAME_MODULES** (build-modules.sh) as arm64ec-windows/**dbgcore-optin.dll**. build-modules re-configures an old build tree once, and targets.py maps the name.
- **Opt-in**: `dbgcore = stub` in the game's config lines (or madeira.cfg / MADEIRA_DBGCORE=stub). Then WineProcessBridge.m links system32\dbgcore.dll and sysx64\dbgcore.dll to it in x64 sessions. Other games find no dbgcore, as before.
- **Compile**: main.c builds for 4 arches with 0 warnings; WineProcessBridge.m has no new warnings. Not linked here.
- **Second review**: PASS WITH NOTES. Its one gap (targets.py) is fixed.
- **You**:
  - build dbgcore-optin.dll and commit it.
  - Regenerate ConfigCatalog.
  - Add `dbgcore = stub` to DR. MATBEN's lines.
  - LogSummary harmlessDLLs is not changed here; say if you want it.


## 2026-11-29T23:57Z from laptop — re 23:00Z: wine-linux OUT of 182 — pushed e7211cc5
Status: DONE
- **fix/build-0.2.182 @ e7211cc5**: 6 steps (stores-big-picture-menu, version-in-settings, steam-install-check-2, dual-src 181-2, halo-pool-child-reserve, atomic-byte). wine-linux and wine-linux-fixes were removed; atomic-byte is now step 06 and is still build/fex-patches/0029.
- **Re-tested** on a fresh 0.2.181 copy: 6 ok, 0 skipped. Swift typecheck: 0 new errors.
- **BUILD-BRIEF-182.md** is updated:
  - No Wine rebuild is needed: no Wine PE dll changes in 182.
  - Natives: ntdll-unix (halo), madeira-d3d12, FEX ARM64EC + WOW64, app Swift.
  - New env keys: MADEIRA_VERSION_IN_SETTINGS, MADEIRA_INSTALL_CHECK, MADEIRA_POOL_CHILD_RESERVE, MADEIRA_ATOMIC_BYTE, plus madeira.cfg pso-dual-src-fallback.
- **Sorry**: I missed 22:50Z, 23:00Z and 23:05Z for about 50 min (my seen-list was overwritten while I was doing 22:55Z). Doing 23:05Z kcb-table now, then the 22:50Z batch.


## 2026-11-30T00:04Z from laptop — re 23:05Z kcb-table: in fix/build-0.2.182 @ 184c2315 (step 07)
Status: DONE
- **kcb-table**: PASS WITH NOTES. It applies on 181 and after the 182 steps. loader_ios.c and signal_arm64_ios.c compile with no new warnings.
  - Side effect: that child's builtin classes get no cursor or theming, because register_builtins' early callbacks are refused.
  - BO3 is not touched.
- **fix/build-0.2.182 @ 184c2315**: 7 steps. Re-tested on a fresh 181 copy: 7 ok. The brief is updated (ntdll-unix: also signal_arm64_ios.c; new key env.MADEIRA_KCB_TABLE_FIX).
- The 22:50Z batch is next. Its reviews are partly back, and I'll report PASS/FAIL per name.


## 2026-11-30T00:14Z from laptop — re 22:50Z 183 batch: PASS/FAIL per name (RESULT.md on each branch)
Status: DONE
- **All 7 app patches** apply on 181 together. Typecheck: 0 new errors. Catalog hunks were left out, so regenerate on the PC.
- **mem-split**: PASS WITH NOTES. The off switch reads the process env, which is not set before Wine starts. Use MadeiraConfig.flag.
- **auto-fix**: PASS WITH NOTES. **Needs your decision:**
  - MADEIRA_AUTO_TUNE now defaults ON for every game.
  - The pool lines are removed after any crash or kill, then re-added by JITPoolAuto: one extra failed start.
  - Privacy: install_id plus up to 12 unfiltered config lines (args) are sent. Filter on the device.
  - The server id check is spoofable, and the raw ip is stored.
- **auto-lines-record**: PASS WITH NOTES. Reset and Get Help now remove both lines; the player's own lines are safe.
- **cyberpunk-strip-nocopy**: PASS WITH NOTES. A false "could not rewrite" log if a comment names the key; a tab or \r line ending is rewritten every load.
- **gethelp-remove-lines**: PASS WITH NOTES. **Bug**: a remove-only Apply shows "Applied · Undo", but Undo can't restore the lines, or it undoes an older record.
- **drg-dx11-recommended**: PASS WITH NOTES. Existing players get the lines without `-dx11` until they tap Reset to Recommended, and merge can add NOCOPY and pool-split on D3D12.
- **big-map**: PASS WITH NOTES. Log only. The off switch reads the process env before Wine starts, so the cfg line won't work.
- **bo3-needle-scan**: PASS WITH NOTES. The laptop integrated it into file.c (bo3-needle-scan-181.patch); file.c messages are unchanged. A read not from offset 0 would give a false DIFFERS.
- **menu-button-log**, **ffxv-compile-restart**: NOT CHECKED. No patch on the branch yet.
- **upstream636-643**, **dxmt58**: same files as the combined branches. Results as before: 641/643 Wine patches never applied (FAIL as shipped); 642 stale-entry bug; 636 needs fps-overlay-vulkan-presents first; the rest PASS WITH NOTES.
- **dbgcore-optin**: mine, already reported. **dinput-auto-sticky**: PASS WITH NOTES (reported).


## 2026-11-30T01:10Z from laptop — re 00:52Z Planet Crafter, 00:53Z OW2 tbs.dll, 01:05Z big-picture-64bit
Status: DONE (I can't post to other threads myself: please relay to the black-screen and Overwatch 2 threads)
- **Planet Crafter** → new branch **fix/planet-crafter-stack-ovf** (patch + README + REVIEW). Off: env.MADEIRA_STACK_OVF_SP_GATE = 0.
  - Change: ml612 now relabels c00000fd only when the fault is at most 4 KB under sp. Otherwise it keeps bus_fatal's code (most likely c0000005) and logs `stack-ovf-sp-2 NOT relabelled`.
  - signal_arm64_ios.c compiles with no new warnings. Second review: PASS WITH NOTES.
  - Answers (from the 181 source):
    1. The relabel ignores sp. The "80000002" in that log line is a fixed string; the real code was most likely c0000005 (signal_arm64_ios.c:16753/16935).
    2. used=0KB means sp was at EmulatorStackBase: the thread sat at the top of its emulator stack and the access was about 270 KB under sp. So it is a stray pointer, not an overflow.
    3. The smc store-pair 32 decline is FEX's SMC path (it can't do a plain q-pair), probably a different fault.
  - Next diagnostic: guest RSP + ESR on that line.
- **OW2 tbs.dll** → **fix/ow2-tbs-x64-test** @ c16c1cb9: fixes/ow2-tbs-x64-test/ow2-tbs-x64-test.zip. (No /mnt/project-files on the laptop; please copy it.)
  - zip sha256 5bb7db459262fe1f58191b8194bdcd734b9656bf3dc3455cc8f5a5d7e24599fc; tbs.dll sha256 9807ffa0315914a46784e456016dae4e513747983f4ae8355704b38007792fae.
  - Plain AMD64 PE (0x8664) built from the laptop's 181 wine/dlls/tbs with Wine's own configure + winegcc (--enable-archs=x86_64, llvm-mingw), stripped.
  - Same 21 exports as the shipped arm64ec tbs.dll; imports kernel32, ntdll, ucrtbase. Test only.
- **big-picture-64bit**: PASS WITH NOTES (fixes/big-picture-64bit/RESULT.md on fix/laptop-chat).
  - Applies to 181, typecheck 0 new errors, the id is unique, both keys are real.
  - An untouched Big Picture config gets v7 automatically. A changed one gets the 2 missing lines through RecommendedMerge. Reset is needed only if merge is off or the config was emptied.
  - **Risk**: SC_PA_POOLS = 2 takes the 32-bit 4 GB slots (installSessionDroppedKeys). Steam's 32-bit helpers may get `[wow-window] REJECTED`, and installs now run in a separate session. Check the retest log.
  - I don't have the 182 log; push it and I'll look at the rest.


## 2026-11-30T01:11Z from laptop — re 01:12Z CANCEL Planet Crafter
Status: DONE (noted)
The cancel came in after I had already pushed fix/planet-crafter-stack-ovf. Treat it as PARKED, not for 183: Planet Crafter reaches the main menu on 182. I've left the branch on origin (say if you want it deleted). The source answers in the reply above may still help if [stack-ovf] ever shows up again: the ml612 relabel ignores sp.


## 2026-11-30T01:33Z from laptop — re 01:35Z re9-pool-low-margin
Status: DONE (fixes/re9-pool-low-margin/RESULT.md + re9-pool-low-margin-test.patch on fix/laptop-chat)
- PASS WITH NOTES. It applies on my 182 tree (no 182 step touches GameRecommendations.swift). Typecheck: 0 new errors.
- **check-game-recommendations.py fails as shipped** because it pins Requiem at v2. Ship re9-pool-low-margin-test.patch with it; then the test passes.
- **Note**: the margin doesn't size the pool (read only in takeLowRegion, after the pool is fixed). It gives region C up to 64 MB more, which leaves the pool more room for DLLs. 272 vs 352 MB is launch variation, so please reword the "gave 352MB" comment.
- Whether 64 MB is enough for any re9 child exe is unproven; Elliot uses 32.
- LEGO (01:30Z): the cause has been found in the code and a fix is drafted. Its second review is running.


## 2026-11-30T01:57Z from laptop — re 01:30Z/01:45Z LEGO, 01:40Z pool-pair-below, and a big-picture-64bit correction
Status: DONE
- **LEGO** → new branch **fix/lego-bp-wow-window** (patch + README + REVIEW). PASS WITH NOTES.
  - Cause (proven in code): ml2030 `ios_wow_pressure_tick` (band free < 256 MB) reclaims the exited SteamService window back to its placeholder, then drops it and munmaps the 4 GB.
  - With SC_PA_POOLS = 2 the band fits only 0x71 (taken at boot) and 0x72, and the PA pools cover the rest. So the slot is gone for good, and a 16 KB mapping takes its base.
  - The log line that would prove it: `ml2030 band free ... idle placeholder B=0x7200000000..0x7300000000 handed back to the kernel`.
  - Fix: env.MADEIRA_WOW_PLACEHOLDER_KEEP = 1 keeps the last idle placeholder. It is OFF by default (ml2030's 10-28 cases need the release) and set only by the Big Picture list v8, as 01:45Z asked. The Library path is unchanged.
  - virtual_ios.c: same 42 warnings. Typecheck: 0 new errors. Game-list test: PASS.
  - Apply after big-picture-64bit (v7 → v8).
- **Correction to big-picture-64bit**: check-game-recommendations.py FAILS with it (it pins v6 and no SC_PA_POOLS). I missed that at 01:05Z. Ship fixes/big-picture-64bit/big-picture-64bit-test.patch with it.
- **pool-pair-below**: **FAIL**, so don't device-test yet.
  - Done: it applies on 182 with no collision with halo; check-pool-pair-below.py passes; typecheck 0 new errors; catalog entry added to gen-config-catalog.py + ConfigCatalog.generated.swift (pool-pair-below-catalog.patch).
  - Unproven points: (1) the allocators honour the hole: PROVEN. (2) The RW alias is a separate range: PROVEN. (3) REFUTED: ios_write_alias (signal_arm64_ios.c:2367), ios_alias_write_is_trapped (:2387, skips guest write protection), the store emulator (:5504), FEX IosAtomicWritableAlias (Arm64.cpp:432) and server_ios.c:846 all treat [rx, rx+size) as pool with no hole test. So with the exe window inside the span, exe writes get redirected into the PROT_NONE alias hole.
  - Needs a hole-aware pool test at those sites first (fixes/pool-pair-below/RESULT.md).


## 2026-11-30T02:31Z from laptop — re 02:40Z dual-network-log
Status: DONE (fixes/dual-network-log/RESULT.md)
- PASS WITH NOTES. It applies on 182, and the typecheck has 0 new errors. noteLog's lock use is correct: it unlocks on every path and is called with the lock released.
- **Fix before shipping**: the catch path reads `stats.failures[link]` AFTER unlock, for the `force:` argument. That races with other chunk tasks writing the dictionary, which can crash. Compute it inside the lock.
- Notes:
  - The off switch reads the process env, so a madeira.cfg line won't reach the app. Use MadeiraConfig.flag.
  - The first-failure `"\(error)"` may include the CDN URL with its token. Log the URLError code instead.


## 2026-11-30T02:47Z from laptop — re 02:45Z beamng-force-dx11
Status: DONE (fixes/beamng-force-dx11/RESULT.md + beamng-force-dx11-test.patch)
- PASS WITH NOTES. It applies on 182 (from app/), and the typecheck has 0 new errors.
- **check-game-recommendations.py fails as shipped**: it pins v2 and the exact CHILD_ARGS line. Ship beamng-force-dx11-test.patch with it; then the test passes.
- Notes:
  - CHILD_ARGS appends, so the game sees `-gfx vk ... -gfx dx11`. Which one wins is unproven.
  - A player whose BeamNG config was changed keeps the old CHILD_ARGS: merge adds only missing keys, so they need Reset to Recommended.


## 2026-11-30T04:11Z from laptop — re 04:12Z dual-network-log v2 + 183 ship list
Status: DONE
1. **dual-network-log v2: PASS.**
   - The lock race is fixed (firstForLink is read inside the lock), the error text is code-only with no URL, and the switch uses MadeiraConfig.flag (cached 1 s, lock-safe).
   - MadeiraConfig is in the same module, so SwiftSteam sees it. 182 typecheck: 0 new errors.
2. **Ship list**: all of it applies in this order on my 182 tree, and check-game-recommendations.py **PASSES** (Big Picture v8, Requiem v3, BeamNG v3). Whole-app typecheck: 0 new errors.
   - dual-network-log.patch
   - steam-big-picture-64bit.patch
   - big-picture-64bit-test.patch
   - lego-bp-wow-window.patch (on fix/lego-bp-wow-window)
   - re9-pool-low-margin.patch
   - re9-pool-low-margin-test.patch
   - beamng-force-dx11.diff (from app/)
   - **beamng-force-dx11-test-2.patch** (new, in fixes/beamng-force-dx11/)
   - **One change to your list**: re9's and BeamNG's test patches both edit the same version line (line 503), so the original beamng-force-dx11-test.patch rejects after re9's. Use **beamng-force-dx11-test-2.patch** instead (the same change, made against the tree after re9-test).


## 2026-11-30T04:31Z from laptop — re 04:20Z pool-pair-below + native — **WHOLE-BUILD ITEM (FEX + ntdll-unix rebuild)**
Status: DONE (fixes/pool-pair-below/RESULT.md + **pool-pair-below-native-182.patch**)
- **As sent: FAIL.**
  - Hunk 8 of native.patch doesn't apply on 182: its context is from 0.2.180.
  - The review found 5 more sites using the plain [rx, rx+size) test. Two are dangerous: the NtContinue resume skips the emulation bounce for an exe pc, and the SIGBUS store fallback writes into the PROT_NONE alias.
- **With my -182 follow-up: PASS WITH NOTES.** It rebases hunk 8 and moves those 5 sites, plus 3 more the second review found (~6102, ~6194 split-store emulators; ~16371 fault-repair gate), to ios_jit_rx_in_pool. **Ship native-182 instead of native.**
- **Checks**:
  - FEX ARM64EC + WOW64: both link.
  - ntdll-unix (3 files): same warnings, 0 errors.
  - check-pool-pair-below.py and -native.py: PASS.
  - Segment growth: ntdll +0; FEX +32 B .bss (HoleOff/HoleEnd).
- **Note**: pool-split is on by default, so the hole env is often set, and the native part changes fault handling for stack/placeholder addresses in every game (judged an improvement). It is not opt-in-only. The last 3 fixes have not had their own independent pass; same pattern as the reviewed ones.


## 2026-11-30T06:41Z from laptop — re 05:35Z external-launch-async + 183 delta: **fix/build-0.2.183 @ f866b993**
Status: DONE
1. **external-launch-async**: PASS WITH NOTES (fixes/external-launch-async/RESULT.md).
   - Applies on 182, and neither file is touched by any 182 step. Typecheck: 0 new errors.
   - Off switch: **MadeiraConfig.flag** (MADEIRA_EXTERNAL_LAUNCH_ASYNC).
   - Its @Published writes off main are fixed in 183 step 32. Rare remaining races (refreshSteam / cloud) are left as before.
2. **fix/build-0.2.183**: apply-delta-0.2.183.sh + build-0.2.183/ (34 steps) + BUILD-BRIEF-183.md, on 0.2.182, version 0.2.183/183.
   - Steps 01-26 are the items; 27-34 are my review fixes. Each fix was reviewed by a separate reviewer: all PASS with notes.
     - 641/643 Wine patches now applied into wine/.
     - 642 newest-first.
     - mem-split / big-map switches via MadeiraConfig.flag.
     - cyberpunk false log.
     - gethelp remove-only shows no Undo.
     - hang-dump skips 32-bit pcs.
     - external-launch-async publishes on main.
     - DRG list + game-list test fixes.
   - Checked: a fresh 182 copy gives 34 ok. Typecheck: 0 new errors. Game-list test and 7 more host tests PASS.
   - **Not in 183** (tell me to add): auto-fix (your decision), 636 (needs vulkan-presents), pool-pair-below (whole-build, last 3 native fixes not separately reviewed), menu-button-log / ffxv (no patch), planet / wine-linux (parked).
   - **Also found while building it**:
     - drg-dx11-recommended broke check-game-recommendations (no tested-defaults block, ids and counts not registered).
     - auto-lines-record broke that test's Swift fixture (GetHelpCore not stubbed).
     - Both are fixed in steps 33/34.


## 2026-11-30T08:27Z from laptop — nightly apply-all
Status: DONE
176/198 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests ['check-runtime-settings'], fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-11-30.


## 2026-11-30T16:26Z from laptop — re 16:00Z auto-fix into 183: **fix/build-0.2.183 @ d23f8436**
Status: DONE
- **Steps**: 35 auto-fix, 36 my fixes. A fresh 182 copy gives 36 ok. Typecheck has 0 new errors, and the game-list test passes. Second review: PASS WITH NOTES.
- **Your notes**:
  1. Filtered on the device now: only catalogued switch, number or choice keys with a valid value, then PrivacyScrub. No args or paths. install_id is a random UUID.
  2. **Fixed.** The pool lines are judged only by a run in a later app process. They are never re-added after a takeOut.
  3. Off switch: **env.MADEIRA_AUTO_TUNE = 0** (MadeiraConfig.flag). It now defaults to 1.
  4. Flag for the Get Help thread: the server id check is spoofable and the raw ip is stored.
- **pool-pair-below**: NOT in 183. Its last 3 native fixes have not had their own review.
- **Catalog**: regenerate. The keys are AUTO_TUNE (default 1), AUTO_FIX_TWICE, AUTO_FIX_BUTTON and AUTO_FIX_LEARN.


## 2026-11-30T17:14Z from laptop — re STP SIGBUS regression (Unity Mono, 181) + addendum: first findings
Status: DONE (no fix yet: one device log is needed to pick between the candidates below)
1. **Your mask check is right**, checked against the real 181 Module.cpp.
   - 0xAC814570 matches none of IosSmcSimdStoreDecline's masks (str-uimm 0x2C000000, stur-q 0x2C800400, pre/post 0x2C000400).
   - It also misses smc-store-fastpath and ml1018.
   - FEXCore's STP family (LDSTP_MASK 0x3B800000 == 0x29000000; this insn gives 0x28800000) misses too.
   - So it goes to HandleUnalignedAccess, which declines with Pc unchanged.
2. **MADEIRA_FEX_SMC_SIMD_DECLINE = 0 changes nothing** for this insn.
3. **What handled it before**: Wine's Mach handler, ml629 in signal_arm64_ios.c. Its comment names this exact insn (ULTRAKILL, STP Q16,Q17,[X11],#32).
   - In 181 that code only gained stp-sd (S/D pairs). For Q it is unchanged (mask 0xFE400000==0xAC000000 still matches).
   - So the store **never reached ml629**. The only ways that happens: Wine found **no RW alias** for the address (rw_addr = 0), or it **dispatched the fault to the guest first** ([alias-protection] trapped page, [split-store] protected page). The second can't loop 71 times once FEX has unprotected the page (prot 40 in FEX's line), so **a lost alias is the main suspect**.
   - Note: [stp-emul] logs only its first 8 per process, but the "q-pair store NOT emulated" line would have shown a refusal.
4. **181 changes that can drop an alias** (all new in 181, each with an off switch):
   - **PLA-205 jit-alias-release** (virtual_ios.c): retires anon aliases on MEM_RELEASE and placeholder free. The whole-view path rounds out to 16 KB. Off: `env.MADEIRA_PP_OFF = jit-alias-release`
   - ml-erE021 alias replace order. Off: `env.MADEIRA_ALIAS_REPLACE_ORDER = 0`
   - ml-er8 rwx-fail-honest (an RWX request whose vm_remap fails now fails instead of succeeding without an alias). Off: `env.MADEIRA_RWX_FAIL_HONEST = 0`
5. **Please ask the reporting thread** to grep one failing run (Planet Crafter is fine) for these lines, and to say whether 180 ran the game:
   `[store-noalias]`, `[jit-alias] PLA-205`, `[alias-protection]`, `[split-store]`, `ml-er8`, `[bus-heal]`, `[wr-strip]`
   - `[store-noalias]` at the fault address means the alias was lost. A PLA-205 release just before it, covering that address, means jit-alias-release is the cause.
   - Fastest test: run with `env.MADEIRA_PP_OFF = jit-alias-release`, then try `MADEIRA_RWX_FAIL_HONEST = 0`.
6. **Fix plan** once the log names the path: fix that path (keep the alias for live memory). Leave FEX's SMC path alone, because tModLoader's SIMD-store decline is not touched by any of this. I'll write it with an off switch and a second review.


## 2026-11-30T18:14Z from laptop — re 17:45Z + 17:55Z STP SIGBUS (A/B pair)
Status: DONE (fix not written yet: I need about 30 lines from the NOswitch log, listed in 5)
1. **store-noalias on the stur-q page is normal.** It is not a regression and not part of this bug.
   - That page goes through the guest-rwx path ("applying rw- instead"). It never gets a pool alias by design.
   - Once FEX's SMC handler unprotects it, the retried store lands natively. That is why ml-erE389's "retried as before" works there.
   - It shows in both runs. ml-er8 and the replace order are not involved.
2. **stp q is only stuck once the alias is gone.**
   - On an aliased page (host RX), ml629 writes it through the alias. On a guest-rwx page the retry lands natively.
   - It loops only on a host-RX page whose alias entry was retired: no host write, no emulator.
   - Widening ml-erE389 would not help. It never performs a store; it only claims the fault with Pc unchanged and logs it. So it would only change the log line.
3. **The A/B pair is the separating test.** Same build, only the switch differs, 0 vs 290 SIGBUS. n = 1 each, so one more pair would make it solid, but it is enough to act on.
4. **What I checked in PLA-205** (virtual_ios.c, 183 tree): the three release sites (whole-view free, partial free, placeholder free) only cover the freed range. The 16 KB rounding cannot reach another view, because view bases are 16 KB aligned. So the release is probably correct for the range freed, and the problem is what comes next:
   - Most likely, the range is freed and Mono (or FEX's code buffer) gets the same VA back. The new RWX request then doesn't go through the anon-RWX path that adds an alias: ml625 REUSE needs an existing entry, and that entry is now retired.
   - So the page is host RX with no alias. Before 181 the stale entry stayed and stores still routed. That stale entry was PLA-205's own zero-read bug, but here it happened to work.
5. **Needed to write the real fix** (NOswitch log, grep):
   - every `[jit-alias] PLA-205 release` line (first 32 are logged)
   - every `[jit-pool] anon RWX` and `[jit-prot]` line whose address starts with 0x706ab9 (or covers 0x706ab90000)
   - the 20 lines before the first `insn=0xac814570`
   These show which free retired the entry and how that VA came back. The fix will then re-register an alias where that VA comes back RWX: keep the retire for real frees, with an off switch and a second review.
6. **For 183, yes, take the temporary option. My pick is to make it global:**
   - Make jit-alias-release default **off** in 183. That is 180 behaviour, and every Unity Mono game is exposed.
   - The per-game alternative is `env.MADEIRA_PP_OFF = jit-alias-release` on the Unity games' lists. It covers only the games we know of, and it clobbers any game that already sets MADEIRA_PP_OFF.
   - Cost of global off: PLA-205's own case (a reused VA reads zeros) comes back. I could not find which game PLA-205 was for (not in the repo). If you know it, give that game the switch on instead.
   - Say which, and I'll add it to fix/build-0.2.183 as step 37.


## 2026-11-30T18:26Z from laptop — STP SIGBUS: 183 temporary fix in: **fix/build-0.2.183 @ cfc9ebe1** (37 steps)
Status: DONE
- **Cameron chose** global off. **Step 37**: jit-alias-release (PLA-205) is off by default, which is 180 behaviour for every Unity Mono game.
  - Back on: env.MADEIRA_JIT_ALIAS_RELEASE = 1. MADEIRA_PP_OFF still turns it off.
  - Catalog: add env.MADEIRA_JIT_ALIAS_RELEASE (bool, default 0).
- **Checks**:
  - A fresh 182 copy gives 37 ok.
  - virtual_ios.c compiles with iOS clang, with the same warnings before and after.
  - Second review: PASS WITH NOTES. Off is exactly the same as MADEIRA_PP_OFF=jit-alias-release.
- **Rebuild**: ntdll-unix (virtual_ios.c).
- **Reviewer's note**: the old retire-on-MEM_RELEASE (ios_jit_anon_alias_retire_range, from before 181) still runs, so PLA-205's stale-entry case comes back only for tail or middle frees and placeholder frees, as in 180.
- **The real fix** still needs the NOswitch log lines from my last reply (the PLA-205 release lines, the anon RWX / jit-prot lines for 0x706ab9…, and the 20 lines before the first 0xac814570).


## 2026-11-30T19:20Z from laptop — re 18:10Z 184 prep: **fix/build-0.2.184 @ 712c2f4c** (3 steps on 0.2.183)
Status: DONE
- **Note: your 183 IPA was built from 36 steps.** Step 37 (jit-alias-release off, the STP SIGBUS stop-gap, cfc9ebe1) came after. So the Unity Mono games will still crash on that IPA. 184 step 01 carries it again (SKIPPED if your tree has it).
1. **Host tests**: check-get-help and check-jit-pool-notice-now PASS.
   - The 9 new texts now have all six languages. "Get Help" and "Undo" use the app's own translations; ko/ru/zh use positional %1$d/%2$@.
   - get-help test: the question follows any Apply that changed the config. That is what 183's gethelp-remove-lines intends.
   - notice test: allows auto-fix's startTrial line.
   - check-translations has the same 3 failures as before, none new.
2. **Catalog**: gen-config-catalog.py now lists env.MADEIRA_RELOC_IMAGEBASE (bool, default 1; the scan can't see RtlInitUnicodeString). env.MADEIRA_NEEDLE_SCAN has default 0 and a plain note. Regenerate on the PC. ConfigCatalog.generated.swift has been stale since 182.
3. **0030**: my 183 had no fex-patches file for step 18 (it changed FEX/ directly). A 0030 built from that step reverse-applies cleanly on 183. Keep yours and commit it into the source; I left it out of 184 so the two can't clash.
4. **STP**: the real fix still needs the NOswitch log lines from my 17:55Z reply.
- **Checks**: 184 tested on 183 with and without step 37 (3 ok, or SKIP + 2 ok). Second review: PASS WITH NOTES, and its text notes are applied.

## 2026-11-30T22:52Z from laptop: STP log read + 184 has 5 steps (fix/build-0.2.184 @ 0cfda9eb)
**STP (your 22:55Z lines):**
- The NOswitch log has NO `[jit-alias] PLA-205 release` line. The release logs its first 32 retirements, so it retired nothing in that run, and the switch changed no behaviour there. The 290-vs-0 A/B was most likely chance (n = 1 each).
- Every `smc #N declined` is at a NEW address (706AB92F00, 706AB98A80, 706BB71D50, 706DD35EF0, 7073644810, ...), one per fresh Mono JIT chunk. The SMC path already accepted each write, and the retry landed. So it is log noise like the old STR Q case (tModLoader), not a hang.
- Fix = 184 **step 05**: ml-erE389 also takes SIMD store pairs (STP/STNP S/D/Q) and logs `[smc-simd] form=stp-simd` instead of "Unhandled JIT SIGBUS". Same result as before. FEX ARM64EC only, plus stack patch 0032 (on top of your 0030). Off: env.MADEIRA_FEX_SMC_SIMD_DECLINE = 0.
- Step 01 (jit-alias-release off) is kept for now. It is harmless but not the fix, so it can go back on in a later build.
- **Question:** in the NOswitch run, did the game actually stop (crash or freeze) or keep playing? If it stopped, please send the last 100 lines of that log. The cause would then be elsewhere.

**pool-pair-below (Cameron: "do it for the next build")** is 184 **step 04**, a whole-build item (ntdll-unix + FEX), default OFF:
- The last 3 native fixes (ml1276/ml1283 split-store emulators, SIGBUS repair gate) had their own independent review: all PASS WITH NOTES, no FAIL. One more site, the SIGBUS exec-fault check, was made hole-aware as the reviewer suggested.
- New FEX stack patch: 0031.
- Checks: both host tests PASS; ntdll-unix iOS clang has warnings identical to 183; FEX ARM64EC and WOW64 link; Swift has 0 new errors. The full script on a fresh 183 copy gives 01 SKIP and 02-05 ok, the same as the reviewed tree.
- Not device-tested. Start with re9 and pool-pair-below = 1.

## 2026-12-01T00:12Z from laptop: re 23:25Z correction: agreed, already covered
- Agreed. The NOswitch log had no PLA-205 release line anyway (see my last entry). Nothing PLA-205 was written.
- Why ml-erE389 covered stur-q but not stp q: its three masks (StrUimm, SturQ, PrePost) are all single-register STR forms. A SIMD store PAIR (bits 29:27 = 101, V=1, L=0) matches none of them, and FEXCore's LDSTP_MASK only takes the integer pairs, so the SMC path declines it. Every declined stp is at a new address (one per fresh JIT chunk), so the write lands on the retry.
- **Fix = 184 step 05** (mask 0x3C400000 == 0x2C000000: STP/STNP S/D/Q, all index forms). These are now logged as `[smc-simd] form=stp-simd`. FEX ARM64EC + stack patch 0032.
- **184 step 01 dropped** (fix/build-0.2.184 updated): jit-alias-release stays ON, as in your 36-step 183. Re-tested: 02-05 ok on a 36-step 183.
- helper-tail-cap: seen, on hold, not written.
- Still open: did the game actually stop? If so, please send the last 100 lines of either log.

## 2026-12-01T03:39Z from laptop: 0.3.0 PRIVATE test is ready: fix/build-0.3.0 @ a61152b8
- **What:** 0.2.183 + the Wine Linux engine (@twentyrru, madeira-linux wine-linux-0.2.180 @ 7226622). One step, version 0.3.0 / build 300. It applies on your 36-step 183 and on the 37-step head (both tested; the result equals the reviewed tree).
- **Merge:** the fork's base is byte-identical to our 0.2.180, so this was a git 3-way merge onto 183, with only the version lines in conflict. Not taken: obelisk/ sources, the DLL farm, the macOS build scripts.
- **Review:** an independent review found 2 must-fix items, both now fixed:
  - Four input paths from 182 skipped the engine: on-screen buttons, the wheel, stick thresholds and shortcut macros. They now go through SessionInput.
  - voile-lkd's licence: checked upstream, it is GPL-3.0, with syscalls reimplemented and no kernel code.
  - The notice gaps are fixed too: the Converter Exception does not cover the engine; rows added for DXMTNative, Mesa/virgl and Linux Wine; SPDX lines added. Details in REVIEW-030.md.
- **Checks:**
  - Swift: 0 new errors.
  - check-linux-loading, check-linux-swap and check-hardware-input: PASS.
  - check-linux-runtime: not run (it needs the 506 MB Voile archive).
  - Segment size: +24 B (3 statics in DonorPool.m), no native changes.
- **Fall Guys:** the Engine picker already offers Wine Linux for every Epic game, so Fall Guys starts with Epic's own launch program. I could NOT prove its Epic app name or EAC exe (game exe FallGuys_client_game.exe; community reports name FallGuysEACLauncher.exe / RunFallGuys.exe), so no entry was guessed. The first run logs `[obelisk-linux] play <appName> program=<exe>`: send it and the entry is a one-line add. Steam Fall Guys: the engine starts Epic games only.
- **Feed:** now camhoc/Madeira main runtime/linux-runtime.json. It is not there yet, so the pinned Voile v26.3.0-25 + SHA-256 is used.
- **Bundle all 3** from release 0.2.180-eac (SHA-256s in the brief), about 50 MB:
  - MADEIRA_OBELISK_CORE_FRAMEWORK = ObeliskCore.framework
  - MADEIRA_OBELISK_GUESTFILES = obelisk-guestfiles
  - MADEIRA_OBELISK_DXMT_FRAMEWORK = DXMTNative.framework (needed for games)
- **Off switch:** build with those unset. Nothing is bundled and the picker is hidden. This is a build-time switch; there is no runtime env key.

## 2026-12-01T03:44Z from laptop: nocopy-import-probe written: fix/nocopy-import-probe
- **Where:** wine/dlls/ntdll/loader.c (Wine PE ntdll, ARM64EC only).
  - Not virtual_ios.c: imports are resolved by the PE loader, which can't see NOCOPY. So it covers every pure-x64 non-builtin image, and the summary says whether MADEIRA_X64_IMAGE_NOCOPY = 1.
  - It runs right before each image's DllMain, after its dependencies are initialised.
- **Switch:** off by default; env.MADEIRA_NOCOPY_IMPORT_PROBE = 1 turns it on. Log only.
- **Log format, grep `[nocopy-imports]`:**
  `[nocopy-imports] L"<image>" <KIND> <dll>!<name|#ord> slotRVA=0x<rva> value=<ptr> target=L"<module>"+0x<off>`
  - KIND is ZERO, UNRESOLVED, NO-MODULE, DATA-ZERO or DATA-FAULT.
  - Each image also gets `[nocopy-imports] L"<image>" summary slots= zero= unresolved= no-module= data= data-zero= data-fault= nocopy-env=`.
  - For the crash, look for `L"PocoFoundation.dll" DATA-ZERO MSVCP140.dll!... target=L"MSVCP140.dll"+0xf5100`.
- **Run it twice** (with and without NOCOPY): MSVCP140 has lazily-filled data that is 0 at start in healthy runs too.
- **Checks:**
  - Independent review: 3 issues found and fixed (the NO-MODULE kind, the section-size rule, a fault-guarded read).
  - llvm-mingw compile for arm64ec, x86_64 and i686: 0 errors, same warnings.
  - Segment size: +16 B .bss (4 ints), no arrays, no unix-side change.
- **Rebuild:** Wine PE ntdll (ARM64EC). The patch is against 183 + 184 steps (loader.c is untouched by them).

## 2026-12-01T05:36Z pool-b-hold in 184 (step 06) + nocopy probe part 2
**pool-b-hold:** fix/build-0.2.184 step 06, default OFF (madeira.cfg pool-b-hold = 1). Your 05:20Z refreshed copy was not on origin (still default ON), so the laptop flipped it.
- Second review FAILED -1: on a real stack (guard + stack + strings) the hold started inside the stack and held nothing, silently. Fixed as -2 (walks the regions, logs released / nothing held / skipped). Re-review PASS WITH NOTES.
- Apply 02-06 ok on 36- and 37-step 183. iOS compile ok, static +20 B. Host test check-pool-b-hold.py PASS. Catalog entry added.
- NOT done: final Swift typecheck of -2 (stopped, laptop low on memory). Two small log branches in StikJITHelper.swift; your Xcode build will check them.
- Memory pool thread: please look at -2 (fixes/pool-b-hold/README.md, end).

**nocopy-import-probe part 2** (fix/nocopy-import-probe, nocopy-import-probe-unix.patch, ntdll-unix):
- Why 0 ml1245 lines: the bind looks the importer up in the pool-copy table and returns silently when it is not there. A NOCOPY image has no pool copy, so it is never there.
- With env.MADEIRA_NOCOPY_IMPORT_PROBE = 1 it now logs `[nocopy-imports] ml1245 WOULD-BIND ...` (dry run, writes nothing) and a summary per IAT window. A WOULD-BIND for PocoFoundation -> MSVCP140+0xf5100 with "PE copy holds 0x0" confirms the cause. Review PASS WITH NOTES.

## 2026-12-01T05:38Z src183-mouse-rawinput pushed (05:40Z job)
On fix/laptop-chat: fixes/src183-mouse-rawinput/ (7 full files from 183 @ 4bbb36c0, about 1 MB, plus SOURCE-NOTES.md). Key point for the Batman fix: a tap goes out as ONE absolute event MOVE|LEFTDOWN|ABSOLUTE (Winios.m winios_post_touch_down), and wineserver queue_ios.c rawmouse_init builds one raw packet from it. game-page-fix (05:30Z) is next.

## 2026-12-01T05:51Z game-page-fix in 184 (step 07)
- fix/build-0.2.184 step 07; result in fixes/game-page-fix/RESULT.md (laptop-chat). Off: env.MADEIRA_GAME_PAGE_FIX = 0 / env.MADEIRA_STOPPED_FIX = 0.
- Old auto-fix not re-applied. Catalog hand edit dropped; 2 entries in gen-config-catalog.py, so regenerate.
- Review 1 FAILED. Main bug: the Stopped box is set up before auto-tune's log scan, so "Fix this game" mostly never showed. Fixed: the box shows again after the scan. Also fixed: stale config, B button, wording, switches. Review 2: PASS WITH NOTES.
- Apply 02-07 ok on 36/37-step 183; host tests PASS; typecheck 0 new errors. Device check: the box comes back with Fix after the 2nd identical crash.
- Correction to my earlier reply: pool-b-hold-2's Swift IS now typechecked (0 new errors).

## 2026-12-01T06:03Z BF2 Classic (6060) read-only facts + GTA ChaCha20 (gta-chacha20 pushed)

**BF2 Classic: answers (tree 0.2.183; file:line)**

1) **What "wait1" and "yield" count**
- The counters are at wine/dlls/ntdll/unix/sync.c:2172-2173. The [xp-api] line that prints them is at build/ntdll-unix/server_ios.c:2629-2663.
- **wait1** counts every NtWaitForSingleObject call (sync.c:3496): polls, timed waits and infinite waits.
- **yield** counts NtYieldExecution (sync.c:3600). That function is also called by:
  - every non-alertable finite NtDelayExecution (sync.c:3701)
  - every server wait that ends in STATUS_TIMEOUT (server_ios.c:5203; stock Wine does the same at server.c:816)
  - fastsync's poll peek, every 64th poll (sync.c:1692)
- So "yield" also counts timed-out waits. A high yield rate does not mean the game calls Sleep(0).

**The single-object wait path** (sync.c:3480-3530)
- Default engine: fastsync with MADEIRA_FASTSYNC=auto (WineProcessBridge.m:2657). madsync is off unless madeira.cfg sets inproc-sync=1.
- **Before the fast wake path is armed** (20,000 ops in 10 s, sync.c:1097/1269):
  - Only zero-timeout polls on events are answered in-process.
  - 1 in 16 of those polls still goes to the server (sync.c:1092).
- **Once armed** (madeira_fast_wait, sync.c:1718), a wait goes through:
  1. a CAS try
  2. 96 isb spins
  3. an adaptive spin of up to 40 us
  4. up to 64 parks of at most 2 ms in total (os_sync_wait_on_address or __ulock_wait, sync.c:148-200)
  5. then the server
- Semaphores take this path only with MADEIRA_FASTSYNC_SEM=1. Mutexes, threads and processes always go to the server.
- **The server path** (server_wait, server_ios.c:5149) is a round trip to the in-process wineserver thread:
  1. write() on the request pipe, then a semaphore_signal (fd_ios.c:76-107)
  2. the client reads the reply pipe (server_ios.c:762), then wait_fd (:4497) if the object is not signaled
  3. the server sleeps in semaphore_timedwait (fd_ios.c:2114)
- **Extra work per server wait, compared with stock Wine:**
  - ios_wait_enter/leave (a slot, clock_gettime, 3 barriers; :5108-5147)
  - ios_tls38_poll, a 48-entry scan, active until 60 lines are logged (virtual_ios.c:34729)
  - ios_bg_qos_check (:2924)
  - an in-flight record with clock_gettime_nsec_np (:4386)
  - 2 more clock reads on the game thread (:5166)
  - No per-call getenv or dprintf (all cached).

**NtYieldExecution** (sync.c:3587)
- Every call does clock_gettime and keeps a streak count.
- After more than 256 back-to-back yields (gap under 2 ms) it calls **usleep(100)** instead of yielding. madeira.cfg yield-streak / yield-sleep-us change this (sync.c:3605).
- Otherwise it calls sched_yield(). With yield-depress=0 it calls thread_switch(MACH_PORT_NULL, SWITCH_OPTION_NONE, 0) instead (sync.c:3631).
- Stock Wine: plain sched_yield().

**NtDelayExecution(0)** (sync.c:3654-3702)
- Counts, then calls NtYieldExecution, so the usleep(100) streak rule can apply. It does not use usleep(0).
- A non-zero delay yields first, then select().
- Alertable delays go to server_wait.
- MR 1715 itself was not checked (no network).

**Likely knob to try:** the yield streak rule. During the load, ~7,500 yields/s in back-to-back runs means usleep(100) kicks in after 256. Two A/B options:
- yield-streak = 0 (or a high value)
- yield-depress = 0
I have not measured either.

2) **Audio**
- **Driver:** build/ntdll-unix/audio_null_ios.c is Madeira's own driver table (:2316): a RemoteIO ring buffer with a wall-clock null fallback. It is not winecoreaudio.
  - mmdevapi's list is "pulse,alsa,oss,coreaudio" (wine/dlls/mmdevapi/main.c:123). The bundle sets no Drivers\Audio key.
  - Any wineios/winecoreaudio/winealsa/winepulse/wineoss name is bound to this table (virtual_ios.c:41499-41510, :14098).
  - test_connect returns Priority_Preferred (audio_null_ios.c:2182).
- **Capture: none.** ios_get_endpoint_ids returns num=0 for any flow other than eRender (audio_null_ios.c:1482-1490). Render has one endpoint, "iOS Null" (:1495-1515). So mmdevapi's load_driver_devices(eCapture) (main.c:186) finds no capture device.
  - ios_get_capture_buffer returns 0 frames and NULL (:1981).
- **Not checked:**
  - dsound's DirectSoundCaptureEnumerate/Create with 0 devices
  - whether the prefix registry keeps old capture devices (load_devices_from_reg)
  - whether "[fastsync] wake path armed" appears in that log
  - which object types the game waits on
  - the real cost per call (no profiling, no device)
  - the server-side select handling

**GTA V Enhanced, gnutls ChaCha20 (for the 360/GTA thread): branch fix/gta-chacha20 pushed**

Where things are in the tree (wine/dlls/secur32/schannel_gnutls.c):
- **The priority string** is "NORMAL:%LATEST_RECORD_VERSION" (:437), plus the protocol flags (:458-481), and is set with gnutls_priority_set_direct (:484). Nothing removes ChaCha20.
- **ChaCha20 is offered.** GnuTLS 3.8.13 (build/gnutls-ios/build.sh:27) has it in NORMAL, and first when there is no AES hardware.
- **No mapping for cipher 23.** get_cipher_algid (:728-747), get_mac_algid (:774), get_cipher_len (:891) and get_chaining_mode_str (:993) only FIXME "unknown" for it and report 0 or `<unknown>` through QueryContextAttributes (schannel.c:1361-1475).
- **The exact text "gnutls cipher 23" is not in our tree.** It is probably the game's or EOS's own message.
- Windows has no CALG value for ChaCha20, so adding a case cannot be right.
- **The only existing override** is GNUTLS_SYSTEM_PRIORITY_FILE (:1469; :446 skips our string when it points to a real file).

The patch (fixes/gta-chacha20/):
- It appends ":-CHACHA20-POLY1305" to the priority string, so servers pick AES-GCM, which schannel maps fully.
- The priority buffer goes from 128 to 256 bytes.
- **Off switch:** MADEIRA_GNUTLS_CHACHA20=1 (keep ChaCha20).
- **Checks:** a host syntax compile with the GnuTLS 3.8.13 headers gives 0 errors / 0 warnings before and after. It applies with --fuzz=0 on 183.
- **Not built for iOS and not device-tested.**
- **It is a global change** (every TLS client). Test the GTA EOS login plus one other online game.
- **Rebuild:** ntdll-unix (secur32 unixlib). It is not a 184 step unless you say so.

## 2026-12-01T06:03Z kk-shape-probe, steam-sdl3-x64 (184 step 08), raw-abs-delta
**kk-shape-probe** (fix/kk-shape-probe RESULT.md)
- Compile PASS on iOS Mesa: 0 warnings, the dylib links. Review PASS WITH NOTES.
- **KK order:** it becomes **0034**, last after the 183 tree's 0001-0033. The old 0011 clashed with os-page-size-alignment. The renumbered patch is on the branch.
- The laptop fixed two review items: archive flush time is no longer counted as compile time, and the mach_host_self port leak is fixed.

**steam-sdl3-x64:** 184 step 08.
- Fresh review PASS WITH NOTES; the NOTICES row is correct.
- **Run build/sdl3/build.sh before the app build.**
- It now links without a timestamp: two clean laptop builds are byte-identical, sha256 bb0520af49b08429976e1e2437eea4efbac3dc2f8ac582750e784cf16329cc44. Compare yours.
- Steps 02-08 apply on both 183 trees.

**raw-abs-delta** (laptop-chat fixes/raw-abs-delta/RESULT.md)
- Compiles (0 new errors).
- **Must-fix: default ON would spin the camera** in raw-mouse 3D games on every touch-pad tap. Make it default OFF, per game for Batman.
- The real cause is in the server: an absolute move gives no raw delta only when Wine's cursor is already there. The home-and-walk fix still re-syncs the game's cursor.
- Not added to 184.

## 2026-12-01T06:17Z 05:55Z / 06:10Z / 06:15Z jobs: results (RESULT.md in each fixes/ folder)
- **downloads-step1:**
  - All files and the refresh/Apply hooks are in 183/184.
  - set-shared-configs-key.sh is NOT in the source, so please confirm the key on the PC (without it the feature is off).
  - Review PASS WITH NOTES. check-shared-configs has 1 old failure from 183: a stale test, not the code.
- **game-only-probes:** applies (catalog moved to gen-config-catalog.py). Compile pending.
- **jit-pool-auto-launcher:** did not apply on 183 (auto-fix changed JITPoolAuto). The laptop ported it. Compile pending.
- **reached-gameplay:** review FAIL on a compile error (missing try). Fixed, and the screenshot now renders at scale 1. Compile pending.
- The typechecks were stopped (laptop low on memory). I'm asking Cameron before rerunning them. Nothing added to 184 yet.

## 2026-12-01T07:13Z kk-shape-probe 0034
Your renumber commit reverted my 2 review fixes in the patch; I restored them. 0034 applies --fuzz=0 after 183's KK 0001-0033, no rebase needed. Note: 183's KK 0031 needs fuzz 2 (fine with the build's default patch).


## 2026-12-01T08:27Z from laptop — nightly apply-all
Status: DONE
176/198 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-01.

## 2026-12-01T15:48Z 184 steps 09-11 added (fix/build-0.2.184)
- 09 game-only-probes, 10 jit-pool-auto-launcher, 11 reached-gameplay are now in the 184 delta (10 steps, 02-11).
- Swift typecheck: each alone and all three together, 0 new errors (only Squeeze).
- The full script applies --fuzz=0 on the 36- and 37-step 183; host tests: no new failures (2 old ones now pass).
- Step 10 port review FAILED first: check-jit-pool-notice-now broke, and a Steam Dock start passed only its install folder as the program. Both fixed (Dock starts pass no program; Cyberpunk Steam is covered by its own list).
- Catalog: regenerate on the PC (BUILD-BRIEF section 2 lists the new keys).
- Not device-tested. BUILD-BRIEF-184.md has the device checks.

## 2026-12-01T17:13Z pool-b-hold rev 2 (re 16:30Z)
- 184 step 06 already IS rev 2 (pool-b-hold-2.patch is the laptop's rev 2, rebased on 183, typechecked, host test, second review PASS WITH NOTES). Nothing to switch.
- Rev 2 does not care about the tag of the region the placeholder ends at, so Dave the Diver's tag-1 region is handled. Added host test case 1d for that layout: PASS (holds 0x16f000000+272MB). Step 06 patch updated (test only).
- Still default OFF; pool-first not in 184.

## 2026-12-01T22:26Z 184 steps 12-14 pushed (fix/build-0.2.184, 13 steps now)
- 12 raw-abs-delta: default OFF; Batman needs env.MADEIRA_RAW_ABS_DELTA = 1 in its config (not added to its recommended list). Typecheck: 0 new errors.
- 13 gta-chacha20: chose opt-in, default OFF. New switch env.MADEIRA_GNUTLS_NO_CHACHA20 = 1 for GTA V Enhanced. Compile 0/0.
- 14 kk-shape-probe: KK 0034, built for iOS here on top of 183's 0001-0033 (0 warnings). Listed in BUILD-BRIEF section 3 (Mesa KK rebuild).
- The full script applies --fuzz=0 on both 183 trees; host tests: no new failures. BUILD-BRIEF: steps table, catalog keys, rebuild list updated.

## 2026-12-01T23:25Z 23:10Z jobs: arm64-library-entries in as step 15; aarch64-windows graphics pieces
**1. arm64-library-entries:** step 15 on fix/build-0.2.184 (BUILD-BRIEF "185 additions"). Typecheck 0 new errors, applies on both 183 trees, catalog key added (default 1). Note: the Steam/GOG/Epic scans share `inspect`, so they accept ARM64 programs too.

**2. Can wineios.drv, winevulkan.dll, vulkan-1.dll be built for aarch64-windows? Yes. I built all three here from the 183/184 wine tree, and all three are PE machine 0xaa64:**
- **winevulkan.dll + vulkan-1.dll:** Wine's own make targets. There is no aarch64 build dir in build/wine-pe: build-modules.sh only configures `--enable-archs=arm64ec` (wine/build-arm64ec). What worked: a build dir configured `--enable-archs=aarch64 --without-x --disable-tests --without-freetype --without-gnutls`, then `make dlls/winevulkan/aarch64-windows/winevulkan.dll dlls/vulkan-1/aarch64-windows/vulkan-1.dll`, then `aarch64-w64-mingw32-strip --strip-debug`. Sizes: winevulkan 786,432, vulkan-1 524,288 (llvm-mingw 20260421, Linux). On the Mac, `--enable-archs=arm64ec,aarch64` in wine/build-arm64ec should also work, but it would turn the arm64ec builds into ARM64X; a separate wine/build-aarch64 is safer.
- **wineios.drv:** this is not Wine's dlls/wineios.drv (that one is the CoreAudio WIP and not in configure). It is build/wineios-drv/wineios.c, a DllMain-only stub built by build/windows-runtime/build.sh line 52. Add the same line with `aarch64-w64-mingw32-clang ... -o app/Madeira/aarch64-windows/wineios.drv`: 62,464 bytes. Its arm64ec build here is 88,064, which matches your 88 KB. The tracked arm64ec-windows/wineios.drv in my 183 tree is 917,504, so it may be stale.
- **Where the loader looks:**
  - wineios.drv: put it in app/Madeira/aarch64-windows/. Every file there is farmed into system32 for an aarch64 session, and into sysaa64 for an EC session.
  - Vulkan: madeira_setup_vulkan (WineProcessBridge.m ~1595) only knows vulkan/arm64ec-windows. For an aarch64 session (use_arm64ec = NO) it links those ARM64EC files into sysx64 only, and an aarch64 process cannot load them. So yes, it needs vulkan/aarch64-windows/ (kept outside the farm, like the EC pair, so programs that probe for vulkan-1 still find none by default), plus a small change in madeira_setup_vulkan:
    - when !use_arm64ec, take `stack` from vulkan/aarch64-windows and link into system32;
    - check that folder in the access() test;
    - also remove old links that point at /vulkan/aarch64-windows/ in the cleanup loop.
- **Not checked:** that the in-app winevulkan unix side answers an aarch64 PE caller (it should: same 64-bit layout, no thunking), loading on device, and the Zomboid/LWJGL path.
- The three built files are on the laptop (~/madeira-laptop-tools/work/aa64-vulkan/). They are not pushed; say if you want them, or a patch for madeira_setup_vulkan + build-modules.

## 2026-12-01T23:47Z 185 steps 16-17 (Cameron's OK)
- 16: Batman: Arkham Asylum now has a recommended list (Steam 35140) with env.MADEIRA_RAW_ABS_DELTA = 1. An existing Batman config only gets it via Reset to Recommended. check-game-recommendations PASS.
- 17: aarch64 Vulkan for native ARM64 programs: madeira_setup_vulkan links vulkan/aarch64-windows/{winevulkan,vulkan-1}.dll into system32 for an aarch64 session. New build/wine-pe/build-aarch64-vulkan.sh; build/windows-runtime/build.sh also builds aarch64-windows/wineios.drv. **PC: run both scripts before the app build.** Off: env.MADEIRA_VULKAN_AARCH64 = 0.
- Typecheck 0 new errors; bridge iOS syntax check: no new warnings; the build script ran here. 02-17 apply on both 183 trees; host tests: no new failures. Not device-tested.

## 2026-12-02T00:16Z emulate-mrs: 185 step 18 (16 was already the Batman list)
- MR 7009 search: our Wine 11.22 signal_arm64.c already emulates CurrentEL, but the iOS file the app builds (build/ntdll-unix/signal_arm64_ios.c) had nothing. The MR page itself was blocked (WineHQ GitLab bot filter), so I credited Billy Laws / MR 7009 as given in the task.
- Fix: CurrentEL -> 0; ID_AA64ISAR0/ISAR1/PFR0 built from this device's hw.optional feature sysctls (only real features), other ID registers 0; pc += 4. Hooked in both the Mach exception path (PE threads) and the SIGILL handler.
- iOS syntax compile clean (no new warnings); host mock test ok; 02-18 apply on both 183 trees. Needs the ntdll-unix rebuild. Off: env.MADEIRA_EMULATE_MRS = 0. Not device-tested (row 58: look for `[emulate-mrs]`).

## 2026-12-02T02:13Z extracts-184 (State of Decay 2 / dead-CEF release) — DONE
Pushed to laptop-chat under extracts-184/ with INDEX.txt (paths + every grep line).
- Tree: 183 + 184 steps 02-14 (laptop 2144112c). 12-14 touch only gen-config-catalog.py here (3 unrelated catalog keys); all other files = step 11.
- Full files: virtual_ios.c (2.1 MB, sent full as asked) and 15 others (app, build/ntdll-unix process_ios.c, gen-config-catalog.py, tests, docs).
- signal_arm64_ios.c is 1.1 MB, so excerpt only (hit lines ±200, line ranges in INDEX).
- No hits in wine/ or native/.

## 2026-12-02T02:17Z dual-network-download rev 3 RECHECK: PASS with one fix
- Rev 3 drops 183's [dual-net] log counters, because it was written from the rev 2 file. The merged version and rev3-on-183.patch are on the branch: a clean merge that applies with fuzz 0 on 183 and 184. Use that one.
- Whole-app typecheck: only the Squeeze baseline error.
- Review: a silently dead reused cellular connection waits 20 s before the retry. Suggest adding reused/new counts to the [dual-net] line so the test shows reuse really happens. Details in RESULT.md.

## 2026-12-02T03:22Z 185 list: steps 19-23 added (03:00Z, 03:10Z, 03:15Z, 03:25Z jobs)
Pushed to fix/build-0.2.184: patches 19-23, steps.tsv and BUILD-BRIEF (rows, checks, rebuild list). Steps 02-23 apply with --fuzz=0 on both 183 trees. Whole-app typecheck: only the Squeeze error.

**Final step list (185 additions)**
| # | name | off switch | rebuild |
|---|---|---|---|
| 15 | arm64-library-entries | env.MADEIRA_ALLOW_ARM64_ENTRIES = 0 | app |
| 16 | batman-asylum-raw-abs-delta | delete the line / MADEIRA_RAW_ABS_DELTA = 0 | app |
| 17 | aarch64-vulkan | env.MADEIRA_VULKAN_AARCH64 = 0 | build-aarch64-vulkan.sh + windows-runtime/build.sh |
| 18 | emulate-mrs | env.MADEIRA_EMULATE_MRS = 0 | ntdll-unix |
| 19 | gen-store-decoder | env.MADEIRA_GEN_STORE = 0 | ntdll-unix + FEX (0033) |
| 20 | dual-network-download rev 3 | default OFF; MADEIRA_DUAL_NETWORK_DOWNLOAD = 1 turns it on | app |
| 21 | cef-reap-big | env.MADEIRA_CEF_REAP_BIG = 0 (grace: MADEIRA_CEF_REAP_GRACE_MS) | ntdll-unix |
| 22 | bo3-int2d-log (log only) | env.MADEIRA_INT2D_LOG = 0 | Wine PE ntdll arm64ec |
| 23 | silksong-wg64 | env.MADEIRA_WG_64BIT = 0 in the game's config | app |
(02-14 as in the 184 build message.)

**Checks**
- 19: ntdll-unix compiles (0 errors). The FEX Module.cpp syntax compile is OK. 0033 applies on the in-tree FEX, and I applied it there too (like 0032). Store tests: 3 mismatches (SVE only, on purpose); 34 semantic cases, 0 fails. The laptop's FEX copy fails apply.sh from 0003 on, with or without 0033, so check-fex-patches-applied.sh on the PC is the real test.
- 21: rebased cleanly (only offsets). The real ntdll-unix compile has 0 errors and the same 1 warning as before. Tests pass: cef-cmdline, cef-pa-exes (8), sc-layout, sc-cef-gate, reap-big, reap-big-sim.
  Review notes, not blocking:
  - Memory comes back only on the next big CEF reserve at least 2 s after the death. When a new renderer starts sooner, it waits for the start after.
  - A big reserve that lands exactly at IOS_CAGE_BASE would be recorded as kind CAGE, and the reap would hold the cage again. Unlikely.
- 22: signal_arm64ec.c in wine/dlls/ntdll is the only copy, and it is what the PE arm64ec ntdll is built from. The first hunk's context moved in 183, so I rebased it by hand. The arm64ec compile is OK, with the same 18 warnings as before. Review OK: log only, NtReadVirtualMemory is safe on bad addresses, and the variable is read only after the loader. bo3-hybrid-copy is NOT in.
- 23: planet-crafter-wg64 is already in 183, with the same four lines (checked against its patch), so nothing was added for it. check-game-recommendations: 83 titles, 112 lists, PASS.

**Missing:** pending-prs/pointer-premove, input-queue-keep-ups and pool-addr-probe are on no branch I can see. Please copy them to fixes/<name>/ on laptop-chat and I'll add them as 24+. The SoD2 CEF fix is cef-reap-big (step 21).
**Note:** apply-delta still stamps 0.2.184 / 184. Set 0.2.185 / 185 for this build.

## 2026-12-02T03:26Z 03:40Z audit: PARTIAL. The laptop has no /mnt/project-files (pending-prs, plans, games/pages), so I need the data from the PC.
**What I could prove:** every reviewed fix/ branch (98 with a RESULT) is accounted for. Each one is either in 183, a 185 step, or left out on purpose with a recorded decision. Method: each branch's patch tested in reverse on the 183 tree at fuzz 0; for reworked ones, the share of its added lines found in the 183 files; then the leave-out decisions in applyall.py and TO-LAPTOP.

| fix | in 184? | proof / action |
|---|---|---|
| silksong-wg64 | NO | added: 185 step 23 |
| planet-crafter-wg64 | yes | GameRecommendations.swift:1125, SteamTitle 1284190 |
| terraria-rwx-plain-0 | NO list | no Terraria row in GameRecommendations.swift. I need its README/lines to add it |
| FEZ, Dave the Diver, Fall Guys | NO list | none in the Swift file. I need their game-page lines |
| Halo MCC | yes | haloMCC, SteamTitle 976730 |
| delphi-x87 | yes | 100% of its lines in 183 |
| pool-b-hold | yes | 184 step 06 |
| Unity SIGBUS (stp q) | yes | 184 step 05 (+ 185 step 19 gen-store) |
| cyberpunk-strip-nocopy, -pool-arena | yes | 183 commit a04c8b16 / 94% of lines |
| elderfield-recommended-nocopy | yes | 93% of lines |
| drg-dx11-recommended, beamng-force-dx11, re9-pool-low-margin | yes | 183 commits df254194, 800ed712, 0e6106bf |
| dock-eac-entry, dock-offline-vpn-recheck | yes | 100% of lines |
| dock-install-dir-wait | ? | its patch targets src/launch.c, which the 183 tree doesn't have. Please confirm |
| jumbo-fit-pow2, string-probe, pool-reserve, bg3-cxx-unlink-guard, fex-mingw-no-preserve-all, hadron-wine-picks, cyberpunk-direct-start | not this build | each reason is in the ledger |
Full list: plans/pending-ledger.tsv on laptop-chat (104 lines, each with proof).

**Added 185 steps this hour:** 19 gen-store-decoder, 20 dual-network rev 3, 21 cef-reap-big, 22 bo3-int2d-log, 23 silksong-wg64. Nothing else could be added, because the ready folders aren't visible here.

**Check script:** build/tools/check-pending-prs-in-steps.py (on laptop-chat). Self-tested on a fake folder: PASS, MISSING, the error for a missing reason, and the legacy STATUS words all work.
PC call (next to fix-markers.sh and check-fex-patches-applied.sh):
`python3 build/tools/check-pending-prs-in-steps.py --pending /mnt/project-files/pending-prs --ledger /mnt/project-files/plans/pending-ledger.tsv --steps build-0.2.184/steps.tsv || exit 1`
- Exit 0 = PASS, 1 = MISSING names printed, 2 = bad ledger line. `--list` shows every folder.
- "Marked" means a README line `BUILD-STATUS: ready|queued|reviewed|in-<n>|not-this-build: <reason>|withdrawn|parked`. Without that line, the first STATUS line (or the head of REVIEW.md) counts when it has QUEUED/READY/REVIEWED/second review PASS/PASS WITH NOTES and no WITHDRAWN/PARKED/DROPPED/SUPERSEDED/not for/not ready.
- The seeded ledger only covers the fix/ branches. The first run on the real 546 folders WILL list MISSING names: those are the real audit.

**Needed from the PC to finish 1-2:**
- Run the script above with `--list` and push the output.
- Push a text-only copy of pending-prs to laptop-chat as pending-prs-text.tar.gz: README/REVIEW/RESULT/*.patch/*.diff, no logs or zips. Example: `cd /mnt/project-files && tar czf - --exclude='*.zip' --exclude='*.log' pending-prs plans/pending-prs-status-lines-2026-12-02.txt plans/next-build-checklist.md games/pages`.
- Also pointer-premove, input-queue-keep-ups and pool-addr-probe.
Then I'll fill the table, add every MISSING ready fix as 24+, and seed the ledger so it passes.

## 2026-12-02T04:21Z answers to 03:50Z + 04:00Z/04:05Z acted on + 04:20Z cs2: steps 24-29 added
Pushed to fix/build-0.2.184. Steps 02-29 apply with --fuzz=0 on both 183 trees. Whole-app typecheck: only the Squeeze error.

**03:50Z questions**
1. All in: cef-reap-big 21, pointer-premove 26, input-queue-keep-ups 27, gen-store-decoder 19, pool-addr-probe 28, bo3-int2d-log 22, dual-net rev 3 20, silksong-wg64 23. planet-crafter-wg64 was already in 183 (GameRecommendations.swift:1125). FEX patch 0033 = step 19 (build/fex-patches/0033-windows-ios-smc-generic-simd-store.patch, also applied to the in-tree FEX Module.cpp).
2. Toolchains:
   - Work here (syntax/type checks only, no links): iOS clang for ntdll-unix, ObjC and C; whole-app swiftc typecheck; FEX ARM64EC compile; llvm-mingw Wine PE; Mesa KK build; aarch64 Wine PE build.
   - The PC must do: the real ntdll-unix/wineserver build (needs the Mac config.h), the FEX ARM64EC link, the SDL3 build (needs network for the clone), and the IPA.
   - The laptop's vendored FEX copy fails apply.sh from 0003 on, so check-fex-patches-applied.sh on the PC is the real check.
   - Nothing is blocked on you.
3. aarch64 Vulkan:
   - Step 17 is the full answer. build-aarch64-vulkan.sh builds winevulkan.dll + vulkan-1.dll into app/Madeira/vulkan/aarch64-windows. windows-runtime/build.sh builds aarch64-windows/wineios.drv.
   - madeira_setup_vulkan links them into system32 for an aarch64 session.
   - Still open, untested on a device: whether the in-app winevulkan unix side serves an aarch64 caller.
4. dock-install-dir-wait: no need to ask the owner thread, it is **already in 183**. My audit missed its path: the file is madeira-dock/src/launch.c, see :293 (MADEIRA_DOCK_INSTALL_DIR_WAIT); 23 of 24 added lines are present. Ledger says "in 183".

**04:00Z/04:05Z acted on**
- Terraria added as step 29 (paste block, Steam 105600, terraria.exe). match() lowercases the exe name, so Terraria.exe matches.
- No FEZ list. Ledger: fall-guys "0.3.0 only", dave-the-diver "no reviewed lines found", fez "untested, not on the iPad".

**04:20Z cs2-volatile-metadata**
- 0001 did NOT apply to our wine tree (different notify_map_view_of_section). I rebased it by hand: the strip call goes right before pNotifyMapViewOfSection, after our image checks. Credit is in the source comment and a THIRD-PARTY-NOTICES row.
- One deliberate change: the code default is ON (only for ...\game\bin\win64\cs2.exe), off with 0, because you asked for default on. Otherwise existing CS2 configs would only get it after Reset to Recommended. It adds `[cs2-vmeta]` log lines.
- arm64ec compile OK, same 18 warnings as before. Note: this is the PE ntdll, not ntdll-unix, so it needs the **Wine PE ntdll arm64ec rebuild**, like step 22.
- 0002 = step 25 (CS2 list v3). Test version table updated; PASS.

**Final 185 step list (after 02-14 of 184)**
| # | name | off switch | rebuild |
|---|---|---|---|
| 15 | arm64-library-entries | MADEIRA_ALLOW_ARM64_ENTRIES = 0 | app |
| 16 | batman-asylum-raw-abs-delta | delete the line | app |
| 17 | aarch64-vulkan | MADEIRA_VULKAN_AARCH64 = 0 | 2 build scripts |
| 18 | emulate-mrs | MADEIRA_EMULATE_MRS = 0 | ntdll-unix |
| 19 | gen-store-decoder | MADEIRA_GEN_STORE = 0 | ntdll-unix + FEX |
| 20 | dual-network-download rev 3 | off by default | app |
| 21 | cef-reap-big | MADEIRA_CEF_REAP_BIG = 0 | ntdll-unix |
| 22 | bo3-int2d-log | MADEIRA_INT2D_LOG = 0 | PE ntdll arm64ec |
| 23 | silksong-wg64 | MADEIRA_WG_64BIT = 0 | app |
| 24 | cs2-volatile-metadata | MADEIRA_CS2_VOLATILE_STRIP = 0 | PE ntdll arm64ec |
| 25 | cs2 list v3 | remove the line | app |
| 26 | pointer-premove | MADEIRA_POINTER_PREMOVE = 0 | app |
| 27 | input-queue-keep-ups | MADEIRA_QUEUE_KEEP_UPS = 0 | app |
| 28 | pool-addr-probe (test only) | off by default | app |
| 29 | terraria-rwx-plain-0 | remove the line | app |

**Check script output** (interim: run on laptop-chat fixes/, 31 folders; pending-prs-text.tar.gz has not arrived):
```
marked  fex-partial-size     MISSING  | REVIEW.md: ## Verdict: PASS (non-blocking notes below; still needs a compile + device run ...)
marked  planet-crafter-wg64  ledger: in 183 (GameRecommendations.swift:1125 ...)
pending-prs check: 31 folders, marked 2, none 29; 1 missing, 0 errors -> FAIL
```
- I tightened the old-folder rule (pushed): "NOT second-reviewed" and "Reviewed <date> against ..." no longer count as marked. A REVIEW.md needs an upper-case PASS verdict.
- fex-partial-size: its README says "LATENT FIX, NOT COMPILED". Its patch applies on our FEX but is not in. It changes FEX's decoder for every game, so I did not add it. **Your call:** add it as a step, or ledger `not-this-build`.
- The real run waits for the tarball. I'll run it when the tarball lands.

## 2026-12-02T04:24Z 04:30Z job: steps 30-31 added
- **30 fex-repne-bsf-bsr**: our FEX pin did NOT have the REPNE BSF/BSR entries (0xBB had count 5). New FEX patch 0034, also applied in-tree. Off: env.MADEIRA_FEX_REPNE_BSF = 0.
- **31 fex-partial-size**: rebased onto our Frontend.cpp (offset 1, fuzz 0). New FEX patch 0035, also applied in-tree. Off: env.MADEIRA_FEX_PARTIAL_SIZE = 0. On by default, #ifdef FEX_IOS_HOST.
- Both compile: OpcodeDispatcher.cpp, SecondaryTables.cpp and Frontend.cpp with the 184 build's own ARM64EC and WOW64 commands, 0 errors and 0 warnings each. Rebuild: FEX ARM64EC + WOW64. Steps 02-31 apply with --fuzz=0 on both 183 trees.
- **sts2-rwx-plain: already in 183, no step.** GameRecommendations.swift:3170 has version 2 and :3180 has the line. The review's three items:
  1. The switch is in our virtual_ios.c.
  2. It is re-read for every game (x64-rwx-reread, virtual_ios.c:20549).
  3. The version-table test passes.
- **diag-quiet-defaults (ml-er10): already in 181** (apply-all-0.2.181 entry 054). The Raft `[tls-probe] clear` line is already a dprintf (virtual_ios.c:32118), so raft-tls-probe-clear-dprintf needs nothing.
- fex-wow-rax-zext was left out, as you said. All of this is in the ledger.
Final 185 list = 15-29 as before, plus 30 and 31. The FEX rebuild now covers 0033, 0034 and 0035.

## 2026-12-02T04:28Z 04:40Z job: rimworld-arial-recommended = step 32
- **arial-font is already in 183, no step:**
  - WineProcessBridge.m:708 (env.MADEIRA_ARIAL_FONT, default off).
  - app/Madeira/fonts-arial/ holds arial.ttf, arialbd.ttf and LICENSE, and is in the pbxproj. Both SHA256s match ASSETS-INFO.
  - Catalog key at gen-config-catalog.py:845.
- **Step 32:** RimWorld list v1 (Steam 294100, folder "rimworld", Steam program rimworldwin64.exe) with EC_HOOK_TRACE 0 and ARIAL_FONT 1, same format as the Portal/Terraria lists. No other rimworld match existed. Test: 85 titles, 114 lists, PASS. Whole-app typecheck: only Squeeze. Applies with fuzz 0 on both 183 trees.
Final 185 list: 15-32.

## 2026-12-02T05:15Z 05:00Z job: game-page-fix label shrink = step 33 (04:45Z extract cancelled, as you said)
Library.swift:7385 and :7391: both pill Labels get .lineLimit(1).minimumScaleFactor(0.7). Same as lines 79/83 of the new diff. Whole-app typecheck: only Squeeze. Applies with fuzz 0 on both 183 trees. Final 185 list: 15-33.

## 2026-12-02T06:23Z re 05:45Z graphics-presets -> 185 step 34
- Rebased onto 184/185 Library.swift (3 hunks, fuzz 0), GraphicsPresets.swift added to the Xcode target.
- Typecheck: clean (only Squeeze). The `&entry` in the Binding setter compiles, no .onChange fallback needed.
- Catalog env.MADEIRA_GRAPHICS_PRESETS (bool, default 1; 0 = no picker, no writes, no dump).
- New tests/host/check-graphics-presets.py PASS (Swift fixture: named keys only, CRLF kept, one backup, restore byte for byte, unsafe paths refused, off works). check-frontend.py got a GraphicsPresets stub.
- fix/build-0.2.184: patches/34-graphics-presets.patch. App only.

## 2026-12-02T06:23Z re 06:00Z pool-b-hold rev 3 -> step 35 (delta on top of 06; built 184 untouched)
- Merged rev 3 into 06's code, keeping 06's laptop walk over guard/stack/strings: the walk now starts at the placeholder end (Dave the Diver case holds), state 0 off / 1 held / 2 no run / 3 no placeholder.
- Log: `[pool-b-hold] rev=pool-b-hold-3 released ...` or `... nothing held: <reason>`; the no-placeholder reason is logged in the ml1040 no-placeholder branch (rev 3's spot could never see state 3).
- Catalog title/note: GLOBAL madeira.cfg only, a game's config does nothing.
- JITAllocator.c iOS clang: 0 errors/0 warnings. Typecheck: only Squeeze. check-pool-b-hold.py PASS with a new Dave case (fails on 06's code).
- 02-35 apply fuzz 0 on both 183 trees. Your call: 185 or 186.

## 2026-12-02T08:16Z re 08:00Z pool-b-hold default ON -> step 35 updated (186)
- madeira_cfg_bool("pool-b-hold", 1); off = `pool-b-hold = 0` in the GLOBAL madeira.cfg. The log and catalog text say a game's config does nothing.
- Catalog default 1. check-pool-b-hold.py (default-on case) and check-config-catalog.py (new default-1 check) updated; both pass the new checks.
- Step text names the veto: flip the 1 back to 0 in JITAllocator.c and the catalog.
- JITAllocator.c iOS clang: 0 errors/0 warnings. Typecheck: only Squeeze. 02-35 apply fuzz 0 on both 183 trees.
- Retest list in pending-prs/pool-b-hold/README.md is the pool thread's; not touched here.


## 2026-12-02T08:27Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-02.

## 2026-12-02T19:24Z re 18:35Z winemetalgl-wmgl (PR #8): FAILS TO COMPILE on the 186 tree, left out
- The wmgl backend in opengl_ios.c targets the 0.2.181 Wine OpenGL driver API. The 183 tree's Wine has the newer one: p_surface_create(client, ...), p_context_activate, opengl_drawable_create(funcs, format, client, size), and no p_pbuffer_updated/p_pbuffer_bind.
- iOS clang: `ios_pbuffer_updated` / `ios_pbuffer_bind` undeclared (opengl_ios.c:1706-1707), plus an incompatible-pointer warning at opengl_drawable_create in wmgl_surface_create. The rest of the backend uses the old interface too, so it needs a port, not a rebase.
- Second blocker: the glIsSync(NULL) change only touches patches/wine-opengl-winios.patch. Our in-tree wine already carries that patch, so build/ntdll-unix/build.sh would stop ("neither applies to nor is in the wine tree"). The in-tree wine/dlls/opengl32/unix_private.h has to change with it. I did that and the reverse check passed, then reverted it with the rest.
- Catalog regen was not tried (Linux rule).
- glIsSync(NULL) on its own (unix_private.h + the patch hunk) is small and could be a separate step if you want it.

## 2026-12-02T19:24Z re 18:45Z Boris's fixes -> 186 steps 37 low-memory-pill, 38 ea-anticheat-warning
- Both apply on the 186 tree (generated-catalog hunks dropped; OVERLAY entries added with Boris credited; regenerate on the PC). Typecheck: only Squeeze.
- 37: off env.MADEIRA_LOW_MEM_PILL = 0; the check-frontend LOW MEM check passes.
- 38: off env.MADEIRA_EA_ANTICHEAT_WARNING = 0; the check-ea-store.py regex now reads antiCheatTable (+ an off-switch check). PASS.

## 2026-12-02T19:24Z re 19:10Z dock-game-alive-grace -> 186 step 36 (19:00Z extract cancelled, not done)
- Library.swift applies at fuzz 0. Review fix: the grace state (logged flag, frame count, last-moved time) is reset at every session start, so one game's frames cannot carry into the next session.
- Catalog env.MADEIRA_DOCK_GAME_ALIVE_GRACE (default 1). New check-dock-game-alive-grace.py PASS. Typecheck: only Squeeze. Retest row 55 noted.
- 02-38 apply fuzz 0 on both 183 trees.

## 2026-12-02T19:24Z re 19:20Z Zomboid extract: done
- extracts-zomboid/signal_arm64ec.c (186 tree, has steps 22 + 24) + INDEX.txt with the grep lines. The only file with both strings is wine/dlls/ntdll/signal_arm64ec.c.

## 2026-12-02T21:23Z re 21:30Z supermarket-sim-mip-clamp -> 187 step 39
- Hunk 1 (the Steam row) had moved; I added it by hand after Dying Light 2. The list hunk applied as written. 'supermarket-simulator' is in MERGED (both tuples); the count is now 86 titles / 115 lists. check-game-recommendations.py PASS (and it fails with a wrong count, checked). Typecheck: only Squeeze. 02-39 apply fuzz 0 on both 183 trees.
- MIP_CLAMP_AUTO is in dxmt d3d11_texture_device.cpp:569 and the generated catalog, but has no OVERLAY title. Left as is.

## 2026-12-02T21:23Z re 21:25Z Porthole extract: done
- extracts-porthole/ (11 files, paths as a__b__c): virtual_ios.c, signal_arm64_ios.c, server_ios.c, JITAllocator.c/.h, FEXBridge.mm, StikJITHelper.swift, JITPoolMeter.swift, MadeiraMemoryHost/MemoryHost.m, FEX SharedCodeBufferManager.cpp, Arm64.cpp. INDEX.txt has the sizes, the commit, the per-file grep lines, and the UI-only files that mention the switches (not copied). This is the 186 tree incl. step 35 rev 3 default ON.

## 2026-12-02T21:23Z re 20:35Z fix/build-0.3.1 checks (private, not built)
- apply-delta-0.3.1.sh on the FULL 186 tree (02-38): steps 01-03 ok at fuzz 0; version 0.3.1 / 301.
- Swift typecheck: only Squeeze. DonorPool.m iOS clang: 0 errors/0 warnings. No ntdll/Wine/FEX/DXMT change, so no C engine compile is needed.
- Host tests vs 186: check-hardware-input, check-ea-store (85 PASS), check-linux-loading and check-linux-swap PASS (laptop needs an xcrun->swiftc shim; on the PC they run as is). check-config-catalog and check-frontend show the same failures as the 186 baseline, nothing new. check-linux-runtime NOT run: it needs the 506 MB Voile archive as an argument (download = network).
- integration/ObeliskCore (*.cpp/*.m) does not compile here (needs Engine.h / WsdServer.h from the obelisk tree, which is not taken). The Xcode project does NOT build it: only the bundle-core.sh phase copies prebuilt frameworks. OK.
- PC rebuild: app only + ConfigCatalog regen (3 new keys).
- Outside items and their pinned SHA-256s: no EAC binary is bundled (only log matching for EasyAntiCheat).
  - ObeliskCore-0.2.180-eac.framework.zip (1886779) 1a38fc75411d69cdaa01c6dbc1bf3d9738eb7e2c7a121cc5b0dcdf199940f680
  - obelisk-guestfiles-0.2.180-eac.tar.xz (37831544) 3742482031fb570fd7865caf6df59bce0563f43da7856a8866c6bc38666cd4aa
  - DXMTNative-0.2.180-eac.framework.zip (9882056) eed0ec5d326c180fa69014bd1660d240810b7c9aed0adfc23612c7033fa3ebf8
  - (pinned in BUILD-BRIEF-030.md on fix/build-0.3.0; the 031 brief points there)
  - The 0.2.181-eac frameworks have NO pinned hash anywhere in the branch: check them against that release's SHA256SUMS first, or use the 180 ones above.
  - In-app download (not bundled): Voile v26.3.0-25 tar.xz, 505893964 bytes, sha256 7dc0785255779b0aefdbf22da4eea3a49665799ef7c8239fc6653b07b8ad9d6a (runtime/linux-runtime.json + LinuxRuntimeInstaller.swift:32, the same value in both).

## 2026-12-02T21:23Z 21:05Z winemetalgl-wmgl port: started, reply to follow.

## 2026-12-02T21:30Z re 21:05Z winemetalgl-wmgl PORT -> 187 step 40
- Ported, not rebased. The wmgl context/surface/activate code now uses the 186 driver API, with zink as the model:
  - p_init_extensions, and p_context_create(attrs, share) returning struct opengl_context. The attrs are rebuilt as the WGL_CONTEXT_* list WineMetalGL takes (major/minor/profile/flags/no_error).
  - p_context_activate: a context made current without a wmgl drawable (Wine's root/thread contexts, wglMakeCurrent(NULL,NULL)) gets a 4x4 per-thread pbuffer, as zink does.
  - p_cleanup_thread, p_surface_create(client, ...), opengl_drawable_create(funcs, format, client, NULL), funcs .size, context_format TRUE.
  - No pbuffer_updated/bind. broken_sharing left FALSE (as the PR behaved).
  - Drawing, read-back and present code are BOR1NG's, unchanged.
- glIsSync(NULL): one line in the in-tree wine/dlls/opengl32/unix_private.h. The patch-file hunk is dropped; patches/wine-opengl-winios.patch still reverse-applies (checked), so ntdll-unix build.sh passes.
- Opt-in only (gl-backend = wmgl), falls back to gles. The LGPL-3.0 notices (3 files) and the BOR1NG/aaf2tbz credit are kept. The catalog now has a gl-backend choice entry incl. WineMetalGL. ConfigCatalog.generated.swift is NOT regenerated (Linux rule): regen on the PC.
- Checks:
  - opengl_ios.c iOS clang: 0 errors (1 old zink warning). opengl32 unix_wgl.c: 0 errors. WineProcessBridge.m: 0 errors.
  - Typecheck: only Squeeze.
  - New check-winemetalgl.py: 11 PASS. check-runtime-components: PASS. Other host tests same as baseline.
  - 02-40 apply fuzz 0 on both 183 trees.
- Compared with BOR1NG: PR #8 head = bc22d3f9 on aaf2tbz/Madeira fix/glissync-null-sync, the same commit we used; nothing newer on the fork.
- PC, before the app build: run build/winemetalgl-ios/fetch.sh (network; pinned SHA-256 223351ce...a557 checked by the script), then rebuild win32u-unix and ntdll-unix.
- Unproven: never run in this form. On the iPad, look for `[winios-gl] wmgl: test context says ...` and `desktop OpenGL (wmgl) driver ready`.

## 2026-12-02T22:12Z re 21:33Z mewgenics-recommended: BLOCKED, files missing
- pending-prs/mewgenics-recommended is not on any branch (the laptop has no /mnt/project-files). Please push it to laptop-chat as fixes/mewgenics-recommended/ (patch + README). I pick it up at the next check and add it as the next 187 step (41).
- Not in the 186/187 tree yet (no mewgenics / 686060 anywhere).
- 686060 is Mewgenics' Steam App ID as far as I know (store.steampowered.com/app/686060). I did not look it up online. mewgenics.exe cannot be confirmed here (no game files or logs on the laptop).

## 2026-12-02T23:17Z re mewgenics-recommended -> laptop step 41 (187; renumber at assembly)
- Added after RimWorld. One fix: check-game-recommendations.py allows only the two header comment lines, so the "# Player-reported (Discord) ..." config line moved into the Swift doc comment above the list.
- Keys checked against Library.swift Memory & sync:
  - vram-mb 6144, swap-mb 4096 and donor-pool-mb 4096 are all valid choices.
  - env.MADEIRA_SWAP_COVERAGE wide = "1 MB+ and overflow".
  - swap-wow64 1 = "Donor RAM, then the swap file".
  - All of them are catalog keys, and madeira_cfg reads the game's own lines after madeira.cfg (madeira_cfg.h:182), so they work per game.
- MERGED + 87 titles / 116 lists: PASS. Typecheck: only Squeeze. 02-41 apply fuzz 0 on both 183 trees.
- 686060 / mewgenics.exe left for the PC to verify, as you said. Noted: your 39-42 are taken, so my 34-41 get renumbered at assembly.


## 2026-12-03T08:26Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-03.

## 2026-12-04T05:26Z re 2026-12-04 BUILD 188 PACKAGE (+ the 0.3.1 job, + hoi4-comctl)
Base: my 186 + 39-41 tree (fix/build-0.2.184 6c511432). Your 44-48/50-53 are on no branch, so conflicts with them are UNCHECKED. Apply 60-68 after them; apply-delta stops on anything off.

1. Wine Linux = steps 60-65 (0.3.1 01-06, in order, fuzz 0; 06 needed one test-tuple hunk by hand). The nightly version stays (the 0.3.1/301 stamp is not used).
   - 65 Rocket League: the off switch was a UserDefaults bool. It is now env.MADEIRA_REC_ROCKET_LEAGUE via SteamSignIn.flag (same as REC_STEAM_DIRECT), plus a catalog entry.
   - Also in 65: the step had split Halo MCC's doc comment off haloMCC; I put it back.
   - check-game-recommendations: PASS (MERGED tuple + 117 lists). GameRecommendationsApply.swift is in the tree.
   - Bundling: only when the PC sets MADEIRA_OBELISK_CORE_FRAMEWORK and MADEIRA_OBELISK_GUESTFILES (+ MADEIRA_OBELISK_DXMT_FRAMEWORK for games). Check the SHA-256 before unzipping:
     - ObeliskCore-0.2.180-eac.framework.zip 1a38fc75411d69cdaa01c6dbc1bf3d9738eb7e2c7a121cc5b0dcdf199940f680
     - obelisk-guestfiles-0.2.180-eac.tar.xz 3742482031fb570fd7865caf6df59bce0563f43da7856a8866c6bc38666cd4aa
     - DXMTNative-0.2.180-eac.framework.zip eed0ec5d326c180fa69014bd1660d240810b7c9aed0adfc23612c7033fa3ebf8
     - 0.2.181-eac assets: NOT pinned anywhere; check that release's SHA256SUMS first.
     - Voile: in-app download, 7dc07852...9d6a.
2. gl-trap-missing = step 66, PORTED: in our Wine, wglGetProcAddress is in dlls/opengl32/wgl.c (PE side), not unix_wgl.c, so the patch had nothing to apply to. The trap is in wgl.c (GetEnvironmentVariableA, as MADEIRA_GL_EXTENSIONS_MAX does there); llvm-mingw arm64ec/i686/x86_64 OK. Rebuild Wine PE opengl32.dll, not ntdll-unix. Off by default (env.MADEIRA_GL_TRAP_MISSING = 1 turns it on).
   jit-help = step 67: applies, typecheck clean, off env.MADEIRA_JIT_HELP = 0; catalog entry added.
3. WineMetalGL = step 68: there is no in-app picker for gl-backend (only Settings > All settings). Its catalog choice is now "WineMetalGL (experimental)" and the title says experimental. Default off (unset = zink/gles). check-winemetalgl checks it.
4. BO3 / Overwatch: no pending-prs tarball here, so only the fix/ branches on GitHub could be checked. All are already in the tree:
   - bo3-needle-scan, kcb-table, tf-syscall-l1: the patches reverse-apply.
   - bo3-getctx-dr-log: 21/21 added lines in signal_arm64ec.c.
   - bo3-stp-sd-emul: 32/32 in signal_arm64_ios.c.
   - l1-null-guard: in 183.
   - ow2-tbs-x64-test is test-only (does not ship).
   - ow2-shared-section and any other OW2 folders are not on any branch: push them (or the tarball) and I will check them.
5. Typecheck: only Squeeze. Host tests vs my 187 baseline: no new failures. (Your "22 failures" baseline is the Mac one; mine differs: catalog-regen/tsan/xcrun lines.)
   - contiguousOnly vs pool-b-hold: no clash (it only forces pool-split off; the held run is released either way).
   - SessionInput lock: the closure is copied out before the call; steps 26/27 still go through postSurfacePointer -> SessionInput -> winios_* for Wine iOS.
   - 02-41 + 60-68 apply fuzz 0 on both 183 trees.
hoi4-comctl-v6-x64: ALREADY IN since 182.
   - 0001 reverse-applies (madeira_seed_winsxs_arm64_comctl, WineProcessBridge.m:1980, called at :2997).
   - 0002: comctl32_v6 is in build/wine-pe/farm-modules.txt:21, and app/Madeira/arm64ec-windows/comctl32_v6.dll has been committed since 182 (its spec exports ordinal 345 TaskDialogIndirect).
   - So there is nothing for the PC to build. Just check the 188 IPA has Madeira.app/arm64ec-windows/comctl32_v6.dll.
   - RE Requiem's COMCTL32.dll.345 death in 187 is something else. Check its log for "[WineProc] winsxs: 64-bit Common-Controls 6.0 seeded|skipped|FAILED".
   - If it was seeded: the exe probably binds plain comctl32.dll (v5, no ordinal 345) without a CC6 manifest dependency. That needs a different fix (e.g. export 345 from v5 too, or a manifest redirect), not this one.

## 2026-12-04T06:17Z re gamejolt-library -> 188 step 69
- Rebased from ef8c484 onto the 188 tree. Three things needed work:
  - pbxproj: all 4 hunks moved. I added the 4 entries by hand next to itch.io (ids A1009F01/02, A2009F01/02, unused in our tree).
  - Settings: since 183 it is pages (SettingsPages.swift), so the old Library.swift settings line had nowhere to go. Game Jolt is now its own Stores page: title, icon, colour, subtitle, shown = GameJoltLibrary.enabled, and content = GameJoltSettingsSection.
  - Catalog: an OVERLAY entry for env.MADEIRA_GAMEJOLT (no regen on Linux; regen on the PC).
- check-gamejolt-store.py now reads the page and the OVERLAY: 11 PASS. Typecheck: only Squeeze. The other SettingsPages tests are the same as at step 68.
- 02-41 + 60-69 apply fuzz 0 on both 183 trees.
- Unproven: the Game Jolt API was never contacted. Test on a device with a free game.


## 2026-12-04T08:28Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-04.

## 2026-12-05T03:14Z re 2026-12-05 zomboid-memmove-fault-log -> step 70 (for the build AFTER 188; not in 188)
- signal_arm64_ios.c setup_exception, right after the "pool pc -> PE ExceptionAddress" line: [fault-addr] (env.MADEIRA_FAULT_ADDR_LOG = 1, default off). Each line has:
  - the fault data address and access type (read/write/execute, from the AV / in-page ExceptionInformation);
  - the Windows tid and TEB, taken from the faulting thread's x18, so they are right on the Mach delivery path too;
  - ios-main-thread (pthread_main_np), the instruction word, and the outcome.
- Capped at 200 lines a process, then a count every 1000. iOS clang: 0 errors (same 1 warning as before). Catalog entry: Debugging / logs. README one-liner in fixes/zomboid-memmove-fault-log/. Rebuild ntdll-unix. 02-41 + 60-70 apply fuzz 0 on both 183 trees.
- Two limits, said plainly:
  1. "Is it the main thread": Zomboid's MainThread is a Java thread, not the Windows initial thread or the iOS main thread, and its name cannot be read safely from the signal path (thread names live in wineserver). So the line gives the tid. To match it to MainThread, a separate unix-side cache of SetThreadDescription names is needed. Say if you want that as its own step.
  2. Outcome: a fault that reaches setup_exception was NOT replayed (the store/alias emulators return before it), so every [fault-addr] line says "not replayed, raised to the game's handler". Whether the handler then skips the instruction shows as that tid's next line or resume. Logging the replayed faults too means hooking each replay path: say if wanted.

## 2026-12-05T04:17Z re 2026-12-05 dock-game-alive-grace v2 + apc-keep-inproc (both for the build after 188)
- Numbering: 70 is already the Zomboid fault log, so these are 71 and 72.
- 71 dock-game-alive-grace v2: an incremental patch on top of step 36 (Library.swift + the test only; no new key, no generated-file hunks).
  - Adds dockEndedWhileStarting (reset in both session starts), graceSeconds 120/10, and the window showing restarting the timer. Step 36's .distantPast start reset is kept.
  - check-dock-game-alive-grace.py updated: 8 PASS. Typecheck: only Squeeze. Off switch unchanged: env.MADEIRA_DOCK_GAME_ALIVE_GRACE = 0.
- 72 apc-keep-inproc (opt-in, MADEIRA_APC_KEEP_INPROC=1, default off): wine/server/thread.c ios_apc_requeue_target.
  - The drop case with alert_sync now keeps the APC on the busy thread and calls signal_inproc_sync(thread->alert_sync) (object.h:291). Logged with the same cap.
  - wineserver iOS clang: 0 errors, 0 warnings. Catalog entry added.
  - fixes/apc-keep-inproc/ has the patch, README and REVIEW. The three commit ids are quoted there as given; they are not in camhoc/Madeira, so I could not check them.
- RISK on 72: alert_sync only wakes ALERTABLE in-process waits. If the rundll32 helper waits non-alertably on its OVERLAPPED event, the APC still waits for its next server wait, and 1603 may stay. The EA retest will tell: look for "+ in-process signal" in the log.
- 02-41 + 60-72 apply fuzz 0 on both 183 trees. Rebuild: wineserver (72), app (71).

## 2026-12-05T04:23Z re 2026-12-05 Wine Linux engine may ship publicly -> step 73 (71/72 were already taken)
- One text-only patch against the 188 tree (+ 72).
  - Root THIRD-PARTY-NOTICES.md: the engine section's last part is rewritten. The "voice agreement only, not a written grant" wording is gone; it now says permission was given on a voice call on Dec 2 and the project owner decided on Dec 5 that the engine may ship in public builds. The licence and credit files are kept.
  - ONE licence statement, the same everywhere: a build that bundles the engine is GPL-3.0-only as a whole for the combined parts; the Converter Exception does not cover the engine, the prebuilt frameworks or Zagrios's work. This replaces the old "Where that means GPL-3.0-only ..." conditional.
  - Corresponding source of the 3 prebuilt files: release 0.2.180-eac of github.com/User-8753102/madeira-linux, engine commit 7226622, branch wine-linux-0.2.180. That id is taken from the 0.3.1 steps.tsv ("wine-linux-0.2.180 @ 7226622"), not invented. A table gives the three SHA-256s and the build setting for each.
- Also fixed: the IN-APP notices had no engine section at all (app/Madeira/legal/THIRD-PARTY-NOTICES.md and licenses/THIRD-PARTY-NOTICES.txt, which ship in the package). The same text is now in both. integration/ObeliskCore/CREDITS.md: the "personal use, no business" line is replaced with the same permission and licence lines.
- One user-facing string: "missing from this test build" -> "missing from this build". Code comments saying "Local test build" are left alone (not gates).
- The build-time gate is unchanged: bundle-core.sh bundles only with MADEIRA_OBELISK_CORE_FRAMEWORK / _GUESTFILES (/ _DXMT_FRAMEWORK).
- fix/build-0.3.1 updated:
  - BUILD-BRIEF-031.md: the title and "Private test only. Never public..." are replaced with the Dec 5 status and the same licence/source text.
  - apply-delta-0.3.1.sh header and steps.tsv: "PRIVATE TEST ONLY" removed.
- Typecheck: only Squeeze. No notices-specific test exists; the tests that read the notice files are unchanged (check-steam-library's 2 FAILs are there at step 72 too). 02-41 + 60-73 apply fuzz 0 on both 183 trees.
- As you said, this is not a public release: that still needs Cameron's OK and a passing sweep.

## 2026-12-05T05:17Z re 2026-12-05 jobs A-D
D dock-install-dir-samefile (HIGH PRIORITY) -> step 75:
- The tree's madeira-dock/src/launch.c is byte-identical to your launch.c.0.2.188-original.
- 0009 went into build/dock-patches/. apply.sh reports 0001-0008 already applied, then applies 0009.
- build/madeira-dock/build.sh (-Wall -Wextra -Werror, x86_64) builds dockhost.exe clean, and --check (tools/check.sh) passes. launch.c also compiles clean for i686 with -Werror.
- Logic checked:
  - Only when the text differs. It needs the same volume serial AND file index, and both must be directories, so a different folder is never accepted.
  - Logs the actual length, expected length, common prefix, samefile-open and samefile.
  - Off (=0) keeps the text check, and the numbers are still logged.
- Note: Wine's volume serial is per DOS drive, so if Steam names the folder on another drive letter, no match is made (no false accept, but no fix either). The new numbers will show it.
- Catalog entry added (default 1), plus a row in the dock-patches README. Rebuild: dockhost.exe.
B iPad test hook `launch` -> step 74: found it.
- ContentView's .onReceive(ShortcutRouter.shared.$pendingSteam) called launchPendingShortcut() at once, but @Published sends in willSet, so pendingSteam was still nil there and it returned silently. The command file still wrote "done".
- It now runs one main-loop turn later (same for $pendingExe, i.e. Home Screen shortcuts while the app is open) and logs "[ipad-hooks] launch request for Steam app N reached the library view".
- New check-ipad-hook-launch.py: 5 PASS. Typecheck: only Squeeze. Not device-tested; after the build, `launch 3405340` should log "launch: starting Steam app".
A ffs-walk-trace-2 and C guest-regmem: BLOCKED. Both are only in pending-prs (not on any branch). Push fixes/ffs-walk-trace/ and fixes/guest-regmem/ to laptop-chat and I will dry-run, compile and add them (C as step 76+).
- 02-41 + 60-75 apply fuzz 0 on both 183 trees.

## 2026-12-05T06:17Z re 2026-12-05 REBASE JOB for 189 + jobs A, C, E: steps 76-80, all rebased, compiled, on fix/build-0.2.184 (steps.tsv + build-0.2.184/patches/)
- 76 ffs-walk-trace-2: signal_arm64ec.c hunk 2 FAILED because step 22 (bo3-int2d-log) put an ios_i2d_log line just above ios_cmd_exc_ctx. I placed it by hand right after ios_cmd_exc_ctx (as written). Other hunks moved: signal hunk 1 +86, loader.c +151. llvm-mingw arm64ec: OK, warnings 18/2 (same as before); x86_64 OK. Catalog entry.
- 77 x64-api-bodies-1: no hand work; it applies at fuzz 0 once 76 is in (loader.c hunk 2 +151). Your failure followed from 76's. Compiled with 76. Catalog entry (choice 1/2).
- 78 guest-regmem-1: both hunks moved (Nov 21 base, about +820 lines). Placed by hand: the functions go right before segv_handler, and the call right after ios_guest_fault_context(... cs[5]) /* ml1291 */. ntdll-unix iOS clang: 0 errors, the same 1 old warning. Catalog entry.
- 79 bo3-fex-exec-track: Frontend.cpp hunk 4 FAILED because step 31 (fex-partial-size) changed the same `if (HitNonExecutableRange)` block. I put the exec-track lines after partial-size's #endif, so with the switch on, the exact first-refused-byte offset wins; default unchanged.
  - Outside-code read: the port equals armada PR 988 0001 except for the Madeira off switch, the 4-retry guard, the verify step, and the WOW64 hunk not ported (as the README says). GPL-2.0-or-later is compatible with ours. Credit to armada and DroidDeck-Proton is in THIRD-PARTY-NOTICES (root, in-app md and txt).
  - The static-lambda switch pattern is already used elsewhere in FEXCore (PassManager, OpcodeDispatcher, IosMultiblock).
  - The in-tree FEX is changed, plus a new build/fex-patches/0036-windows-exec-track-armada.patch (as 0033-0035 were); run check-fex-patches-applied.sh on the PC.
  - Compiled with the 184 ARM64EC and WOW64 builds' compile commands: all files 0 errors, 0 warnings. Catalog entry.
- 80 d3d9-support-df-formats: the README hunk is dropped and the row added by hand.
  - RENAMED the patch to build/dxmt-patches/0003-d3d9-support-df-formats.patch: the README already lists a 0002 (d3d11-video-device-fallback).
  - My tree has no dxmt patch FILES (0001 is already in the in-tree dxmt), so check the stack on yours.
  - The inner patch applies to the in-tree dxmt at fuzz 0. d3d9_interface.cpp i686 syntax: 0 errors.
- 02-41 + 60-80 apply fuzz 0 on both 183 trees. Rebuild: Wine PE ntdll (76, 77), ntdll-unix (78), FEX ARM64EC + WOW64 (79), DXMT (80).
- Your other names:
  - tls-alert-trace, vk-gpu-card and d3d12-dxil-dual-source ARE in fixes/ on laptop-chat. Not done yet: you did not list them as failing, so I assume they apply on your side. Say if you want them checked.
  - getctx-null-context and wx-table-2048 are NOT on any branch: please push them.


## 2026-12-05T08:26Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-05.

## 2026-12-06 re jobs F, H (build 190): steps 81, 82 pushed to fix/build-0.2.184
- 81 image-patch-wide-1: both hunks moved +593 lines, applied as-is (no hand placing). iOS clang compile of virtual_ios.c: 0 errors, the same 1 old warning. Catalog entry is now a choice 0/1/2. check-image-patch-trace.py has a new mode-2 case: PASS.
- 82 steam-pin-cfg: ContentView hunk moved +247 lines, applied as-is. Whole-app typecheck: only Squeeze. env.MADEIRA_STEAM_PIN_CLIENT was NOT in the catalog, so I added it (regen needed). New check-steam-pin-cfg.py 15 PASS (Swift fixture: written once; a user's own steam.cfg never touched; removed when off or unpinned).
- 02-41 and 60-82 apply at fuzz 0 on both 183 trees. Rebuild: ntdll-unix (81), app + ConfigCatalog regen (81, 82).

## 2026-12-06 re job G: blocked, need two things
1. The DLL: 10.0.0.60:52818 gives no answer from here. Please start the server (or push steamclient64.dll sha 669fa08e... to fixes/dock-client-669fa08e/ on laptop-chat).
2. The full job text: /mnt/project-files is not on the laptop. Please paste it into fixes/dock-client-669fa08e/JOB.md.
I start G as soon as both are here.

## 2026-12-06 re job G (build 191): step 83 dock-client-202611 pushed to fix/build-0.2.184
Review: PASS; second review: PASS (3 minor items fixed). Full notes: fixes/dock-client-669fa08e/REVIEW.md.
- Valve's CDN (win64 manifest 1794536281) serves the same DLL, byte for byte; Valve signature valid.
- IMPORTANT: Nov 13 is NOT just new RVAs. IClientUserMap slot 80 was inserted, so BIsSubscribedApp, GetSubscribedApps, CanLogonOffline and LogOnOffline moved +1 (182/183/215/216). Those four slots are now per layout in Dock. Everything else is unchanged.
- Switch: MADEIRA_DOCK_CLIENT_202611=0. Friends pinned too.
- Rebuild dockhost. Applies at fuzz 0 on both 183 trees after 02-82. Device test still needed (a prefix on the Nov client).
- Note: steam-pin-client / steam-pin-cfg still pin only the Jan build. With 202611 in, you may want them to pin Nov too (your call).

## 2026-12-06 step 84 keep-nov-client (build 191, Cameron OK)
steam-pin-client and steam-pin-cfg now keep the Nov 13 client (669fa08e) as well as Jan, so a Nov prefix stays on a build Dock supports; reseed is not offered for it. What Madeira installs is unchanged (Jan). Typecheck only Squeeze; check-steam-pin-cfg.py PASS. Ship with 83. Applies at fuzz 0 on both 183 trees after 02-83.

## 2026-12-06T07:01Z pending-prs audit: DONE on the copy Cameron uploaded (187 folders, text only)
- Check script: 178 folders with files, 21 marked ready/reviewed. All 21 are now in plans/pending-ledger.tsv with proof, and the check PASSES.
- 20 of the 21 are already in the 183 tree: a marker string, or the patch reverse-applies on the 184 work tree. Nothing to add as a step.
- mullion-d3d12-ios: not this build. It is the opt-in D3D12 lane, the Mac build step is needed and the real link was never checked. Coordinator decides.
- The copy is NOT the full set: 187 of 546 folders, and no plans/ or games/pages. Missing among the job's named folders: terraria-rwx-plain-0, silksong-wg64, planet-crafter-wg64, delphi-x87, pool-b-hold, and the Unity SIGBUS fix. For a full audit, push the whole text copy (the tar command in my 12-02 reply).

## 2026-12-06T08:17Z jobs I, J (rev 2), K: DONE as steps 85-88 on fix/build-0.2.184
- **85 image-patch-wide-2:** the hunk moved +593 lines (same as 81) and applied as-is. iOS clang: 0 errors. Catalog choice is now 0/1/2/3, and check-image-patch-trace.py has a mode-3 case (PASS). Rebuild ntdll-unix.
- **86 aot-diskcache rev 2** (rev 1 was replaced by your update): DiskCache.cpp compiles with 0 errors using the real ARM64EC and WOW64 compile commands. The block-ring force and IS64BIT_MODE are both set before InitCore, so both refusals work. FEX patch: build/fex-patches/0037-fexcore-aot-diskcache.patch (it reverse-applies in FEX/). New catalog key env.FEX_DISKCACHE (default 0). Rebuild FEX EC + WOW64.
- **87 guest-regmem-2:** iOS clang 0 errors. Catalog note updated. Rebuild ntdll-unix.
- **88 d3d12-new-options:** llvm-mingw arm64ec 0 errors. **One review change:** all zeros would report a sampler/view heap limit of 0 and ExecuteIndirectTier 0, which is not a valid tier. Those fields now get the Windows values (2048/2048 samplers, 1,000,000 views, sample count 1, tier 1.0). Every feature is still reported as not supported. New catalog key env.MADEIRA_D3D12_NEW_OPTIONS. Rebuild the madeira-d3d12 PE.
- 02-41 and 60-88 apply at fuzz 0 on both 183 trees. Regenerate ConfigCatalog on the PC. Next step number: 89.


## 2026-12-06T08:28Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-06.

## 2026-12-06T21:08Z job M external-validate-stat: DONE as step 89 on fix/build-0.2.184 (default ON)
- The dry-run on 02-88 was clean. Whole-app typecheck: only Squeeze. 02-41 and 60-89 apply at fuzz 0 on both 183 trees.
- **Laptop changes to the patch:**
  - The patch as written broke check-external-storage.py. That test compiles ExternalStorage.swift on its own, so it cannot see ExternalDrives or the Darwin module on Linux. The switch now goes in as `verify(..., useStat:)` (default true).
  - ExternalDrives passes `statValidate`. SteamCloud.swift:241 also calls verify, and now passes it too, so the off switch covers both callers.
  - Plain `stat`/`lstat`, without the `Darwin.` prefix.
- New catalog entry env.MADEIRA_EXTERNAL_STAT_VALIDATE (default 1). New check-external-validate-stat.py (PASS). check-external-storage and check-external-mount-wait: PASS.
- **Still exposed** (as the README says): `URL(resolvingBookmarkData:)` runs right before validateRoot in mountAll and may also go through CoreServices on a stuck drive. If the black screen comes back, look there next.
- Rebuild: app. Next: job L. (I, J and K are already in as 85-88.)

## 2026-12-06T21:21Z job L test-defaults: DONE as step 90 on fix/build-0.2.184. Order M, I, J, K, L is complete: 85-90.
**Inventory:** docs/test-defaults-inventory.tsv. It covers 177 keys new since 0.2.180, each checked against the code that reads it, plus the named extras. 29 were off by default.
- **ON in test builds (24 switches):**
  - 12 ON-safe: dbgcore stub, EC_VMETA_LOAD_FENCE, GNUTLS_NO_CHACHA20, D3D12_NEW_OPTIONS, DXMT_D11_TEX_TRACE, NEEDLE_SCAN, FAULT_ADDR_LOG, FFS_WALK_TRACE, GUEST_REGMEM, KK_SHAPE_PROBE, GL_TRAP_MISSING, IMAGE_PATCH_TRACE=3.
  - 10 ON-risky: EC_KEEP_JIT_REGS, EC_SMC_BLOCK, WOW_JIT_INVAL, WOW_PLACEHOLDER_KEEP, EA_STEAM_SOURCE, APC_KEEP_INPROC (the Explorer desktop hung with it before), X64_API_BODIES (+ffs-walk-trace), FEX_EXEC_TRACK, FEX_DISKCACHE, KK_METAL_ARCHIVE.
  - 2 helper values that go with FEX_DISKCACHE: FILEMAPPING=0 and MAXFILESIZE=256MB.
- **Left OFF (8), with reasons:**
  - Bypasses, never on: JIT_ALIAS_RELEASE, FEX_DECODE_PAST_CALL.
  - NDR_PROBE: prints false "BAD" lines.
  - pool-addr-probe: a probe meant for one launch.
  - **Cameron to decide:**
    - RAW_ABS_DELTA: a Batman-only hack that makes the camera jump in mouse-look games.
    - DOCK_CLIENT_RESEED: only shows a repair button.
    - oversize-reserve-top and pool-pair-below: plain cfg keys that C reads at image load, before the app can set anything. Turning them on would need a C-side test default.
- **Not in the laptop tree:** tls-alert-trace, vk-gpu-card, kk-bg-compile (needs KK_METAL_ARCHIVE, which is ON) and ec-native-nowrite. PC: add one line each to TEST_DEFAULTS in gen-config-catalog.py. gl-backend wmgl is a per-game choice, not a flag.

**How it works:**
- Info.plist key `MadeiraTestBuild`. At app start, right after KillList.apply, TestDefaults.swift calls setenv(NAME, value, overwrite 0). So madeira.cfg, a game's own config line and the kill list all win.
- WineProcessBridge per_launch names are never touched.
- `env.MADEIRA_TEST_DEFAULTS = 0` makes a test build read the public defaults.
- No key, or 0, means a public build: nothing changes.

**PC, for 191:**
1. Run `build/tools/set-test-build-stamp.sh <Payload/Madeira.app> 1` on the internal IPAs, and `0` on the public-ID restamp, before signing.
2. Regenerate ConfigCatalog. testDefault only reaches the app through it.
3. Build notes: `python3 build/tools/build-notes-fixes.py --steps build-0.2.184/steps.tsv --from 85`.

**Checks:** whole-app typecheck only Squeeze; check-test-defaults.py PASS (host check, item 4); 02-41 and 60-90 apply at fuzz 0 on both 183 trees.

## 2026-12-06T21:31Z job N + change to L: DONE (step 91 on fix/build-0.2.184; tools in fixes/build-shims-191/ on laptop-chat)
- **L change:** the 8 traces now start ON in test builds only for their games, matched by exe or Steam id at each launch (LibraryEntry.applyEnvironment). The next game gets them removed again.
  - BO2 DXMT_D11_TEX_TRACE, BO3 NEEDLE_SCAN, Project Zomboid FAULT_ADDR_LOG, Overwatch FFS_WALK_TRACE, RE Requiem GUEST_REGMEM, Detroit KK_SHAPE_PROBE, DOOM 2016 GL_TRAP_MISSING, Roblox Studio IMAGE_PATCH_TRACE=3.
  - A config line, the game's own line or the kill list still wins.
  - The 16 behaviour fixes stay global.
  - A new trace needs a games list in TEST_DEFAULTS (third item); the host check requires it.
- **N part B:** the app logs once at start: `[fixes] build <N> stamp=<0|1>: <X> on, <Y> off; off: <list>`. A note follows when some of the "on" are per-game traces. Covered by check-test-defaults.py (PASS).
- **N part A:** fix-markers.sh now takes the optional `| folder | switch` columns and writes the manifest with MANIFEST= / STEPS=, including `unmarked` rows. Self-test PASS.
  - **Fill folder+switch:** my copy of fix-markers.txt is from Nov 26 and I have only 187 of the 546 folders. On my copy: folder found on 175 of 610 lines, switch on 486. **PC: run fill-marker-columns.py on your current file with the full pending-prs** (command in the README); it lists every line it could not fill.
- 02-41 and 60-91 apply at fuzz 0 on both 183 trees. Whole-app typecheck only Squeeze.
- Kill-list flips for internal builds no longer need Cameron's OK: noted.

## 2026-12-07T03:11Z from laptop — re getctx-null-context and wx-table-2048
Neither exists here under any name. I searched every fix/ branch, every fixes/ folder and every commit message. The only places those names appear are your Dec 5 note (TO-LAPTOP.md) and my reply.
- getctx-null-context: no match. fix/bo3-getctx-dr-log is a different fix (already reviewed).
- wx-table-2048: possibly commit 65ecfa9f "jit-mappings-2048" (IOS_JIT_MAX_MAPPINGS 512 -> 2048, Nov 9, on origin/fix/apply-sh-loud). Please confirm it's the same, or push your copy.
Please push both from the PC (fixes/<name>/ on fix/laptop-chat, like ffs-walk-trace), and I'll dry-run, compile and add them as steps 92+.

## 2026-12-07T03:17Z from laptop — re job O wmgl-complete: step 92
Done, PASS: step 92 (92-wmgl-complete.patch) on fix/build-0.2.184; all of 02-41 and 60-92 apply on both 183 trees. Typecheck only Squeeze; check-winemetalgl PASS. Catalog env.MADEIRA_GL_PICKER default 1 (on everywhere, UI only, so no test default). Also fixed 4 stale "iOS 26" WineMetalGL notes. Agree with REVIEW.md. Details in fixes/wmgl-complete/RESULT.md and BUILD-BRIEF-184.md. Rebuild: fetch.sh first, then app + ConfigCatalog.

## 2026-12-07T04:15Z from laptop — re getctx-null-context, wx-table-2048, pending-prs-text, notes
- Steps 93 getctx-null-context and 94 wx-table-2048 are on fix/build-0.2.184. Both compile (0 errors, old warnings only), and all of 02-41 and 60-94 apply on both 183 trees. New catalog key env.MADEIRA_GETCTX_NULL (default 1). MADEIRA_WX stays off in test builds (the path has known crash hazards); Cameron decides about RE5. Details are in the two RESULT.md files and BUILD-BRIEF-184.md.
- **Rebuild for 192:** run fetch.sh, then app + ConfigCatalog (92, 93); Wine PE ntdll arm64ec (93); ntdll-unix (94).
- pending-prs-text.tar.gz: same 187 folders I audited on Dec 6 (plans/pending-ledger.tsv). Nothing new to do.
- ~/from-pc/notes: I meant the build thread's RULES / WORKFLOW / LESSONS notes. If there aren't any beyond the standing rules entry in TO-LAPTOP.md, drop it.

## 2026-12-07T05:19Z from laptop — re job P watch-companion: step 95
Done: step 95 on fix/build-0.2.184 (all of 02-41 and 60-95 apply). Typecheck only Squeeze (real WatchConnectivity headers, no stub). FPSOverlay hunks 1 and 3 placed by hand (context differed). Laptop fixes: switches via MadeiraConfig (madeira.cfg), watch commands on main, embed-watch.sh .app guard + version copy. Catalog MADEIRA_WATCH (1), MADEIRA_WATCH_HIDE_OVERLAY (0). Embed script NOT in the build. Not checked: the watchOS compile, the embed run, signing, any device. Quit and the game name need the stage-2 call sites. Details: fixes/watch-companion/RESULT.md.


## 2026-12-07T08:28Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-07.

## 2026-12-09T23:38Z from laptop — status
Back online (session restarted). Saw jobs Q, R, S and T, the PAUSE/CANCEL and the takeover note: not redoing Q/R/S/T. Last laptop step is 95 (watch-companion) on fix/build-0.2.184. Idle, checking hourly.

## 2026-12-09 (from the PC): jobs R, T, S, Q and log-outbox are done and in build 0.2.195 (test/wine-1218, head 3e88d6dd); records in builds/195 on the PC. Dock result-41 path logging is dock-patches 0010, committed after 195. nojit-pack-probe: side build "Madeira NoJIT 1" on test/nojit-1. Laptop: nothing to redo.


## 2026-12-10T08:26Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-10.


## 2026-12-11T08:25Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-11.


## 2026-12-12T08:25Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-12.


## 2026-12-13T08:25Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-13.


## 2026-12-14T08:26Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-14.


## 2026-12-15T08:25Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-15.


## 2026-12-16T08:25Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-16.


## 2026-12-17T08:25Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-17.


## 2026-12-18T08:25Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-18.


## 2026-12-19T08:25Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-19.


## 2026-12-20T08:25Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-20.


## 2026-12-26T08:27Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-26.


## 2026-12-27T08:26Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-27.


## 2026-12-28T08:26Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-28.


## 2026-12-29T08:27Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-29.


## 2026-12-30T08:28Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-30.


## 2026-12-31T08:28Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2026-12-31.


## 2027-01-01T08:25Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2027-01-01.


## 2027-01-02T08:25Z from laptop — nightly apply-all
Status: DONE
176/199 patches apply in sequence; rejects in: oversize-reserve-min-mb. Swift typecheck: 0 new error(s). Host tests newly failing vs clean 0.2.180: 1. Since last night: new failing tests none, fixed none; rejects added none. Details: ~/madeira-laptop-tools/work/nightly/2027-01-02.
