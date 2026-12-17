import test from 'node:test';
import assert from 'node:assert/strict';
import { createTimer } from './timer.mjs';
import { newGame } from './game.mjs';
import { encodeSession, decodeSession } from './persistence.mjs';

test('deadline clock supports untimed play, pause, restore and delayed callbacks', () => {
  let now = 0;
  const timer = createTimer(() => now);
  timer.start();
  now = 100000;
  assert.equal(timer.expired(), false);
  timer.configure(30);
  timer.start();
  now += 12500;
  assert.deepEqual(timer.snapshot(), { limit: 30, remaining: 17500 });
  timer.pause();
  now += 50000;
  assert.equal(timer.snapshot().remaining, 17500);
  timer.start();
  now += 17500;
  assert.equal(timer.expired(), true);
  now += 100000;
  assert.equal(timer.snapshot().remaining, 0);
});

test('timer saves round trip, legacy saves remain supported and invalid clocks are rejected', () => {
  const session = { game: newGame(), selected: null, handingOff: false, exchanging: false, exchangeSelection: [] };
  assert.equal(decodeSession(encodeSession(session)).timer, undefined);
  const timer = { limit: 60, remaining: 12345 };
  assert.deepEqual(decodeSession(encodeSession({ ...session, starting: false, timer })).timer, timer);
  for (const invalid of [null, { limit: 1, remaining: 1000 }, { limit: 30, remaining: -1 }, { limit: 30, remaining: 30001 }, { limit: 0, remaining: 1 }]) {
    assert.throws(() => encodeSession({ ...session, timer: invalid }));
  }
});
