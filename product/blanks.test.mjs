import test from 'node:test';
import assert from 'node:assert/strict';
import { newGame, placeTile, turnScore, endTurn, undoTurn } from './game.mjs';

test('bag and racks together contain 98 letters and exactly two blanks', () => {
  const game = newGame();
  const tiles = [...game.bag, ...game.racks.flat()];
  assert.equal(tiles.length, 100);
  assert.equal(tiles.filter(tile => tile === '?').length, 2);
});

test('blank assignment validates before mutation, and undo allows reassignment', () => {
  const game = newGame();
  game.racks[0] = ['?', '?'];
  const before = JSON.stringify(game);
  for (const choice of [undefined, '', 'AB', '1', 'é', null, 3]) {
    assert.equal(placeTile(game, 0, 112, choice), false);
    assert.equal(JSON.stringify(game), before);
  }
  assert.equal(placeTile(game, 0, 112, 'a'), true);
  assert.equal(placeTile(game, 0, 113, 't'), true);
  assert.deepEqual(game.blankCells, [112, 113]);
  assert.equal(game.board[112], 'A');
  assert.equal(turnScore(game), 0);
  undoTurn(game);
  assert.deepEqual(game.racks[0], ['?', '?']);
  assert.deepEqual(game.blankCells, []);
  assert.equal(placeTile(game, 0, 112, 'Z'), true);
  assert.equal(game.board[112], 'Z');
});

test('chosen letters validate words and remain zero after commitment and later undo', () => {
  const game = newGame();
  game.bag = ['?'];
  game.racks = [['?', 'T', '?'], ['E']];
  placeTile(game, 0, 112, 'a');
  placeTile(game, 0, 113);
  assert.equal(turnScore(game), 2); // Blank on DW still doubles the word.
  assert.equal(endTurn(game), null);
  assert.deepEqual(game.scores, [2, 0]);
  placeTile(game, 0, 114);
  assert.equal(turnScore(game), 2); // ATE includes the committed zero-value A.
  undoTurn(game);
  assert.deepEqual(game.blankCells, [112]);
  placeTile(game, 0, 114);
  assert.equal(endTurn(game), null);
  assert.deepEqual(game.scores, [2, 2]);
});

test('blank letter premiums add zero in both crossing words', () => {
  const game = newGame();
  game.board[2] = 'A';
  game.board[18] = 'A';
  game.racks[0] = ['?'];
  placeTile(game, 0, 3, 'T'); // DL, creates AT horizontally and vertically.
  assert.equal(turnScore(game), 2);
  assert.equal(endTurn(game), null);
});

test('invalid words containing blanks preserve the staged choice for correction', () => {
  const game = newGame();
  game.racks[0] = ['?', 'Z'];
  placeTile(game, 0, 112, 'Z');
  placeTile(game, 0, 113);
  const before = JSON.stringify(game);
  assert.match(endTurn(game), /Not in the dictionary/);
  assert.equal(JSON.stringify(game), before);
});
