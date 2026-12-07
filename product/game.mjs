export const SIZE = 15;
const LETTERS = 'AAAAAAAAABBCCDDDDEEEEEEEEEEEEFFGGGHHIIIIIIIIIJKLLLLMMNNNNNNOOOOOOOOPPQRRRRRRSSSSTTTTTTUUUUVVWWXYYZ';

export function newGame(random = Math.random) {
  const bag = [...LETTERS];
  for (let i = bag.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [bag[i], bag[j]] = [bag[j], bag[i]];
  }
  const game = {
    board: Array(SIZE * SIZE).fill(null), bag, racks: [[], []],
    player: 0, turn: 1, pending: [],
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

export function endTurn(game) {
  refill(game, game.player);
  game.pending = [];
  game.player = 1 - game.player;
  game.turn++;
}
