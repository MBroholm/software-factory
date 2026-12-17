import test from 'node:test';
import assert from 'node:assert/strict';
import { newGame, placeTile, undoTurn, endTurn, exchangeTiles, resultMessage } from './game.mjs';

function opening(rack = ['A', 'T'], bag = []) {
  const game = newGame();
  game.racks = [rack, ['Q', 'D', '?']];
  game.bag = bag;
  placeTile(game, 0, 112);
  placeTile(game, 0, 113);
  return game;
}

test('last tile ends only after commitment and refill; settlement includes opponent tiles, blanks and winner', () => {
  const game = opening();
  assert.equal(game.result, null);
  assert.equal(endTurn(game), null);
  assert.deepEqual(game.result.deductions, [0, 12]);
  assert.deepEqual(game.scores, [16, -12]);
  assert.equal(game.result.winner, 0);
  assert.match(resultMessage(game), /Player 1 wins!.*Player 1: 16, Player 2: -12/);
  const before = structuredClone(game);
  assert.equal(placeTile(game, 0, 114), false);
  undoTurn(game);
  assert.match(endTurn(game), /over/);
  assert.match(exchangeTiles(game, [0]), /over/);
  assert.deepEqual(game, before);

  const refilled = opening(['A', 'T'], ['E']);
  endTurn(refilled);
  assert.equal(refilled.result, null);
  assert.deepEqual(refilled.racks[0], ['E']);
});

test('six passes deduct both racks without transfer and can change the winner', () => {
  const game = newGame();
  game.bag = [];
  game.racks = [['Q', '?'], ['A']];
  game.scores = [12, 10];
  for (let i = 0; i < 5; i++) {
    assert.equal(endTurn(game), null);
    assert.equal(game.result, null);
  }
  assert.equal(endTurn(game), null);
  assert.equal(game.result.reason, 'scoreless-turns');
  assert.deepEqual(game.scores, [2, 9]);
  assert.equal(game.result.winner, 1);
  assert.match(resultMessage(game), /Six consecutive scoreless turns.*Player 2 wins!/);
});

test('equal adjusted totals display a draw', () => {
  const game = newGame();
  game.bag = [];
  game.racks = [['A'], ['D']];
  game.scores = [5, 6];
  for (let i = 0; i < 6; i++) endTurn(game);
  assert.deepEqual(game.scores, [4, 4]);
  assert.equal(game.result.winner, null);
  assert.match(resultMessage(game), /Draw!/);
});

test('scoring resets the counter; rejected moves and undo do not consume turns', () => {
  const game = opening(['A', 'T', 'E']);
  game.scorelessTurns = 5;
  endTurn(game);
  assert.equal(game.scorelessTurns, 0);
  assert.equal(game.result, null);
  placeTile(game, 0, 0);
  const before = structuredClone(game);
  assert.equal(typeof endTurn(game), 'string');
  assert.deepEqual(game, before);
  undoTurn(game);
  assert.equal(game.scorelessTurns, 0);
});

test('zero-point blank plays and exchanges count as scoreless turns', () => {
  const game = newGame();
  game.racks[0] = ['?', '?', 'E'];
  game.scorelessTurns = 4;
  placeTile(game, 0, 112, 'A');
  placeTile(game, 0, 113, 'T');
  endTurn(game);
  assert.equal(game.scorelessTurns, 5);
  assert.equal(game.result, null);
  assert.equal(exchangeTiles(game, [0], () => 0), null);
  assert.equal(game.scorelessTurns, 6);
  assert.equal(game.result.reason, 'scoreless-turns');
});
