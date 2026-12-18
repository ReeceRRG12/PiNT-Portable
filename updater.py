"""Check PiNT's public stable release and save verified packages. Never install."""

from dataclasses import dataclass
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path
import platform
import re
import ssl
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

import certifi


APP_VERSION = "1.7.0"
_REPO = "ReeceRRG12/PiNT-Portable"
_LATEST = f"https://api.github.com/repos/{_REPO}/releases/latest"
_MAX_JSON = 1024 * 1024
_MAX_PACKAGE = 256 * 1024 * 1024
_NUMBER = r"(?:0|[1-9][0-9]{0,8})"
_STABLE_TAG = re.compile(rf"v{_NUMBER}\.{_NUMBER}\.{_NUMBER}")
_PACKAGES = {
    ("darwin", "arm64"): "macos-arm64.zip",
    ("darwin", "x86_64"): "macos-x64.zip",
    ("win32", "amd64"): "windows-x64.exe",
    ("win32", "x86_64"): "windows-x64.exe",
}


class UpdateError(Exception):
    """An update problem that can be reported directly to the user."""


class UpdateCancelled(UpdateError):
    pass


@dataclass(frozen=True)
class Release:
    version: str
    notes: str
    filename: str
    url: str
    size: int
    sha256: str


def parse_release(data, system, machine):
    """Accept only stable PiNT tags and the exact asset for this build."""
    if (not isinstance(data, dict) or data.get("draft") is not False
            or data.get("prerelease") is not False):
        raise UpdateError("GitHub did not return a stable release.")
    tag = data.get("tag_name")
    if not isinstance(tag, str) or not _STABLE_TAG.fullmatch(tag):
        raise UpdateError("The release version is invalid.")
    version = tag[1:]
    if tuple(map(int, version.split("."))) <= tuple(map(int, APP_VERSION.split("."))):
        return None

    suffix = _PACKAGES.get((system, machine.lower()))
    if not suffix:
        raise UpdateError("No PiNT update package supports this platform.")
    filename = f"PiNT-{version}-{suffix}"
    url = f"https://github.com/{_REPO}/releases/download/{tag}/{filename}"
    assets = data.get("assets")
    if not isinstance(assets, list):
        raise UpdateError("GitHub did not return the release packages.")
    matches = [a for a in assets if isinstance(a, dict) and a.get("name") == filename]
    if len(matches) != 1:
        raise UpdateError("The update package for this device is unavailable. Try again later.")
    asset = matches[0]
    size, digest = asset.get("size"), asset.get("digest")
    if (asset.get("state") != "uploaded" or asset.get("browser_download_url") != url
            or type(size) is not int or not 0 < size <= _MAX_PACKAGE
            or not isinstance(digest, str) or not re.fullmatch("sha256:[0-9a-f]{64}", digest)):
        raise UpdateError("The release package details could not be verified.")

    notes = data.get("body")
    # Display inert text only, including when the release contains Markdown.
    notes = notes.strip()[:12000] if isinstance(notes, str) else ""
    notes = notes.replace("\x00", "").encode("utf-8", "replace").decode("utf-8")
    return Release(version, notes, filename, url, size, digest[7:])


class _AssetRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Release assets redirect to short-lived signed URLs on GitHub's CDN.
        dest = urlsplit(newurl)
        if req.full_url == _LATEST or dest.scheme != "https" or dest.netloc not in {
            "release-assets.githubusercontent.com", "objects.githubusercontent.com",
        }:
            raise UpdateError("GitHub returned an unexpected redirect.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open(url):
    # Frozen builds may lack a usable system CA path. Keep system roots too.
    context = ssl.create_default_context()
    context.load_verify_locations(cafile=certifi.where())
    opener = build_opener(HTTPSHandler(context=context), _AssetRedirect())
    request = Request(url, headers={"User-Agent": f"PiNT-Desktop/{APP_VERSION}",
                                   "Accept": "application/vnd.github+json" if url == _LATEST
                                   else "application/octet-stream"})
    return opener.open(request, timeout=10)


def check_for_update():
    try:
        with _open(_LATEST) as response:
            payload = response.read(_MAX_JSON + 1)
        if len(payload) > _MAX_JSON:
            raise UpdateError("The release details are too large.")
        data = json.loads(payload)
    except (OSError, HTTPException) as exc:
        raise UpdateError("Could not contact GitHub. Check your connection and try again.") from exc
    except (ValueError, RecursionError) as exc:
        raise UpdateError("Could not read the release details from GitHub.") from exc
    return parse_release(data, sys.platform, platform.machine())


def _mark_download(path):
    """Retain the operating system's internet download checks for a manual install."""
    if sys.platform == "win32":
        Path(f"{path}:Zone.Identifier").write_bytes(b"[ZoneTransfer]\r\nZoneId=3\r\n")
    elif sys.platform == "darwin":
        subprocess.run(["/usr/bin/xattr", "-w", "com.apple.quarantine",
                        f"0081;{int(time.time()):x};PiNT;", str(path)],
                       check=True, timeout=5, capture_output=True)


def download_update(release, directory, cancel, progress):
    """Stream to a private temporary file, then publish without replacing any file."""
    target = Path(directory) / release.filename
    digest = hashlib.sha256()
    received = 0
    deadline = time.monotonic() + 600

    def check_cancelled():
        if cancel.is_set():
            raise UpdateCancelled("Download cancelled.")
        if time.monotonic() > deadline:
            raise UpdateError("Download timed out. Try again.")

    try:
        check_cancelled()
        if target.exists():
            raise FileExistsError
        with tempfile.TemporaryDirectory(prefix=".pint-", dir=directory) as staging:
            partial = Path(staging) / "download.part"
            with _open(release.url) as response, partial.open("xb") as output:
                while True:
                    check_cancelled()
                    chunk = response.read1(128 * 1024)
                    if not chunk:
                        break
                    received += len(chunk)
                    if received > release.size:
                        raise UpdateError("The download exceeded the published file size.")
                    digest.update(chunk)
                    output.write(chunk)
                    progress(received)
            check_cancelled()
            if received != release.size or digest.hexdigest() != release.sha256:
                raise UpdateError("The download failed verification. The package was discarded.")
            _mark_download(partial)
            check_cancelled()
            # rename refuses existing targets on Windows. link gives macOS the same guarantee.
            if sys.platform == "win32":
                os.rename(partial, target)
            else:
                os.link(partial, target)
    except FileExistsError as exc:
        raise UpdateError("This file already exists. Choose a different folder.") from exc
    except (OSError, HTTPException, ValueError, subprocess.SubprocessError) as exc:
        raise UpdateError("Could not download or save the update. Check your connection "
                          "and try a local folder such as Downloads.") from exc
    return target
