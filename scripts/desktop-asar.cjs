// Build the Linux live image's private copy. Never patch an installed browser.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const { createHash } = require('node:crypto');
const { execFileSync } = require('node:child_process');
const root = path.resolve(__dirname, '..');
const webbrain = process.env.WEBBRAIN_DIR || path.join(root, '../webbrain2');
const asar = require(require.resolve('@electron/asar', {
  paths: [path.resolve(webbrain, 'apps/murshid'), root],
}));

async function main() {
  const [, , source, dest] = process.argv;
  const expected = 'c0eb4b011fa39a758d3d7b8d92adaf7040cddb7196eb661178fe84a5c0a9561a';
  if (createHash('sha256').update(fs.readFileSync(source)).digest('hex') !== expected) {
    throw new Error('Unexpected Murshid archive. Review the OS patch for this browser version.');
  }
  if (path.resolve(source) === path.resolve(dest)) throw new Error('Refusing to replace the input');
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'murshid-os-'));
  try {
    asar.extractAll(source, temp);
    execFileSync('git', ['apply', path.join(root, 'browser/murshid-os.patch')], { cwd: temp });
    for (const file of ['main', 'commands', 'companion', 'window', 'menu', 'profile-controller', 'ui/ui']) {
      execFileSync(process.execPath, ['--check', path.join(temp, 'app', file + '.js')]);
    }
    await asar.createPackage(temp, dest);
  } finally {
    fs.rmSync(temp, { recursive: true, force: true });
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
