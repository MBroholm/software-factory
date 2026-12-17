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

test('medium chooses a higher scoring legal opening than easy', t => {
  t.mock.method(performance, 'now', () => 0);
  const easy = position([...'ATXZENO']);
  const medium = structuredClone(easy);
  playComputerTurn(easy);
  playComputerTurn(medium, () => 0.5, 'medium');
  assert.equal(easy.scores[1], 4);
  assert.equal(medium.scores[1], 18);
  assert.equal(medium.player, 0);
});

test('hard breaks equal scores using the remaining rack balance', t => {
  t.mock.method(performance, 'now', () => 0);
  const medium = position([...'AEINRST']);
  const hard = structuredClone(medium);
  playComputerTurn(medium, () => 0.5, 'medium');
  playComputerTurn(hard, () => 0.5, 'hard');
  assert.equal(medium.scores[1], hard.scores[1]);
  assert.equal(medium.board[112], 'E');
  assert.equal(hard.board[112], 'N'); // Leaves two vowels rather than one.
});

test('hard avoids newly exposing a double-word square at equal score and rack leave', t => {
  t.mock.method(performance, 'now', () => 0);
  const medium = position(['A', 'T']);
  medium.board[2] = 'A';
  const hard = structuredClone(medium);
  playComputerTurn(medium, () => 0.5, 'medium');
  playComputerTurn(hard, () => 0.5, 'hard');
  assert.equal(medium.scores[1], 6);
  assert.equal(hard.scores[1], 6);
  assert.deepEqual(medium.racks, hard.racks);
  assert.equal(medium.board[16], 'A'); // Exposes DW at 32.
  assert.equal(hard.board[18], 'T');
  assert.equal(hard.board[16], null);
});

test('all difficulties stop searching at the deadline without leaking staged tiles', t => {
  let calls = 0;
  t.mock.method(performance, 'now', () => calls++ * 200);
  for (const difficulty of ['easy', 'medium', 'hard']) {
    calls = 0;
    const game = position(['A', 'T']);
    const board = [...game.board];
    assert.equal(playComputerTurn(game, () => 0.5, difficulty), 'Computer exchanged its tiles.');
    assert.equal(calls, 2);
    assert.deepEqual(game.board, board);
    assert.deepEqual(game.pending, []);
    assert.equal(game.player, 0);
  }
});

test('deadline commits the best legal candidate already found', t => {
  let calls = 0;
  const clock = t.mock.method(performance, 'now', () => { calls++; return 0; });
  const easy = position(['A', 'T']);
  const medium = structuredClone(easy);
  playComputerTurn(easy, () => 0.5);
  const firstMoveCalls = calls;
  calls = 0;
  clock.mock.mockImplementation(() => ++calls > firstMoveCalls ? 200 : 0);
  assert.equal(playComputerTurn(medium, () => 0.5, 'medium'), 'Computer played a word.');
  assert.deepEqual(medium, easy);
  assert.deepEqual(medium.pending, []);
});
