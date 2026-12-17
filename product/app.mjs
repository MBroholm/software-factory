import { recordCompletedGame, playerStatistics, playerRatings } from './statistics.mjs';
import { SIZE, LETTER_VALUES, PREMIUMS, newGame, placeTile, undoTurn, endTurn, turnScore, exchangeTiles, resultMessage } from './game.mjs';

import { SAVE_KEY, encodeSession, decodeSession } from './persistence.mjs';

import { playComputerTurn } from './computer.mjs';

import { createTimer } from './timer.mjs';

const timer = createTimer();
let starting = true;
let computerOpponent = false;
let computerDifficulty = 'easy';
let game = newGame();
const el = id => document.getElementById(id);
let selected = null;
let handingOff = false;
let exchanging = false;
const exchangeSelection = new Set();

function addTileValue(button, letter, blank = false) {
  const value = document.createElement('span');
  value.className = 'tile-value';
  value.textContent = blank || letter === '?' ? 0 : LETTER_VALUES[letter];
  value.setAttribute('aria-hidden', 'true');
  button.append(value);
}

let computerMessage = '';
function finishPlayerTurn() {
  computerMessage = '';
  if (computerOpponent && game.player === 1 && !game.result) {
    computerMessage = playComputerTurn(game, Math.random, computerDifficulty) || '';
    timer.configure(timer.snapshot().limit);
    if (!game.result) timer.start();
  }
  handingOff = !computerOpponent && !game.result;
}

function render(message = 'Select a letter from your rack, then an empty square.') {
  try {
    const records = recordCompletedGame(window.localStorage, game, computerOpponent);
    const { ratings, changes } = playerRatings(records, game.result ? game.id : undefined);
    el('ratings').textContent = [0, 1].map(player =>
      `Player ${player + 1}: ${ratings[player]}${changes ? ` (${changes[player] >= 0 ? '+' : ''}${changes[player]} this game)` : ''}`
    ).join(' · ');
    el('statistics').textContent = [0, 1].map(player => {
      const stats = playerStatistics(records, player);
      return `Player ${player + 1}: ${stats.games} games, ${stats.wins} wins, ${stats.draws} draws, average score ${stats.average.toFixed(1)}, highest move ${stats.highestMove} points`;
    }).join(' · ');
  } catch {
    el('ratings').textContent = 'Local ratings unavailable; this result has not been confirmed recorded.';
    el('statistics').textContent = 'Local statistics unavailable. Browser storage may be blocked, full or damaged; this result has not been confirmed recorded. Try saving the game to retry by loading it later.';
  }
  el('timer-setup').hidden = !starting;
  renderClock();
  el('turn').textContent = game.result ? 'Game over' : `Player ${game.player + 1} · Turn ${game.turn}`;
  const bagTileCount = game.bag.length;
  el('bag').textContent = bagTileCount === 0 ? 'Bag empty' : `${bagTileCount} ${bagTileCount === 1 ? 'tile' : 'tiles'} in bag`;
  const rackTileCount = game.racks.reduce((total, rack) => total + rack.length, 0);
  el('rack-count').textContent = `${rackTileCount} ${rackTileCount === 1 ? 'tile' : 'tiles'} on racks`;
  game.scores.forEach((score, player) => {
    el(`score-${player}`).textContent = `Player ${player + 1}: ${score} points`;
  });
  el('turn-score').textContent = `This turn: ${turnScore(game)} points`;
  el('status').textContent = resultMessage(game) || (computerMessage ? `${computerMessage} Your turn.` : message);
  computerMessage = '';
  el('board').replaceChildren();
  game.board.forEach((letter, cell) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'square';
    const blank = game.blankCells.includes(cell);
    if (blank) button.classList.add('blank');
    if (letter) button.classList.add('tile');
    if (game.pending.some(tile => tile.cell === cell)) button.classList.add('pending');
    const premium = PREMIUMS[cell];
    if (!letter && premium !== '..') button.classList.add(premium);
    button.textContent = letter || (cell === 112 ? '☆' : premium === '..' ? '' : premium);
    if (letter) addTileValue(button, letter, blank);
    button.setAttribute('aria-label', `Row ${Math.floor(cell / SIZE) + 1}, column ${cell % SIZE + 1}: ${letter ? `${blank ? `Blank as ${letter}` : letter}, ${blank ? 0 : LETTER_VALUES[letter]} points` : `empty${premium === '..' ? '' : `, ${premium}`}`}`);
    button.disabled = !!game.result || starting || handingOff || exchanging || letter !== null;
    button.addEventListener('click', () => {
      if (selected === null) {
        el('status').textContent = 'Select a letter from your rack first.';
        return;
      }
      let chosenLetter;
      if (game.racks[game.player][selected] === '?') {
        const answer = window.prompt('Choose a letter for this blank (A–Z):');
        if (answer === null) return;
        chosenLetter = answer.trim();
        if (!/^[A-Za-z]$/.test(chosenLetter)) {
          el('status').textContent = 'Enter one letter from A to Z for the blank. Select an empty square to try again.';
          return;
        }
      }
      if (expireTurn()) return;
      if (placeTile(game, selected, cell, chosenLetter)) {
        selected = null;
        render('Tile placed. Select another letter or end your turn.');
      }
    });
    el('board').append(button);
  });
  el('rack').replaceChildren();
  if (!handingOff) game.racks[game.player].forEach((letter, index) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = letter === '?' ? 'rack-tile blank' : 'rack-tile';
    button.disabled = !!game.result || starting;
    button.textContent = letter === '?' ? '◇' : letter;
    addTileValue(button, letter);
    button.setAttribute('aria-label', `Tile ${index + 1}: ${letter === '?' ? 'Blank' : letter}, ${letter === '?' ? 0 : LETTER_VALUES[letter]} points`);
    button.setAttribute('aria-pressed', String(exchanging ? exchangeSelection.has(index) : selected === index));
    button.addEventListener('click', () => {
      if (exchanging) {
        if (exchangeSelection.has(index)) exchangeSelection.delete(index);
        else exchangeSelection.add(index);
        [...el('rack').children].forEach((tile, i) => tile.setAttribute('aria-pressed', String(exchangeSelection.has(i))));
        el('exchange-confirm').disabled = !!game.result || exchangeSelection.size === 0;
        el('status').textContent = `${exchangeSelection.size} tiles selected for exchange.`;
        return;
      }
      selected = selected === index ? null : index;
      // Keep focus on the rack button while updating selection.
      [...el('rack').children].forEach((tile, i) => tile.setAttribute('aria-pressed', String(i === selected)));
      el('status').textContent = selected === null ? 'Selection cleared.' : `${letter === '?' ? 'Blank' : letter} selected. Choose an empty square.`;
    });
    el('rack').append(button);
  });
  el('rack-title').textContent = handingOff ? 'Tiles hidden' : `Player ${game.player + 1}'s tiles`;
  el('undo').disabled = !!game.result || starting || handingOff || exchanging || game.pending.length === 0;
  el('end').disabled = !!game.result || starting || handingOff || exchanging;
  el('exchange').disabled = !!game.result || starting || handingOff || game.pending.length > 0 || game.bag.length < 7;
  el('exchange').hidden = exchanging;
  el('exchange-confirm').hidden = !exchanging;
  el('exchange-confirm').disabled = !!game.result || exchangeSelection.size === 0;
  el('exchange-cancel').hidden = !exchanging;
  el('end').textContent = game.pending.length ? 'End turn' : 'Pass turn';
  el('handoff').hidden = !handingOff;
  el('handoff-title').textContent = `Player ${game.player + 1}, your turn`;
}

el('undo').addEventListener('click', () => {
  undoTurn(game);
  selected = null;
  render('This turn’s tiles returned to your rack.');
});
el('end').addEventListener('click', () => {
  const error = endTurn(game);
  if (error) {
    el('status').textContent = error;
    return;
  }
  timer.pause();
  selected = null;
  finishPlayerTurn();
  render('Turn finished. Pass the computer to the next player.');
  if (handingOff) el('ready').focus();
});
el('exchange').addEventListener('click', () => {
  exchanging = true;
  selected = null;
  exchangeSelection.clear();
  render('Select rack tiles to exchange, then confirm. At least seven tiles must remain in the bag.');
  el('rack').firstElementChild?.focus();
});
el('exchange-cancel').addEventListener('click', () => {
  exchanging = false;
  exchangeSelection.clear();
  render('Exchange cancelled. Select a tile to play.');
  el('exchange').focus();
});
el('exchange-confirm').addEventListener('click', () => {
  const error = exchangeTiles(game, [...exchangeSelection]);
  if (error) {
    el('status').textContent = error;
    return;
  }
  exchanging = false;
  exchangeSelection.clear();
  timer.pause();
  selected = null;
  finishPlayerTurn();
  render('Tiles exchanged. Pass the computer to the next player.');
  if (handingOff) el('ready').focus();
});
el('ready').addEventListener('click', () => {
  handingOff = false;
  timer.configure(timer.snapshot().limit);
  timer.start();
  render();
  (el('rack').firstElementChild || el('end')).focus();
});
// Persistence is explicit: ordinary play never overwrites the saved slot.
function session() {
  return { computerOpponent, computerDifficulty, game, selected, handingOff, exchanging, exchangeSelection: [...exchangeSelection], starting, timer: timer.snapshot() };
}

el('save').addEventListener('click', () => {
  try {
    if (window.localStorage.getItem(SAVE_KEY) !== null &&
        !window.confirm('Replace the saved game with the current game?')) return;
    window.localStorage.setItem(SAVE_KEY, encodeSession(session()));
    el('status').textContent = 'Game saved on this browser. You can load it after refreshing or returning later.';
  } catch {
    el('status').textContent = 'Could not save the game. Browser storage may be blocked or full. Your current game is unchanged.';
  }
});
el('load').addEventListener('click', () => {
  try {
    const text = window.localStorage.getItem(SAVE_KEY);
    if (text === null) {
      el('status').textContent = 'No saved game on this browser. Choose Start fresh or continue playing.';
      return;
    }
    const saved = decodeSession(text);
    if (!window.confirm('Replace the current game with the saved game? Unsaved progress will be lost.')) return;
    timer.configure(saved.timer?.limit || 0, saved.timer?.remaining || 0);
    starting = saved.starting ?? false;
    el('turn-limit').value = String(saved.timer?.limit || 0);
    if (!starting && !saved.handingOff && !saved.game.result) timer.start();
    game = saved.game;
    computerOpponent = saved.computerOpponent ?? false;
    computerMessage = '';
    computerDifficulty = saved.computerDifficulty ?? 'easy';
    el('opponent').value = computerOpponent ? (computerDifficulty === 'easy' ? 'computer' : computerDifficulty) : 'human';
    selected = saved.selected;
    handingOff = saved.handingOff;
    exchanging = saved.exchanging;
    exchangeSelection.clear();
    saved.exchangeSelection.forEach(index => exchangeSelection.add(index));
    render('Saved game loaded. Continue your turn.');
    if (handingOff) el('ready').focus();
  } catch {
    el('status').textContent = 'Could not load the saved game. Storage may be unavailable, or the save is damaged or unsupported. Your current game is unchanged.';
  }
});
el('new').addEventListener('click', () => {
  if (!window.confirm('Start fresh and replace the current game? Unsaved progress will be lost. The saved game will remain until you save over it.')) return;
  timer.configure(0);
  starting = true;
  el('turn-limit').value = '0';
  computerOpponent = false;
  computerMessage = '';
  el('opponent').value = 'human';
  game = newGame();
  selected = null;
  handingOff = false;
  exchanging = false;
  exchangeSelection.clear();
  render('New game started. Your saved game has been kept.');
});
try {
  render(window.localStorage.getItem(SAVE_KEY) === null
    ? 'Choose a time limit or No limit, then Start game. Save game keeps your progress on this browser.'
    : 'A saved game is available. Choose Load game to resume it, Start fresh, or play this new game.');
} catch {
  render('Browser storage is unavailable. You can play, but saving and loading may not work.');
}

function renderClock() {
  const { limit, remaining } = timer.snapshot();
  const seconds = Math.ceil(remaining / 1000);
  el('countdown').textContent = !limit ? 'No turn timer' : starting ? 'Timer ready' : game.result ? 'Timer stopped' : handingOff ? 'Timer paused until ready' : `Time left: ${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
}

function expireTurn() {
  if (starting || handingOff || game.result || !timer.expired()) return false;
  timer.pause();
  undoTurn(game);
  endTurn(game);
  selected = null;
  exchanging = false;
  exchangeSelection.clear();
  finishPlayerTurn();
  render('Time expired. Staged tiles returned; turn passed. Pass the computer to the next player.');
  if (handingOff) el('ready').focus();
  return true;
}

el('start').addEventListener('click', () => {
  computerOpponent = ['computer', 'medium', 'hard'].includes(el('opponent').value);
  computerDifficulty = ['medium', 'hard'].includes(el('opponent').value) ? el('opponent').value : 'easy';
  timer.configure(Number(el('turn-limit').value));
  starting = false;
  timer.start();
  render();
});
// Enforce expiry before a late click can commit a move, even in a throttled tab.
document.querySelector('.game').addEventListener('click', event => {
  if (expireTurn()) {
    event.preventDefault();
    event.stopImmediatePropagation();
  }
}, true);
window.setInterval(() => {
  if (!expireTurn()) renderClock();
}, 200);
