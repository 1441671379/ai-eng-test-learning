'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { waitForService } = require('./startup-readiness.cjs');
const alive = () => ({ process: { exitCode: null } });
const response = value => ({ ok: true, json: async () => value });
const healthy = { modelReady: true, transcriberReady: true, ttsReady: true, wordTiming: { ready: true } };
function options(key, fetchHealth) {
  let time = 0;
  return { key, label: key, url: 'http://127.0.0.1/health', processState: alive,
    fetchHealth, now: () => time, pause: async ms => { time += ms; }, pollMs: 1, timeoutMs: 5 };
}
test('a transient connection failure is retried until all assessment models are ready', async () => {
  let attempts = 0;
  await waitForService(options('ai', async () => {
    if (++attempts === 1) throw Error('connection refused');
    return response(attempts === 2 ? { ...healthy, transcriberReady: false } : healthy);
  }));
  assert.equal(attempts, 3);
});
for (const [name, key, value] of [
  ['phoneme model', 'ai', { loadError: 'CUDA out of memory' }],
  ['transcriber', 'ai', { transcriberLoadError: 'missing weights' }],
  ['word alignment', 'ai', { wordTiming: { error: 'incompatible model' } }],
  ['reference TTS in assessment', 'ai', { ttsLoadError: 'unsupported CUDA architecture' }],
  ['standalone TTS', 'tts', { ttsLoadError: 'DLL load failed' }],
  ['TTS import', 'tts', { ttsImportError: 'missing dependency' }],
]) test(`the ${name} failure reaches the startup error immediately`, async () => {
  let attempts = 0;
  await assert.rejects(waitForService(options(key, async () => { attempts++; return response(value); })), /加载失败/);
  assert.equal(attempts, 1);
});
test('a crashed child fails without waiting for its HTTP endpoint', async () => {
  const opts = options('ai', () => { throw Error('must not fetch'); });
  opts.processState = () => ({ process: { exitCode: 3221225477 } });
  await assert.rejects(waitForService(opts), /退出代码 3221225477/);
});
test('web readiness does not depend on a JSON body', async () => {
  await waitForService(options('web', async () => ({ ok: true })));
});
test('an incomplete health response does not produce a misleading JavaScript crash', async () => {
  let attempts = 0;
  await waitForService(options('tts', async () => response(++attempts === 1 ? null : { ttsReady: true })));
  assert.equal(attempts, 2);
});
test('the external-model gateway must be ready in external-only mode', async () => {
  let attempts = 0;
  await waitForService(options('coach', async () => response({ ready: true, localLlmEnabled: ++attempts === 1 })));
  assert.equal(attempts, 2);
});
test('an unready service still ends with a bounded timeout and its log name', async () => {
  await assert.rejects(waitForService(options('tts', async () => response({ ttsReady: false }))), /tts\.log/);
});
