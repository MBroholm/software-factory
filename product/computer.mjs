import { isWord } from './dictionary.mjs';
import { SIZE, placeTile, placementError, wordError, endTurn, exchangeTiles } from './game.mjs';

// Deliberately small vocabulary and no lookahead: easy play tries only two-letter
// words, in board order. The shared engine checks extensions and cross words too.
const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
const words = [...alphabet].flatMap(a => [...alphabet].map(b => a + b)).filter(isWord);

export function playComputerTurn(game, random = Math.random) {
  if (game.result || game.pending.length) return null;
  for (const word of words) {
    for (const step of [1, SIZE]) {
      for (let start = 0; start < SIZE * SIZE; start++) {
        const last = start + step;
        if (last >= game.board.length || (step === 1 && start % SIZE === SIZE - 1)) continue;
        const rack = [...game.racks[game.player]];
        const placements = [];
        let possible = true;
        for (let i = 0; i < word.length; i++) {
          const cell = start + i * step;
          const letter = word[i];
          if (game.board[cell] !== null) {
            if (game.board[cell] !== letter) possible = false;
            continue;
          }
          let index = rack.indexOf(letter);
          if (index < 0) index = rack.indexOf('?');
          if (index < 0) { possible = false; break; }
          rack.splice(index, 1);
          placements.push({ index, cell, letter });
        }
        if (!possible || !placements.length) continue;
        const trial = {
          ...game, board: [...game.board], blankCells: [...game.blankCells],
          racks: game.racks.map(rack => [...rack]), bag: [...game.bag],
          pending: [], scores: [...game.scores],
        };
        for (const { index, cell, letter } of placements) placeTile(trial, index, cell, letter);
        if (placementError(trial) || wordError(trial)) continue;
        endTurn(trial);
        Object.assign(game, trial);
        return 'Computer played a word.';
      }
    }
  }
  if (game.bag.length >= 7 && game.racks[game.player].length) {
    exchangeTiles(game, game.racks[game.player].map((_, index) => index), random);
    return 'Computer exchanged its tiles.';
  }
  endTurn(game);
  return 'Computer passed.';
}
