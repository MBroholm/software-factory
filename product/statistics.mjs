// Completed-game records keep duplicate detection and totals in one storage write.
export const STATS_KEY = 'letter-table.statistics.v1';

export function readStatistics(storage) {
  const text = storage.getItem(STATS_KEY);
  if (text === null) return [];
  const saved = JSON.parse(text);
  if (saved?.version !== 1 || !Array.isArray(saved.games) ||
      !saved.games.every(game => game && typeof game.id === 'string' && game.id.length &&
        [null, 0, 1].includes(game.winner) &&
        Array.isArray(game.scores) && game.scores.length === 2 && game.scores.every(Number.isSafeInteger) &&
        Array.isArray(game.highestMoves) && game.highestMoves.length === 2 &&
        game.highestMoves.every(value => Number.isSafeInteger(value) && value >= 0)) ||
      new Set(saved.games.map(game => game.id)).size !== saved.games.length) {
    throw new Error('Invalid local statistics.');
  }
  return saved.games;
}

export function recordCompletedGame(storage, game) {
  const games = readStatistics(storage);
  if (game.result && !games.some(record => record.id === game.id)) {
    games.push({ id: game.id, scores: [...game.scores], winner: game.result.winner,
      highestMoves: [...game.highestMoves] });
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
