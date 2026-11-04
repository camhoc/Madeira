#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2026 ft7t8drgwf-wq
# Madeira Converter Exception: see LICENSE-EXCEPTION.md
"""Project Reclaimer on Halo: MCC (app/Madeira/ProjectReclaimer.swift).

Project Reclaimer is a fan multiplayer client for Halo 3 that loads the player's own
MCC copy of Halo 3 and checks ownership through Steam. MCC's Steam page installs its
client from Project Reclaimer's GitHub releases (checked against the release's
SHA256SUMS.txt, or the pinned release's own SHA-256) as a mod in MCC's folder, has
"Steam starts" start it in place of MCC, and turns Halo 3's DLC on; MCC's download
sheet offers "Only Halo 3".

Source checks (every host): the rows are on MCC's Steam page and download sheet, the
download is checked before it is installed, the file is in the Xcode project.

Swift fixture (macOS CI with --require-swift, or SWIFTC=...; skipped without a
compiler): the part above "MARK: Views" on synthetic DLC lists, release answers,
checksum files and configs.
"""
from pathlib import Path
import argparse, os, shutil, subprocess, sys, tempfile

parser = argparse.ArgumentParser()
parser.add_argument('--require-swift', action='store_true')
args = parser.parse_args()

root = Path(__file__).resolve().parents[2]
app = root / 'app/Madeira'
failures = 0


def check(condition, label):
    global failures
    print(('PASS: ' if condition else 'FAIL: ') + label)
    if not condition:
        failures += 1


source = (app / 'ProjectReclaimer.swift').read_text(encoding='utf-8')
games = (app / 'SteamGames.swift').read_text(encoding='utf-8')
dock = (app / 'DockStartProgram.swift').read_text(encoding='utf-8')
project = (app.parent / 'Madeira.xcodeproj/project.pbxproj').read_text(encoding='utf-8')

# ------------------------------------------------------------------ source checks
check(sum('ProjectReclaimer.swift' in line for line in project.splitlines()) == 4,
      'ProjectReclaimer.swift is in the Xcode project (file, build file, group, sources)')
check('if appID == ProjectReclaimer.mccAppID {\n                    ProjectReclaimerRows(entry: $entry, dockProgram: $dockProgram' in games,
      "MCC's Steam page shows Project Reclaimer's rows, sharing the Steam starts choice")
check('appID == ProjectReclaimer.mccAppID, SteamOwnedLibrary.dlcEnabled {\n                        ProjectReclaimerDownloadRows(appID: appID)' in games,
      "MCC's download sheet offers Only Halo 3")
check('static let mccAppID = 976730' in source, 'MCC is Steam app 976730')
check('ceef542ac17980d178e281ebf510b4aaaf28ef650a288f1d68e8250731ad7e70' in source and 'version: "0.9.23"' in source,
      'the pinned release is v0.9.23 by its SHA-256 (checked 2026-11-03 against its SHA256SUMS.txt)')
install = source[source.index('    static func install(_ release: ProjectReclaimer.Release'):]
install = install[:install.index('    static func remove(appID:')]
check(install.index('guard try WineMonoInstaller.sha256(of: temp) == expected') < install.index('GameMods.install(folder'),
      'the download is checked before it is installed')
check('has no checksum for its client' in install, 'a release without a checksum is never installed')
check(install.index('GameMods.install(folder') < install.index('where mod.name != name'),
      'older clients go only once the new one is in')
check('DockStartProgram.setChosen(appID, release.fileName)' in install and 'ProjectReclaimer.withConfig(profile.text)' in install,
      'Steam starts the client, and the config turns its own updater off')
check('entry.steamStart = nil' in source, 'Project Reclaimer runs through Madeira Dock (Steam checks ownership)')
check('// The chosen program is gone' in dock and dock.index('// The chosen program is gone') < dock.index('try files.copyItem(at: source, to: target)'),
      "a removed client puts MCC's own program back at the next Dock start")
foundation = source[:source.index('// MARK: Views')]
code = '\n'.join(l for l in foundation.splitlines() if not l.strip().startswith('//'))
check('LibraryModel' not in code and 'LogStore' not in code and 'LibraryEntry' not in code and 'View {' not in code,
      'the model part is Foundation only')

# ------------------------------------------------------------------ Swift fixture
main_swift = r'''
import Foundation
typealias R = ProjectReclaimer
let dlc: [(id: Int, name: String, hasFiles: Bool)] = [
    (1064220, "Halo: Reach", true), (1064221, "Halo: Combat Evolved Anniversary", true),
    (1064270, "Halo 2: Anniversary", true), (1064271, "Halo 3", true), (1064272, "Halo 3: ODST", true),
    (1064273, "Halo 4", true), (1080080, "Halo 3 Multiplayer", true), (1, "Halo 3 Soundtrack", false),
    (2, "Halo 30th Anniversary Pack", true),
]
let split = R.halo3Only(dlc)
print("on=\(split.on.map(String.init).joined(separator: ","))")
print("off=\(split.off.map(String.init).joined(separator: ","))")
print("assets=\(R.clientAsset(["LICENSE-fsbex.txt", "project-reclaimer-dedicated-v0.9.23.exe", "reclaimer-rcon-v0.9.23.exe", "project-reclaimer-client-v0.9.23.exe", "SHA256SUMS.txt"]) ?? "nil")")
print("old=\(R.clientAsset(["project-reclaimer-dedicated-v0.9.1.exe", "project-reclaimer-v0.9.1.exe"]) ?? "nil")")
print("oldest=\(R.clientAsset(["project-reclaimer.exe"]) ?? "nil")")
print("none=\(R.clientAsset(["project-reclaimer-dedicated-v0.9.23.exe", "reclaimer-customization-editor-v0.9.23.exe"]) ?? "nil")")
let sums = """
ceef542ac17980d178e281ebf510b4aaaf28ef650a288f1d68e8250731ad7e70  project-reclaimer-client-v0.9.23.exe
a0f6c14674a3571d9d8827490618f49e4ff5a9d9b34b3026260035508ca25296  project-reclaimer-dedicated-v0.9.23.exe
ABCDE14674a3571d9d8827490618f49e4ff5a9d9b34b3026260035508ca25296 *project-reclaimer-client-v0.9.24.exe
1234  short.exe
"""
print("sum=\(R.sha256(in: sums, for: "project-reclaimer-client-v0.9.23.exe") ?? "nil")")
print("sumstar=\(R.sha256(in: sums, for: "project-reclaimer-client-v0.9.24.exe") ?? "nil")")
print("sumshort=\(R.sha256(in: sums, for: "short.exe") ?? "nil")")
print("summissing=\(R.sha256(in: sums, for: "nope.exe") ?? "nil")")
func latest(_ json: String) -> String {
    guard let r = R.release(fromLatest: Data(json.utf8)) else { return "nil" }
    return "\(r.version)|\(r.fileName)|\(r.url.absoluteString)|\(r.sha256 ?? "nil")|\(r.sumsURL?.lastPathComponent ?? "nil")"
}
let base = "https://github.com/ProjectReclaimer/project-reclaimer-releases/releases/download"
print("latest=" + latest("""
{"tag_name":"v0.9.24","draft":false,"prerelease":false,"assets":[
 {"name":"project-reclaimer-dedicated-v0.9.24.exe","browser_download_url":"\(base)/v0.9.24/project-reclaimer-dedicated-v0.9.24.exe"},
 {"name":"SHA256SUMS.txt","browser_download_url":"\(base)/v0.9.24/SHA256SUMS.txt"},
 {"name":"project-reclaimer-client-v0.9.24.exe","browser_download_url":"\(base)/v0.9.24/project-reclaimer-client-v0.9.24.exe"}]}
"""))
print("pinnedlatest=" + latest("""
{"tag_name":"v0.9.23","assets":[{"name":"project-reclaimer-client-v0.9.23.exe","browser_download_url":"\(base)/v0.9.23/project-reclaimer-client-v0.9.23.exe"}]}
"""))
print("pre=" + latest("""
{"tag_name":"v1.0.0","prerelease":true,"assets":[{"name":"project-reclaimer-client-v1.0.0.exe","browser_download_url":"\(base)/v1.0.0/project-reclaimer-client-v1.0.0.exe"}]}
"""))
print("elsewhere=" + latest("""
{"tag_name":"v1.0.0","assets":[{"name":"project-reclaimer-client-v1.0.0.exe","browser_download_url":"https://example.com/x.exe"}]}
"""))
print("badtag=" + latest("""
{"tag_name":"v1.0.0/../x","assets":[{"name":"project-reclaimer-client-v1.0.0.exe","browser_download_url":"\(base)/v1.0.0/project-reclaimer-client-v1.0.0.exe"}]}
"""))
print("garbage=" + latest("not json"))
print("newer=\(R.isNewer("0.9.23", than: "0.9.9")),\(R.isNewer("0.9.23", than: "0.9.23")),\(R.isNewer("0.9.22", than: "0.9.23")),\(R.isNewer("1.0", than: "0.9.23")),\(R.isNewer("0.9.23.1", than: "0.9.23"))")
print("mod=\(R.version(ofMod: "Project Reclaimer 0.9.23") ?? "nil"),\(R.version(ofMod: "BepInEx 5.4.23.5 (x64)") ?? "nil"),\(R.version(ofMod: "Project Reclaimer Maps") ?? "nil")")
print("halo3=\(R.isHalo3("Halo 3")),\(R.isHalo3("Halo 3: ODST")),\(R.isHalo3("Halo 30th")),\(R.isHalo3("halo 3 multiplayer")),\(R.isHalo3("Shalo 3")),\(R.isHalo3("Halo 2"))")
let cfg = "pool-split = 1\nenv.MADEIRA_EC_HOOK_TRACE = 0\n"
let once = R.withConfig(cfg), twice = R.withConfig(once)
print("cfgonce=\(once == twice)")
print("cfgkeeps=\(once.hasPrefix(cfg))")
print("cfglines=\(once.components(separatedBy: "\n").filter { $0 == "env.RECLAIMER_UPDATE_URL = off" }.count)")
print("cfgback=\(R.withoutConfig(once) == cfg)")
print("cfgempty=\(R.withConfig("") == R.configHeader + "\n" + "env.RECLAIMER_UPDATE_URL = off\n")")
print("cfgnonl=\(R.withConfig("pool-split = 1").hasPrefix("pool-split = 1\n#"))")
'''

expected = {
    'on': '1064271,1080080',
    'off': '1064220,1064221,1064270,1064272,1064273,2',
    'assets': 'project-reclaimer-client-v0.9.23.exe',
    'old': 'project-reclaimer-v0.9.1.exe',
    'oldest': 'project-reclaimer.exe',
    'none': 'nil',
    'sum': 'ceef542ac17980d178e281ebf510b4aaaf28ef650a288f1d68e8250731ad7e70',
    'sumstar': 'abcde14674a3571d9d8827490618f49e4ff5a9d9b34b3026260035508ca25296',
    'sumshort': 'nil',
    'summissing': 'nil',
    'latest': '0.9.24|project-reclaimer-client-v0.9.24.exe|https://github.com/ProjectReclaimer/project-reclaimer-releases/releases/download/v0.9.24/project-reclaimer-client-v0.9.24.exe|nil|SHA256SUMS.txt',
    'pinnedlatest': '0.9.23|project-reclaimer-client-v0.9.23.exe|https://github.com/ProjectReclaimer/project-reclaimer-releases/releases/download/v0.9.23/project-reclaimer-client-v0.9.23.exe|ceef542ac17980d178e281ebf510b4aaaf28ef650a288f1d68e8250731ad7e70|nil',
    'pre': 'nil',
    'elsewhere': 'nil',
    'badtag': 'nil',
    'garbage': 'nil',
    'newer': 'true,false,false,true,true',
    'mod': '0.9.23,nil,nil',
    'halo3': 'true,false,false,true,false,false',
    'cfgonce': 'true',
    'cfgkeeps': 'true',
    'cfglines': '1',
    'cfgback': 'true',
    'cfgempty': 'true',
    'cfgnonl': 'true',
}
labels = {
    'on': "Halo 3's DLC (and a Halo 3 multiplayer DLC) stay on; a DLC without files is left alone",
    'off': "every other MCC DLC with files, ODST and Halo 30th included, goes off for Only Halo 3",
    'assets': 'the client is picked among the release files, never the dedicated server or RCON tool',
    'old': "an older release's project-reclaimer-v<version>.exe is the client",
    'oldest': 'the oldest name project-reclaimer.exe is the client',
    'none': 'a release with no client gives none',
    'sum': "SHA256SUMS.txt gives the client's checksum",
    'sumstar': 'a binary-mode (*) line works and the checksum is lowercased',
    'sumshort': 'a malformed checksum is refused',
    'summissing': 'a file not listed has no checksum',
    'latest': "GitHub's latest release gives its version, client and SHA256SUMS.txt",
    'pinnedlatest': "the pinned release keeps its own SHA-256",
    'pre': 'a prerelease is not offered',
    'elsewhere': 'a download outside github.com is not offered',
    'badtag': 'a tag that is not a version is refused',
    'garbage': 'an unreadable answer gives nothing (the pinned release is offered)',
    'newer': 'versions compare by number',
    'mod': "only Project Reclaimer's mod records give a version",
    'halo3': 'Halo 3 is told from Halo 3: ODST, Halo 30th and other names',
    'cfgonce': 'the config lines are added once',
    'cfgkeeps': "the game's own lines are kept",
    'cfglines': 'the updater line appears once',
    'cfgback': 'removing takes exactly our lines out',
    'cfgempty': 'an empty config gets just our lines',
    'cfgnonl': 'a config without a final newline still gets its own line',
}

with tempfile.TemporaryDirectory(prefix='madeira-project-reclaimer-') as directory:
    temporary = Path(directory)
    compiler = os.environ.get('SWIFTC') or shutil.which('swiftc')
    if not compiler:
        if args.require_swift:
            raise SystemExit('Swift compiler required for the Project Reclaimer fixture')
        print('SKIP: Swift compiler unavailable locally; macOS CI runs this check with --require-swift')
    else:
        body = foundation.replace('import SwiftUI\n', '')
        (temporary / 'ProjectReclaimer.swift').write_text(body)
        (temporary / 'main.swift').write_text(main_swift)
        binary = temporary / 'reclaimer'
        subprocess.run(compiler.split() + ['-swift-version', '5', str(temporary / 'ProjectReclaimer.swift'),
                                           str(temporary / 'main.swift'), '-o', str(binary)], check=True)
        out = dict(line.split('=', 1) for line in subprocess.run([str(binary)], capture_output=True, text=True,
                                                                 check=True).stdout.splitlines())
        for key, want in expected.items():
            check(out.get(key) == want, labels[key] + ('' if out.get(key) == want else f' (got {out.get(key)!r})'))

print('FAIL' if failures else 'PASS')
sys.exit(1 if failures else 0)
