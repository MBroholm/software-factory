import test from 'node:test';
import assert from 'node:assert/strict';
import { newGame, placeTile, endTurn, undoTurn } from './game.mjs';
import { isWord } from './dictionary.mjs';

function stage(word, cells, committed = []) {
  const game = newGame();
  for (const [cell, letter] of committed) game.board[cell] = letter;
  game.racks[0] = [...word];
  for (const cell of cells) assert.equal(placeTile(game, 0, cell), true);
  return game;
}
function reject(game, word) {
  const before = JSON.stringify(game);
  assert.match(endTurn(game), new RegExp(`Not in the dictionary: .*${word}`));
  assert.equal(JSON.stringify(game), before);
}

test('bundled ENABLE lookup is case insensitive and rejects absent words', () => {
  assert.equal(isWord('hello'), true);
  assert.equal(isWord('QUIZZES'), true);
  assert.equal(isWord('ZZQ'), false);
});

test('invalid opening and isolated single letter preserve all staged state; undo and retry work', () => {
  const game = stage('ZZ', [112, 113]);
  reject(game, 'ZZ');
  undoTurn(game);
  game.racks[0] = [...'CAT'];
  for (const cell of [111, 112, 113]) placeTile(game, 0, cell);
  assert.equal(endTurn(game), null);
  assert.equal(game.player, 1);
  reject(stage('A', [112]), 'A');
});

test('full horizontal and vertical extensions include committed letters', () => {
  for (const step of [1, 15]) {
    assert.equal(endTurn(stage('S', [112 + 3 * step], [[112, 'C'], [112 + step, 'A'], [112 + 2 * step, 'T']])), null);
    reject(stage('Z', [112 + 3 * step], [[112, 'C'], [112 + step, 'A'], [112 + 2 * step, 'T']]), 'CATZ');
  }
});

test('valid main word cannot conceal invalid cross words in either direction', () => {
  for (const step of [1, 15]) {
    const cross = step === 1 ? 15 : 1;
    reject(stage('CAT', [111, 111 + step, 111 + 2 * step], [[111 - cross, 'Z']]), 'ZC');
  }
});

test('single tile validates both crossing words and row edges do not wrap', () => {
  assert.equal(endTurn(stage('A', [112], [[111, 'C'], [113, 'T'], [97, 'B'], [127, 'R']])), null);
  reject(stage('A', [112], [[111, 'C'], [113, 'T'], [97, 'Z']]), 'ZA');
  assert.equal(endTurn(stage('T', [14], [[13, 'A'], [15, 'Z']])), null);
});

test('a rejected word can be extended and submitted again in the same turn', () => {
  const game = stage('CA', [111, 112]);
  game.racks[0].push('T');
  reject(game, 'CA');
  assert.equal(placeTile(game, 0, 113), true);
  assert.equal(endTurn(game), null);
  assert.equal(game.player, 1);
  assert.equal(game.turn, 2);
  assert.deepEqual(game.scores, [10, 0]);
});

test('every cross word is checked even when the main word and another cross are valid', () => {
  for (const step of [1, 15]) {
    const cross = step === 1 ? 15 : 1;
    // CAT forms CHI at its first tile and ZA at its second; only ZA is invalid.
    const game = stage('CAT', [111, 111 + step, 111 + 2 * step], [
      [111 + cross, 'H'], [111 + 2 * cross, 'I'], [111 + step - cross, 'Z'],
    ]);
    assert.equal(isWord('CHI'), true);
    reject(game, 'ZA');
  }
});
