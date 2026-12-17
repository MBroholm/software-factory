import test from 'node:test';
import assert from 'node:assert/strict';
import { newGame } from './game.mjs';
import { STATS_KEY, readStatistics, recordCompletedGame, playerRatings } from './statistics.mjs';

const storage = () => {
  const values = new Map();
  return { getItem: key => values.get(key) ?? null, setItem: (key, value) => values.set(key, value) };
};
const finished = winner => Object.assign(newGame(), { result: { winner } });

test('Elo handles wins, losses and draws relative to opponent strength', () => {
  const store = storage();
  const win = finished(0);
  let records = recordCompletedGame(store, win);
  assert.deepEqual(playerRatings(records, win.id), { ratings: [1016, 984], changes: [16, -16] });
  const draw = finished(null);
  records = recordCompletedGame(store, draw);
  assert.deepEqual(playerRatings(records, draw.id), { ratings: [1015, 985], changes: [-1, 1] });
  const loss = finished(1);
  records = recordCompletedGame(store, loss);
  assert.deepEqual(playerRatings(records, loss.id), { ratings: [998, 1002], changes: [-17, 17] });
  assert.deepEqual(playerRatings([ { id: 'draw', rated: true, winner: null } ], 'draw'),
    { ratings: [1000, 1000], changes: [0, 0] });
});

test('unfinished, computer and legacy games are unrated; saved identities count once', () => {
  const store = storage();
  recordCompletedGame(store, newGame());
  recordCompletedGame(store, finished(0), true);
  const legacy = { id: 'legacy', winner: 1, scores: [0, 0], highestMoves: [0, 0] };
  store.setItem(STATS_KEY, JSON.stringify({ version: 1, games: [...readStatistics(store), legacy] }));
  assert.deepEqual(playerRatings(readStatistics(store)), { ratings: [1000, 1000], changes: null });
  const game = finished(1);
  recordCompletedGame(store, game);
  const records = recordCompletedGame(store, JSON.parse(JSON.stringify(game)));
  assert.equal(records.length, 3);
  assert.deepEqual(playerRatings(records, game.id), { ratings: [984, 1016], changes: [-16, 16] });
  assert.equal(playerRatings(records, legacy.id).changes, null);
});

test('failed writes do not advance ratings and retries apply once', () => {
  const store = storage();
  const game = finished(0);
  assert.throws(() => recordCompletedGame({ ...store, setItem() { throw Error('full'); } }, game));
  assert.deepEqual(playerRatings(readStatistics(store)).ratings, [1000, 1000]);
  recordCompletedGame(store, game);
  assert.deepEqual(playerRatings(recordCompletedGame(store, game)).ratings, [1016, 984]);
  const damaged = JSON.stringify({ version: 1, games: [{ id: 'bad', winner: 0, scores: [0, 0], highestMoves: [0, 0], rated: 'yes' }] });
  store.setItem(STATS_KEY, damaged);
  assert.throws(() => recordCompletedGame(store, game));
  assert.equal(store.getItem(STATS_KEY), damaged);
});
