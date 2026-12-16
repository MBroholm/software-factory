// Load the same bundled list in the browser and in Node's logic tests.
const source = new URL('./data/enable1.txt', import.meta.url);
let text;
if (source.protocol === 'file:') {
  const { readFile } = await import('node:fs/promises');
  text = await readFile(source, 'utf8');
} else {
  const response = await fetch(source);
  if (!response.ok) throw new Error(`Cannot load dictionary: HTTP ${response.status}`);
  text = await response.text();
}
const words = new Set(text.trim().toUpperCase().split(/\s+/));
export const isWord = word => words.has(word.toUpperCase());
