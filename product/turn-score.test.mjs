import test from 'node:test';
import assert from 'node:assert/strict';
import { newGame, placeTile, undoTurn, endTurn, turnScore } from './game.mjs';

test('turn preview follows placements and undo without changing player totals', () => {
  const game = newGame();
  game.racks = [['A', 'Q', 'D'], ['Z', 'K']];
  game.bag = [];
  assert.equal(turnScore(game), 0);
  placeTile(game, 0, 112);
  assert.equal(turnScore(game), 2);
  placeTile(game, 0, 113);
  assert.equal(turnScore(game), 22);
  assert.equal(placeTile(game, 0, 113), false);
  assert.equal(turnScore(game), 22);
  assert.deepEqual(game.scores, [0, 0]);
  undoTurn(game);
  assert.equal(turnScore(game), 0);
  assert.deepEqual(game.scores, [0, 0]);
  placeTile(game, 0, 114);
  assert.equal(turnScore(game), 2);
});

test('ending valid words awards the preview and resets it, including passes', () => {
  const game = newGame();
  game.racks = [['A', 'T', 'L', '?'], ['E', 'R', '?']];
  game.bag = [];
  for (const [cells, scores] of [[[112, 113], [4, 0]], [[114], [4, 3]], [[111], [8, 3]], [[115], [8, 8]]]) {
    for (const cell of cells) assert.equal(placeTile(game, 0, cell), true);
    const preview = turnScore(game);
    const previous = game.scores[game.player];
    const player = game.player;
    assert.equal(endTurn(game), null);
    assert.equal(game.scores[player], previous + preview);
    assert.equal(turnScore(game), 0);
    assert.deepEqual(game.scores, scores);
    assert.deepEqual(game.pending, []);
  }
  assert.equal(endTurn(game), null);
  assert.deepEqual(game.scores, [8, 8]);
});
