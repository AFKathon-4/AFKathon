import type {Status} from '../contracts';

export type StatusTone = 'pending' | 'needs' | 'done';

/** 지식 상태 enum → 화면 라벨·색 톤. 색만으로 구분하지 않도록 라벨을 항상 함께 쓴다. */
export const STATUS_META: Record<Status, {label: string; tone: StatusTone}> = {
  unknown: {label: '학습 대기', tone: 'pending'},
  needs_learning: {label: '보완 필요', tone: 'needs'},
  mastered: {label: '이해 완료', tone: 'done'},
};

export function statusMeta(status: Status) {
  return STATUS_META[status];
}

const HTTP_MESSAGES: Record<number, string> = {
  400: '요청 내용이 올바르지 않습니다. 입력을 확인해 주세요.',
  404: '요청한 내용을 찾을 수 없습니다.',
  409: '다른 곳에서 내용이 바뀌었습니다. 새로고침 후 다시 시도해 주세요.',
  422: '입력값을 처리할 수 없습니다. 내용을 확인해 주세요.',
  503: 'AI 서비스가 잠시 응답하지 않습니다. 잠시 후 다시 시도해 주세요.',
};

/**
 * 예외 객체를 사람이 읽을 수 있는 문장으로 바꾼다.
 * shared/api.ts는 서버의 error.message(없으면 한국어 기본 문구)를 그대로 던진다.
 * 한국어 문장은 그대로 쓰고, 영어 원문은 일반 문구로 바꾼다. 예전 "API 409: {...}" 형식도 계속 처리한다.
 */
export function toErrorMessage(error: unknown): string {
  const raw = error instanceof Error ? error.message : typeof error === 'string' ? error : '';
  const match = /^API (\d{3}):\s*([\s\S]*)$/.exec(raw);
  if (match) {
    const status = Number(match[1]);
    try {
      const body = JSON.parse(match[2]) as {error?: {message?: string}};
      const message = body.error?.message;
      if (message && /[가-힣]/.test(message)) return message;
    } catch {
      /* 본문이 JSON이 아니면 상태 코드 문구를 쓴다 */
    }
    return HTTP_MESSAGES[status] ?? (status >= 500 ? '서버에 문제가 생겼습니다. 잠시 후 다시 시도해 주세요.' : '요청을 처리하지 못했습니다.');
  }
  if (/failed to fetch|networkerror|load failed/i.test(raw)) return '서버에 연결할 수 없습니다. 네트워크 상태를 확인해 주세요.';
  if (/[가-힣]/.test(raw)) return raw.trim();
  if (raw.trim()) return '요청을 처리하지 못했습니다. 다시 시도해 주세요.';
  return '알 수 없는 문제가 생겼습니다. 다시 시도해 주세요.';
}
