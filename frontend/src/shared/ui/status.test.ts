import {describe, expect, it} from 'vitest';
import {STATUS_META, toErrorMessage} from './status';

describe('STATUS_META', () => {
  it('세 상태 모두 서로 다른 라벨과 톤을 가진다', () => {
    const labels = Object.values(STATUS_META).map(m => m.label);
    const tones = Object.values(STATUS_META).map(m => m.tone);
    expect(new Set(labels).size).toBe(3);
    expect(new Set(tones).size).toBe(3);
    expect(STATUS_META.unknown.label).toBe('학습 대기');
    expect(STATUS_META.needs_learning.label).toBe('보완 필요');
    expect(STATUS_META.mastered.label).toBe('이해 완료');
  });
});

describe('toErrorMessage', () => {
  it('API 오류를 사람이 읽을 수 있는 문장으로 바꾼다', () => {
    expect(toErrorMessage(new Error('API 409: {"error":{"code":"409","message":"Graph version mismatch"}}'))).toContain('새로고침');
    expect(toErrorMessage(new Error('API 500: Internal Server Error'))).toContain('서버');
  });
  it('한국어 서버 메시지는 그대로 쓴다', () => {
    expect(toErrorMessage(new Error('API 422: {"error":{"code":"unsupported_goal","message":"지원하지 않는 목표입니다."}}'))).toBe('지원하지 않는 목표입니다.');
  });
  it('shared/api.ts가 던지는 평문 서버 메시지를 그대로 보여준다', () => {
    expect(toErrorMessage(new Error('선수 관계에 순환이 있습니다: a → b → a'))).toBe('선수 관계에 순환이 있습니다: a → b → a');
    expect(toErrorMessage(new Error('요청을 처리하지 못했습니다. 다시 시도해 주세요.'))).toBe('요청을 처리하지 못했습니다. 다시 시도해 주세요.');
  });
  it('영어 원문 메시지는 일반 문구로 바꾼다', () => {
    expect(toErrorMessage(new Error('Graph version mismatch'))).toBe('요청을 처리하지 못했습니다. 다시 시도해 주세요.');
  });
  it('네트워크 오류와 알 수 없는 값을 처리한다', () => {
    expect(toErrorMessage(new TypeError('Failed to fetch'))).toContain('연결');
    expect(toErrorMessage(42)).toContain('다시 시도');
  });
});
