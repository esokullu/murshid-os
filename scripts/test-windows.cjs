// Run after scripts/refresh-image. Exercise the pinned Murshid window code
// with a test double for Electron, without launching a browser on the host.
'use strict'
const assert = require("node:assert/strict")
const vm = require("node:vm")
const {EventEmitter} = require("node:events")
const p = require("node:path")
const root = p.resolve(__dirname, '..')
const webbrain = process.env.WEBBRAIN_DIR || p.join(root, '../webbrain2')
const asar = require(require.resolve('@electron/asar', {
  paths: [p.resolve(webbrain, 'apps/murshid'), root],
}))
function run(archive,platform,argv,profile="default") {
  const read = file=>asar.extractFile(p.join(root,".work",archive+".asar"), "app/"+file+".js").toString()
  const process={platform,argv}
  const display={id:1,workArea:{x:0,y:36,width:1280,height:764}}
  const dummy=class{}
  class Window extends EventEmitter {
    constructor(opts){
      super()
      this.opts=opts
      this.visible=opts.show
      this.max=false
      this.webContents=Object.assign(new EventEmitter(),{
        loadFile:(file,{query})=>this.query=query,
        setWindowOpenHandler(){},
        send:(event,state)=>this.out=state
      })
    }
    maximize(){this.max=true}
    isMaximized(){return this.max}
    isDestroyed(){return false}
    isFullScreen(){return false}
    isMinimized(){return false}
    getBounds(){return display.workArea}
    show(){this.visible=true}
  }
  const electron = {BrowserWindow:Window,nativeTheme:new EventEmitter(),screen:{getPrimaryDisplay:()=>display,getAllDisplays:()=>[display]}}
  const geometry = {module:{exports:{}}}
  vm.runInNewContext(read("window-bounds"),geometry)
  const mocked = (id)=>({
    "node:path":p, electron,
    "./window-bounds":geometry.module.exports,
    "./blood/view":{canView:()=>true},
    "./omnibox-popup":{OmniboxPopup:dummy},
    "./peek":{PeekOverlay:dummy},
    "./agent-toast":{AgentToast:dummy}
  })[id] || {}
  const env={process,require:mocked,module:{exports:{}},__dirname:"/opt/Murshid/resources/app.asar/app",setTimeout,clearTimeout}
  vm.runInNewContext(read("window"),env)
  const s=read("main")
  const body=s.slice(s.indexOf("const ctx = {"),s.indexOf("async function start()"))
  assert(body.includes("createWindow("))
  const ctx=vm.runInNewContext(body+"\nctx",{process,profiles:{id:profile},MurshidWindow:env.module.exports.MurshidWindow,reopenProfile:false})
  Object.assign(ctx, {createIncognitoSession:()=>({}),settings:{get:()=>null,set(){}}, newTabUrls:()=>[],webBrainInfo:()=>({}),scheduleSessionSave(){},companion:{uiState:()=>({found:true,quota:{remaining:64}})}})
  function create(opts={}){
    const w=ctx.createWindow({empty:true,...opts})
    const win=w.win
    const immediate=win.visible
    // A hidden Wayland window can finish loading without ever painting.
    // A late paint must not re-show an OS window the user has minimized.
    if (ctx.osMode) {
      assert(immediate, 'Murshid OS windows must be visible before ready-to-show')
      win.visible=false
      win.emit("ready-to-show")
      assert(!win.visible, 'A late paint must not raise a minimized OS window')
      win.visible=true
    }
    win.emit("ready-to-show")
    w.uiReady=true
    w.pushState()
    let blocked=false
    win.emit("close",{preventDefault(){blocked=true}})
    let newTabs=0
    w.addTab=()=>newTabs++
    w.destroyPanel=()=>{}
    w.scheduleState=()=>{}
    w.tabs=[{id:1,wc:{isDestroyed:()=>true}}]
    w.activeTab=w.tabs[0]
    w.forgetTab(w.activeTab)
    return JSON.parse(JSON.stringify({opts:win.opts,query:win.query,max:win.max,immediate,visible:win.visible,blocked,newTabs,quota:win.out.companion?.quota?.remaining}))
  }
  return [create(),create(),create({appMode:true}),create({incognito:true})]
}
function checkDeviceRetry(archive) {
  const source=asar.extractFile(p.join(root,'.work',archive+'.asar'), 'app/companion.js').toString()
  const mod={exports:{}}
  vm.runInNewContext(source, {module:mod,require:()=>({})})
  for (const osMode of [false,true]) {
    const companion=new mod.exports.Companion({osMode,refreshAllWindows(){}})
    let attempts=0
    companion.pushCompassGuid=async()=>{attempts++}
    companion.fetchCompass=async()=>{}
    companion.setDeviceGuid('device')
    // An early report can arrive before Companion's port opens.
    companion.setDeviceGuid('device')
    assert.equal(attempts,osMode?2:1)
    companion.guidReported='device'
    companion.setDeviceGuid('device')
    assert.equal(attempts,osMode?2:1)
  }
}
const args = process.argv.slice(2)
for(const arch of args.length ? args : ['arm64','amd64']){
  assert(['arm64','amd64'].includes(arch))
  const patched="desktop-"+arch
  checkDeviceRetry(patched)
  for(const os of ['linux','darwin','win32']){
    const baseline=run('stock-'+arch,os,[])
    assert.deepEqual(run(patched,os,[]),baseline)
    if(os!=='linux')assert.deepEqual(run(patched,os,['--murshid-os']),baseline)
    assert.equal(baseline[0].quota,64)
    console.log(arch,os,"normal and secondary windows match original archive")
  }
  const [main,...others]=run(patched,'linux',['--murshid-os'])
  assert(main.max && main.immediate && main.visible && main.blocked && main.newTabs===1)
  assert.equal(main.opts.frame,false)
  assert.equal(main.opts.titleBarOverlay,false)
  assert.equal(main.query.desktop,'1')
  assert.equal(main.quota,undefined)
  for(const w of [...others,...run(patched,'linux',['--murshid-os'],'nondefault')]){
    assert(!w.max && w.visible && !w.blocked && w.newTabs===0)
    assert.equal(w.quota,undefined)
    assert(w.opts.titleBarOverlay)
  }
  console.log(arch,'Linux desktop controls, replacement tab, quotas and secondary windows OK')
}
