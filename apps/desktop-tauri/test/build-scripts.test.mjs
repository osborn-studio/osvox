import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, mkdtempSync, mkdirSync, writeFileSync, chmodSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';

const pkg = JSON.parse(readFileSync(new URL('../package.json', import.meta.url), 'utf8'));
test('npm dev and build use the cross-platform local Tauri executable', () => {
  for (const name of ['dev', 'build']) {
    assert.doesNotMatch(pkg.scripts[name], /\$HOME|\$PATH|(?:^|\s)PATH=/, 'POSIX environment assignments cannot run in Windows cmd');
  }
});

test('npm passes dev/build and extra arguments to its local CLI', (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'vox-tauri-scripts-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  mkdirSync(join(dir, 'node_modules', '.bin'), { recursive: true });
  writeFileSync(join(dir, 'package.json'), JSON.stringify({ scripts: pkg.scripts }));
  const cli = join(dir, 'node_modules', '.bin', 'tauri');
  writeFileSync(cli, '#!/usr/bin/env node\nconsole.log(JSON.stringify(process.argv.slice(2)));\n');
  chmodSync(cli, 0o700);
  writeFileSync(join(dir, 'fake-cli.cjs'), 'console.log(JSON.stringify(process.argv.slice(2)));\n');
  writeFileSync(cli + '.cmd', `@"${process.execPath}" "%~dp0\\..\\..\\fake-cli.cjs" %*\r\n`);
  for (const command of ['dev', 'build']) {
    const result = spawnSync(process.platform === 'win32' ? 'npm.cmd' : 'npm', ['run', '--silent', command, '--', '--help'], {
      cwd: dir, encoding: 'utf8', shell: process.platform === 'win32',
    });
    assert.equal(result.status, 0, result.stderr);
    assert.deepEqual(JSON.parse(result.stdout.trim()), [command, '--help']);
  }
});
