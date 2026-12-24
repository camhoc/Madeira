This moves main to the source of nightly 0.2.233 and names it 0.3.0. Later nightlies are named 0.3.x. It is one pull request because the app, the engine code and the engine pins need each other. It sits on `fbad4304` and has every commit of main under it.

### What changes for you

- **Library look.** Our library replaces the zoomable grid (#372, #542, #557), Group by (#199) and the liquid metal look.
- **Licences.** This adds parts under AGPL-3.0 and parts under GPL-3.0-only. The repository's own code stays GPL-3.0-or-later with the Converter Exception. All notices are in `THIRD-PARTY-NOTICES.md` and `LICENSES/`.
- **Open pull requests.** 76 of the 86 open ones GitHub can merge fit main today. After this, 18 do. 47 of those that stop fitting are from other people: #481, #497, #581, #588, #594 to #600, #605, #609, #610, #613, #615, #620 to #622, #624, #625, #631, #632, #636, #637, #639 to #644, #651, #652, #655, #656, #658, #659, #664, #675, #677, #679 to #684 and #717.
- **Engine pins.** FEX, wine, dxmt and Madeira Dock point to branches `madeira-0.2.233` on the camhoc forks. All four contain everything in your current pins; wine moves to 11.22.
- **Get Help and update check.** A build with the Get Help key sends game logs after each run (Settings > Logs > Send crash reports turns it off). The GitHub build has no key. The About page looks for newer nightlies on camhoc/Madeira.

### Parts, one commit each

| Commit | What it has |
|---|---|
| Pin FEX, wine, dxmt and Madeira Dock | the four engine pins |
| Engine code, patches and build scripts | `build/`, `patches/`, `runtime/`, `integration/` |
| madeira-d3d12 | Direct3D 12 changes |
| App | library, stores, settings, touch controls, per-game fixes |
| cnc-ddraw and d3d8to9 | sources for older DirectX games |
| Host checks | new and updated checks |
| Docs, tools, licence texts and CI | README, `docs/`, `tools/`, `build.yml` |
| Version 0.3.0, still build 233 | the new name; rules made for a build compare build numbers |

### Building

- `tools/build-ipa.sh` and `build.yml` keep their steps. The file list for the Windows DLLs now has the ones the nightly adds (`build/windows-runtime/shipped-names.txt`).
- The engine pins already hold our FEX, DXMT and Dock patches, so the `apply.sh` scripts have nothing left to do.
- Not built by GitHub, so missing from its IPA: the Linux Wine engine, MetalVulkan, MetalCL, WineMetalGL, OpenAL Soft and the optional extra Windows DLLs. Each is optional in the code; an app without all of them has not been run. The 0.3.0 release IPA is built separately and has them.

### Checked

- Nightly 0.2.233 has been out since December 22 and was picked from player logs.
- 0.3.0 adds only the last commit to that nightly. That commit has not been run on a device.
- Host checks on Linux, before that commit: 389 of 479 pass. 55 checks that pass on main fail here. The same 55 fail on the released 0.2.233 source.
- Reverting the merge gives today's main back exactly.
- Not checked before this pull request: the build on GitHub. It should be green before merging.

Please use a merge commit, so the parts stay separate in the history.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01QwPPpudAJ87s1xpDHmdV99
