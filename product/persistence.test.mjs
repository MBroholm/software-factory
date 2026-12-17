import test from 'node:test';
import assert from 'node:assert/strict';
import { newGame, placeTile, undoTurn, endTurn, exchangeTiles } from './game.mjs';
import { SAVE_KEY, encodeSession, decodeSession } from './persistence.mjs';

const session = game => ({ game, selected: null, handingOff: false, exchanging: false, exchangeSelection: [] });
const roundTrip = value => {
  const loaded = decodeSession(encodeSession(value));
  assert.deepEqual(loaded, { version: 1, ...value });
  return loaded;
};

test('complete save preserves pending blanks, bag order, undo and future draws', () => {
  const game = newGame(() => 0.999);
  assert.equal(game.racks[0][0], '?');
  placeTile(game, 0, 112, 'A');
  const loaded = roundTrip(session(game));
  assert.notEqual(loaded.game, game);
  undoTurn(game);
  undoTurn(loaded.game);
  assert.deepEqual(loaded.game, game);
  exchangeTiles(game, [0, 2], () => 0.5);
  exchangeTiles(loaded.game, [0, 2], () => 0.5);
  assert.deepEqual(loaded.game, game);
});

test('saves handoff, selected exchange tiles and final result without settling twice', () => {
  const game = newGame();
  endTurn(game);
  roundTrip({ ...session(game), handingOff: true });
  roundTrip({ ...session(game), exchanging: true, exchangeSelection: [0, 4] });
  for (let i = 0; i < 5; i++) endTurn(game);
  const loaded = roundTrip(session(game));
  const before = structuredClone(loaded.game);
  assert.ok(endTurn(loaded.game));
  assert.deepEqual(loaded.game, before);
});

test('rejects malformed, unsupported and inconsistent saves', () => {
  for (const text of ['{', 'null', '{}', '{"version":2}']) assert.throws(() => decodeSession(text));
  for (const mutate of [
    value => value.game.board.pop(),
    value => value.game.bag.pop(),
    value => value.game.pending.push({ cell: 112, letter: 'A' }),
    value => value.game.blankCells.push(112),
    value => value.game.scores[0] = null,
    value => value.exchangeSelection.push(99),
  ]) {
    const value = session(newGame());
    mutate(value);
    assert.throws(() => decodeSession(JSON.stringify({ version: 1, ...value })));
  }
});

// Native-button wiring with a small DOM stand-in, without browser dependencies.
class Element {
  children = [];
  listeners = {};
  classList = { add() {} };
  attributes = {};
  append(child) { this.children.push(child); }
  replaceChildren() { this.children = []; }
  setAttribute(key, value) { this.attributes[key] = value; }
  addEventListener(event, callback) { this.listeners[event] = callback; }
  focus() {}
  get firstElementChild() { return this.children[0]; }
  click() { if (!this.disabled) this.listeners.click?.(); }
}

test('UI save/load/fresh confirmations, refresh recovery, and storage failures', async () => {
  const elements = new Map();
  const get = id => {
    if (!elements.has(id)) elements.set(id, new Element());
    return elements.get(id);
  };
  const storage = new Map();
  let confirmed = true;
  let prompts = 0;
  let unavailable = false;
  globalThis.document = { getElementById: get, createElement: () => new Element() };
  globalThis.window = {
    localStorage: {
      getItem(key) { if (unavailable) throw Error(); return storage.get(key) ?? null; },
      setItem(key, value) { if (unavailable) throw Error(); storage.set(key, value); },
    },
    confirm() { prompts++; return confirmed; },
  };
  try {
    await import('./app.mjs?save-test');
    get('end').click();
    get('save').click();
    const saved = storage.get(SAVE_KEY);
    assert.equal(decodeSession(saved).handingOff, true);
    assert.equal(prompts, 0);
    confirmed = false;
    get('new').click();
    assert.equal(get('handoff').hidden, false);
    get('ready').click();
    get('save').click();
    assert.equal(storage.get(SAVE_KEY), saved);
    get('load').click();
    assert.equal(get('handoff').hidden, true);
    confirmed = true;
    get('load').click();
    assert.equal(get('handoff').hidden, false);
    get('new').click();
    assert.equal(get('turn').textContent, 'Player 1 · Turn 1');
    assert.equal(storage.get(SAVE_KEY), saved);
    elements.clear();
    await import('./app.mjs?refresh-test');
    assert.match(get('status').textContent, /saved game is available/);
    get('load').click();
    assert.equal(get('turn').textContent, 'Player 2 · Turn 2');
    assert.equal(get('handoff').hidden, false);
    storage.set(SAVE_KEY, '{bad');
    get('load').click();
    assert.match(get('status').textContent, /Could not load/);
    assert.equal(get('turn').textContent, 'Player 2 · Turn 2');
    unavailable = true;
    get('save').click();
    assert.match(get('status').textContent, /Could not save/);
    get('load').click();
    assert.match(get('status').textContent, /Could not load/);
  } finally {
    delete globalThis.window;
    delete globalThis.document;
  }
});
