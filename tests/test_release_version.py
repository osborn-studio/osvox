import plistlib
import tomllib
from pathlib import Path

from engine import __version__


ROOT = Path(__file__).resolve().parents[1]


def test_release_version_is_3_3_1_across_engine_package_and_app_bundle():
    with (ROOT / "pyproject.toml").open("rb") as handle:
        package_version = tomllib.load(handle)["project"]["version"]
    with (ROOT / "macos/VoxLog/Resources/Info.plist").open("rb") as handle:
        app_info = plistlib.load(handle)

    assert package_version == "3.3.1"
    assert __version__ == package_version
    assert app_info["CFBundleShortVersionString"] == package_version
    assert app_info["CFBundleVersion"] == package_version
