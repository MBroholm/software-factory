import test from 'node:test';
import assert from 'node:assert/strict';

class Element {
  children = [];
  listeners = {};
  classList = { add() {} };
  append(child) { this.children.push(child); }
  replaceChildren() { this.children = []; }
  setAttribute() {}
  addEventListener(event, callback) { this.listeners[event] = callback; }
  focus() {}
  get firstElementChild() { return this.children[0]; }
  click() { if (!this.disabled) this.listeners.click?.(); }
}

test('UI displays local ratings and signed changes without rerating loaded results', async () => {
  const elements = new Map();
  const values = new Map();
  const get = id => {
    if (!elements.has(id)) elements.set(id, new Element());
    return elements.get(id);
  };
  globalThis.document = { getElementById: get, createElement: () => new Element(), querySelector: () => get('game') };
  globalThis.window = {
    setInterval() {}, confirm: () => true,
    localStorage: { getItem: key => values.get(key) ?? null, setItem: (key, value) => values.set(key, value) },
  };
  try {
    await import('./app.mjs?ratings-ui');
    assert.equal(get('ratings').textContent, 'Player 1: 1000 · Player 2: 1000');
    get('opponent').value = 'human';
    get('turn-limit').value = '0';
    get('start').click();
    get('save').click(); // Earlier snapshot has the same identity.
    const earlier = new Map(values);
    for (let i = 0; i < 6; i++) {
      get('end').click();
      if (i < 5) get('ready').click();
    }
    assert.equal(get('turn').textContent, 'Game over');
    const ratings = get('ratings').textContent;
    assert.match(ratings, /Player 1: \d+ \([+-]\d+ this game\)/);
    assert.match(ratings, /Player 2: \d+ \([+-]\d+ this game\)/);
    assert.match(get('statistics').textContent, /Player 1: 1 games/);
    assert.match(get('statistics').textContent, /Player 2: 1 games/);
    get('save').click();
    get('load').click();
    assert.equal(get('ratings').textContent, ratings);
    assert.match(get('statistics').textContent, /Player 1: 1 games/);
    get('new').click();
    assert.doesNotMatch(get('ratings').textContent, /this game/);
    assert.match(get('statistics').textContent, /Player 1: 1 games/);
    // Replace only the game slot with the earlier saved snapshot.
    for (const [key, value] of earlier) values.set(key, value);
    get('load').click();
    for (let i = 0; i < 6; i++) {
      get('end').click();
      if (i < 5) get('ready').click();
    }
    assert.match(get('statistics').textContent, /Player 1: 1 games/);
    assert.equal(get('ratings').textContent, ratings);
  } finally {
    delete globalThis.window;
    delete globalThis.document;
  }
});
