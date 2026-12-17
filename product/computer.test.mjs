import test from 'node:test';
import assert from 'node:assert/strict';
import { newGame, placeTile, endTurn } from './game.mjs';
import { playComputerTurn } from './computer.mjs';

function position(rack) {
  const game = newGame(() => 0.5);
  game.racks = [['X'], rack];
  game.player = 1;
  return game;
}

test('computer opening uses the human placement, dictionary and scoring path', () => {
  const game = position(['A', 'T']);
  const human = structuredClone(game);
  assert.equal(playComputerTurn(game), 'Computer played a word.');
  const added = game.board.flatMap((letter, cell) => letter ? [{ letter, cell }] : []);
  assert.equal(added.length, 2);
  assert.ok(game.board[112]);
  for (const { letter, cell } of added) {
    assert.ok(placeTile(human, human.racks[1].indexOf(letter), cell));
  }
  assert.equal(endTurn(human), null);
  assert.deepEqual(game, human);
});

test('computer blank assignments score zero and cross words remain legal', () => {
  const game = position(['?', 'T']);
  game.board[112] = 'A';
  const before = structuredClone(game);
  playComputerTurn(game);
  const human = structuredClone(before);
  for (let cell = 0; cell < game.board.length; cell++) {
    if (!before.board[cell] && game.board[cell]) {
      const blank = game.blankCells.includes(cell);
      assert.ok(placeTile(human, human.racks[1].indexOf(blank ? '?' : game.board[cell]), cell, game.board[cell]));
    }
  }
  assert.ok(human.pending.length);
  assert.equal(endTurn(human), null);
  assert.deepEqual(game, human);
});

test('no candidate exchanges at seven bag tiles or passes below that threshold', () => {
  for (const count of [6, 7]) {
    const game = position(Array(7).fill('Q'));
    game.bag = Array(count).fill('E');
    const board = [...game.board];
    assert.equal(playComputerTurn(game, () => 0.5), count === 7 ? 'Computer exchanged its tiles.' : 'Computer passed.');
    assert.deepEqual(game.board, board);
    assert.equal(game.player, 0);
    assert.equal(game.scorelessTurns, 1);
    assert.deepEqual(game.racks[1], Array(7).fill(count === 7 ? 'E' : 'Q'));
  }
});

test('pass can finish the game; finished games and staged turns are unchanged', () => {
  const game = position(['Q']);
  game.bag = [];
  game.scorelessTurns = 5;
  playComputerTurn(game);
  assert.equal(game.result.reason, 'scoreless-turns');
  const finished = structuredClone(game);
  assert.equal(playComputerTurn(game), null);
  assert.deepEqual(game, finished);
  const pending = position(['A', 'T']);
  placeTile(pending, 0, 112);
  const before = structuredClone(pending);
  assert.equal(playComputerTurn(pending), null);
  assert.deepEqual(pending, before);
});
