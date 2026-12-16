# Letter Table

A small Scrabble-style browser prototype for two people sharing one computer.
No runtime dependencies. Words are checked against the bundled ENABLE dictionary.

Both players' running scores remain visible, including during handoff. Ending a
turn adds the English Scrabble values of that turn's placed letters to its
player's total. **This turn** previews those points after each placement without
changing either total. Undo clears the preview; ending or passing a turn resets
it to zero, including during handoff. Undo and passing earn no points. Only newly placed tiles score;
there are no word, square, or seven-tile bonuses. Refresh resets both scores.
Letter values: A/E/I/L/N/O/R/S/T/U = 1; D/G = 2; B/C/M/P = 3;
F/H/V/W/Y = 4; K = 5; J/X = 8; Q/Z = 10.

## Open and play

Serve this directory with any static HTTP server, for example
`python3 -m http.server 8000 --directory product` from the repository root,
then open http://localhost:8000. JavaScript modules require HTTP rather than
opening the HTML as a local file.

1. Player 1 selects one of seven tiles, then an empty board square.
2. Place more tiles if desired. **Undo this turn** returns all uncommitted tiles.
3. **End turn** checks placement and every word formed, keeps valid placed tiles and replenishes the rack. **Pass turn** also
   switches players without placing tiles.
4. Pass the computer. Player 2 presses **I'm ready** to reveal their rack.

The opening move must cover the centre star. Later moves must touch an existing
committed tile above, below, left or right. All new tiles must lie in one row or
column with no empty squares between them; existing tiles may fill the spaces.
Tiles can be staged in any order. If **End turn** rejects a move, the status
explains how to correct it; tiles stay staged and scores, racks, and the active
player are not advanced. Add missing tiles or use **Undo this turn** to rearrange.
Passing with no staged tiles is allowed, including before the opening move.
Every horizontal and vertical word touching a new tile must appear in the word
list, including cross words and extensions through existing tiles. Lookup ignores
case. An isolated opening letter is also checked; ENABLE has no one-letter words,
so the opening needs at least two letters. Invalid words are named in the status
message and do not consume the turn or change scores, bag, racks or staged tiles.

The 15×15 board starts empty. Both players draw from a shuffled bag of 98 English
letter tiles (no blanks). Tiles cannot overwrite occupied squares. When the bag
is empty, play can continue with remaining tiles or players can pass. There is
no automatic winner or game-over rule. Refresh starts over; nothing is saved.

## Code and checks

`game.mjs` holds the board, racks, bag, and turn actions. `app.mjs` connects these
to native buttons: selecting a rack tile and a board square calls `placeTile`;
rendering reads `turnScore` from the pending tiles, using the same calculation
as `endTurn` to keep the preview and awarded points consistent;
ending the turn calls `endTurn`, which uses `placementError` and then `wordError` before changing any
state. `wordError` walks both board directions through each pending tile and
checks the complete words against `dictionary.mjs`. That module loads the bundled
text once (HTTP in the browser, filesystem in Node) into a lookup set. Dictionary
loading must succeed before the game module becomes available; it never silently
accepts words if loading fails. The app displays a returned explanation or hides the next rack until the
handoff is done after a valid turn.
`style.css` provides the layout; narrow screens can scroll the board horizontally.

Run the logic checks with `node --test product/*.test.mjs`.
For browser review, check two consecutive turns, hidden racks during handoff,
keyboard selection, undo, and horizontal board scrolling on a narrow screen.
Check that the turn preview changes after each placement, clears on undo and
handoff, and leaves both players' totals visible.
Owner review is required before merge; no deployment or service changes are needed.

## Dictionary source and licence

`data/enable1.txt` is the ENABLE (Enhanced North American Benchmark Lexicon)
English word list, compiled by M. Cooper and Alan Beale. The bundled file was
provided in the repository by commit `08f0375` and is used without modification.
The upstream distribution is mirrored at
https://github.com/dolph/dictionary/blob/master/enable1.txt;
its public-domain notice is at
https://github.com/dolph/dictionary/blob/master/README.md.
ENABLE is released into the **public domain**, with no copyright restrictions
on using, modifying or redistributing the list. This notice applies to the word
list, independently of any licence for the application code.
