"""Offline release selection and download checks for PiNT Desktop."""

import hashlib
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.request import Request

import updater


PACKAGE = b"offline fixture" * 65536
SHA256 = hashlib.sha256(PACKAGE).hexdigest()
BASE = "https://github.com/ReeceRRG12/PiNT-Portable/releases/download"
MAJOR, MINOR, _ = map(int, updater.APP_VERSION.split("."))
NEWER = f"{MAJOR}.{MINOR + 10}.0"


def release_data(version=NEWER):
    assets = []
    for suffix in ("windows-x64.exe", "macos-arm64.zip", "macos-x64.zip"):
        name = f"PiNT-{version}-{suffix}"
        assets.append({
            "name": name, "state": "uploaded", "size": len(PACKAGE),
            "digest": f"sha256:{SHA256}",
            "browser_download_url": f"{BASE}/v{version}/{name}",
        })
    return {
        "tag_name": f"v{version}", "draft": False, "prerelease": False,
        "body": "Release notes", "assets": assets,
    }


class ReleaseTests(unittest.TestCase):
    def test_numeric_version_comparison_and_platform_selection(self):
        for system, machine, suffix in (
            ("win32", "AMD64", "windows-x64.exe"),
            ("darwin", "arm64", "macos-arm64.zip"),
            ("darwin", "x86_64", "macos-x64.zip"),
        ):
            with self.subTest(system=system, machine=machine):
                result = updater.parse_release(release_data(), system, machine)
                self.assertEqual(result.version, NEWER)
                self.assertEqual(result.notes, "Release notes")
                self.assertEqual(result.filename, f"PiNT-{NEWER}-{suffix}")
                self.assertEqual(result.url, f"{BASE}/v{NEWER}/{result.filename}")
                self.assertEqual(result.size, len(PACKAGE))
                self.assertEqual(result.sha256, SHA256)

    def test_equal_and_older_releases_are_ignored(self):
        for version in (updater.APP_VERSION, "1.6.0"):
            self.assertIsNone(updater.parse_release(release_data(version), "win32", "AMD64"))

    def test_only_stable_releases_with_valid_tags_are_offered(self):
        for changes in ({"draft": True}, {"prerelease": True},
                        {"tag_name": f"v{NEWER}-beta.1"}, {"tag_name": "latest"},
                        {"tag_name": f"v{NEWER}/../other"}):
            with self.subTest(changes=changes), self.assertRaises(updater.UpdateError):
                updater.parse_release(release_data() | changes, "win32", "AMD64")

    def test_no_fallback_to_wrong_or_ambiguous_package(self):
        data = release_data()
        for system, machine, assets in (
            ("linux", "x86_64", data["assets"]),
            ("darwin", "unknown", data["assets"]),
            ("win32", "AMD64", data["assets"][1:]),
            ("win32", "AMD64", data["assets"] * 2),
        ):
            with self.subTest(system=system, machine=machine), self.assertRaises(updater.UpdateError):
                updater.parse_release(data | {"assets": assets}, system, machine)

    def test_invalid_package_metadata_is_rejected(self):
        for changes in (
            {"size": True}, {"size": 0}, {"size": 2**40}, {"state": "starter"},
            {"digest": None}, {"digest": "sha256:" + "x" * 64},
            {"browser_download_url": "https://github.com.example.com/download"},
            {"browser_download_url": f"{BASE}/v{NEWER}/another.exe"},
        ):
            with self.subTest(changes=changes), self.assertRaises(updater.UpdateError):
                data = release_data()
                data["assets"][0].update(changes)
                updater.parse_release(data, "win32", "AMD64")


class TransportTests(unittest.TestCase):
    @patch("updater.platform.machine", return_value="arm64")
    @patch("updater.sys.platform", "darwin")
    def test_public_latest_release_endpoint(self, machine):
        payload = json.dumps(release_data()).encode()
        with patch("updater._open", return_value=io.BytesIO(payload)) as fetch:
            self.assertEqual(updater.check_for_update().version, NEWER)
        fetch.assert_called_once_with("https://api.github.com/repos/ReeceRRG12/PiNT-Portable/releases/latest")

    def test_unusable_release_responses(self):
        for payload in (b"{}", b"[]", b"<html>Sign in</html>", b" " * (1024 * 1024 + 1)):
            with patch("updater._open", return_value=io.BytesIO(payload)), self.assertRaises(updater.UpdateError):
                updater.check_for_update()
        with patch("updater._open", side_effect=TimeoutError()), self.assertRaises(updater.UpdateError):
            updater.check_for_update()

    def test_only_github_asset_cdn_can_receive_redirected_requests(self):
        handler = updater._AssetRedirect()
        asset = Request(release_data()["assets"][0]["browser_download_url"])
        cdn = "release-assets.githubusercontent.com"
        valid = f"https://{cdn}/download?token=fixture"
        redirect = handler.redirect_request
        self.assertEqual(redirect(asset, None, 302, "", {}, valid).full_url, valid)
        for url in (f"http://{cdn}/", f"https://{cdn}.example.org/", "file:///tmp/test",
                    f"https://{cdn}@example.org/"):
            with self.subTest(url=url), self.assertRaises(updater.UpdateError):
                redirect(asset, None, 302, "", {}, url)
        with self.assertRaises(updater.UpdateError):
            redirect(Request(updater._LATEST), None, 302, "", {}, valid)


class PackagingTests(unittest.TestCase):
    def test_display_and_platform_versions_agree(self):
        root = Path(__file__).resolve().parents[1]
        windows = (root / "version_info.txt").read_text(encoding="utf-8")
        mac = (root / "pint-macos.spec").read_text(encoding="utf-8")
        version = updater.APP_VERSION
        for name in ("filevers", "prodvers"):
            self.assertIn(f"{name}=({version.replace('.', ', ')}, 0)", windows)
        self.assertIn(f"u'{version}.0'", windows)
        self.assertIn(f"u'{version}'", windows)
        for name in ("CFBundleShortVersionString", "CFBundleVersion"):
            self.assertIn(f"'{name}': '{version}'", mac)


class DownloadTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.release = updater.parse_release(release_data(), "win32", "AMD64")
        self.target = self.folder / self.release.filename
        self.cancel = threading.Event()

    def download(self, payload=PACKAGE, progress=lambda count: None):
        with patch("updater._open", return_value=io.BytesIO(payload)):
            return updater.download_update(self.release, self.folder, self.cancel, progress)

    def test_verified_package_and_cumulative_progress(self):
        counts = []
        self.assertEqual(self.download(progress=counts.append), self.target)
        self.assertEqual(counts, sorted(counts))
        self.assertEqual(counts[-1], len(PACKAGE))
        self.assertEqual(self.target.read_bytes(), PACKAGE)
        self.assertEqual(list(self.folder.iterdir()), [self.target])

    def test_incorrect_digest_truncation_and_excess_data_leave_no_file(self):
        for payload in (PACKAGE[::-1], PACKAGE[:-1], PACKAGE + b"!"):
            with self.subTest(length=len(payload)):
                if len(payload) != len(PACKAGE):
                    # Keep the digest valid so size checks are exercised independently.
                    data = release_data()
                    data["assets"][0]["digest"] = "sha256:" + hashlib.sha256(payload).hexdigest()
                    self.release = updater.parse_release(data, "win32", "AMD64")
                with self.assertRaises(updater.UpdateError):
                    self.download(payload)
                self.assertEqual(list(self.folder.iterdir()), [])

    def test_cancel_during_transfer_discards_partial_file(self):
        with self.assertRaises(updater.UpdateCancelled):
            self.download(progress=lambda count: self.cancel.set())
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_existing_file_is_preserved(self):
        self.target.write_bytes(b"existing")
        with self.assertRaises(updater.UpdateError):
            self.download()
        self.assertEqual(self.target.read_bytes(), b"existing")
        self.assertEqual(list(self.folder.iterdir()), [self.target])

    def test_file_created_during_download_is_not_overwritten(self):
        with self.assertRaises(updater.UpdateError):
            self.download(progress=lambda count: self.target.write_bytes(b"new file"))
        self.assertEqual(self.target.read_bytes(), b"new file")
        self.assertEqual(list(self.folder.iterdir()), [self.target])

    def test_failure_to_mark_internet_download_discards_package(self):
        with patch("updater._mark_download", side_effect=OSError()), self.assertRaises(updater.UpdateError):
            self.download()
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_failed_connection_or_invalid_folder_leaves_no_download(self):
        with patch("updater._open", side_effect=TimeoutError()), self.assertRaises(updater.UpdateError):
            updater.download_update(self.release, self.folder, self.cancel, lambda count: None)
        self.assertEqual(list(self.folder.iterdir()), [])
        self.folder = self.folder / "file"
        self.folder.touch()
        with self.assertRaises(updater.UpdateError):
            self.download()
        self.assertEqual(self.folder.read_bytes(), b"")
