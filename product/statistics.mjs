// Completed-game records keep duplicate detection and totals in one storage write.
export const STATS_KEY = 'letter-table.statistics.v1';

export function readStatistics(storage) {
  const text = storage.getItem(STATS_KEY);
  if (text === null) return [];
  const saved = JSON.parse(text);
  if (saved?.version !== 1 || !Array.isArray(saved.games) ||
      !saved.games.every(game => game && typeof game.id === 'string' && game.id.length &&
        [null, 0, 1].includes(game.winner) &&
        (game.rated === undefined || typeof game.rated === 'boolean') &&
        Array.isArray(game.scores) && game.scores.length === 2 && game.scores.every(Number.isSafeInteger) &&
        Array.isArray(game.highestMoves) && game.highestMoves.length === 2 &&
        game.highestMoves.every(value => Number.isSafeInteger(value) && value >= 0)) ||
      new Set(saved.games.map(game => game.id)).size !== saved.games.length) {
    throw new Error('Invalid local statistics.');
  }
  return saved.games;
}

export function recordCompletedGame(storage, game, computerOpponent = false) {
  const games = readStatistics(storage);
  if (game.result && !games.some(record => record.id === game.id)) {
    games.push({ id: game.id, scores: [...game.scores], winner: game.result.winner,
      highestMoves: [...game.highestMoves], rated: !computerOpponent });
    storage.setItem(STATS_KEY, JSON.stringify({ version: 1, games }));
  }
  return games;
}

export function playerStatistics(games, player) {
  return {
    games: games.length,
    wins: games.filter(game => game.winner === player).length,
    draws: games.filter(game => game.winner === null).length,
    average: games.length ? games.reduce((sum, game) => sum + game.scores[player], 0) / games.length : 0,
    highestMove: games.reduce((best, game) => Math.max(best, game.highestMoves[player]), 0),
  };
}

// Replay recorded results in completion order; legacy records lack opponent mode.
// Deriving ratings from the same records keeps updates and duplicate detection atomic.
export function playerRatings(games, gameId) {
  const ratings = [1000, 1000];
  let changes = null;
  for (const game of games) {
    if (game.rated !== true) continue;
    const expected = 1 / (1 + 10 ** ((ratings[1] - ratings[0]) / 400));
    const actual = game.winner === null ? 0.5 : game.winner === 0 ? 1 : 0;
    const delta = Math.round(32 * (actual - expected));
    const pair = [delta || 0, -delta || 0];
    ratings[0] += pair[0];
    ratings[1] += pair[1];
    if (game.id === gameId) changes = pair;
  }
  return { ratings, changes };
}
