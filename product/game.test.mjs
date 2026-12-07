import test from 'node:test';
import assert from 'node:assert/strict';
import { newGame, placeTile, undoTurn, endTurn } from './game.mjs';

const sorted = letters => [...letters].sort().join('');

test('starts with an empty 15×15 board and two seven-letter racks', () => {
  const game = newGame();
  assert.equal(game.board.length, 225);
  assert.ok(game.board.every(cell => cell === null));
  assert.deepEqual(game.racks.map(rack => rack.length), [7, 7]);
  assert.equal(game.bag.length, 84);
  assert.equal(game.player, 0);
});

test('placement consumes the selected tile and rejects overwrites or invalid input', () => {
  const game = newGame();
  const letter = game.racks[0][2];
  assert.equal(placeTile(game, 2, 112), true);
  assert.equal(game.board[112], letter);
  assert.equal(game.racks[0].length, 6);
  const snapshot = JSON.stringify(game);
  for (const [rack, cell] of [[0, 112], [-1, 0], [99, 0], [0, -1], [0, 225], [0, 1.5]]) {
    assert.equal(placeTile(game, rack, cell), false);
    assert.equal(JSON.stringify(game), snapshot);
  }
});

test('two players alternate; committed tiles survive undo on a later turn', () => {
  const game = newGame();
  const playerTwoRack = [...game.racks[1]];
  placeTile(game, 0, 112);
  const committed = game.board[112];
  endTurn(game);
  assert.equal(game.player, 1);
  assert.equal(game.turn, 2);
  assert.equal(game.racks[0].length, 7);
  assert.equal(game.bag.length, 83);
  assert.deepEqual(game.racks[1], playerTwoRack);
  placeTile(game, 0, 113);
  placeTile(game, 0, 114);
  undoTurn(game);
  assert.equal(game.board[112], committed);
  assert.equal(game.board[113], null);
  assert.equal(game.board[114], null);
  assert.equal(sorted(game.racks[1]), sorted(playerTwoRack));
  assert.deepEqual(game.pending, []);
  endTurn(game);
  assert.equal(game.player, 0);
  assert.equal(game.turn, 3);
});

test('passing preserves tiles and empty bag permits turns without undefined draws', () => {
  const game = newGame();
  const racks = JSON.stringify(game.racks);
  endTurn(game);
  assert.equal(JSON.stringify(game.racks), racks);
  assert.equal(game.bag.length, 84);
  game.bag = [];
  while (game.racks[1].length) placeTile(game, 0, game.racks[1].length);
  endTurn(game);
  assert.equal(game.racks[1].length, 0);
  assert.ok(game.board.every(cell => cell === null || /^[A-Z]$/.test(cell)));
  endTurn(game);
  assert.equal(game.player, 1);
});
