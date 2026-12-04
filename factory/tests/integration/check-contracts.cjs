'use strict';
// Foundation-only fake/local contract gate. No service deployment or credentials.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const root = path.resolve(__dirname, '../../..');
const args = process.argv.slice(2);
if (args.length && (args.length !== 2 || args[0] !== '--python')) {
  throw Error('Usage: node factory/tests/integration/check-contracts.cjs [--python /path/to/python]');
}
const python = args[1] || process.env.FACTORY_TEST_PYTHON || 'python3';
// Shared schema, adapter and normalized source checks live in test_contracts.py.
for (const fixture of ['test_contracts.py']) {
  const result = spawnSync(python, ['-m', 'unittest', 'discover', '-s', 'factory/runner/tests', '-p', fixture, '-v'],
    { cwd: root, encoding: 'utf8', timeout: 60000, maxBuffer: 1024 * 1024 });
  if (result.error) throw result.error;
  process.stdout.write(result.stdout || '');
  process.stderr.write(result.stderr || '');
  assert.equal(result.status, 0, 'Foundation contract gate failed: ' + fixture);
}
console.log('Factory contract checks passed.');
