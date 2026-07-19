from scripts.frozen_engine import parse_args


def test_frozen_engine_accepts_coordinator_launch_contract():
    args = parse_args([
        "--host", "127.0.0.1",
        "--port", "18900",
        "--log-level", "warning",
    ])

    assert args.host == "127.0.0.1"
    assert args.port == 18900
    assert args.log_level == "warning"


def test_release_bundle_includes_frozen_engine():
    build_script = open("scripts/build_voxagent_dmg.sh", encoding="utf-8").read()
    workflow = open(".github/workflows/release-dmg.yml", encoding="utf-8").read()

    assert "scripts/frozen_engine.py" in build_script
    assert 'voxagent-engine' in build_script
    assert 'Contents/Resources/bin' in build_script
    assert "actions/setup-python" in workflow
    assert "pip install" in workflow
