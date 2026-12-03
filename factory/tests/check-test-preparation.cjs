// Exercise the two public mapper CLIs in a disposable copy with synthetic inputs.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { spawnSync } = require('node:child_process');

const root = path.resolve(__dirname, '../..');
const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'factory-preparation-'));
const workflows = ['refine', 'reserve', 'collect', 'track'];
const prefix = 'factory/local/';
const fixtureSecret = 'NO_SECRET_IN_MAPPED_OUTPUT';

function run(file, args, expected = 0) {
  const result = spawnSync(process.execPath, [file, ...args], { cwd: temp, encoding: 'utf8' });
  assert.equal(result.status, expected, result.stdout + result.stderr + result.error);
}

function hash(text) {
  return createHash('sha256').update(text).digest('hex');
}

function writeEnv(name, values) {
  const file = path.join(temp, name);
  fs.writeFileSync(file, Object.entries(values).map(([key, value]) => `${key}=${value}`).join('\n'),{mode:0o600});
  return file;
}

function verifyOutput(target, directory) {
  const manifest = JSON.parse(fs.readFileSync(path.join(directory, 'manifest.json'), 'utf8'));
  assert.equal(manifest.target, target);
  assert.equal(manifest.active, false);assert.equal(manifest.mode,'advanced');
  assert.equal(fs.statSync(directory).mode&0o777,0o700);
  if (target === 'test') assert.equal(manifest.live_isolation_verified, false);
  assert.deepEqual(Object.keys(manifest.workflows).sort(), workflows.toSorted());

  for (const name of workflows) {
    const file = path.join(directory, name + '.json');
    const mapped = fs.readFileSync(file, 'utf8');
    const source = fs.readFileSync(path.join(temp, 'factory/workflows', name + '.json'));
    assert.equal(JSON.parse(mapped).active, false);
    assert.equal(manifest.workflows[name].source_sha256, hash(source));
    assert.equal(manifest.workflows[name].mapped_sha256, hash(mapped));
  }

  for (const name of fs.readdirSync(directory)) {
    const file = path.join(directory, name);
    assert.equal(fs.statSync(file).mode & 0o777, 0o600);
    assert(!fs.readFileSync(file, 'utf8').includes(fixtureSecret));
  }
}

try {
  fs.mkdirSync(path.join(temp, 'factory'));
  for (const directory of ['scripts', 'tests', 'workflows']) {
    fs.cpSync(path.join(root, 'factory', directory), path.join(temp, 'factory', directory), { recursive: true });
  }
  const operational = writeEnv('operational.env', {
    FACTORY_MODE: 'advanced',
    FACTORY_TARGET: 'operational',
    FACTORY_CONTROL_TABLE_ID: 'prod_table',
    FACTORY_GEMINI_CREDENTIAL_ID: 'prod_model',
    FACTORY_RUNNER_CREDENTIAL_ID: 'prod_runner',
    FACTORY_RUNNER_URL: 'http://runner:8787',
    FACTORY_POLICY_HASH: 'a'.repeat(64),
    N8N_API_KEY: fixtureSecret,
  });
  const isolated = writeEnv('test.env', {
    FACTORY_MODE: 'advanced',
    FACTORY_TARGET: 'test',
    FACTORY_TEST_INSTANCE: 'factory-advanced-test',
    N8N_BASE_URL: 'http://localhost:5680',
    FACTORY_CONTROL_TABLE_ID: 'test_table',
    FACTORY_OPERATIONAL_CONTROL_TABLE_ID: 'prod_table',
    FACTORY_OPERATIONAL_CREDENTIAL_IDS: 'prod_model,prod_runner',
    FACTORY_GEMINI_CREDENTIAL_ID: 'test_model',
    FACTORY_RUNNER_CREDENTIAL_ID: 'test_runner',
    FACTORY_TEST_RUNNER_URL: 'http://127.0.0.1:8788',
    FACTORY_TEST_REPOSITORY: 'test/fixture',
    FACTORY_TEST_OWNER_ID: '7',
    FACTORY_POLICY_HASH: 'b'.repeat(64),
    FACTORY_TEST_MODEL_URL: 'http://127.0.0.1:8791',
    N8N_API_KEY: fixtureSecret,
  });
  const map = 'factory/scripts/map-workflows.cjs';
  const prepare = 'factory/tests/prepare-test-artifacts.cjs';
  run(map, ['--env', isolated], 1);
  run(prepare, ['--isolated', '--env', operational], 1);
  assert(!fs.existsSync(path.join(temp, prefix)));

  const cases = [
    { target: 'operational', file: map, args: ['--env', operational], oldPath: 'mapped/operational/basic-b' },
    { target: 'test', file: prepare, args: ['--isolated', '--env', isolated], oldPath: 'basic-b-test' },
  ];
  for (const { target, file, args } of cases) {
    const other = target === 'operational' ? 'test' : 'operational';
    assert(!fs.existsSync(path.join(temp, prefix, 'mapped', 'advanced', target)));
    run(file, args);
    const directory = path.join(temp, prefix, 'mapped', 'advanced', target);
    verifyOutput(target, directory);
    if (target === 'operational') assert(!fs.existsSync(path.join(temp, prefix, 'mapped', 'advanced', other)));
    else run(map, ['--env', operational, '--check']);
  }

  const directory = path.join(temp, prefix, 'mapped', 'advanced', 'operational');
  const fullManifest = fs.readFileSync(path.join(directory, 'manifest.json'), 'utf8');
  const collect = path.join(directory, 'collect.json');
  fs.unlinkSync(collect);
  const selected = ['--env', operational, '--workflow', 'collect'];
  run(map, selected);
  run(map, [...selected, '--check']);
  assert.equal(fs.readFileSync(path.join(directory, 'manifest.json'), 'utf8'), fullManifest);
  const selection = JSON.parse(fs.readFileSync(path.join(directory, 'collect-manifest.json'), 'utf8'));
  assert.deepEqual(Object.keys(selection.workflows), ['collect']);
  assert.equal(selection.workflows.collect.mapped_sha256, hash(fs.readFileSync(collect)));

  for (const { target, file, args, oldPath } of cases) {
    const checkArgs = [...args, '--check'];
    run(file, checkArgs);
    const current = path.join(temp, prefix, 'mapped', 'advanced', target, 'track.json');
    const former = path.join(temp, prefix, oldPath, 'track.json');
    fs.mkdirSync(path.dirname(former), { recursive: true });
    fs.renameSync(current, former);
    const original = fs.readFileSync(former, 'utf8');
    run(file, checkArgs, 1);
    assert(!fs.existsSync(current));
    assert.equal(fs.readFileSync(former, 'utf8'), original);
    fs.writeFileSync(current, 'stale');
    run(file, checkArgs, 1);
    assert.equal(fs.readFileSync(current, 'utf8'), 'stale');
    run(file, args);
    run(file, checkArgs);
  }

  console.log('PASS both mapper targets, manifests, permissions, selection, rejection and read-only checks.');
} finally {
  fs.rmSync(temp, { recursive: true, force: true });
}
