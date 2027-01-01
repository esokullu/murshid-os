'use strict';
const $ = id => document.getElementById(id);
let messages, languages;
const languageOf = locale => /^zh_(TW|HK|MO)$/.test(locale)
  ? 'zh-Hant' : (languages[locale] || 'en').split(/[_@]/)[0];
const translation = locale => {
  const lang = languageOf(locale);
  return messages[lang] || messages.en;
};
function populateLanguages() {
  const options = Object.entries(languages).map(([id,locale]) => {
    const [base, modifier] = locale.split('@');
    const code = languageOf(id);
    let label = base;
    try {
      const tag = base.replace('_','-');
      label = new Intl.DisplayNames([tag], {type:'language', languageDisplay:'standard'}).of(tag);
    } catch { /* POSIX locale or a language unknown to this Chromium version. */ }
    if (modifier) label += ' · ' + modifier;
    if (!messages[code]) label += ' · English UI';
    const priority = id === 'en' ? 0 : id === 'zh_CN' ? 1 : messages[code] ? 2 : 3;
    return {id,label,priority};
  });
  options.sort((a,b) => a.priority-b.priority || a.label.localeCompare(b.label));
  for (const {id,label} of options) $('language').add(new Option(label,id));
}
const key = location.hash.slice(1) || sessionStorage.getItem('session');
history.replaceState(null, '', location.pathname);
sessionStorage.setItem('session', key);
let view = location.pathname === '/hermes' ? 'hermes' : 'welcome';
let s = {}, t = {}, busy = false, selected = '', remember = false, auto = view === 'hermes';
let message = '', last = '';
async function api(action, data = {}) {
  const r = await fetch('/api', {method:'POST',headers:{'X-Murshid':key,'Content-Type':'application/json'},
    body:JSON.stringify({action,...data})});
  if (r.status === 403) throw Error('expired');
  if (!r.ok) throw Error(action);
  return r.json();
}
function row(action, icon, title, info = '') {
  const b = document.createElement('button');
  b.className = 'row';
  b.dataset.action = action;
  b.innerHTML = '<i aria-hidden="true"></i><span><strong></strong><small></small></span><b aria-hidden="true">›</b>';
  b.querySelector('i').textContent = icon;
  b.querySelector('strong').textContent = title;
  b.querySelector('small').textContent = info;
  $('choices').append(b);
}
function link(action, label) {
  const b = document.createElement('button');
  b.dataset.action = action;
  b.textContent = label;
  $('links').append(b);
}
const modelLabels = new Map([['compass','WebBrain Compass Light'],['compass-max','WebBrain Compass Max']]);
function modelName(id) {
  return modelLabels.get(id) || id;
}
function showModels() {
  const group = $('models'), list = $('model-list');
  group.hidden = view !== 'hermes' || !s.models.length;
  if (group.hidden) return;
  group.disabled = busy;
  group.querySelector('legend').textContent = t.pick;
  if (!selected) selected = s.selected || (s.models.length === 1 ? s.models[0] : '');
  // Keep the same inputs and keyboard focus during background progress updates.
  const models = JSON.stringify(s.models);
  const changed = list.dataset.models !== models;
  if (changed) {
    list.dataset.models = models;
    list.replaceChildren();
    for (const id of s.models) {
      const label = document.createElement('label');
      const radio = document.createElement('input');
      radio.type = 'radio';
      radio.name = 'model';
      radio.value = id;
      const name = document.createElement('bdi');
      name.textContent = modelName(id);
      label.append(radio,name);
      list.append(label);
    }
  }
  for (const radio of list.querySelectorAll('input')) radio.checked = radio.value === selected;
  if (changed) {
    const choice = list.querySelector(':checked')?.parentElement;
    list.scrollTop = choice ? choice.offsetTop - list.clientHeight / 2 + choice.offsetHeight / 2 : 0;
  }
}
$('model-list').onchange = e => {
  selected = e.target.value;
  auto = false;
  message = '';
  render();
};
function render() {
  t = translation(s.language);
  const code = languageOf(s.language);
  document.documentElement.lang = messages[code] ? code : 'en';
  document.documentElement.dir = ['ar','he','fa','ur'].includes(document.documentElement.lang) ? 'rtl' : 'ltr';
  document.title = (view === 'hermes' ? 'Hermes' : t.welcome) + ' · Murshid OS';
  document.querySelectorAll('[data-t]').forEach(el => el.textContent = t[el.dataset.t]);
  $('language').value = s.language;
  $('keyboard').value = s.keyboard;
  $('live').textContent = s.live ? t.live : '';
  $('shortcuts').hidden = view !== 'welcome' && view !== 'ready';
  $('install').hidden = !s.install || view !== 'welcome';
  $('install').textContent = t.install;
  $('home').hidden = view === 'welcome';
  $('home').textContent = t.home;
  $('choices').replaceChildren();
  $('links').replaceChildren();
  showModels();
  const local = s.local;
  let status = local ? '' : t.wait;
  if (local?.phase === 'downloading') {
    const p = local.progress;
    status = t.download + (p?.total ? ' · ' + Math.floor(100*p.done/p.total) + '%' : '…');
    link('cancel', t.cancel);
  } else if (['installing','starting'].includes(local?.phase)) status = t.loading;
  else if (local?.phase === 'error') status = t.error;
  else if (local?.phase === 'running') status = t.running + ' · ' + local.name;
  $('intro').textContent = '';
  if (view === 'welcome') {
    $('title').textContent = t.welcome;
    $('intro').textContent = t.intro;
    row('details','↓',t.local,local?.name && (local.installed || (local.fits && local.space)) ? local.name : t.offline);
    row('add','↗',t.add,t.addInfo);
    row('compass','☁',t.compass,t.plans);
    link('skip',t.skip);
    link('open',t.hermes);
    if (s.remembered) link('forget',t.forget);
  } else if (view === 'details') {
    $('title').textContent = local?.name || t.local;
    if (local) {
      $('intro').textContent = [local.backend, !local.installed && (local.size/1e9).toFixed(2)+' GB', s.live && t.warning].filter(Boolean).join(' · ');
      if (['idle','error'].includes(local.phase)) {
        if (local.installed || (local.fits && local.space)) row('download','↓',local.installed ? t.start : t.later,t.offline);
        else status = t.space;
      }
      link('local',t.settings);
    }
    link('skip',t.skip);
    link('open',t.hermes);
  } else if (view === 'hermes') {
    $('title').textContent = t.choose;
    const available = s.models.includes(selected);
    if (s.models.length && selected && !available) status = t.unavailable;
    row(s.models.length ? 'computer' : 'home','✦',t.computer,
        !s.models.length ? t.setup : available ? modelName(selected) : t.pick);
    row('personal','↗',t.own,t.personal);
    const label = document.createElement('label');
    const check = document.createElement('input');
    check.type = 'checkbox';
    check.checked = remember;
    check.onchange = () => { remember = check.checked; };
    label.append(check,t.remember);
    $('choices').append(label);
    if (s.remembered) link('forget',t.forget);
  } else {
    $('title').textContent = t.ready;
    $('intro').textContent = t.browse;
    row('open','✦',t.hermes);
  }
  $('notice').textContent = message || status;
  document.querySelectorAll('button,select').forEach(b => b.disabled = busy);
  const computer = $('choices').querySelector('[data-action=computer]');
  if (computer && !s.models.includes(selected)) computer.disabled = true;
}
async function refresh(force=false) {
  const state = await api('state');
  if (busy) return;
  const signature = JSON.stringify(state);
  if (force || signature !== last) {
    last = signature;
    s = state;
    render();
  }
  if (auto && s.remembered && (s.remembered === 'personal' || s.models.includes(s.selected))) {
    auto = false;
    remember = true;
    selected = s.selected;
    await act(s.remembered);
  }
}
async function act(action, value) {
  if (busy) return;
  auto = false;
  message = '';
  if (action === 'home' || action === 'open' || action === 'skip' || action === 'details') {
    view = {home:'welcome',open:'hermes',skip:'ready',details:'details'}[action];
    if (action === 'open') { auto = true; await refresh(true); return; }
    render();
    return;
  }
  busy = true;
  message = action === 'install' ? t.installInfo : t.busy;
  render();
  try {
    if (action === 'personal' || action === 'computer') {
      if (action === 'computer' && !s.models.includes(selected)) throw Error('model');
      const result = await api('hermes',{mode:action,model:selected,remember});
      location.replace(result.launch);
      return;
    }
    await api(action,{value});
    message = action === 'language' ? translation(value).changed : '';
    if (action === 'download') selected = '';
    if (action === 'forget') { remember = false; selected = ''; }
  } catch(e) {
    message = e.message === 'expired' ? t.reload : e.message === 'model' ? t.pick : t.failed;
  }
  busy = false;
  render();
  await refresh(true).catch(() => $('notice').textContent = t.reload);
}
document.addEventListener('click',e => {
  const action = e.target.closest('button')?.dataset.action;
  if (action) act(action);
});
for (const id of ['language','keyboard']) $(id).onchange = e => act(id,e.target.value);
async function poll() {
  try { if (!busy) await refresh(); }
  catch { $('notice').textContent = t.reload; }
  setTimeout(poll,2500);
}
Promise.all(['/layouts','/languages','/messages.json'].map(url => fetch(url).then(r => r.json())))
.then(([layouts,locales,catalog]) => {
  languages = locales;
  messages = catalog;
  t = messages.en;
  populateLanguages();
  for (const [id,name] of Object.entries(layouts)) $('keyboard').add(new Option(name,id));
  poll();
}).catch(() => $('notice').textContent = 'Could not load languages. Reload this tab.');
