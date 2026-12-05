'use client';

import { useState } from 'react';
import type { Graph } from '../../shared/contracts';
import { httpLearningAdapter } from './api';
import type { LearningAdapter, PublicShareResponse, ShareResponse } from './types';

export type SharePanelProps = {
  sessionId: string;
  graph: Graph;
  adapter?: LearningAdapter;
  onStartSharedDiagnosis?: (sharedGraph: Graph) => void;
};

export function SharePanel({
  sessionId,
  graph,
  adapter = httpLearningAdapter,
  onStartSharedDiagnosis,
}: SharePanelProps) {
  const [share, setShare] = useState<ShareResponse | null>(null);
  const [preview, setPreview] = useState<PublicShareResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function handleCreateShare() {
    setBusy(true);
    setError('');
    try {
      const created = await adapter.createShare({
        session_id: sessionId,
        graph_id: graph.graph_id,
        graph_version: graph.version,
      });
      setShare(created);
      setPreview(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function handlePreviewShare() {
    if (!share) return;
    setBusy(true);
    setError('');
    try {
      const data = await adapter.getShare(share.share_id);
      setPreview(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-label="목표 그래프 공유">
      <h3>목표 그래프 공유</h3>
      <p>
        목표 개념과 선수 지식 그래프만 공유합니다. 발신자의 답변과 숙련도는 포함되지 않으며,
        수신자는 별도 진단을 새로 시작합니다.
      </p>
      <button type="button" disabled={busy} onClick={handleCreateShare}>
        공유 링크 생성
      </button>

      {error && <p role="alert">{error}</p>}

      {share && (
        <div>
          <p>
            공유 링크: <code>{share.url}</code>
          </p>
          <button type="button" disabled={busy} onClick={handlePreviewShare}>
            공유 미리보기 (수신자 화면)
          </button>
        </div>
      )}

      {preview && (
        <div aria-label="공유 수신자 미리보기">
          <h4>공유된 학습 목표</h4>
          <p>
            목표 개념 ID: <strong>{preview.target_id}</strong> (버전 {preview.graph.version})
          </p>
          <p>포함 개념 수: {preview.graph.nodes.length}개 (개인 답변/숙련도 미포함)</p>
          {onStartSharedDiagnosis && (
            <button
              type="button"
              disabled={busy}
              onClick={() => onStartSharedDiagnosis(preview.graph)}
            >
              이 목표로 새 진단 시작하기
            </button>
          )}
        </div>
      )}
    </section>
  );
}
