import type { QuestionOption } from '../types/study';

export interface ShuffledOptionEntry {
  item: QuestionOption;
  originalKey: string;
  displayKey: string;
}

export interface ShuffledOptionsResult {
  entries: ShuffledOptionEntry[];
  origToDisplay: Record<string, string>;
  displayToOrig: Record<string, string>;
  isShuffled: boolean;
}

function hashSeed(input: string): number {
  let h = 2166136261;
  for (let i = 0; i < input.length; i++) {
    h ^= input.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function getSessionShuffleSalt(): number {
  try {
    const key = 'ant-scicomm-shuffle-salt-v1';
    const existing = window.sessionStorage.getItem(key);
    if (existing) return Number(existing) || 1031;
    const next = Math.floor(Math.random() * 1_000_000) + 17;
    window.sessionStorage.setItem(key, String(next));
    return next;
  } catch {
    return 1031;
  }
}

export function buildShuffledOptions(
  options: QuestionOption[],
  seedKey: string,
  round: number,
  retryNonce: number,
  sessionSalt: number,
  enabled: boolean,
): ShuffledOptionsResult {
  const displayLabels = options.map((_, i) => String.fromCharCode(65 + i));
  if (!enabled || options.length <= 1) {
    const origToDisplay: Record<string, string> = {};
    const displayToOrig: Record<string, string> = {};
    const entries = options.map((item, idx) => {
      const displayKey = displayLabels[idx] || item.key;
      origToDisplay[item.key] = displayKey;
      displayToOrig[displayKey] = item.key;
      return { item, originalKey: item.key, displayKey };
    });
    return { entries, origToDisplay, displayToOrig, isShuffled: false };
  }

  const rand = mulberry32(hashSeed(`${seedKey}|r${round}|n${retryNonce}|s${sessionSalt}`));
  const arr = [...options];
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  const sameOrder = arr.every((o, i) => o.key === options[i].key);
  if (sameOrder && arr.length > 1) {
    [arr[0], arr[1]] = [arr[1], arr[0]];
  }

  const origToDisplay: Record<string, string> = {};
  const displayToOrig: Record<string, string> = {};
  const entries = arr.map((item, idx) => {
    const displayKey = displayLabels[idx] || item.key;
    origToDisplay[item.key] = displayKey;
    displayToOrig[displayKey] = item.key;
    return { item, originalKey: item.key, displayKey };
  });

  return { entries, origToDisplay, displayToOrig, isShuffled: true };
}
