"""Tests for the GitHub release update checker."""

from __future__ import annotations

import json

import pytest

from coords_to_csv.infrastructure import update_checker
from coords_to_csv.infrastructure.update_checker import (
    LATEST_RELEASE_API,
    RELEASES_PAGE,
    UpdateInfo,
    check_for_update,
    fetch_latest_release,
    is_newer,
    linux_package_kind,
    macos_arch_key,
    parse_latest_release,
    parse_version,
    pick_download_url,
    platform_asset_key,
)


def asset(name: str, url: str = "https://example.com/download") -> dict[str, str]:
    return {"name": name, "browser_download_url": url}


def test_parse_version() -> None:
    assert parse_version("v1.2.3") == (1, 2, 3)
    assert parse_version("release-2.0") == (2, 0)
    assert parse_version("") is None
    assert parse_version("no digits") is None


def test_is_newer() -> None:
    assert is_newer("v1.2.0", "1.1.9")
    assert not is_newer("v1.0.0", "1.0.0")
    assert not is_newer("v0.9.0", "1.0.0")
    assert not is_newer("garbage", "1.0.0")
    assert not is_newer("v1.0.0", "garbage")


@pytest.mark.parametrize(
    ("platform_name", "key"),
    [
        ("win32", "windows"),
        ("darwin", "macos"),
        ("linux", "linux"),
        ("freebsd", "linux"),
    ],
)
def test_platform_asset_key(platform_name: str, key: str) -> None:
    assert platform_asset_key(platform_name) == key


@pytest.mark.parametrize(
    ("machine", "key"),
    [("arm64", "arm64"), ("aarch64", "arm64"), ("x86_64", "x64"), ("AMD64", "x64")],
)
def test_macos_arch_key(machine: str, key: str) -> None:
    assert macos_arch_key(machine) == key


def test_linux_package_kind_reads_os_release(tmp_path) -> None:
    os_release = tmp_path / "os-release"
    os_release.write_text('ID=ubuntu\nID_LIKE="debian"\n', encoding="utf-8")

    assert linux_package_kind(str(os_release), which=lambda _name: None) == "deb"

    os_release.write_text("ID=fedora\n", encoding="utf-8")
    assert linux_package_kind(str(os_release), which=lambda _name: None) == "rpm"


def test_linux_package_kind_detects_tools() -> None:
    assert linux_package_kind("/does/not/exist", which=lambda name: name == "apt-get") == "deb"
    assert linux_package_kind("/does/not/exist", which=lambda name: name == "dnf") == "rpm"
    assert linux_package_kind("/does/not/exist", which=lambda _name: None) == "deb"


def test_pick_download_url_prefers_the_linux_package(monkeypatch) -> None:
    assets = [
        asset("CoordsToCsv-1.1.0-linux-amd64.deb", "https://example.com/a.deb"),
        asset("CoordsToCsv-1.1.0-linux-x86_64.rpm", "https://example.com/a.rpm"),
    ]
    monkeypatch.setattr(update_checker, "linux_package_kind", lambda: "rpm")

    assert pick_download_url(assets, "linux") == "https://example.com/a.rpm"


def test_pick_download_url_windows_setup() -> None:
    assets = [
        asset("CoordsToCsv-1.1.0-windows-setup.exe", "https://example.com/setup.exe"),
        asset("CoordsToCsv-1.1.0-windows-portable.zip", "https://example.com/p.zip"),
    ]

    assert pick_download_url(assets, "win32") == "https://example.com/setup.exe"


def test_pick_download_url_macos_architecture(monkeypatch) -> None:
    assets = [
        asset("CoordsToCsv-1.1.0-macos-x64.dmg", "https://example.com/x64.dmg"),
        asset("CoordsToCsv-1.1.0-macos-arm64.dmg", "https://example.com/arm64.dmg"),
    ]
    monkeypatch.setattr(update_checker, "macos_arch_key", lambda: "arm64")

    assert pick_download_url(assets, "darwin") == "https://example.com/arm64.dmg"


def test_pick_download_url_falls_back_to_any_macos_image(monkeypatch) -> None:
    assets = [asset("CoordsToCsv-1.1.0-macos.dmg", "https://example.com/a.dmg")]
    monkeypatch.setattr(update_checker, "macos_arch_key", lambda: "arm64")

    assert pick_download_url(assets, "darwin") == "https://example.com/a.dmg"


def test_pick_download_url_falls_back_to_the_release_page() -> None:
    assert pick_download_url([], "linux", release_url="https://example.com/release") == (
        "https://example.com/release"
    )
    assert pick_download_url([asset("other.zip")], "linux") == RELEASES_PAGE


def test_pick_download_url_ignores_insecure_assets() -> None:
    assets = [asset("CoordsToCsv-1.1.0-linux.deb", "http://example.com/a.deb")]

    assert pick_download_url(assets, "linux") == RELEASES_PAGE


def test_pick_download_url_ignores_malformed_assets() -> None:
    assets = [None, "text", {"name": "CoordsToCsv-linux.deb"}]

    assert pick_download_url(assets, "linux") == RELEASES_PAGE


def release_payload(**overrides) -> dict:
    payload = {
        "tag_name": "v1.1.0",
        "html_url": "https://github.com/example/project/releases/tag/v1.1.0",
        "assets": [
            asset("CoordsToCsv-1.1.0-linux-amd64.deb", "https://example.com/a.deb"),
        ],
    }
    payload.update(overrides)
    return payload


def test_parse_latest_release(monkeypatch) -> None:
    monkeypatch.setattr(update_checker, "linux_package_kind", lambda: "deb")

    info = parse_latest_release(release_payload(), "linux", current_version="1.0.0")

    assert info == UpdateInfo(
        version="1.1.0",
        download_url="https://example.com/a.deb",
        release_url="https://github.com/example/project/releases/tag/v1.1.0",
    )


def test_parse_latest_release_ignores_the_current_version() -> None:
    assert parse_latest_release(release_payload(), "linux", current_version="1.1.0") is None


def test_parse_latest_release_rejects_malformed_payloads() -> None:
    assert parse_latest_release([], "linux") is None
    assert parse_latest_release({"tag_name": 1}, "linux") is None
    assert parse_latest_release({"tag_name": "garbage"}, "linux") is None


def test_parse_latest_release_repairs_the_release_url() -> None:
    info = parse_latest_release(
        release_payload(html_url="http://insecure"),
        "linux",
        current_version="1.0.0",
    )

    assert info is not None
    assert info.release_url == RELEASES_PAGE


def test_fetch_latest_release(monkeypatch) -> None:
    body = json.dumps(release_payload()).encode("utf-8")

    class FakeResponse:
        def read(self, _limit: int) -> bytes:
            return body

        def __enter__(self):
            return self

        def __exit__(self, *_args) -> bool:
            return False

    recorded: dict[str, object] = {}

    def fake_urlopen(request, timeout):
        recorded["url"] = request.full_url
        recorded["timeout"] = timeout
        recorded["user_agent"] = request.get_header("User-agent")
        return FakeResponse()

    monkeypatch.setattr(update_checker.urllib.request, "urlopen", fake_urlopen)

    payload = fetch_latest_release(timeout=3)

    assert payload["tag_name"] == "v1.1.0"
    assert recorded["url"] == LATEST_RELEASE_API
    assert recorded["timeout"] == 3
    assert recorded["user_agent"].startswith("CoordsToCsv/")


def test_fetch_latest_release_rejects_invalid_json(monkeypatch) -> None:
    class FakeResponse:
        def read(self, _limit: int) -> bytes:
            return b"not json"

        def __enter__(self):
            return self

        def __exit__(self, *_args) -> bool:
            return False

    monkeypatch.setattr(
        update_checker.urllib.request,
        "urlopen",
        lambda _request, timeout: FakeResponse(),
    )

    with pytest.raises(ValueError):
        fetch_latest_release()


def test_fetch_latest_release_rejects_non_objects(monkeypatch) -> None:
    class FakeResponse:
        def read(self, _limit: int) -> bytes:
            return b"[]"

        def __enter__(self):
            return self

        def __exit__(self, *_args) -> bool:
            return False

    monkeypatch.setattr(
        update_checker.urllib.request,
        "urlopen",
        lambda _request, timeout: FakeResponse(),
    )

    with pytest.raises(ValueError):
        fetch_latest_release()


def test_check_for_update(monkeypatch) -> None:
    monkeypatch.setattr(
        update_checker,
        "fetch_latest_release",
        lambda timeout: release_payload(),
    )
    monkeypatch.setattr(update_checker, "linux_package_kind", lambda: "deb")

    info = check_for_update("linux")

    assert info is not None
    assert info.version == "1.1.0"
