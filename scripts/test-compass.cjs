// Load the packaged panel with a fake event stream and no external requests.
'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const assets = path.resolve(process.argv[2]);
const { chromium } = require(require.resolve('playwright', {
  paths: [path.resolve(process.env.WEBBRAIN_DIR || path.join(root, '../webbrain2')), root],
}));

async function check(browser) {
  const page = await browser.newPage({ viewport: { width: 440, height: 760 } });
  page.setDefaultTimeout(4000);
  const errors = [], requests = [];
  page.on('pageerror', error => { errors.push(error.message); console.error(error.message); });
  const state = {
    language: 'en', welcomed: true, version: '0.8.0-murshid-os', running: true, network: false,
    api_key: 'fixture', base_url: 'http://127.0.0.1:8327', accounts: [], models: [], providers: [],
    local: { model_name: 'Bonsai', plan: { fits: true }, system: {} }, speech: {}, decision: {}, voice: {}, update: {},
    developer_ide: { available: true, phase: 'off', version: '0.26.1' },
    compass: { status: 'ok', tier: 'free', weekly_limit_usd: 0.5, fetched_at: new Date().toISOString() },
    compass_subscribe_url: 'https://example.org/subscribe', compass_account_url: 'https://example.org/account',
    compass_can_connect: true, compass_connecting: false, serve_compass: false,
  };
  await page.addInitScript(() => {
    window.EventSource = class extends EventTarget {
      constructor() { super(); window.events = this; }
    };
  });
  const origin = 'http://127.0.0.1:8327';
  await page.route('**/*', route => {
    const req = route.request();
    const url = new URL(req.url());
    if (url.origin !== origin) { errors.push('Unexpected external request'); return route.abort(); }
    if (url.pathname === '/companion/api/state') return route.fulfill({ json: state });
    if (url.pathname.startsWith('/companion/api/')) {
      requests.push([req.method(), url.pathname.slice('/companion/api'.length), req.postData(), req.headers()['x-companion-key']]);
      return route.fulfill({ json: { ok: true } });
    }
    const file = url.pathname === '/companion/' ? 'index.html' : url.pathname.slice('/companion/static/'.length);
    return route.fulfill({ path: path.join(assets, file) });
  });
  const update = changes => page.evaluate(s => window.events.dispatchEvent(
    new MessageEvent('state', { data: JSON.stringify(s) })), Object.assign(state, changes));
  const click = selector => page.locator(selector).click();
  const action = name => '[data-act="' + name + '"]';
  const submit = async (name, url, body = null) => {
    const response = page.waitForResponse(origin + '/companion/api' + url);
    await click(name);
    await response;
    assert.deepEqual(requests.shift(), [body ? 'PATCH' : 'POST', url, body, 'fixture']);
  };
  const screenshot = async name => {
    if (process.env.PANEL_SCREENSHOTS) {
      await page.evaluate(() => document.fonts.ready);
      await page.screenshot({ path: path.join(process.env.PANEL_SCREENSHOTS, name + '.png'), animations: 'disabled' });
    }
  };
  const connect = action('compass-connect'), cancel = action('compass-cancel');
  const share = '[data-change="serve-compass"]';
  const light = '[data-change="serve-compass-light"]';
  await page.goto(origin + '/companion/#k=fixture');
  await click('#row-compass');
  assert.match(await page.innerText('.compass-link'), /Attach here moves your plan/);
  await screenshot('sign-in');
  assert.equal(await page.locator(light).count(), 0);
  await update({ compass_light_available: true, serve_compass_light: true, models: ['compass'] });
  assert(await page.isChecked(light));
  assert.match(await page.innerText('.compass-link'), /same free weekly allowance/);
  assert.equal(await page.locator('.connected-plan').count(), 0);
  await submit(light, '/settings', JSON.stringify({ serve_compass_light: false }));
  await update({ network: true, serve_compass_light: false, models: [] });
  assert(await page.isDisabled(light));
  await update({ network: false, compass_light_available: false });
  await submit(connect, '/compass/connect');
  await update({ compass_connecting: true });
  await submit(cancel, '/compass/cancel');
  await update({ compass_connecting: false, compass_can_connect: false });
  assert.equal(await page.locator(connect).count(), 0);
  assert.equal(await page.locator(action('open-url')).count(), 0);
  await update({ compass_can_connect: true, compass: { status: 'error' } });
  assert.equal(await page.locator('[data-url*="subscribe"]').count(), 0);
  await page.keyboard.press('Escape');
  await update({ language: 'tr', compass: { status: 'ok', tier: 'free', weekly_limit_usd: 0.5, fetched_at: new Date().toISOString() } });
  await click('#btn-add');
  await click('.providers ' + action('compass-open'));
  assert.equal(await page.innerText(connect), 'E-postayla giriş yap');
  await screenshot('giris');
  await page.keyboard.press('Escape');
  await click('#btn-settings');
  assert(await page.isDisabled(share));
  await update({ compass_light_available: true });
  assert(!await page.isChecked(light));
  assert.match(await page.innerText('.opts:has([data-change="serve-compass-light"])'), /ücretsiz haftalık kotayı/);
  await submit(light, '/settings', JSON.stringify({ serve_compass_light: true }));
  await update({ compass_light_available: false });
  await click('.compass-shortcut');
  await submit(connect, '/compass/connect');
  await update({ compass_connecting: true });
  await screenshot('kontrol');
  // Fresh OS profiles consume the local-sharing default at browser handoff.
  await update({ compass_connecting: false, serve_compass: true, compass: { status: 'ok', tier: 'plus' } });
  assert.equal(await page.innerText('.connected-plan'), 'Plan bağlandı');
  assert.equal(await page.locator(cancel).count(), 0);
  assert.equal(await page.locator(connect).count(), 0);
  assert(await page.isChecked(share));
  await screenshot('plus');
  await submit(share, '/settings', JSON.stringify({ serve_compass: false }));
  await update({ serve_compass: false, network: true });
  assert(!await page.isChecked(share));
  assert(await page.isDisabled(share));
  await update({ network: false, compass: { status: 'ok', tier: 'paid' } });
  await submit(share, '/settings', JSON.stringify({ serve_compass: true }));
  await update({ serve_compass: true });
  assert.match(await page.innerText('.compass-link'), /Yerel modeller bekleniyor/);
  await update({ models: ['compass', 'compass-max'] });
  assert.match(await page.innerText('.compass-link'), /Yerel listede compass ve compass-max hazır/);
  assert(await page.isChecked(share));
  await submit(share, '/settings', JSON.stringify({ serve_compass: false }));
  assert.deepEqual(requests, []);
  assert.deepEqual(errors, []);
  console.log('PASS Compass panel EN/TR, add/settings, session, polling, free/plus/paid, sharing default and opt-out');
}
(async () => {
  const browser = await chromium.launch();
  try { await check(browser); } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
