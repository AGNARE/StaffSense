import type { MemoType } from './types';

/**
 * Намерение, которое один экран передаёт другому.
 *
 * <p>Маршруты приложения — плоский хеш без параметров: {@code App.tsx}
 * разбирает {@code #/memos} и {@code #/surveys} целиком, поэтому
 * {@code #/memos?employee=7} увёл бы на «Обзор». Пока параметры адреса
 * не поддержаны, намерение («открой форму записки на этого человека»,
 * «открой вот этот опрос») передаётся через {@code sessionStorage}:
 * экран-источник записывает его перед переходом, целевой экран забирает
 * ровно один раз при монтировании и сразу очищает.
 *
 * <p>Ничего не бросает: приватный режим браузера может запрещать хранилище —
 * тогда экран просто откроется без предзаполнения, а не упадёт.
 */

const MEMO_KEY = 'staffsense:intent:memo';
const SURVEY_KEY = 'staffsense:intent:survey';

/** Что открыть на экране записок: на кого и (необязательно) какой тип. */
export interface MemoIntent {
  employeeId: number;
  type: MemoType | null;
}

function put(key: string, value: unknown): void {
  try {
    window.sessionStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Хранилище недоступно — предзаполнение не сработает, переход останется.
  }
}

function take<T>(key: string): T | null {
  try {
    const raw = window.sessionStorage.getItem(key);
    if (raw === null) {
      return null;
    }
    window.sessionStorage.removeItem(key);
    return JSON.parse(raw) as T;
  } catch {
    return null;
  }
}

/** Запомнить сотрудника, на которого открыть форму записки. */
export function rememberMemoIntent(employeeId: number, type: MemoType | null = null): void {
  put(MEMO_KEY, { employeeId, type });
}

/** Прочитать и сбросить намерение по записке. */
export function takeMemoIntent(): MemoIntent | null {
  const intent = take<MemoIntent>(MEMO_KEY);
  if (!intent || typeof intent.employeeId !== 'number' || !Number.isFinite(intent.employeeId)) {
    return null;
  }
  return intent;
}

/** Запомнить, какой опрос открыть на странице списка. */
export function rememberSurveyIntent(surveyId: number): void {
  put(SURVEY_KEY, surveyId);
}

/** Прочитать и сбросить намерение по опросу. */
export function takeSurveyIntent(): number | null {
  const id = take<number>(SURVEY_KEY);
  return typeof id === 'number' && Number.isFinite(id) ? id : null;
}
