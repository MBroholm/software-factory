import test from 'node:test';
import assert from 'node:assert/strict';
import { SAVE_KEY, decodeSession } from './persistence.mjs';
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


test('computer mode replies automatically and survives save/load and timed expiry', async t => {
  const elements = new Map();
  const get = id => {
    if (!elements.has(id)) elements.set(id, new Element());
    return elements.get(id);
  };
  let saved;
  let tick;
  let now = 0;
  t.mock.method(performance, 'now', () => now);
  globalThis.document = { getElementById: get, createElement: () => new Element(), querySelector: () => get('game') };
  globalThis.window = {
    setInterval(callback) { tick = callback; }, confirm: () => true,
    localStorage: { getItem: () => saved ?? null, setItem(key, value) { saved = value; } },
  };
  try {
    await import('./app.mjs?computer-ui');
    get('opponent').value = 'computer';
    get('turn-limit').value = '30';
    get('start').click();
    get('end').click();
    assert.equal(get('turn').textContent, 'Player 1 · Turn 3');
    assert.equal(get('handoff').hidden, true);
    assert.match(get('status').textContent, /Computer/);
    get('save').click();
    assert.equal(decodeSession(saved).computerOpponent, true);
    get('new').click();
    get('load').click();
    assert.equal(get('opponent').value, 'computer');
    for (const difficulty of ['medium', 'hard']) {
      get('new').click();
      get('opponent').value = difficulty;
      get('turn-limit').value = '30';
      get('start').click();
      get('end').click();
      assert.equal(get('turn').textContent, 'Player 1 · Turn 3');
      get('save').click();
      assert.equal(decodeSession(saved).computerDifficulty, difficulty);
      get('new').click();
      get('load').click();
      assert.equal(get('opponent').value, difficulty);
    }
    now += 30000;
    tick();
    assert.equal(get('turn').textContent, 'Player 1 · Turn 5');
    assert.equal(get('countdown').textContent, 'Time left: 0:30');
    assert.equal(get('handoff').hidden, true);
  } finally {
    delete globalThis.window;
    delete globalThis.document;
  }
});
