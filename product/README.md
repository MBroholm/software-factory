# Letter Table

A small Scrabble-style browser prototype for two people sharing one computer, or one person playing an easy, medium or hard computer opponent.
No runtime dependencies. Words are checked against the bundled ENABLE dictionary.

Both players' running scores remain visible, including during handoff. Ending a
turn scores every complete word formed, including cross words and existing letters.
**This turn** previews the same calculation without changing either total.
DL/TL squares double/triple a new letter; DW/TW squares multiply the whole word
(the centre star is DW). Multiple word premiums multiply together, after letter
premiums. A new square's premium applies to each word formed through it, and
never applies again after the tile is committed. Playing seven tiles in one turn
adds 50 points. Undo and passing earn no points; undo, ending and passing clear
the preview. Starting fresh resets both scores. The preview is provisional until placement
and dictionary checks pass.
Letter values: A/E/I/L/N/O/R/S/T/U = 1; D/G = 2; B/C/M/P = 3;
F/H/V/W/Y = 4; K = 5; J/X = 8; Q/Z = 10.

## Open and play

Serve this directory with any static HTTP server, for example
`python3 -m http.server 8000 --directory product` from the repository root,
then open http://localhost:8000. JavaScript modules require HTTP rather than
opening the HTML as a local file.

Choose **Human player**, **Easy computer**, **Medium computer** or **Hard computer** before starting. The computer plays as Player 2 and replies automatically after a play, exchange, pass or timeout. Human mode retains the hidden-rack handoff. Saves retain the opponent choice; older saves load as human games.

1. Player 1 selects one of seven tiles, then an empty board square.
2. Blanks show ◇ on the rack. When placing one, enter a letter A–Z in the prompt; cancel leaves it on the rack. Blanks have a purple, dashed appearance and always score zero, even on letter premiums or in later words. Word premiums still apply to the word. Undo returns an unassigned blank so you can choose again.
3. Place more tiles if desired. **Undo this turn** returns all uncommitted tiles.
4. **End turn** checks placement and every word formed, keeps valid placed tiles and replenishes the rack. **Pass turn** also
   switches players without placing tiles.
5. To exchange instead of playing, first undo any staged tiles. Choose **Exchange tiles**, toggle one or more rack tiles, then **Confirm exchange**. **Cancel exchange** keeps the rack and turn unchanged. Exchange requires at least seven tiles in the bag, replaces only the selected tiles (including blanks), earns no points, and ends the turn. Replacements are drawn before the returned tiles are shuffled into the bag.
6. Pass the computer. Player 2 presses **I'm ready** to reveal their rack.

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

The 15×15 board starts empty. Both players draw from a shuffled bag of 100 tiles: 98 English
letter tiles and two blanks. Tiles cannot overwrite occupied squares. When the bag
is empty, play can continue with remaining tiles or players can pass. There is
an automatic ending when a player uses their last tile and cannot refill, or after six
consecutive scoreless turns (passes, exchanges, or zero-point plays). A scoring
play resets that count; rejected moves and undo do not count. Each player loses
the value of their remaining rack (blanks are zero). When a player empties their
rack, they also gain the opponent’s deduction. Adjusted totals determine the
winner or draw; negative totals are allowed. The final result stays visible and
further play is disabled. Use **Start fresh** to begin again, or save the finished game to retain its result.

## Save and resume

**Save game** stores one complete snapshot in this browser’s local storage for
this site address (origin). It includes board tiles and blank assignments, rack
and bag order, scores, player and turn, staged placements, scoreless-turn count,
final result, rack selection, exchange selection and hidden-rack handoff state.
Saving again asks before replacing the existing save. Saving is explicit; play
after saving does not update that snapshot automatically.

On returning or refreshing, choose **Load game** to resume the saved snapshot,
or **Start fresh** to begin again. Both ask before replacing the current game;
cancelling leaves it unchanged. Starting fresh keeps the saved snapshot until
you explicitly save over it. A loaded handoff keeps the next rack hidden until
**I'm ready**. Invalid saves or unavailable/full storage show an error without
replacing the current game. Saves belong to this browser profile and site address;
clearing site data removes them, and private browsing may not retain them.

## Local player statistics

The statistics panel records completed games for the two local player slots,
including games against the computer (Player 2). It shows games, wins, draws,
average final score including rack deductions, and the highest committed move
score across completed games. Unfinished games do not contribute. Player slots
are shared on this browser, rather than named player accounts.

Each new game has an identity retained by saves. After a human or computer turn
finishes a game, `app.mjs` passes it to `statistics.mjs`, which adds a completed
record only if that identity is absent. The records and duplicate detection are
saved together in a separate local-storage entry. Reloading a finished save or
finishing an earlier save of that game again keeps the first recorded result.
Start fresh keeps statistics; clearing browser site data removes them. Storage
errors display a message and do not silently replace damaged statistics. A failed
write can be retried by saving the finished game and loading it when storage works.

`game.mjs` tracks each player's highest move only after placement and dictionary
validation, before final rack deductions; saves retain these values. Older saves
have no earlier move history, so their highest-move tracking starts at zero when
loaded. Their exact snapshot supplies a stable legacy identity: repeated loads
of that same old snapshot count once, but distinct snapshots made before game
identities existed cannot be recognized as the same game.

## Local unofficial ratings

Both local player slots start at 1000. Completed human-versus-human games update
ratings using Elo with K=32 and a rounded, equal-and-opposite change. Wins count
as 1, draws as 0.5 and losses as 0. The statistics panel shows current ratings
and each slot's signed change for the displayed completed rated game.
These are local, unofficial ratings, not accounts or an online ranking.

`app.mjs` passes the opponent mode to `recordCompletedGame` in `statistics.mjs`.
The completed record stores whether it is rated; `playerRatings` replays rated
results in recording order. This uses the existing single storage write and game
identity, so re-rendering, loading a finished save or replaying an earlier save
does not rate the same game twice. Computer games and unfinished games do not
affect ratings. Existing statistics without opponent metadata remain unrated.
Start fresh preserves ratings; clearing site data removes them. No additional
store, service or dependency is needed. Storage failures show ratings as unavailable
and can be retried by loading the finished save, as with statistics.

## Computer opponents

The easy opponent tries the bundled dictionary’s two-letter words in alphabetical
order, horizontally then vertically in board order, and takes the first legal
placement. It can reuse board letters and assign blanks. This intentionally
limited search has no score optimization or lookahead, and can miss legal longer
plays. If no candidate works, it exchanges its whole rack when at least seven
tiles remain in the bag; otherwise it passes.

Medium searches the same two-letter candidates and chooses the highest-scoring
legal move found. Hard ranks them by score minus 0.6 times a remaining-rack cost
(tile values, vowel/consonant imbalance, and a credit for retained blanks), minus
0.8 times newly exposed bonus-square weights (DL 1, TL 2, DW 3, TW 5). Exposure
means an empty premium adjacent to a tile. These are simple heuristics, without
opponent-rack knowledge or lookahead; all levels can miss longer plays.

Every difficulty checks a 200 ms deadline before each candidate and stops after
at most 60,000 attempts, committing the best legal move found so far or using the
exchange/pass fallback. One in-progress candidate and committing the turn can add
small overhead; browser scheduling can also delay the reply. Saves preserve the
difficulty; previous computer saves default to easy.

`computer.mjs` stages each candidate on a copy, calls the same `placementError`
and `wordError` used by human turns (including all cross words), then commits
through `endTurn` for identical scoring, refill and game-ending rules. Fallbacks
use `exchangeTiles` or `endTurn`. `app.mjs` runs this reply before returning control
to Player 1 and restarting their timer. No service or dependency is added.

## Code and checks

`game.mjs` holds the board, racks, bag, and turn actions. Rack/bag blanks use `?`; placing one stores its chosen letter and records its position in `blankCells` for rendering, zero scoring, and undo. `app.mjs` connects these
to native buttons: selecting a rack tile and a board square calls `placeTile`;
rendering reads `turnScore` from all words touching pending tiles, using the same calculation
as `endTurn` to keep the preview and awarded points consistent;
exchange mode collects rack indices and calls `exchangeTiles`, which validates the bag threshold, selection and absence of staged placements before replacing tiles and switching players;
completed plays and exchanges call `finishTurn` to count scoreless turns and settle
final scores once; `resultMessage` supplies the winner/draw display. Ending the turn calls `endTurn`, which uses `placementError` and then `wordError` before changing any
state. The shared `formedWords` traversal walks both board directions through each pending tile,
keeps distinct board positions, and supplies both scoring and validation. `wordError`
checks the complete words against `dictionary.mjs`. That module loads the bundled
text once (HTTP in the browser, filesystem in Node) into a lookup set. Dictionary
loading must succeed before the game module becomes available; it never silently
accepts words if loading fails. The app displays a returned explanation or hides the next rack until the
handoff is done after a valid turn.
`persistence.mjs` encodes and validates a versioned snapshot, including tile
inventory. The Save button passes the game and interaction state to that module
and writes the result to local storage after any overwrite confirmation. Load
validates the stored snapshot before confirmation and replaces the current state
only after the user agrees. This single local slot needs no server or dependency.
`style.css` provides the layout; desktop board sizing reserves space for local
statistics and the collapsed instructions. Open “How to play and save” to read
the full instructions. Narrow screens can scroll the board horizontally.

Run the logic checks with `node --test product/*.test.mjs`.
For browser review, check that the board, statistics and controls fit without
scrolling at desktop viewports of 1280 × 720 and 1366 × 768 with instructions
collapsed, including setup, handoff and exchange. Check that the instructions
expand with mouse and keyboard. Also check two consecutive turns, hidden racks during handoff,
keyboard selection, undo, exchange selection/cancellation/confirmation, and horizontal board scrolling on a narrow screen.
Check that the turn preview changes after each placement, clears on undo and
handoff, and leaves both players' totals visible.
Also check Save → refresh → Load, pending blank undo after loading, exchange and
handoff restoration, finished-game loading, cancelled replacement prompts, and
browser storage denied/full.
Owner review is required before merge; no deployment or service changes are needed.

## Dictionary source and licence

`data/enable1.txt` is the ENABLE (Enhanced North American Benchmark Lexicon)
English word list, compiled by M. Cooper and Alan Beale. The bundled file was
provided in the repository by commit `08f0375` and is used without modification.
The upstream distribution is mirrored at
https://github.com/dolph/dictionary/blob/master/enable1.txt;
its public-domain notice is at
https://wordlist.aspell.net/agid-readme/.
ENABLE is released into the **public domain**, with no copyright restrictions
on using, modifying or redistributing the list. This notice applies to the word
list, independently of any licence for the application code.

## Factory task evidence

Medium/hard opponents, local statistics and local ratings were delivered through
[issues #57–59 / PRs #70–72](../evidence/issues-57-59-completion-20261217.json).
All were owner-reviewed, including visual browser acceptance, merged and labelled
Done. The statistics task included desktop-layout QA rework on the same PR.
Verification counts and final candidate identities remain in the dated record;
this documentation update does not claim another test or browser run.
