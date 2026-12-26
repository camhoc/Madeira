#!/usr/bin/env python3
"""Put the newest public Madeira release at the top of apps.json (the AltStore/SideStore source).

Reads the "latest" release of willfaust/Madeira. Version, build number and minimum iOS come from
the IPA itself (only its Info.plist is downloaded); size and SHA-256 come from GitHub.
AltStore and SideStore refuse an install when these differ from the app, so any doubt stops the run
and leaves apps.json as it was. Older entries, the source's name and its identifier never change.

  update_source.py            update apps.json if a newer release is out
  update_source.py --check    change nothing; exit 3 if apps.json is behind the latest release

The news line shown in the source comes from a hidden line in the release notes:
  <!-- news: A short sentence about this version. -->
Without it, a plain "is out" sentence is used.
"""
import argparse
import html
import io
import json
import os
import pathlib
import plistlib
import re
import sys
import urllib.request
import zipfile

API = "https://api.github.com/repos/willfaust/Madeira/releases/latest"
BUNDLE_ID = "com.willfaust.madeora"
NEWS_IMAGE = "https://raw.githubusercontent.com/camhoc/Madeira/main/news/news-card.png"
DEFAULT_FILE = pathlib.Path(__file__).resolve().parents[2] / "apps.json"
# The notes for installers and the source/licence part below them stay on the release page.
NOTES_END = re.compile(r"^(-{3,}|\*{0,2}(Before you install|Source)\b.*)$", re.I)


class Stop(Exception):
    """Something doesn't add up; apps.json must not be touched."""


def open_url(url, headers=None):
    request = urllib.request.Request(url, headers={"User-Agent": "update-source", **(headers or {})})
    return urllib.request.urlopen(request, timeout=60)


def latest_release():
    headers = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with open_url(API, headers) as response:
        return json.load(response)


class RemoteFile(io.RawIOBase):
    """A file on the web, read in pieces, so a 400 MB IPA doesn't have to be downloaded."""

    def __init__(self, url, size):
        self.url, self.size, self.position = url, size, 0

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=io.SEEK_SET):
        self.position = offset + {io.SEEK_SET: 0, io.SEEK_CUR: self.position, io.SEEK_END: self.size}[whence]
        return self.position

    def readinto(self, buffer):
        end = min(self.position + len(buffer), self.size)
        if end <= self.position:
            return 0
        with open_url(self.url, {"Range": f"bytes={self.position}-{end - 1}"}) as response:
            if response.status != 206:
                raise Stop("the download server doesn't send parts of a file")
            if response.headers["Content-Range"].rpartition("/")[2] != str(self.size):
                raise Stop("the IPA's size differs from what the release says")
            data = response.read()
        buffer[: len(data)] = data
        self.position += len(data)
        return len(data)


def read_info(url, size):
    with zipfile.ZipFile(io.BufferedReader(RemoteFile(url, size), 1 << 16)) as ipa:
        names = [n for n in ipa.namelist() if re.fullmatch(r"Payload/[^/]+\.app/Info\.plist", n)]
        if len(names) != 1:
            raise Stop(f"expected one app in the IPA, found {len(names)}")
        return plistlib.loads(ipa.read(names[0]))


def plain_notes(body):
    """Release notes as plain text: the source's screens don't show Markdown."""
    lines = []
    for line in re.sub(r"<!--.*?-->", "", body.replace("\r\n", "\n"), flags=re.S).split("\n"):
        if NOTES_END.match(line.strip()):
            break
        line = re.sub(r"^#+\s*", "", line)
        line = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", line)
        line = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", line)
        line = re.sub(r"\*\*|`", "", line)
        # "Not tested on a device" remarks stay on the release page.
        line = re.sub(r"\s*[^.]*\bnot\b[^.]*\bon a device\b[^.]*\.", "", line)
        lines.append(html.unescape(line).rstrip())
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def make_entry(release):
    if release.get("draft") or release.get("prerelease"):
        raise Stop("the release is a draft or a pre-release")
    assets = [a for a in release["assets"] if a["name"].lower().endswith(".ipa")]
    if len(assets) != 1:
        raise Stop(f"expected one IPA in {release['tag_name']}, found {len(assets)}")
    asset = assets[0]
    info = read_info(asset["browser_download_url"], asset["size"])
    version = info["CFBundleShortVersionString"]
    if info["CFBundleIdentifier"] != BUNDLE_ID:
        raise Stop(f"the IPA's app ID is {info['CFBundleIdentifier']}, not {BUNDLE_ID}")
    if version != release["tag_name"].removeprefix("v"):
        raise Stop(f"the IPA says {version} but the release is {release['tag_name']}")
    notes = plain_notes(release.get("body") or "")
    entry = {
        "version": version,
        "buildVersion": info["CFBundleVersion"],
        "date": release["published_at"][:10],
        "localizedDescription": f"Madeira {version}\n\n{notes}".strip(),
        "downloadURL": asset["browser_download_url"],
        "size": asset["size"],
        "minOSVersion": info["MinimumOSVersion"],
    }
    algorithm, _, digest = (asset.get("digest") or "").partition(":")
    if algorithm == "sha256" and re.fullmatch(r"[0-9a-f]{64}", digest):
        entry["sha256"] = digest
    return entry


def make_news(release, entry):
    version = entry["version"]
    written = re.search(r"<!--\s*news:\s*(.+?)\s*-->", release.get("body") or "", re.S | re.I)
    return {
        "title": f"Madeira {version}",
        "identifier": f"madeira-{version}",
        "caption": " ".join(written[1].split()) if written else f"Madeira {version} is out. Tap to see what's new.",
        "date": entry["date"],
        "tintColor": "#E8772E",
        "imageURL": NEWS_IMAGE,
        "url": release["html_url"],
        "appID": BUNDLE_ID,
        "notify": True,
    }


def update(source, release):
    """Change source in place. Returns what was done, or None if there was nothing to do."""
    app = source["apps"][0]
    newest = app["versions"][0]
    entry = make_entry(release)
    if int(entry["buildVersion"]) < int(newest["buildVersion"]):
        return None  # an older release was made "latest" again: the source keeps what it has
    if entry["buildVersion"] == newest["buildVersion"]:
        if entry["version"] != newest["version"]:
            raise Stop(f"build {entry['buildVersion']} is already listed as {newest['version']}")
        # Same version: only follow the file itself, so notes edited by hand stay.
        changed = [k for k in ("downloadURL", "size", "minOSVersion", "sha256") if k in entry and newest.get(k) != entry[k]]
        if not changed:
            return None
        newest.update({k: entry[k] for k in changed})
        done = f"Madeira {entry['version']}: {', '.join(changed)} updated"
    else:
        app["versions"].insert(0, entry)
        source["news"].insert(0, make_news(release, entry))
        app["versionDate"] = entry["date"]
        app["versionDescription"] = entry["localizedDescription"]
        done = f"Add Madeira {entry['version']} to the AltStore source"
    # Older AltStore versions read these from the app itself.
    for key in ("version", "buildVersion", "downloadURL", "size", "minOSVersion"):
        app[key] = app["versions"][0][key]
    return done


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="change nothing; exit 3 if apps.json is behind")
    parser.add_argument("--file", type=pathlib.Path, default=DEFAULT_FILE, help="the source file (default: the repo's apps.json)")
    parser.add_argument("--release", type=pathlib.Path, help="read the release from a saved API answer instead")
    args = parser.parse_args()
    source = json.loads(args.file.read_text(encoding="utf-8"))
    try:
        release = json.loads(args.release.read_text(encoding="utf-8")) if args.release else latest_release()
        done = update(source, release)
    except Stop as reason:
        sys.exit(f"Stopped, apps.json is unchanged: {reason}")
    if done is None:
        print("Nothing newer to add.")
    elif args.check:
        print(f"Behind: {done}")
        sys.exit(3)
    else:
        with args.file.open("w", encoding="utf-8", newline="\n") as out:
            out.write(json.dumps(source, indent=2, ensure_ascii=False) + "\n")
        print(done)


if __name__ == "__main__":
    main()
