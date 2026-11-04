// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright 2026 ft7t8drgwf-wq
// Madeira Converter Exception: see LICENSE-EXCEPTION.md
//
//  Project Reclaimer for Halo: The Master Chief Collection (Steam app 976730).
//
//  Project Reclaimer (github.com/ProjectReclaimer/project-reclaimer-releases) is a
//  free fan multiplayer client for Halo 3. It is one 64-bit Direct3D 11 program
//  that loads the player's own MCC copy of Halo 3 (halo3\halo3.dll and
//  halo3\maps) into its own process and checks ownership through MCC's own
//  steam_api64.dll, so it needs Valve's client (Madeira Dock) running. It does not
//  start MCC-Win64-Shipping.exe or Easy Anti-Cheat, and nothing of MCC is changed.
//
//  Game details › Steam on MCC's page sets it up in one tap:
//    - Halo 3's DLC is turned on (MCC's other games stay as they are); before MCC
//      is downloaded, the download sheet offers "Only Halo 3" (every other DLC off);
//    - the client of Project Reclaimer's latest GitHub release is downloaded,
//      checked against that release's SHA256SUMS.txt (the pinned release by its
//      own SHA-256 when GitHub's API can't be read), and installed into MCC's
//      folder as a mod (Game details › Mods lists it; Remove takes it out);
//    - "Steam starts" (DockStartProgram) is set to it, so Valve's client starts
//      Project Reclaimer in place of MCC; "Play" switches back to MCC at any time;
//    - the game's config gets env.RECLAIMER_UPDATE_URL = off: the client's own
//      updater would replace the copy Steam starts, and the next Dock start would
//      put the old copy back. Madeira offers each new release instead.
//
//  Everything above "MARK: Views" is Foundation only:
//  tests/host/check-project-reclaimer.py compiles it with a test harness.
//

import Foundation
import SwiftUI

enum ProjectReclaimer {
    /// Halo: The Master Chief Collection on Steam.
    static let mccAppID = 976730
    static let releasesPage = URL(string: "https://github.com/ProjectReclaimer/project-reclaimer-releases/releases")!
    static let latestAPI = URL(string: "https://api.github.com/repos/ProjectReclaimer/project-reclaimer-releases/releases/latest")!
    /// The mod record's name is this plus the version ("Project Reclaimer 0.9.23").
    static let modPrefix = "Project Reclaimer "

    struct Release: Equatable {
        /// "0.9.23" (the tag without its "v").
        var version: String
        /// The client's file name, which is also its name in MCC's folder.
        var fileName: String
        var url: URL
        /// Lowercase hex; nil until read from the release's SHA256SUMS.txt.
        var sha256: String?
        var sumsURL: URL?
    }

    /// v0.9.23 (22 Oct 2026), checked 2026-11-03 against its SHA256SUMS.txt.
    static let pinned = Release(
        version: "0.9.23", fileName: "project-reclaimer-client-v0.9.23.exe",
        url: URL(string: "https://github.com/ProjectReclaimer/project-reclaimer-releases/releases/download/v0.9.23/project-reclaimer-client-v0.9.23.exe")!,
        sha256: "ceef542ac17980d178e281ebf510b4aaaf28ef650a288f1d68e8250731ad7e70",
        sumsURL: URL(string: "https://github.com/ProjectReclaimer/project-reclaimer-releases/releases/download/v0.9.23/SHA256SUMS.txt")!)

    // MARK: Halo 3's DLC

    /// Halo 3's DLC by its Steam name ("Halo 3", "Halo 3 Multiplayer"), never ODST's.
    static func isHalo3(_ name: String) -> Bool {
        let lower = name.lowercased()
        guard !lower.contains("odst"), let found = lower.range(of: "halo 3") else { return false }
        if found.upperBound < lower.endIndex, lower[found.upperBound].isNumber { return false }
        if found.lowerBound > lower.startIndex, lower[lower.index(before: found.lowerBound)].isLetter { return false }
        return true
    }

    /// MCC's DLC (App ID, name, has files) split for a download only Project
    /// Reclaimer needs: Halo 3's on, every other DLC with files off.
    static func halo3Only(_ dlc: [(id: Int, name: String, hasFiles: Bool)]) -> (on: [Int], off: [Int]) {
        let withFiles = dlc.filter { $0.hasFiles }
        return (withFiles.filter { isHalo3($0.name) }.map { $0.id }, withFiles.filter { !isHalo3($0.name) }.map { $0.id })
    }

    // MARK: Releases

    /// The client among a release's files: project-reclaimer-client-v<version>.exe;
    /// older releases named it project-reclaimer-v<version>.exe or project-reclaimer.exe.
    /// Never the dedicated server, the RCON tool or the customization editor.
    static func clientAsset(_ names: [String]) -> String? {
        let pairs = names.map { ($0, $0.lowercased()) }.filter { !$0.1.contains("/") && !$0.1.contains("\\") }
        if let hit = pairs.first(where: { $0.1.hasPrefix("project-reclaimer-client-") && $0.1.hasSuffix(".exe") }) { return hit.0 }
        if let hit = pairs.first(where: { $0.1.hasPrefix("project-reclaimer-v") && $0.1.hasSuffix(".exe") }) { return hit.0 }
        return pairs.first(where: { $0.1 == "project-reclaimer.exe" })?.0
    }

    /// The SHA-256 a SHA256SUMS.txt gives for `file` (sha256sum format, "*" binary mark allowed).
    static func sha256(in sums: String, for file: String) -> String? {
        for line in sums.split(whereSeparator: \.isNewline) {
            let parts = line.split(whereSeparator: { $0 == " " || $0 == "\t" })
            guard parts.count == 2 else { continue }
            var name = String(parts[1])
            if name.hasPrefix("*") { name.removeFirst() }
            let hash = parts[0].lowercased()
            guard name == file, hash.count == 64, hash.allSatisfy(\.isHexDigit) else { continue }
            return hash
        }
        return nil
    }

    /// A version Madeira accepts: digits and dots only ("0.9.23").
    static func validVersion(_ version: String) -> Bool {
        !version.isEmpty && version.count <= 32 && version.allSatisfy { $0.isASCII && ($0.isNumber || $0 == ".") }
            && !version.hasPrefix(".") && !version.hasSuffix(".") && !version.contains("..")
    }

    /// GitHub's "latest release" answer: its version and client download (files on
    /// github.com only); nil for a draft, a prerelease or an answer without a client.
    static func release(fromLatest data: Data) -> Release? {
        guard let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let tag = object["tag_name"] as? String, let assets = object["assets"] as? [[String: Any]] else { return nil }
        if object["draft"] as? Bool == true || object["prerelease"] as? Bool == true { return nil }
        var urls: [String: URL] = [:]
        for asset in assets {
            guard let name = asset["name"] as? String, let link = asset["browser_download_url"] as? String,
                  let url = URL(string: link), url.scheme == "https", url.host?.lowercased() == "github.com" else { continue }
            urls[name] = url
        }
        let version = tag.hasPrefix("v") ? String(tag.dropFirst()) : tag
        guard validVersion(version), let file = clientAsset(urls.keys.sorted()), let url = urls[file] else { return nil }
        return Release(version: version, fileName: file, url: url,
                       sha256: file == pinned.fileName ? pinned.sha256 : nil, sumsURL: urls["SHA256SUMS.txt"])
    }

    /// Whether version `a` is newer than `b` ("0.9.23" > "0.9.9").
    static func isNewer(_ a: String, than b: String) -> Bool {
        let x = a.split(separator: ".").map { Int($0) ?? 0 }, y = b.split(separator: ".").map { Int($0) ?? 0 }
        for i in 0..<max(x.count, y.count) {
            let p = i < x.count ? x[i] : 0, q = i < y.count ? y[i] : 0
            if p != q { return p > q }
        }
        return false
    }

    /// The version in a mod record's name ("Project Reclaimer 0.9.23"), nil for any other mod.
    static func version(ofMod name: String) -> String? {
        guard name.hasPrefix(modPrefix) else { return nil }
        let version = String(name.dropFirst(modPrefix.count))
        return validVersion(version) ? version : nil
    }

    // MARK: The game's config

    static let configHeader = "# Project Reclaimer (set by Madeira, which offers its updates; removing it takes this out)"
    static let configLines = ["env.RECLAIMER_UPDATE_URL = off"]

    /// The game's config with Project Reclaimer's lines (once, at the end).
    static func withConfig(_ text: String) -> String {
        var out = withoutConfig(text)
        if !out.isEmpty && !out.hasSuffix("\n") { out += "\n" }
        return out + ([configHeader] + configLines).joined(separator: "\n") + "\n"
    }

    /// The game's config without Project Reclaimer's lines; the rest is kept as it was.
    static func withoutConfig(_ text: String) -> String {
        let ours = Set([configHeader] + configLines)
        var lines = text.components(separatedBy: "\n")
        lines.removeAll { ours.contains($0.trimmingCharacters(in: .whitespaces)) }
        return lines.joined(separator: "\n")
    }
}

// MARK: Views

/// Downloads and installs the client; the parts that touch the app.
enum ProjectReclaimerSetup {
    /// The latest release, or the pinned one when GitHub's API can't be read.
    static func latest() async -> ProjectReclaimer.Release {
        var request = URLRequest(url: ProjectReclaimer.latestAPI, timeoutInterval: 20)
        request.setValue("application/vnd.github+json", forHTTPHeaderField: "Accept")
        do {
            let (data, response) = try await URLSession.shared.data(for: request)
            if let http = response as? HTTPURLResponse, http.statusCode == 200, let release = ProjectReclaimer.release(fromLatest: data) {
                LogStore.shared.log("[reclaimer] latest release \(release.version) (\(release.fileName))")
                return release
            }
            LogStore.shared.log("[reclaimer] GitHub's latest release could not be read: the pinned \(ProjectReclaimer.pinned.version) is offered")
        } catch {
            LogStore.shared.log("[reclaimer] GitHub's latest release could not be read (\(error.localizedDescription)): the pinned \(ProjectReclaimer.pinned.version) is offered")
        }
        return ProjectReclaimer.pinned
    }

    /// Project Reclaimer's mod records on the game, oldest first.
    static func mods(windowsPath: String) -> [InstalledMod] {
        GameMods.mods(windowsPath).filter { ProjectReclaimer.version(ofMod: $0.name) != nil }
    }

    /// The installed client (version and file in the game's folder), nil without one.
    static func installed(windowsPath: String, gameFolder: String) -> (version: String, fileName: String)? {
        for mod in mods(windowsPath: windowsPath).reversed() {
            guard let version = ProjectReclaimer.version(ofMod: mod.name), let file = mod.files.first,
                  FileManager.default.fileExists(atPath: LibraryModel.drive.appendingPathComponent(file).path) else { continue }
            return (version, (file as NSString).lastPathComponent)
        }
        return nil
    }

    /// Downloads `release`'s client, checks it, installs it into the game's folder,
    /// takes out older clients, sets "Steam starts" to it and adds the config lines.
    /// Returns the client's file name.
    static func install(_ release: ProjectReclaimer.Release, appID: Int, windowsPath: String, gameFolder: String) async throws -> String {
        let fm = FileManager.default
        let name = ProjectReclaimer.modPrefix + release.version
        // This version already in the game's folder: only the choice and the lines are set again.
        let present = mods(windowsPath: windowsPath).last { $0.name == name }?.files.first.map {
            fm.fileExists(atPath: LibraryModel.drive.appendingPathComponent($0).path)
        } ?? false
        if !present {
            var expected = release.sha256
            if expected == nil, let sumsURL = release.sumsURL {
                let (data, response) = try await URLSession.shared.data(from: sumsURL)
                if let http = response as? HTTPURLResponse, http.statusCode == 200, let text = String(data: data, encoding: .utf8) {
                    expected = ProjectReclaimer.sha256(in: text, for: release.fileName)
                }
            }
            guard let expected else {
                throw LibraryError.message("Project Reclaimer \(release.version) has no checksum for its client, so Madeira didn't install it.")
            }
            LogStore.shared.log("[reclaimer] downloading \(release.fileName)")
            let (temp, response) = try await URLSession.shared.download(from: release.url)
            defer { try? fm.removeItem(at: temp) }
            if let http = response as? HTTPURLResponse, http.statusCode != 200 {
                throw LibraryError.message("GitHub answered \(http.statusCode) for Project Reclaimer.")
            }
            guard try WineMonoInstaller.sha256(of: temp) == expected else {
                throw LibraryError.message("The download does not match Project Reclaimer \(release.version)'s checksum.")
            }
            let folder = fm.temporaryDirectory.appendingPathComponent("ProjectReclaimer/" + UUID().uuidString, isDirectory: true)
            try fm.createDirectory(at: folder, withIntermediateDirectories: true)
            defer { try? fm.removeItem(at: folder) }
            try fm.moveItem(at: temp, to: folder.appendingPathComponent(release.fileName))
            // A record of this version whose file is gone goes first.
            for mod in mods(windowsPath: windowsPath) where mod.name == name {
                try? GameMods.remove(mod, windowsPath: windowsPath, gameFolder: gameFolder)
            }
            let plan = try GameMods.plan(folder, gameFolder: gameFolder)
            try GameMods.install(folder, plan: plan, place: .gameFolder, name: name, windowsPath: windowsPath, gameFolder: gameFolder)
        }
        // Older clients go once the new one is in.
        for mod in mods(windowsPath: windowsPath) where mod.name != name {
            try? GameMods.remove(mod, windowsPath: windowsPath, gameFolder: gameFolder)
        }
        DockStartProgram.setChosen(appID, release.fileName)
        let profile = GameProfile(windowsPath: windowsPath)
        profile.text = ProjectReclaimer.withConfig(profile.text)
        LogStore.shared.log("[reclaimer] installed \(name) (\(release.fileName)); Steam starts it in place of MCC")
        return release.fileName
    }

    /// Takes the client out: its files, "Steam starts" (back to MCC) and the config lines.
    static func remove(appID: Int, windowsPath: String, gameFolder: String) {
        let files = Set(mods(windowsPath: windowsPath).flatMap { $0.files.map { ($0 as NSString).lastPathComponent.lowercased() } })
        for mod in mods(windowsPath: windowsPath) { try? GameMods.remove(mod, windowsPath: windowsPath, gameFolder: gameFolder) }
        if let chosen = DockStartProgram.chosen(appID), files.contains(chosen.lowercased()) { DockStartProgram.setChosen(appID, nil) }
        let profile = GameProfile(windowsPath: windowsPath)
        profile.text = ProjectReclaimer.withoutConfig(profile.text)
        LogStore.shared.log("[reclaimer] removed; Steam starts MCC again")
    }

    /// MCC's owned DLC in the shape ProjectReclaimer.halo3Only takes.
    static func dlc(_ owned: [SteamOwnedDLC]) -> [(id: Int, name: String, hasFiles: Bool)] {
        owned.map { (id: $0.id, name: $0.name, hasFiles: !$0.depots.isEmpty) }
    }
}

/// Game details › Steam on MCC's page: Project Reclaimer's rows.
struct ProjectReclaimerRows: View {
    @Binding var entry: LibraryEntry
    /// The Steam section's "Steam starts" choice, kept in step with it.
    @Binding var dockProgram: String?
    /// Madeira manages the install (it can download Halo 3's DLC).
    let downloads: Bool
    /// A download of the game is running or paused.
    let downloading: Bool
    @ObservedObject private var steam = SteamOwnedLibrary.shared
    @ObservedObject private var dlcChoices = SteamDLCChoices.shared
    @State private var installed: (version: String, fileName: String)?
    @State private var latest: ProjectReclaimer.Release?
    @State private var hasHalo3 = false
    @State private var working: String?
    @State private var error: String?

    private var appID: Int { entry.steamAppID ?? ProjectReclaimer.mccAppID }
    private var gameFolder: String { GameSetup.gameFolder(entry) }

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("Project Reclaimer").font(.headline)
            Text("Fan multiplayer client for Halo 3. It plays your own MCC copy of Halo 3, checked by Steam, without MCC's anti-cheat.")
                .font(.caption).foregroundStyle(.secondary)
        }
        if !hasHalo3 {
            if downloads, !downloading {
                Button { downloadHalo3() } label: { Label("Download Halo 3", systemImage: "puzzlepiece.extension") }
                    .disabled(!steam.signedIn || steam.game(appID)?.dlc == nil)
                Text(steam.game(appID)?.dlc == nil
                     ? "Refresh your Steam library to read MCC's DLC first."
                     : "Project Reclaimer needs Halo 3's files (halo3\\halo3.dll and its maps). This turns Halo 3's DLC on and adds it; MCC's other games stay as they are.")
                    .font(.caption).foregroundStyle(.secondary)
            } else {
                Text("Halo 3 isn't installed yet. Project Reclaimer needs it.").font(.caption).foregroundStyle(.orange)
            }
        }
        if let installed {
            Picker("Play", selection: Binding(get: { dockProgram == installed.fileName ? "reclaimer" : "mcc" }, set: { play($0) })) {
                Text("Project Reclaimer").tag("reclaimer")
                Text("Halo: MCC").tag("mcc")
            }
            LabeledContent("Project Reclaimer", value: installed.version)
            if let latest, ProjectReclaimer.isNewer(latest.version, than: installed.version) {
                Button { install(latest) } label: { Label("Update to \(latest.version)", systemImage: "arrow.down.circle") }
                    .disabled(working != nil)
                Text("Servers and players must run the same version.").font(.caption).foregroundStyle(.secondary)
            }
            Button("Remove Project Reclaimer", role: .destructive) { remove() }.disabled(working != nil)
        } else {
            Button { Task { let release = await ProjectReclaimerSetup.latest(); install(release) } } label: {
                Label("Install Project Reclaimer", systemImage: "arrow.down.circle")
            }.disabled(working != nil)
            Text("Madeira downloads its client from Project Reclaimer's GitHub releases, checks it, puts it in MCC's folder and has Steam start it in place of MCC. Play switches back to MCC.")
                .font(.caption).foregroundStyle(.secondary)
        }
        if let working { HStack { ProgressView(); Text(working).foregroundStyle(.secondary) } }
        if let error { Text(error).font(.caption).foregroundStyle(.red) }
        Link(destination: ProjectReclaimer.releasesPage) { Label("Project Reclaimer releases", systemImage: "safari") }
            .font(.caption)
            .onAppear { reload() }
            .task(id: "\(installed?.version ?? "")") {
                guard installed != nil else { return }
                latest = await ProjectReclaimerSetup.latest()
            }
            .task(id: "\(downloading)") { reload() }
    }

    private func reload() {
        installed = ProjectReclaimerSetup.installed(windowsPath: entry.windowsPath, gameFolder: gameFolder)
        hasHalo3 = FileManager.default.fileExists(atPath: LibraryModel.drive.appendingPathComponent(gameFolder)
            .appendingPathComponent("halo3/halo3.dll").path)
    }

    private func downloadHalo3() {
        let split = ProjectReclaimer.halo3Only(ProjectReclaimerSetup.dlc(steam.game(appID)?.dlc ?? []))
        guard !split.on.isEmpty else {
            error = "Steam lists no Halo 3 DLC for this account. Refresh your Steam library and try again."
            return
        }
        error = nil
        for id in split.on { dlcChoices.set(id, on: true, for: appID) }
        LogStore.shared.log("[reclaimer] Halo 3 DLC on: \(split.on.map(String.init).joined(separator: ","))")
        steam.repair(appID)
    }

    private func install(_ release: ProjectReclaimer.Release) {
        error = nil
        working = "Installing Project Reclaimer \(release.version)…"
        let windowsPath = entry.windowsPath, folder = gameFolder, id = appID
        Task {
            do {
                let file = try await ProjectReclaimerSetup.install(release, appID: id, windowsPath: windowsPath, gameFolder: folder)
                dockProgram = file
                // Valve's client must run: Project Reclaimer checks ownership through Steam.
                if entry.steamStart != nil { entry.steamStart = nil }
            } catch {
                self.error = error.localizedDescription
                LogStore.shared.log("[reclaimer] install failed: \(error.localizedDescription)")
            }
            working = nil
            reload()
        }
    }

    private func play(_ choice: String) {
        guard let installed else { return }
        let next: String? = choice == "reclaimer" ? installed.fileName : nil
        guard next != dockProgram else { return }
        dockProgram = next
        DockStartProgram.setChosen(appID, next)
        if next != nil, entry.steamStart != nil { entry.steamStart = nil }
        LogStore.shared.log("[reclaimer] Play starts \(next == nil ? "MCC" : "Project Reclaimer")")
    }

    private func remove() {
        ProjectReclaimerSetup.remove(appID: appID, windowsPath: entry.windowsPath, gameFolder: gameFolder)
        dockProgram = DockStartProgram.chosen(appID)
        reload()
    }
}

/// The download sheet for MCC (not installed yet): "Only Halo 3", for Project Reclaimer.
struct ProjectReclaimerDownloadRows: View {
    let appID: Int
    @ObservedObject private var steam = SteamOwnedLibrary.shared
    @ObservedObject private var dlcChoices = SteamDLCChoices.shared

    var body: some View {
        let split = ProjectReclaimer.halo3Only(ProjectReclaimerSetup.dlc(steam.game(appID)?.dlc ?? []))
        let off = SteamDLC.off(appID)
        let chosen = !split.on.isEmpty && split.on.allSatisfy { !off.contains($0) } && split.off.allSatisfy { off.contains($0) }
        Section {
            if chosen {
                Label("Only Halo 3 downloads with MCC", systemImage: "checkmark.circle")
                Button("Download every MCC game") {
                    for id in split.on + split.off { dlcChoices.set(id, on: true, for: appID) }
                }
            } else {
                Button { halo3Only(split) } label: { Label("Only Halo 3 (for Project Reclaimer)", systemImage: "scope") }
                    .disabled(split.on.isEmpty)
            }
        } header: {
            Text("Project Reclaimer")
        } footer: {
            Text(split.on.isEmpty
                 ? "Steam lists no Halo 3 DLC yet. Refresh your Steam library."
                 : "Project Reclaimer, a fan multiplayer client for Halo 3, needs only Halo 3. This turns MCC's other games off for this download; you can add them later on the game's Steam page. Once MCC is installed, install Project Reclaimer on its Steam page.")
        }
    }

    private func halo3Only(_ split: (on: [Int], off: [Int])) {
        for id in split.on { dlcChoices.set(id, on: true, for: appID) }
        for id in split.off { dlcChoices.set(id, on: false, for: appID) }
        LogStore.shared.log("[reclaimer] MCC download: only Halo 3 (on \(split.on.count), off \(split.off.count))")
    }
}
