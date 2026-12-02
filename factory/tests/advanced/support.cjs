'use strict';

// Fixture-only transports. This module never contacts Docker, GitHub or a model.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { randomUUID } = require('node:crypto');

function disposableFixture() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'factory-advanced-'));
  fs.chmodSync(root, 0o700);
  return { root, dispose: () => fs.rmSync(root, { recursive: true, force: true }) };
}

function isolatedTarget(config) {
  if (!config || config.mode !== 'isolated-test' ||
      typeof config.context !== 'string' || !config.context.trim() ||
      config.context === 'default' || config.project !== 'factory-advanced-test' ||
      !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(config.deployment ?? '') ||
      typeof config.repository !== 'string' || !/^[\w.-]+\/[\w.-]+$/.test(config.repository)) {
    throw Error('Explicit isolated context/project/deployment/repository required');
  }
  // Syntactic configuration only. Callers must independently inspect the target
  // identity, storage, credentials and rootless capabilities before mutations.
  return Object.freeze({ ...config });
}

function fakeTransport(steps, { maxCalls = 100, maxBytes = 262144 } = {}) {
  if (!Array.isArray(steps) || steps.length > maxCalls ||
      !Number.isSafeInteger(maxCalls) || maxCalls < 1 || maxCalls > 1000 ||
      !Number.isSafeInteger(maxBytes) || maxBytes < 1 || maxBytes > 1048576) {
    throw Error('Invalid bounded fixture transport');
  }
  const pending = steps.slice(), calls = [];
  return {
    calls,
    request(request) {
      if (calls.length >= maxCalls || Buffer.byteLength(JSON.stringify(request)) > maxBytes) {
        throw Error('Fixture request limit exceeded');
      }
      const step = pending.shift();
      if (!step) throw Error('Unexpected fixture request');
      step.assert(request);
      calls.push(structuredClone(request));
      if (step.error) throw step.error;
      if (Buffer.byteLength(JSON.stringify(step.response)) > maxBytes) {
        throw Error('Fixture response limit exceeded');
      }
      return structuredClone(step.response);
    },
    assertConsumed() {
      if (pending.length) throw Error('Unconsumed fixture requests');
    },
  };
}

module.exports = { disposableFixture, isolatedTarget, fakeTransport, randomUUID };
