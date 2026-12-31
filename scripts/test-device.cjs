// Exercise the patched provider manager offline, before it goes into either ISO.
'use strict'
const assert = require('node:assert/strict')
const {webcrypto} = require('node:crypto')
const fs = require('node:fs')
const vm = require('node:vm')

const source = fs.readFileSync(process.argv[2], 'utf8')
const key = source.match(/^const WEBBRAIN_DEVICE_GUID_KEY = .+;$/m)?.[0]
const start = source.indexOf('export class ProviderManager {')
assert(key && start >= 0, 'Unexpected WebBrain provider manager')
const script = new vm.Script(key + '\n' + source.slice(start + 'export '.length) + '\nnew ProviderManager()')
const uuidV4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i

// Extension contexts in the same profile share storage and an origin lock.
function profile(initial) {
  const values = {webbrainDeviceGuid: initial}
  let tail = Promise.resolve()
  const locks = {
    request(name, action) {
      assert.equal(name, 'webbrainDeviceGuid')
      const result = tail.then(action)
      tail = result.catch(() => {})
      return result
    },
  }
  const local = {
    writes: 0,
    async get(name) {
      return {[name]: values[name]}
    },
    async set(data) {
      await new Promise(resolve => setImmediate(resolve))
      Object.assign(values, data)
      this.writes++
    },
  }
  function load() {
    return script.runInNewContext({chrome: {storage: {local}}, navigator: {locks}, crypto: webcrypto})
  }
  return {load, values, local}
}

async function test() {
  const first = profile()
  const workers = [first.load(), first.load()]
  const ids = await Promise.all(Array.from({length: 12}, (_, i) => workers[i % 2]._getDeviceGuid()))
  const id = first.values.webbrainDeviceGuid
  assert.match(id, uuidV4)
  assert(ids.every(value => value === id), 'Concurrent callers must agree')
  assert.equal(await workers[0]._getDeviceGuid(id), id)
  assert.equal(await first.load()._getDeviceGuid(), id, 'Worker reload')
  assert.equal(await profile(id).load()._getDeviceGuid(id), id, 'Browser restart with saved profile')
  assert.equal(first.local.writes, 1)

  for (const stale of [undefined, 'invalid', '00000000-0000-5000-8000-000000000000']) {
    const other = profile(stale)
    const fresh = await other.load()._getDeviceGuid(stale)
    assert.match(fresh, uuidV4)
    assert.notEqual(fresh, id, 'Independent live profiles must not share an identity')
    assert.equal(other.values.webbrainDeviceGuid, fresh)
  }

  const broken = profile()
  broken.local.set = async () => { throw new Error('Storage unavailable') }
  await assert.rejects(broken.load()._getDeviceGuid(), /Storage unavailable/)
  console.log('WebBrain live profile identity, concurrent startup, reload and isolation OK')
}

test().catch(error => { console.error(error); process.exitCode = 1 })
