export const SIZE = 15;
export const LETTER_VALUES = Object.freeze({
  A: 1, B: 3, C: 3, D: 2, E: 1, F: 4, G: 2, H: 4, I: 1,
  J: 8, K: 5, L: 1, M: 3, N: 1, O: 1, P: 3, Q: 10, R: 1,
  S: 1, T: 1, U: 1, V: 4, W: 4, X: 8, Y: 4, Z: 10,
});
const LETTERS = 'AAAAAAAAABBCCDDDDEEEEEEEEEEEEFFGGGHHIIIIIIIIIJKLLLLMMNNNNNNOOOOOOOOPPQRRRRRRSSSSTTTTTTUUUUVVWWXYYZ';

export function newGame(random = Math.random) {
  const bag = [...LETTERS];
  for (let i = bag.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [bag[i], bag[j]] = [bag[j], bag[i]];
  }
  const game = {
    board: Array(SIZE * SIZE).fill(null), bag, racks: [[], []],
    player: 0, turn: 1, pending: [], scores: [0, 0],
  };
  refill(game, 0);
  refill(game, 1);
  return game;
}

function refill(game, player) {
  while (game.racks[player].length < 7 && game.bag.length) {
    game.racks[player].push(game.bag.pop());
  }
}

export function placeTile(game, rackIndex, cell) {
  const rack = game.racks[game.player];
  if (!Number.isInteger(cell) || cell < 0 || cell >= game.board.length ||
      game.board[cell] !== null || !Number.isInteger(rackIndex) ||
      rackIndex < 0 || rackIndex >= rack.length) return false;
  const [letter] = rack.splice(rackIndex, 1);
  game.board[cell] = letter;
  game.pending.push({ cell, letter });
  return true;
}

export function undoTurn(game) {
  for (const { cell, letter } of game.pending) {
    game.board[cell] = null;
    game.racks[game.player].push(letter);
  }
  game.pending = [];
}

export function turnScore(game) {
  return game.pending.reduce((sum, { letter }) => sum + LETTER_VALUES[letter], 0);
}

export function endTurn(game) {
  game.scores[game.player] += turnScore(game);
  refill(game, game.player);
  game.pending = [];
  game.player = 1 - game.player;
  game.turn++;
}
