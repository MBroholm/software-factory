import test from 'node:test';
import assert from 'node:assert/strict';
import { newGame, placeTile, undoTurn, endTurn, turnScore } from './game.mjs';

test('turn preview follows placements and undo without changing player totals', () => {
  const game = newGame();
  game.racks = [['A', 'Q', 'D'], ['Z', 'K']];
  game.bag = [];
  assert.equal(turnScore(game), 0);
  placeTile(game, 0, 0);
  assert.equal(turnScore(game), 1);
  placeTile(game, 0, 1);
  assert.equal(turnScore(game), 11);
  assert.equal(placeTile(game, 0, 1), false);
  assert.equal(turnScore(game), 11);
  assert.deepEqual(game.scores, [0, 0]);
  undoTurn(game);
  assert.equal(turnScore(game), 0);
  assert.deepEqual(game.scores, [0, 0]);
  placeTile(game, 0, 2);
  assert.equal(turnScore(game), 2);
});

test('ending awards the preview and resets it for each player, including passes', () => {
  const game = newGame();
  game.racks = [['A', 'Q', 'D'], ['Z', 'K']];
  game.bag = [];
  placeTile(game, 0, 0);
  placeTile(game, 0, 1);
  const firstPreview = turnScore(game);
  endTurn(game);
  assert.equal(turnScore(game), 0);
  assert.deepEqual(game.scores, [firstPreview, 0]);
  placeTile(game, 0, 2);
  assert.equal(turnScore(game), 10);
  placeTile(game, 0, 3);
  assert.equal(turnScore(game), 15);
  endTurn(game);
  assert.equal(turnScore(game), 0);
  assert.deepEqual(game.scores, [11, 15]);
  placeTile(game, 0, 4);
  assert.equal(turnScore(game), 2);
  endTurn(game);
  assert.equal(turnScore(game), 0);
  assert.deepEqual(game.scores, [13, 15]);
  endTurn(game);
  assert.equal(turnScore(game), 0);
  assert.deepEqual(game.scores, [13, 15]);
});
