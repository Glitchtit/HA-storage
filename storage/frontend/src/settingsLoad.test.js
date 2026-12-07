// Run with `npm test` (Node's built-in runner).

import test from 'node:test';
import assert from 'node:assert/strict';
import { loadSettings } from './settingsLoad.js';

test('loadSettings ignores the removed HA/config endpoints', async () => {
  const api = {
    getHealth: () => Promise.resolve({ data: { version: '0.31.5', db_tables: ['a', 'b', 'c'], status: 'ok' } }),
    getAiConfig: () => Promise.resolve({ data: { provider: 'claude', model: 'm', claude_model: 'c' } }),
    getHaShoppingStatus: () => Promise.reject(new Error('404')),
    getHaStockStatus: () => Promise.reject(new Error('404')),
    getConfig: () => Promise.reject(new Error('404')),
  };
  const result = await loadSettings(api);
  assert.equal(result.health.version, '0.31.5');
  assert.equal(result.health.db_tables.length, 3);
  assert.equal(result.ai.provider, 'claude');
  assert.equal(result.ai.claudeModel, 'c');
});

test('loadSettings falls back to defaults for an empty AI config', async () => {
  const api = {
    getHealth: () => Promise.resolve({ data: {} }),
    getAiConfig: () => Promise.resolve({ data: {} }),
  };
  const result = await loadSettings(api);
  assert.equal(result.ai.provider, 'gemini');
  assert.equal(result.ai.model, '');
  assert.equal(result.ai.ollamaUrl, '');
  assert.equal(result.ai.ollamaModel, '');
  assert.equal(result.ai.claudeModel, '');
});