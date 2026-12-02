'use strict';
// Foundation-only fake/local contract gate. No service deployment or credentials.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const root = path.resolve(__dirname, '../../..');
const args = process.argv.slice(2);
if (args.length && (args.length !== 2 || args[0] !== '--python')) {
  throw Error('Usage: node factory/tests/advanced/check-contracts.cjs [--python /path/to/python]');
}
const python = args[1] || process.env.FACTORY_TEST_PYTHON || 'python3';
for (const [left, right] of [
  ['factory/runner/factory_runner/advanced-contracts.json', 'factory/executor/advanced-contracts.json'],
  ['factory/runner/factory_runner/advanced_contracts.py', 'factory/executor/contracts.py'],
  ['factory/runner/factory_runner/verification_adapters.py', 'factory/verification/adapters.py'],
]) {
  assert.equal(fs.readFileSync(path.join(root, left), 'utf8'), fs.readFileSync(path.join(root, right), 'utf8'));
}
assert.equal(fs.readFileSync(path.join(root,'factory/runner/factory_runner/task_files.py'),'utf8').replace('from .contracts import canonical','from .identity import canonical'),
  fs.readFileSync(path.join(root,'factory/executor/task_files.py'),'utf8'));
for (const fixture of ['test_advanced_contracts.py', 'test_advanced_compatibility.py']) {
  const result = spawnSync(python, ['-m', 'unittest', 'discover', '-s', 'factory/runner/tests', '-p', fixture, '-v'],
    { cwd: root, encoding: 'utf8', timeout: 60000, maxBuffer: 1024 * 1024 });
  if (result.error) throw result.error;
  process.stdout.write(result.stdout || '');
  process.stderr.write(result.stderr || '');
  assert.equal(result.status, 0, 'Foundation contract gate failed: ' + fixture);
}
console.log('Foundation contracts and legacy characterization passed; advanced admission remains disabled.');
