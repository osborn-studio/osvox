// Exercise Metro's actual parser call, including the formerly looping ICNS case.
const assert = require('node:assert/strict');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
if (process.argv.includes('--child')) {
  const { getAssetSize } = require(path.resolve(__dirname,
    '../mobile/voxagent-companion/node_modules/metro/src/Assets.js'));
  const png = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jhAAAAABJRU5ErkJggg==', 'base64');
  assert.deepEqual(getAssetSize('png', png, 'synthetic.png'), { width: 1, height: 1 });
  const malformed = Buffer.alloc(16);
  malformed.write('icns');
  malformed.writeUInt32BE(16, 4);
  malformed.write('icp4', 8); // zero-length entry used to loop forever
  assert.throws(() => getAssetSize('png', malformed, 'synthetic.png'));
} else {
  const result = spawnSync(process.execPath, [__filename, '--child'], { timeout: 5000, encoding: 'utf8' });
  assert.equal(result.error, undefined, 'Metro asset parser hung or failed to start');
  assert.equal(result.status, 0, result.stderr);
  console.log('Metro PNG compatibility and malformed ICNS rejection passed');
}
