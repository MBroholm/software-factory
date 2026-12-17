// A deadline avoids losing time when browser interval callbacks are delayed.
export const TURN_LIMITS = [0, 30, 60, 120, 300];

export function createTimer(now = () => performance.now()) {
  let limit = 0;
  let remaining = 0;
  let deadline = null;
  return {
    configure(seconds, milliseconds = seconds * 1000) {
      limit = seconds;
      remaining = milliseconds;
      deadline = null;
    },
    start() {
      if (limit && deadline === null) deadline = now() + remaining;
    },
    pause() {
      remaining = this.snapshot().remaining;
      deadline = null;
    },
    snapshot() {
      return { limit, remaining: deadline === null ? remaining : Math.max(0, deadline - now()) };
    },
    expired() {
      return deadline !== null && now() >= deadline;
    },
  };
}
