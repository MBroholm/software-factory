import test from 'node:test';
import assert from 'node:assert/strict';
import { newGame, placeTile, exchangeTiles, endTurn } from './game.mjs';

const inventory = game => [...game.bag, ...game.racks.flat()].sort();

test('exchange selected duplicates and blanks at exactly seven bag tiles, drawing before return', () => {
  const game = newGame();
  game.racks = [['A', 'A', '?', 'B', 'C', 'D', 'E'], ['X']];
  game.bag = [...'FGHIJKL'];
  game.scores = [12, 9];
  game.board[112] = 'T';
  const before = structuredClone(game);
  assert.equal(exchangeTiles(game, [2, 0], () => 0), null);
  assert.deepEqual(game.racks[0], ['K', 'A', 'L', 'B', 'C', 'D', 'E']);
  assert.equal(game.bag.length, 7);
  assert.ok(game.bag.includes('?'));
  assert.ok(game.bag.includes('A'));
  assert.deepEqual(inventory(game), inventory(before));
  assert.deepEqual(game.board, before.board);
  assert.deepEqual(game.blankCells, before.blankCells);
  assert.deepEqual(game.pending, []);
  assert.deepEqual(game.scores, before.scores);
  assert.deepEqual(game.racks[1], before.racks[1]);
  assert.equal(game.player, 1);
  assert.equal(game.turn, 2);
  assert.equal(endTurn(game), null);
  assert.equal(game.player, 0);
});

test('all seven rack tiles may be exchanged when the bag has more than seven', () => {
  const game = newGame();
  const before = structuredClone(game);
  assert.equal(exchangeTiles(game, [0, 1, 2, 3, 4, 5, 6]), null);
  assert.equal(game.racks[0].length, 7);
  assert.equal(game.bag.length, before.bag.length);
  assert.deepEqual(inventory(game), inventory(before));
});

test('exchange rejects fewer than seven bag tiles without changing state', () => {
  for (const count of [0, 1, 6]) {
    const game = newGame();
    game.bag.length = count;
    const before = structuredClone(game);
    assert.match(exchangeTiles(game, [0]), /seven/);
    assert.deepEqual(game, before);
  }
});

test('invalid selections and staged placements cannot consume a turn or mutate tiles', () => {
  const game = newGame();
  for (const indices of [[], null, '0', [0, 0], [-1], [7], [0.5], [NaN], ['0'], [0, 99]]) {
    const before = structuredClone(game);
    assert.equal(typeof exchangeTiles(game, indices), 'string');
    assert.deepEqual(game, before);
  }
  placeTile(game, 0, 112, 'A');
  const before = structuredClone(game);
  assert.match(exchangeTiles(game, [0]), /Undo/);
  assert.deepEqual(game, before);
});
