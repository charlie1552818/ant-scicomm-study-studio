import type { PracticeState } from '../types/study';
export type { ThemeMode } from './themeSchedule';
import { applyThemeToDom, loadEffectiveTheme, type ThemeMode } from './themeSchedule';

const PRACTICE_KEY = 'ant-scicomm-study-practice-v1';

export function loadTheme(): ThemeMode {
  return loadEffectiveTheme().theme;
}

export function saveTheme(theme: ThemeMode): void {
  applyThemeToDom(theme);
}

export function createEmptyPracticeState(): PracticeState {
  return {
    doneKeys: {},
    bookmarkedKeys: {},
    selectedOptions: {},
    submittedKeys: {},
    selfNotes: {},
    selfDrafts: {},
    selfRatings: {},
    srsNextDue: {},
    srsStreak: {},
    attemptHistory: {},
    paperRounds: {},
    paperSubmissions: [],
  };
}

export function loadPracticeState(): PracticeState {
  try {
    const raw = window.localStorage.getItem(PRACTICE_KEY);
    if (!raw) return createEmptyPracticeState();
    const parsed = JSON.parse(raw) as Partial<PracticeState>;
    return {
      ...createEmptyPracticeState(),
      ...parsed,
    };
  } catch {
    return createEmptyPracticeState();
  }
}

export function savePracticeState(state: PracticeState): void {
  try {
    window.localStorage.setItem(PRACTICE_KEY, JSON.stringify(state));
  } catch {
    // ignore storage quota errors
  }
}

export function computeNextSrsDue(
  outcome: 'correct' | 'fuzzy' | 'wrong',
  prevStreak: number,
  now = Date.now(),
): { nextDue: number; nextStreak: number } {
  const DAY = 24 * 60 * 60 * 1000;
  if (outcome === 'wrong') {
    return { nextDue: now, nextStreak: 0 };
  }
  if (outcome === 'fuzzy') {
    return { nextDue: now + DAY, nextStreak: Math.max(1, prevStreak) };
  }
  const nextStreak = prevStreak + 1;
  const intervals = [2, 5, 12, 24, 45];
  const days = intervals[Math.min(nextStreak - 1, intervals.length - 1)];
  return { nextDue: now + days * DAY, nextStreak };
}
