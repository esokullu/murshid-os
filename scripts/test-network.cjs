// Exercise the packaged page IPC without starting a host application.
'use strict';
const assert = require('node:assert/strict');
const {EventEmitter} = require('node:events');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '..');
const webbrain = process.env.WEBBRAIN_DIR || path.join(root, '../webbrain2');
const asar = require(require.resolve('@electron/asar', {paths:[path.join(webbrain,'apps/murshid'),root]}));

async function verify(arch) {
  const archive = path.join(root,'.work','desktop-'+arch+'.asar');
  const read = file => asar.extractFile(archive, 'app/'+file).toString();
  const main = read('main.js');
  const ipc = main.slice(main.indexOf('function installPageIpc()'),main.indexOf("app.on('window-all-closed'"));
  const target = 'https://example.invalid/';
  const error = 'murshid://error/?url='+encodeURIComponent(target)+'&description=';
  const frame = {url:error+'ERR_INTERNET_DISCONNECTED'};
  const event = {senderFrame:frame,sender:{mainFrame:frame}};
  const tab = {wc:event.sender,errorFor:target};
  const win = {activeTab:tab,tabs:[tab],sesIsPersistent:()=>true};
  const ctx = {osMode:false,windowForContents:()=>win};
  let handler;
  const ipcMain = {handle(name,fn){if(name==='murshid-page') handler=fn;}};
  const launches = [];
  const spawn = (file,args) => {
    launches.push([file,...args]);
    const child = Object.assign(new EventEmitter(), {unref(){}});
    queueMicrotask(()=>child.emit('spawn'));
    return child;
  };
  vm.runInNewContext(ipc+'\ninstallPageIpc()', {ctx,ipcMain,URL,require:id=>{
    assert.equal(id,'node:child_process');
    return {spawn};
  }});
  const check = action => handler(event,'networkSettings',action);
  assert.equal(await check('available'),false);
  assert.equal(await check('open'),false);
  ctx.osMode = true;
  assert.equal(await check('available'),true);
  assert.equal(await check('arbitrary'),false);
  win.activeTab = null;
  assert.equal(await check('open'),false);
  win.activeTab = tab;
  event.senderFrame = {...frame};
  assert.equal(await check('open'),false);
  event.senderFrame = frame;
  tab.errorFor = null;
  assert.equal(await check('open'),false);
  tab.errorFor = target;
  for (const url of [error+'ERR_CERT_DATE_INVALID',error+'ERR_INTERNET_DISCONNECTED&mode=https',
                     error.replace('://error','://settings')+'ERR_INTERNET_DISCONNECTED',target]) {
    frame.url=url;
    assert.ok(!await check('open'));
  }
  assert.equal(launches.length,0);
  frame.url=error+'ERR_NAME_NOT_RESOLVED';
  assert.equal(await check('open'),true);
  assert.deepEqual(launches,[['/usr/bin/foot','-T','Network','/usr/bin/nmtui']]);
  for (const file of asar.listPackage(archive).filter(f=>/^[/]app[/]locales[/].*\.js$/.test(f))) {
    const mod = {exports:{}};
    vm.runInNewContext(read(file.slice(5)),{module:mod});
    assert.ok(mod.exports['page.error.networkSettings'],file);
  }
  console.log('PASS',arch,'OS-only network settings, tab, frame, error type and locale checks');
}
(async()=>{for(const arch of ['arm64','amd64']) await verify(arch);})()
  .catch(e=>{console.error(e); process.exitCode=1;});
