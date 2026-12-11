'use strict';

function healthStatus(key, value) {
  if (key === 'web') return { ready: true, error: '' };
  if (!value || typeof value !== 'object') return { ready: false, error: '' };
  const fields = key === 'tts'
    ? [value.ttsLoadError, value.ttsImportError]
    : key === 'ai'
      ? [value.loadError, value.transcriberLoadError, value.transcriberImportError,
        value.wordTiming?.error, value.ttsLoadError, value.ttsImportError]
      : [value.loadError];
  const error = fields.find(item => typeof item === 'string' && item.trim()) || '';
  const ready = key === 'ai'
    ? value.modelReady === true && value.transcriberReady === true && value.ttsReady === true && value.wordTiming?.ready === true
    : key === 'tts' ? value.ttsReady === true
      : value.ready === true && value.localLlmEnabled === false;
  return { ready, error };
}

async function waitForService({ key, label, url, processState,
  fetchHealth = url => fetch(url, { signal: AbortSignal.timeout(2500) }),
  pause = ms => new Promise(resolve => setTimeout(resolve, ms)),
  now = Date.now, timeoutMs = 480000, pollMs = 1200 }) {
  const deadline = now() + timeoutMs;
  while (now() < deadline) {
    const child = processState();
    if (child.error || child.process.exitCode !== null) {
      const reason = child.error?.message || `退出代码 ${child.process.exitCode}`;
      throw new Error(`${label}启动失败：${reason}。请查看 ${key}.log。`);
    }
    let response, value;
    // Retry transport/JSON failures while the server is still binding its port.
    // Explicit model failures are inspected outside this catch and must surface.
    try {
      response = await fetchHealth(url);
      if (response.ok && key !== 'web') value = await response.json();
    } catch {
      await pause(pollMs);
      continue;
    }
    if (response.ok) {
      const status = healthStatus(key, value);
      if (status.error) throw new Error(`${label}加载失败：${status.error}。请查看 ${key}.log。`);
      if (status.ready) return;
    }
    await pause(pollMs);
  }
  throw new Error(`${label}加载超时，请查看 ${key}.log，并检查内存、显卡驱动及安装文件。`);
}

module.exports = { healthStatus, waitForService };
