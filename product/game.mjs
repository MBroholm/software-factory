import { isWord } from './dictionary.mjs';

export const SIZE = 15;
export const LETTER_VALUES = Object.freeze({
  A: 1, B: 3, C: 3, D: 2, E: 1, F: 4, G: 2, H: 4, I: 1,
  J: 8, K: 5, L: 1, M: 3, N: 1, O: 1, P: 3, Q: 10, R: 1,
  S: 1, T: 1, U: 1, V: 4, W: 4, X: 8, Y: 4, Z: 10,
});
// Standard board, reflected across its centre; the centre is double word.
export const PREMIUMS = Object.freeze([
  'TW .. .. DL .. .. .. TW .. .. .. DL .. .. TW',
  '.. DW .. .. .. TL .. .. .. TL .. .. .. DW ..',
  '.. .. DW .. .. .. DL .. DL .. .. .. DW .. ..',
  'DL .. .. DW .. .. .. DL .. .. .. DW .. .. DL',
  '.. .. .. .. DW .. .. .. .. .. DW .. .. .. ..',
  '.. TL .. .. .. TL .. .. .. TL .. .. .. TL ..',
  '.. .. DL .. .. .. DL .. DL .. .. .. DL .. ..',
  'TW .. .. DL .. .. .. DW .. .. .. DL .. .. TW',
  '.. .. DL .. .. .. DL .. DL .. .. .. DL .. ..',
  '.. TL .. .. .. TL .. .. .. TL .. .. .. TL ..',
  '.. .. .. .. DW .. .. .. .. .. DW .. .. .. ..',
  'DL .. .. DW .. .. .. DL .. .. .. DW .. .. DL',
  '.. .. DW .. .. .. DL .. DL .. .. .. DW .. ..',
  '.. DW .. .. .. TL .. .. .. TL .. .. .. DW ..',
  'TW .. .. DL .. .. .. TW .. .. .. DL .. .. TW',
].flatMap(row => row.split(' ')));

const LETTERS = 'AAAAAAAAABBCCDDDDEEEEEEEEEEEEFFGGGHHIIIIIIIIIJKLLLLMMNNNNNNOOOOOOOOPPQRRRRRRSSSSTTTTTTUUUUVVWWXYYZ';

export function newGame(random = Math.random) {
  const bag = [...LETTERS, '?', '?'];
  for (let i = bag.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [bag[i], bag[j]] = [bag[j], bag[i]];
  }
  const game = {
    id: globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random()}-${Math.random()}`,
    highestMoves: [0, 0],
    board: Array(SIZE * SIZE).fill(null), blankCells: [], bag, racks: [[], []],
    player: 0, turn: 1, pending: [], scores: [0, 0], scorelessTurns: 0, result: null,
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

export function placeTile(game, rackIndex, cell, chosenLetter) {
  if (game.result) return false;
  const rack = game.racks[game.player];
  if (!Number.isInteger(cell) || cell < 0 || cell >= game.board.length ||
      game.board[cell] !== null || !Number.isInteger(rackIndex) ||
      rackIndex < 0 || rackIndex >= rack.length) return false;
  const blank = rack[rackIndex] === '?';
  if (blank && (typeof chosenLetter !== 'string' || !/^[A-Za-z]$/.test(chosenLetter))) return false;
  const [tile] = rack.splice(rackIndex, 1);
  const letter = blank ? chosenLetter.toUpperCase() : tile;
  if (blank) game.blankCells.push(cell);
  game.board[cell] = letter;
  game.pending.push({ cell, letter });
  return true;
}

export function undoTurn(game) {
  if (game.result) return;
  for (const { cell, letter } of game.pending) {
    game.board[cell] = null;
    const blank = game.blankCells.includes(cell);
    game.racks[game.player].push(blank ? '?' : letter);
    game.blankCells = game.blankCells.filter(other => other !== cell);
  }
  game.pending = [];
}

export function turnScore(game) {
  const pending = new Set(game.pending.map(tile => tile.cell));
  let total = 0;
  for (const cells of formedWords(game)) {
    let letters = 0;
    let multiplier = 1;
    for (const cell of cells) {
      const premium = pending.has(cell) ? PREMIUMS[cell] : '..';
      letters += (game.blankCells.includes(cell) ? 0 : LETTER_VALUES[game.board[cell]]) * (premium === 'DL' ? 2 : premium === 'TL' ? 3 : 1);
      multiplier *= premium === 'DW' ? 2 : premium === 'TW' ? 3 : 1;
    }
    total += letters * multiplier;
  }
  return total + (game.pending.length === 7 ? 50 : 0);
}

// Pending tiles may be arranged in any order; validate the completed move.
// Return an actionable explanation, or null when the turn can be committed.
export function placementError(game) {
  if (!game.pending.length) return null; // Passing remains legal.
  const cells = game.pending.map(tile => tile.cell);
  const pending = new Set(cells);
  const sameRow = cells.every(cell => Math.floor(cell / SIZE) === Math.floor(cells[0] / SIZE));
  const sameColumn = cells.every(cell => cell % SIZE === cells[0] % SIZE);
  if (!sameRow && !sameColumn) {
    return 'Place all new tiles in one row or one column. Use Undo this turn to rearrange them.';
  }
  const step = sameRow ? 1 : SIZE;
  for (let cell = Math.min(...cells); cell <= Math.max(...cells); cell += step) {
    if (game.board[cell] === null) {
      return 'Fill every gap between your tiles in that row or column, or use Undo this turn to rearrange them.';
    }
  }
  const hasCommittedTiles = game.board.some((letter, cell) => letter !== null && !pending.has(cell));
  if (!hasCommittedTiles) {
    if (!pending.has(Math.floor(SIZE * SIZE / 2))) {
      return 'The opening move must cover the centre star. Add a tile there or use Undo this turn to start again.';
    }
  } else {
    const connected = cells.some(cell => {
      const row = Math.floor(cell / SIZE);
      const column = cell % SIZE;
      const neighbours = [];
      if (row > 0) neighbours.push(cell - SIZE);
      if (row < SIZE - 1) neighbours.push(cell + SIZE);
      if (column > 0) neighbours.push(cell - 1);
      if (column < SIZE - 1) neighbours.push(cell + 1);
      return neighbours.some(other => game.board[other] !== null && !pending.has(other));
    });
    if (!connected) {
      return 'Connect your move to an existing tile directly above, below, left or right. Use Undo this turn to rearrange it.';
    }
  }
  return null;
}

// Only words touching a newly placed tile are formed by this move.
function formedWords(game) {
  const words = new Map();
  for (const { cell } of game.pending) {
    let hasWord = false;
    for (const step of [1, SIZE]) {
      const neighbour = (position, direction) => {
        const next = position + direction * step;
        if (next < 0 || next >= SIZE * SIZE ||
            (step === 1 && Math.floor(next / SIZE) !== Math.floor(position / SIZE))) return null;
        return game.board[next] === null ? null : next;
      };
      let start = cell;
      while (neighbour(start, -1) !== null) start = neighbour(start, -1);
      const cells = [start];
      let position = start;
      while (neighbour(position, 1) !== null) {
        position = neighbour(position, 1);
        cells.push(position);
      }
      if (cells.length > 1) {
        words.set(`${step}:${start}`, cells);
        hasWord = true;
      }
    }
    if (!hasWord) words.set(`single:${cell}`, [cell]);
  }
  return [...words.values()];
}

export function wordError(game) {
  const words = new Set(formedWords(game).map(cells => cells.map(cell => game.board[cell]).join('')));
  const invalid = [...words].filter(word => !isWord(word));
  return invalid.length ? `Not in the dictionary: ${invalid.join(', ')}. Add tiles or use Undo this turn to rearrange them.` : null;
}

function finishTurn(game, score) {
  game.scorelessTurns = score === 0 ? game.scorelessTurns + 1 : 0;
  const emptied = game.bag.length === 0 && game.racks[game.player].length === 0;
  if (emptied || game.scorelessTurns >= 6) {
    const deductions = game.racks.map(rack => rack.reduce((sum, tile) => sum + (LETTER_VALUES[tile] || 0), 0));
    game.scores = game.scores.map((total, player) => total - deductions[player]);
    if (emptied) game.scores[game.player] += deductions[1 - game.player];
    game.result = {
      reason: emptied ? 'empty-rack' : 'scoreless-turns', deductions,
      winner: game.scores[0] === game.scores[1] ? null : game.scores[0] > game.scores[1] ? 0 : 1,
    };
    return;
  }
  game.player = 1 - game.player;
  game.turn++;
}

export function resultMessage(game) {
  if (!game.result) return '';
  const ending = game.result.reason === 'empty-rack' ? 'The bag and a rack are empty.' : 'Six consecutive scoreless turns.';
  const outcome = game.result.winner === null ? 'Draw!' : `Player ${game.result.winner + 1} wins!`;
  return `Game over. ${ending} ${outcome} Final scores: Player 1: ${game.scores[0]}, Player 2: ${game.scores[1]}.`;
}

export function endTurn(game) {
  if (game.result) return 'The game is over. Choose Start fresh to begin a new game.';
  const error = placementError(game) || wordError(game);
  if (error) return error;
  const score = turnScore(game);
  game.highestMoves ??= [0, 0];
  game.highestMoves[game.player] = Math.max(game.highestMoves[game.player], score);
  game.scores[game.player] += score;
  refill(game, game.player);
  game.pending = [];
  finishTurn(game, score);
  return null;
}

// Draw replacements before returning tiles so none can be redrawn immediately.
export function exchangeTiles(game, indices, random = Math.random) {
  if (game.result) return 'The game is over. Choose Start fresh to begin a new game.';
  if (game.pending.length) return 'Undo this turn before exchanging tiles.';
  if (game.bag.length < 7) return 'At least seven tiles must remain in the bag to exchange.';
  const rack = game.racks[game.player];
  if (!Array.isArray(indices) || !indices.length || new Set(indices).size !== indices.length ||
      indices.some(index => !Number.isInteger(index) || index < 0 || index >= rack.length)) {
    return 'Select at least one rack tile to exchange.';
  }
  const returned = indices.map(index => rack[index]);
  for (const index of indices) rack[index] = game.bag.pop();
  game.bag.push(...returned);
  for (let i = game.bag.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [game.bag[i], game.bag[j]] = [game.bag[j], game.bag[i]];
  }
  finishTurn(game, 0);
  return null;
}
