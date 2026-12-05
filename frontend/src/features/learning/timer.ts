/**
 * Study time helpers that strictly separate estimated time (minutes)
 * from actual measured study time (seconds).
 */

export function formatDurationSeconds(totalSeconds: number): string {
  const safe = Math.max(0, Math.floor(totalSeconds));
  const minutes = Math.floor(safe / 60);
  const seconds = safe % 60;
  if (minutes === 0) {
    return `${seconds}초`;
  }
  return `${minutes}분 ${seconds}초`;
}

export function formatEstimatedMinutes(minutes: number): string {
  const safe = Math.max(0, Math.round(minutes));
  return `${safe}분 (예상)`;
}

export type StudyTimer = {
  start: () => void;
  stop: () => number;
  elapsedSeconds: () => number;
  reset: () => void;
};

export function createStudyTimer(now: () => number = () => Date.now()): StudyTimer {
  let startedAt: number | null = null;
  let accumulatedMs = 0;

  return {
    start() {
      if (startedAt === null) {
        startedAt = now();
      }
    },
    stop() {
      if (startedAt !== null) {
        accumulatedMs += Math.max(0, now() - startedAt);
        startedAt = null;
      }
      return Math.floor(accumulatedMs / 1000);
    },
    elapsedSeconds() {
      const running = startedAt === null ? 0 : Math.max(0, now() - startedAt);
      return Math.floor((accumulatedMs + running) / 1000);
    },
    reset() {
      startedAt = null;
      accumulatedMs = 0;
    },
  };
}
