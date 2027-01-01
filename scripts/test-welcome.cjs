// Run the shipped page with deterministic model and account fixtures, offline.
const {chromium} = require(require.resolve('playwright', {paths: [process.env.WEBBRAIN_DIR || __dirname + '/../../webbrain2', __dirname]}));
const assert = require('node:assert/strict');
const root = __dirname + '/../overlay/usr/share/murshid-os';
const messages = require(root + '/messages.json');
const locales = {en:'en_US',tr:'tr_TR'};
for (const id of ('ar_SA az_AZ bg_BG bn_BD de_DE el_GR es_ES fa_IR fil_PH fr_FR he_IL hi_IN id_ID it_IT ' +
                  'ja_JP ka_GE ko_KR ku_TR ms_MY nl_NL pl_PL pt_BR ro_RO ru_RU th_TH uk_UA vi_VN zh_CN zh_TW eo').split(' ')) {
  locales[id] = id;
}
assert.deepEqual([...new Set(Object.values(locales).map(id =>
  id === 'zh_TW' ? 'zh-Hant' : id.split('_')[0]).filter(code => code !== 'eo'))].sort(),
  Object.keys(messages).sort());
const origin = 'http://127.0.0.1:12345';
async function test(browser) {
  const page = await browser.newPage({viewport:{width:1152,height:710}});
  page.setDefaultTimeout(8000);
  const errors = [], actions = [];
  const state = {live:true,install:true,language:'en',keyboard:'us',remembered:'',selected:'',
    local:{name:'Example',fits:true,space:true,installed:false,phase:'idle',backend:'CPU',size:12345},
    models:['compass','other']};
  page.on('pageerror', e => errors.push(e.message));
  await page.route('**/*', async route => {
    const req = route.request(), url = new URL(req.url());
    if (url.origin !== origin) {
      errors.push(url.origin);
      return route.abort();
    }
    if (url.pathname === '/api') {
      assert.equal(req.headers()['x-murshid'],'test');
      const data = req.postDataJSON();
      if (data.action === 'state') return route.fulfill({json:state});
      actions.push(data);
      if (data.action === 'download') state.local.phase = 'downloading';
      if (data.action === 'cancel') state.local.phase = 'idle';
      if (data.action === 'language' || data.action === 'keyboard') state[data.action] = data.value;
      if (data.action === 'hermes') return route.fulfill({json:{launch:origin+'/launched'}});
      return route.fulfill({json:{}});
    }
    if (url.pathname === '/layouts') return route.fulfill({json:{us:'US',cn:'Chinese',tr:'Türkçe Q'}});
    if (url.pathname === '/languages') return route.fulfill({json:locales});
    if (url.pathname === '/launched') return route.fulfill({body:'Launched'});
    if (url.pathname === '/fez.png') return route.fulfill({status:204});
    return route.fulfill({path: root + (['/','/hermes'].includes(url.pathname) ? '/welcome.html' : url.pathname)});
  });
  const click = id => page.click('[data-action="'+id+'"]');
  await page.goto(origin+'/#test');
  await page.waitForSelector('[data-action=skip]');
  assert.equal(page.url(),origin+'/');
  assert.deepEqual(await page.locator('#language option').evaluateAll(
    opts => opts.slice(0,2).map(o => o.value)), ['en','zh_CN']);
  assert.deepEqual(actions,[]);
  await click('shortcuts');
  await page.waitForFunction(() => !document.querySelector('#shortcuts').disabled);
  assert.deepEqual(actions.pop(),{action:'shortcuts'});
  await page.selectOption('#language','tr');
  await page.getByText('Murshid OS’a hoş geldin').waitFor();
  await page.selectOption('#keyboard','tr');
  await click('details');
  await click('download');
  await click('cancel');
  await click('home');
  for (const action of ['compass','add','install','skip','open']) await click(action);
  const computer = page.locator('[data-action=computer]');
  const other = page.getByRole('radio',{name:'other'});
  await page.locator('#shortcuts').waitFor({state:'hidden'});
  assert.ok(await computer.isDisabled());
  await page.locator('#model-list label').first().click({position:{x:110,y:22}});
  assert.ok(await computer.isEnabled());
  await page.keyboard.press('ArrowDown');
  assert.ok(await other.isChecked());
  state.local.progress = {done:1,total:2};
  await page.evaluate(() => refresh());
  assert.ok(await other.evaluate(r => r.checked && r === document.activeElement));
  state.models = ['compass'];
  await page.evaluate(() => refresh());
  assert.ok(await computer.isDisabled());
  assert.equal(await page.locator('#notice').textContent(),messages.tr.unavailable);
  state.models = ['compass','other'];
  await page.evaluate(() => refresh());
  assert.ok(await other.isChecked());
  await page.check('input[type=checkbox]');
  await click('computer');
  await page.waitForURL('**/launched');
  assert.deepEqual(actions.map(a => a.action),['language','keyboard','download','cancel','compass','add','install','hermes']);
  assert.deepEqual(actions.at(-1),{action:'hermes',mode:'computer',model:'other',remember:true});
  state.remembered = 'computer';
  state.selected = 'other';
  state.models = [];
  await page.goto(origin+'/hermes#test');
  await page.waitForSelector('[data-action=personal]');
  assert.ok(await page.locator('#models').isHidden());
  assert.equal(actions.length,8);
  await click('personal');
  await page.waitForURL('**/launched');
  assert.equal(actions.at(-1).mode,'personal');
  state.models = ['other'];
  await page.goto(origin+'/hermes#test');
  await page.waitForURL('**/launched');
  assert.deepEqual(actions.at(-1),{action:'hermes',mode:'computer',model:'other',remember:true});
  state.install = false;
  state.live = false;
  state.local.fits = false;
  await page.goto(origin+'/#test');
  await page.waitForSelector('[data-action=forget]');
  assert.equal(await page.isVisible('#install'),false);
  await click('forget');
  assert.equal(actions.at(-1).action,'forget');
  await click('details');
  await page.getByText('Bu model için yeterli boş alan veya bellek yok.').waitFor();
  assert.equal(await page.isVisible('[data-action=download]'),false);
  await click('home');
  state.remembered = '';
  for (const [id,locale] of Object.entries(locales)) {
    const code = id==='zh_TW' ? 'zh-Hant' : locale.split('_')[0];
    const t = messages[code] || messages.en;
    assert.deepEqual(Object.keys(t).sort(), Object.keys(messages.en).sort());
    assert.ok(Object.values(t).every(v=>v.trim().length));
    await page.selectOption('#language',id);
    await page.locator('#title').getByText(t.welcome,{exact:true}).waitFor();
    assert.equal(await page.locator('html').getAttribute('dir'),['ar','fa','he'].includes(code)?'rtl':'ltr');
    assert.equal(await page.locator('[data-action=add] strong').textContent(),t.add);
    assert.equal(await page.locator('#shortcuts [data-t]').textContent(),t.shortcuts);
    await click('open');
    await page.locator('#title').getByText(t.choose,{exact:true}).waitFor();
    assert.equal(await page.locator('[data-action=personal] strong').textContent(),t.own);
    await click('home');
  }
  state.language = 'ar_SA';
  state.models = Array.from({length:12},(_,i) => 'provider/' + 'long-model-name-'.repeat(4) + i);
  state.selected = state.models.at(-1);
  await page.setViewportSize({width:390,height:700});
  await page.goto(origin+'/hermes#test');
  await page.waitForSelector('#models input:checked');
  assert.ok(await page.locator('#model-list').evaluate(list => {
    const group = list.getBoundingClientRect();
    const item = list.querySelector(':checked').getBoundingClientRect();
    return list.scrollHeight > list.clientHeight && list.scrollWidth === list.clientWidth &&
      item.top >= group.top && item.bottom <= group.bottom &&
      document.documentElement.scrollWidth === innerWidth;
  }));
  console.log('PASS Model picker click, keyboard, focus, availability and long RTL list');
  console.log('PASS', Object.keys(messages).length, 'translated interfaces, direction and fallback');
  assert.deepEqual(errors,[]);
  console.log('PASS Welcome EN/TR, keyboard, download/cancel, subscriptions, install intent, both Hermes choices');
}
(async () => {
  const browser = await chromium.launch();
  try { await test(browser); } finally { await browser.close(); }
})().catch(e=>{ console.error(e);process.exitCode=1; });
