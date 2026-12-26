#!/usr/bin/env python3
"""tools/source/update_source.py against a made-up release served from this machine."""
import copy
import hashlib
import http.server
import importlib.util
import io
import pathlib
import plistlib
import threading
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("update_source", ROOT / "tools/source/update_source.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def ipa(version="0.3.14", build="314", bundle=tool.BUNDLE_ID):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("Payload/Madeira.app/big", bytes(range(256)) * 2000, zipfile.ZIP_STORED)
        z.writestr("Payload/Madeira.app/Info.plist", plistlib.dumps({
            "CFBundleIdentifier": bundle, "CFBundleShortVersionString": version,
            "CFBundleVersion": build, "MinimumOSVersion": "18.0"}))
        z.writestr("Payload/Madeira.app/PlugIns/W.appex/Info.plist", b"not this one")
    return data.getvalue()


FILES = {"/ok.ipa": ipa(), "/id.ipa": ipa(bundle="com.example.other"),
         "/ver.ipa": ipa(version="0.3.15"), "/old.ipa": ipa("0.3.6", "306")}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        data = FILES[self.path]
        start, end = (int(x) for x in self.headers["Range"].removeprefix("bytes=").split("-"))
        part = data[start:end + 1]
        self.send_response(206)
        self.send_header("Content-Range", f"bytes {start}-{end}/{len(data)}")
        self.send_header("Content-Length", str(len(part)))
        self.end_headers()
        self.wfile.write(part)

    def log_message(self, *_):
        pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()

BODY = """**New since 0.3.13**\r
\r
<!-- news: Faster downloads. -->\r
- See [the guide](https://example.com), set `a = 1` &amp; play\r
- Many games. Some are not confirmed on a device yet. Try them\r
\r
**Before you install**\r
- The build number is 314.\r
---\r
Coffee"""


def release(name="ok", tag="v0.3.14", **changes):
    data = FILES[f"/{name}.ipa"]
    return {"tag_name": tag, "draft": False, "prerelease": False, "published_at": "2026-12-30T01:02:03Z",
            "html_url": "https://example.com/" + tag, "body": BODY, "assets": [
                {"name": "Madeira.ipa", "size": len(data), "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
                 "browser_download_url": f"http://127.0.0.1:{server.server_port}/{name}.ipa"},
                {"name": "source.zip"}], **changes}


OLD = {"version": "0.3.13", "buildVersion": "313", "date": "2026-12-26", "localizedDescription": "x",
       "downloadURL": "https://example.com/13.ipa", "size": 1, "minOSVersion": "18.0"}
START = {"identifier": "keep.me", "news": [{"identifier": "madeira-0.3.13"}],
         "apps": [{"version": "0.3.13", "buildVersion": "313", "size": 1, "versions": [OLD]}]}

# A newer release goes first; the rest of the file stays.
source = copy.deepcopy(START)
assert tool.update(source, release()) == "Add Madeira 0.3.14 to the AltStore source"
app = source["apps"][0]
new = app["versions"][0]
assert (new["version"], new["buildVersion"], new["date"], new["minOSVersion"]) == ("0.3.14", "314", "2026-12-30", "18.0")
assert new["size"] == len(FILES["/ok.ipa"]) and new["sha256"] == hashlib.sha256(FILES["/ok.ipa"]).hexdigest()
assert new["localizedDescription"] == ("Madeira 0.3.14\n\nNew since 0.3.13\n\n"
                                       "- See the guide, set a = 1 & play\n- Many games. Try them"), new["localizedDescription"]
assert app["versions"][1:] == [OLD] and source["identifier"] == "keep.me"
assert app["versionDescription"] == new["localizedDescription"] and app["versionDate"] == new["date"]
assert all(app[k] == new[k] for k in ("version", "buildVersion", "downloadURL", "size", "minOSVersion"))
assert [n["identifier"] for n in source["news"]] == ["madeira-0.3.14", "madeira-0.3.13"]
assert source["news"][0]["caption"] == "Faster downloads."

# A second run does nothing, and hand-edited notes stay when only the file was replaced.
before = copy.deepcopy(source)
assert tool.update(source, release()) is None and source == before
new["localizedDescription"] = "by hand"
new["size"] = app["size"] = 5
assert tool.update(source, release()) == "Madeira 0.3.14: size updated"
assert new["localizedDescription"] == "by hand" and app["size"] == new["size"] == len(FILES["/ok.ipa"])

# An older release made "latest" again changes nothing.
source = copy.deepcopy(START)
assert tool.update(source, release("old", "v0.3.6")) is None and source == START

# Anything that doesn't add up stops before the source is touched.
wrong_size = release()
wrong_size["assets"][0]["size"] -= 1
for bad in (release("id"), release("ver"), release(draft=True), release(prerelease=True), release(assets=[]), wrong_size):
    try:
        tool.update(source, bad)
    except (tool.Stop, zipfile.BadZipFile):
        assert source == START
    else:
        raise AssertionError("a bad release was accepted")
print("PASS update-source")
