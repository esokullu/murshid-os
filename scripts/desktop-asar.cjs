// Build the Linux live image's private copy. Never patch an installed browser.
'use strict';
const fs = require('node:fs');
const assert = require('node:assert/strict');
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
  const [, , source, dest, browser] = process.argv;
  const expected = 'c0eb4b011fa39a758d3d7b8d92adaf7040cddb7196eb661178fe84a5c0a9561a';
  if (createHash('sha256').update(fs.readFileSync(source)).digest('hex') !== expected) {
    throw new Error('Unexpected Murshid archive. Review the OS patch for this browser version.');
  }
  if (path.resolve(source) === path.resolve(dest)) throw new Error('Refusing to replace the input');
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'murshid-os-'));
  try {
    asar.extractAll(source, temp);
    // Only reuse the verified Linux package's dependencies. The app and icons
    // come from the same Git snapshot as the bundled WebBrain extension.
    const manifest = path.join(temp, 'package.json');
    const base = JSON.parse(fs.readFileSync(manifest, 'utf8'));
    const { build, devDependencies, scripts, ...app } =
      JSON.parse(fs.readFileSync(path.join(browser, 'package.json'), 'utf8'));
    assert.equal(devDependencies.electron, '45.2.3');
    assert.deepEqual(app, { ...base, version: '0.3.0' }, 'Review the Linux runtime and browser dependencies');
    for (const dir of ['app', 'assets/icons']) {
      const target = path.join(temp, dir);
      fs.rmSync(target, { recursive: true });
      fs.cpSync(path.join(browser, dir), target, { recursive: true });
    }
    fs.writeFileSync(manifest, JSON.stringify(app, null, 2));
    for (const patch of ['murshid-os.patch', 'network-settings.patch']) {
      execFileSync('git', ['apply', path.join(root, 'browser', patch)], { cwd: temp });
    }
    for (const file of ['main', 'commands', 'companion', 'window', 'menu', 'profile-controller', 'ui/ui',
                        'pages/pages', 'pages/preload']) {
      execFileSync(process.execPath, ['--check', path.join(temp, 'app', file + '.js')]);
    }
    await asar.createPackage(temp, dest);
  } finally {
    fs.rmSync(temp, { recursive: true, force: true });
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
