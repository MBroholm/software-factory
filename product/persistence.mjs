import { TURN_LIMITS } from './timer.mjs';

// One versioned save slot on this browser origin; no server or account needed.
export const SAVE_KEY = 'letter-table.saved-game.v1';

const integer = value => Number.isSafeInteger(value);
const cell = value => integer(value) && value >= 0 && value < 225;
const letter = value => typeof value === 'string' && /^[A-Z]$/.test(value);
const tile = value => value === '?' || letter(value);
const unique = values => new Set(values).size === values.length;

export function encodeSession(session) {
  const text = JSON.stringify({ version: 1, ...session });
  decodeSession(text);
  return text;
}

export function decodeSession(text) {
  const saved = JSON.parse(text);
  const game = saved?.game;
  if (saved?.version !== 1 || !game ||
      !Array.isArray(game.board) || game.board.length !== 225 || !game.board.every(value => value === null || letter(value)) ||
      !Array.isArray(game.blankCells) || !game.blankCells.every(value => cell(value) && letter(game.board[value])) || !unique(game.blankCells) ||
      !Array.isArray(game.bag) || !game.bag.every(tile) ||
      !Array.isArray(game.racks) || game.racks.length !== 2 || !game.racks.every(rack => Array.isArray(rack) && rack.length <= 7 && rack.every(tile)) ||
      ![0, 1].includes(game.player) || !integer(game.turn) || game.turn < 1 ||
      !Array.isArray(game.scores) || game.scores.length !== 2 || !game.scores.every(integer) ||
      !integer(game.scorelessTurns) || game.scorelessTurns < 0 || game.scorelessTurns > 6 ||
      !Array.isArray(game.pending) || game.pending.length > 7 ||
      !game.pending.every(value => value && cell(value.cell) && letter(value.letter) && game.board[value.cell] === value.letter) ||
      !unique(game.pending.map(value => value.cell)) ||
      game.pending.length + game.racks[game.player].length > 7 ||
      (game.result !== null && (!game.result || !['empty-rack', 'scoreless-turns'].includes(game.result.reason) ||
        ![null, 0, 1].includes(game.result.winner) || !Array.isArray(game.result.deductions) ||
        game.result.deductions.length !== 2 || !game.result.deductions.every(value => integer(value) && value >= 0))) ||
      typeof saved.handingOff !== 'boolean' || typeof saved.exchanging !== 'boolean' ||
      (saved.selected !== null && (!integer(saved.selected) || saved.selected < 0 || saved.selected >= game.racks[game.player].length)) ||
      !Array.isArray(saved.exchangeSelection) || !unique(saved.exchangeSelection) ||
      !saved.exchangeSelection.every(value => integer(value) && value >= 0 && value < game.racks[game.player].length) ||
      (!saved.exchanging && saved.exchangeSelection.length > 0) ||
      (saved.exchanging && (saved.handingOff || game.result || game.pending.length > 0 || game.bag.length < 7)) ||
      (saved.handingOff && game.result)) {
    throw new Error('Invalid or unsupported saved game.');
  }
  if ((saved.computerDifficulty !== undefined && !['easy', 'medium', 'hard'].includes(saved.computerDifficulty)) ||
      (saved.computerOpponent !== undefined && typeof saved.computerOpponent !== 'boolean') ||
      (saved.computerOpponent === true && (game.player !== 0 || saved.handingOff) && !game.result) ||
      (saved.starting !== undefined && typeof saved.starting !== 'boolean') ||
      (saved.timer !== undefined && (!saved.timer || !TURN_LIMITS.includes(saved.timer.limit) ||
        !Number.isFinite(saved.timer.remaining) || saved.timer.remaining < 0 ||
        saved.timer.remaining > saved.timer.limit * 1000))) {
    throw new Error('Invalid saved timer.');
  }
  if ((game.id !== undefined && (typeof game.id !== 'string' || !game.id.length)) ||
      (game.highestMoves !== undefined && (!Array.isArray(game.highestMoves) ||
        game.highestMoves.length !== 2 || !game.highestMoves.every(value => integer(value) && value >= 0)))) {
    throw new Error('Invalid saved statistics metadata.');
  }
  // Old snapshots have no identity. Keep their exact snapshot as a stable legacy key.
  game.id ??= `legacy:${JSON.stringify(game)}`;
  // Earlier committed move scores cannot be recovered from an old snapshot.
  game.highestMoves ??= [0, 0];
  // Check tile conservation, including blanks represented by chosen board letters.
  const counts = values => values.reduce((all, value) => (all[value] = (all[value] || 0) + 1, all), {});
  const expected = counts([...'AAAAAAAAABBCCDDDDEEEEEEEEEEEEFFGGGHHIIIIIIIIIJKLLLLMMNNNNNNOOOOOOOOPPQRRRRRRSSSSTTTTTTUUUUVVWWXYYZ??']);
  const actual = counts([...game.bag, ...game.racks.flat(), ...game.board.flatMap((value, index) => value === null ? [] : [game.blankCells.includes(index) ? '?' : value])]);
  if (Object.keys(actual).some(value => actual[value] !== expected[value]) ||
      Object.keys(expected).some(value => actual[value] !== expected[value])) {
    throw new Error('Saved game has an invalid tile inventory.');
  }
  return saved;
}
