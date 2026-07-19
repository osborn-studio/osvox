import json
import plistlib
import tomllib
from pathlib import Path

from engine import __version__


ROOT = Path(__file__).resolve().parents[1]


def test_release_version_is_3_5_0_across_engine_package_and_app_bundle():
    with (ROOT / "pyproject.toml").open("rb") as handle:
        package_version = tomllib.load(handle)["project"]["version"]
    with (ROOT / "macos/VoxLog/Resources/Info.plist").open("rb") as handle:
        app_info = plistlib.load(handle)
    with (ROOT / "apps/desktop-tauri/package.json").open(encoding="utf-8") as handle:
        desktop_package = json.load(handle)
    with (ROOT / "apps/desktop-tauri/src-tauri/Cargo.toml").open("rb") as handle:
        desktop_cargo = tomllib.load(handle)
    with (ROOT / "apps/desktop-tauri/src-tauri/tauri.conf.json").open(
        encoding="utf-8"
    ) as handle:
        desktop_config = json.load(handle)

    assert package_version == "3.5.0"
    assert __version__ == package_version
    assert app_info["CFBundleShortVersionString"] == package_version
    assert app_info["CFBundleVersion"] == package_version
    assert desktop_package["version"] == package_version
    assert desktop_cargo["package"]["version"] == package_version
    assert desktop_config["version"] == package_version
