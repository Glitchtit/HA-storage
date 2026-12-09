// Run with `npm test` (Node's built-in runner).

import test from 'node:test';
import assert from 'node:assert/strict';
import { resumeState } from './optimizeResume.js';

test('a running task is picked up and polled', () => {
  const state = resumeState({
    task_id: 'abc',
    status: 'running',
    logs: ['line one'],
    updated: 4,
  });
  assert.equal(state.status, 'running');
  assert.equal(state.taskId, 'abc');
  assert.deepEqual(state.logs, ['line one']);
  assert.equal(state.updated, 4);
  assert.equal(state.poll, true);
});

test('a running task without logs or updated still restores', () => {
  const state = resumeState({ task_id: 'abc', status: 'running' });
  assert.deepEqual(state.logs, []);
  assert.equal(state.updated, 0);
  assert.equal(state.poll, true);
});

test('idle and missing answers restore nothing', () => {
  assert.equal(resumeState({ status: 'idle', task_id: null, logs: [] }), null);
  assert.equal(resumeState(undefined), null);
  assert.equal(resumeState({}), null);
});

test('a finished task restores without polling', () => {
  const state = resumeState({
    task_id: 'abc',
    status: 'done',
    logs: ['complete'],
    updated: 12,
  });
  assert.equal(state.status, 'done');
  assert.equal(state.poll, false);
  assert.deepEqual(state.logs, ['complete']);
  assert.equal(state.updated, 12);
});

test('a failed task restores without polling', () => {
  const state = resumeState({ task_id: 'abc', status: 'error', logs: [] });
  assert.equal(state.status, 'error');
  assert.equal(state.poll, false);
});