import test from 'node:test';
import assert from 'node:assert/strict';
import { newGame, placeTile, endTurn, undoTurn, placementError } from './game.mjs';

function stage(cells, committed = []) {
  const game = newGame();
  game.racks[0] = [...'AAAAAAA'];
  for (const cell of committed) game.board[cell] = 'A';
  for (const cell of cells) assert.equal(placeTile(game, 0, cell), true);
  return game;
}

function rejectsWithoutMutation(game, explanation) {
  const before = JSON.stringify(game);
  assert.match(endTurn(game), explanation);
  assert.equal(JSON.stringify(game), before);
}

test('opening covers the centre, even after a pass; invalid tiles can be undone', () => {
  const game = newGame();
  endTurn(game);
  game.racks[game.player] = ['A', 'T'];
  placeTile(game, 0, 111);
  rejectsWithoutMutation(game, /centre star/);
  placeTile(game, 0, 112);
  assert.equal(endTurn(game), null);
  assert.equal(game.turn, 3);
  const invalid = stage([0]);
  rejectsWithoutMutation(invalid, /centre star/);
  undoTurn(invalid);
  assert.equal(invalid.board[0], null);
  assert.equal(invalid.racks[0].length, 7);
});

test('horizontal and vertical openings can be placed in any order', () => {
  for (const cells of [[113, 111, 112], [127, 97, 112], [112]]) {
    assert.equal(placementError(stage(cells)), null);
  }
});

test('new tiles must share one row or column', () => {
  rejectsWithoutMutation(stage([112, 113, 128]), /one row or one column/);
  rejectsWithoutMutation(stage([112, 128]), /one row or one column/);
});

test('gaps must be filled, including vertically; committed tiles may bridge them', () => {
  for (const cells of [[111, 113], [97, 127]]) {
    const game = stage(cells);
    rejectsWithoutMutation(game, /Fill every gap/);
    placeTile(game, 0, 112);
    assert.equal(placementError(game), null);
    assert.equal(placementError(stage(cells, [112])), null);
  }
});

test('later moves need an orthogonal connection, with no row wrapping', () => {
  for (const cell of [97, 111, 113, 127]) {
    assert.equal(placementError(stage([cell], [112])), null);
  }
  for (const [cells, committed] of [[[0], [112]], [[128], [112]], [[15], [14]], [[14], [15]]]) {
    rejectsWithoutMutation(stage(cells, committed), /Connect your move/);
  }
  assert.equal(placementError(stage([114, 113], [112])), null);
});

test('passing remains valid on empty and occupied boards', () => {
  for (const committed of [[], [112]]) {
    const game = stage([], committed);
    assert.equal(placementError(game), null);
    assert.equal(endTurn(game), null);
    assert.equal(game.player, 1);
    assert.deepEqual(game.scores, [0, 0]);
  }
});
