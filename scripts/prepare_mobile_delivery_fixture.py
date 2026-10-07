#!/usr/bin/env python3
"""Prepare a new owned target-layout fixture from tracked sources; never install."""
import argparse, hashlib, json, pathlib, shutil, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--legacy-dir', required=True, type=pathlib.Path)
    args = parser.parse_args()
    output = pathlib.Path(args.output).resolve()
    build = (ROOT / 'build').resolve()
    if not output.is_relative_to(build) or output == build or output.exists():
        parser.error('Output must be a new directory strictly beneath repository build')
    pin_bytes = (ROOT / 'security/mobile-candidate/safety-verifiers.json').read_bytes()
    if hashlib.sha256(pin_bytes).hexdigest() != '824ff8b85cfda4d7dac2569fff32d67b7cc71010205308e2189f6e7bb8087730':
        raise ValueError('Safety verifier table pin mismatch')
    pins = json.loads(pin_bytes)
    for name, expected in pins.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Source pin mismatch: ' + name)
    tracked = subprocess.check_output(['git', 'ls-files', '-z', 'mobile/voxagent-companion', 'scripts', 'security'], cwd=ROOT).decode().split('\0')
    required = ['scripts/verify_mobile_delivery_install.cjs', 'scripts/test_mobile_delivery_install.cjs']
    if any(name not in tracked for name in required):
        raise ValueError('Commit installation sources before fixture preparation')
    legacy = []
    for entry in json.loads((ROOT / 'security/mobile-dependency-patches.json').read_text())['patches']:
        relative = pathlib.Path(entry['path'])
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Unsafe legacy fixture path')
        data = (args.legacy_dir / relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != entry['after']:
            raise ValueError('Legacy fixture hash mismatch: ' + str(relative))
        legacy.append((relative, data))
    output.mkdir(parents=True)
    for relative, data in legacy:
        target = output / 'security/legacy-defense-fixtures' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    for name in filter(None, tracked):
        source = ROOT / name
        if source.is_symlink():
            raise ValueError('Tracked symlink not permitted: ' + name)
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(subprocess.check_output(['git', 'show', 'HEAD:' + name], cwd=ROOT))
    delivery = ROOT / 'security/mobile-candidate/delivery'
    app = output / 'mobile/voxagent-companion'
    for source, target in [('package.template.json', 'package.json'), ('package-lock.template.json', 'package-lock.json')]:
        shutil.copyfile(delivery / source, app / target)
    patch = ROOT / 'security/mobile-candidate/legacy-oracle-dispatch.patch'
    subprocess.run(['patch', '--batch', '--forward', '-p1', '-i', str(patch)], cwd=output, check=True)
    installer = output / 'scripts/verify_mobile_patch_installer.cjs'
    old = "path.join(repo, 'mobile/voxagent-companion/node_modules', patch.path)"
    new = "path.join(repo, 'security/legacy-defense-fixtures', patch.path)"
    content = installer.read_text()
    if content.count(old) != 1:
        raise ValueError('Legacy fixture installer anchor mismatch')
    installer.write_text(content.replace(old, new))
    helpers = json.loads((ROOT / 'security/mobile-candidate/fixture-verifiers.json').read_text())
    for name, expected in helpers.items():
        if hashlib.sha256((output / 'scripts' / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Prepared helper pin mismatch: ' + name)
    print(json.dumps({'fixture': str(output), 'appRoot': str(app), 'trackedFilesCopied': len(list(filter(None, tracked))), 'installed': False}))

if __name__ == '__main__':
    main()
