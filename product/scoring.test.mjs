import test from 'node:test';
import assert from 'node:assert/strict';
import { PREMIUMS, newGame, placeTile, turnScore, endTurn, undoTurn } from './game.mjs';

function stage(word, cells, committed = []) {
  const game = newGame();
  game.bag = [];
  game.racks[0] = [...word, '?'];
  for (const [cell, letter] of committed) game.board[cell] = letter;
  for (const cell of cells) assert.equal(placeTile(game, 0, cell), true);
  return game;
}
function award(game, expected) {
  assert.equal(turnScore(game), expected);
  assert.equal(endTurn(game), null);
  assert.equal(game.scores[0], expected);
  assert.equal(turnScore(game), 0);
}

test('standard premiums have the expected counts and board symmetry', () => {
  assert.equal(PREMIUMS.length, 225);
  for (const [premium, count] of [['TW', 8], ['DW', 17], ['TL', 12], ['DL', 24]]) {
    assert.equal(PREMIUMS.filter(square => square === premium).length, count);
  }
  for (let cell = 0; cell < 225; cell++) {
    assert.equal(PREMIUMS[cell], PREMIUMS[224 - cell]);
    assert.equal(PREMIUMS[cell], PREMIUMS[(cell % 15) * 15 + Math.floor(cell / 15)]);
  }
});

test('opening word is counted once in either direction and uses centre DW', () => {
  for (const cells of [[111, 112, 113], [97, 112, 127]]) award(stage('CAT', cells), 10);
});

test('one new tile scores both identical crossing words with its new letter premium', () => {
  // Cell 3 is DL: both AT words score A + doubled T.
  award(stage('T', [3], [[2, 'A'], [18, 'A']]), 6);
});

test('new word premium applies independently to both crossing words', () => {
  award(stage('A', [112], [[111, 'C'], [113, 'T'], [97, 'B'], [127, 'R']]), 20);
});

test('all cross words score as well as the main word, including committed letters', () => {
  // CAT with CHI and AT crossing its first two letters; C is on DL.
  // CAT = 8, CHI = 11, AT = 2.
  award(stage('CAT', [108, 109, 110], [[123, 'H'], [138, 'I'], [124, 'T']]), 21);
});

test('letter premiums precede multiplied word premiums and seven tiles add 50 once', () => {
  // Top-row QUIZZERS covers two new TWs and Z on DL: (35 + 10) * 9 + 50.
  award(stage('QUIZZRS', [0, 1, 2, 3, 4, 6, 7], [[5, 'E']]), 455);
});

test('triple letter applies only to a newly covered square', () => {
  award(stage('T', [20], [[19, 'A']]), 4);
  award(stage('E', [21], [[19, 'A'], [20, 'T']]), 3);
});

test('undo restores premium availability, rejected words award nothing, pass scores zero', () => {
  const game = stage('ZZ', [112, 113]);
  const before = JSON.stringify(game);
  assert.match(endTurn(game), /Not in the dictionary/);
  assert.equal(JSON.stringify(game), before);
  undoTurn(game);
  assert.equal(turnScore(game), 0);
  game.racks[0] = [...'AT', '?'];
  placeTile(game, 0, 112);
  placeTile(game, 0, 113);
  award(game, 4);
  assert.equal(endTurn(game), null);
  assert.deepEqual(game.scores, [4, 0]);
});

test('six new tiles do not earn a bonus even if the full word has seven letters', () => {
  award(stage('RAINED', [109, 110, 111, 112, 113, 114], [[108, 'T']]), 16);
});
