import test from 'node:test';
import assert from 'node:assert/strict';
import { newGame, placeTile, endTurn, undoTurn, turnScore } from './game.mjs';
import { encodeSession, decodeSession } from './persistence.mjs';
import { STATS_KEY, recordCompletedGame, playerStatistics } from './statistics.mjs';

const session = game => ({ game, selected: null, handingOff: false, exchanging: false, exchangeSelection: [] });
const storage = () => {
  const values = new Map();
  return { getItem: key => values.get(key) ?? null, setItem: (key, value) => values.set(key, value) };
};

test('completed records aggregate wins, draws, negative final scores and best moves', () => {
  const store = storage();
  const game = newGame();
  assert.deepEqual(recordCompletedGame(store, game), []);
  game.scores = [30, -10];
  game.highestMoves = [20, 8];
  game.result = { winner: 0 };
  recordCompletedGame(store, game);
  const draw = newGame();
  assert.notEqual(draw.id, game.id);
  draw.scores = [10, 10];
  draw.highestMoves = [5, 25];
  draw.result = { winner: null };
  const records = recordCompletedGame(store, draw);
  assert.deepEqual(playerStatistics(records, 0), { games: 2, wins: 1, draws: 1, average: 20, highestMove: 20 });
  assert.deepEqual(playerStatistics(records, 1), { games: 2, wins: 0, draws: 1, average: 0, highestMove: 25 });
});

test('reloading finished and earlier saves of a game counts its completion once', () => {
  const store = storage();
  const game = newGame();
  const earlier = encodeSession(session(game));
  for (let i = 0; i < 6; i++) endTurn(game);
  const finished = encodeSession(session(game));
  recordCompletedGame(store, game);
  assert.equal(recordCompletedGame(store, decodeSession(finished).game).length, 1);
  const replay = decodeSession(earlier).game;
  for (let i = 0; i < 6; i++) endTurn(replay);
  assert.equal(recordCompletedGame(store, replay).length, 1);
  assert.deepEqual(playerStatistics([], 0), { games: 0, wins: 0, draws: 0, average: 0, highestMove: 0 });
});

test('best move changes only when a valid scoring turn is committed and survives saving', () => {
  const game = newGame();
  // Use real inventory: return the original rack and draw A and T from the bag.
  game.bag.push(...game.racks[0]);
  game.racks[0] = ['A', 'T'].map(letter => game.bag.splice(game.bag.indexOf(letter), 1)[0]);
  placeTile(game, 0, 112);
  assert.ok(endTurn(game)); // Single A is invalid.
  assert.deepEqual(game.highestMoves, [0, 0]);
  undoTurn(game);
  placeTile(game, game.racks[0].indexOf('A'), 112);
  placeTile(game, game.racks[0].indexOf('T'), 113);
  const score = turnScore(game);
  assert.equal(endTurn(game), null);
  assert.deepEqual(game.highestMoves, [score, 0]);
  endTurn(game);
  assert.deepEqual(decodeSession(encodeSession(session(game))).game.highestMoves, [score, 0]);
});

test('legacy snapshots have stable identities and unavailable old move history defaults to zero', () => {
  const game = newGame();
  delete game.id;
  delete game.highestMoves;
  const text = JSON.stringify({ version: 1, ...session(game) });
  const first = decodeSession(text).game;
  assert.equal(first.id, decodeSession(text).game.id);
  assert.deepEqual(first.highestMoves, [0, 0]);
});

test('failed writes can be retried; damaged statistics are not overwritten', () => {
  const store = storage();
  const game = newGame();
  for (let i = 0; i < 6; i++) endTurn(game);
  assert.throws(() => recordCompletedGame({ ...store, setItem() { throw new Error('full'); } }, game));
  assert.equal(recordCompletedGame(store, game).length, 1);
  store.setItem(STATS_KEY, '{}');
  assert.throws(() => recordCompletedGame(store, game));
  assert.equal(store.getItem(STATS_KEY), '{}');
});
