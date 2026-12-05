import type {Status} from '../contracts';
import {statusMeta} from './status';
import './ui.css';

export type StatusBadgeProps = {
  status: Status;
  /** 기본 라벨(학습 대기/보완 필요/이해 완료) 대신 쓸 문구. 색 톤은 status를 따른다. */
  label?: string;
};

/** 상태를 색과 텍스트 라벨로 함께 표시한다. */
export function StatusBadge({status, label}: StatusBadgeProps) {
  const meta = statusMeta(status);
  return <span className={`kg-badge kg-badge--${meta.tone}`} data-status={status}>{label ?? meta.label}</span>;
}
