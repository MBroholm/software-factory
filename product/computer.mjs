import { isWord } from './dictionary.mjs';
import { SIZE, LETTER_VALUES, PREMIUMS, turnScore, placeTile, placementError, wordError, endTurn, exchangeTiles } from './game.mjs';

// Deliberately small vocabulary and no lookahead: easy play tries only two-letter
// words, in board order. The shared engine checks extensions and cross words too.
const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
const words = [...alphabet].flatMap(a => [...alphabet].map(b => a + b)).filter(isWord);

export const THINKING_LIMIT_MS = 200;
const MAX_ATTEMPTS = 60000;

function neighbours(cell) {
  return [cell - SIZE, cell + SIZE,
    ...(cell % SIZE ? [cell - 1] : []),
    ...(cell % SIZE < SIZE - 1 ? [cell + 1] : [])]
    .filter(other => other >= 0 && other < SIZE * SIZE);
}

// Charge for newly accessible premiums, rather than already exposed squares.
function exposure(game) {
  return game.board.reduce((total, letter, cell) => total +
    (letter === null && neighbours(cell).some(other => game.board[other] !== null)
      ? ({ DL: 1, TL: 2, DW: 3, TW: 5 }[PREMIUMS[cell]] || 0) : 0), 0);
}

function rackCost(rack) {
  const vowels = rack.filter(letter => 'AEIOU'.includes(letter)).length;
  return rack.reduce((cost, letter) => cost + (letter === '?' ? -4 : LETTER_VALUES[letter]), 0)
    + Math.abs(vowels - (rack.length - vowels));
}

export function playComputerTurn(game, random = Math.random, difficulty = 'easy') {
  if (game.result || game.pending.length) return null;
  const deadline = performance.now() + THINKING_LIMIT_MS;
  let attempts = 0;
  let best = null;
  let bestValue = -Infinity;
  const initialExposure = difficulty === 'hard' ? exposure(game) : 0;
  search: for (const word of words) {
    for (const step of [1, SIZE]) {
      for (let start = 0; start < SIZE * SIZE; start++) {
        if (++attempts > MAX_ATTEMPTS || performance.now() >= deadline) break search;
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
        const score = turnScore(trial);
        const value = score - (difficulty === 'hard'
          ? 0.6 * rackCost(trial.racks[trial.player]) + 0.8 * (exposure(trial) - initialExposure) : 0);
        if (value > bestValue) {
          best = trial;
          bestValue = value;
        }
        if (difficulty === 'easy') break search;
      }
    }
  }
  if (best) {
    endTurn(best);
    Object.assign(game, best);
    return 'Computer played a word.';
  }
  if (game.bag.length >= 7 && game.racks[game.player].length) {
    exchangeTiles(game, game.racks[game.player].map((_, index) => index), random);
    return 'Computer exchanged its tiles.';
  }
  endTurn(game);
  return 'Computer passed.';
}
