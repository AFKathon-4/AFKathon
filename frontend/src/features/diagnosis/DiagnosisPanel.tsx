'use client';
import type {Diagnosis,Graph,Question,Status} from '../../shared/contracts';

type Props = {
  diagnosis: Diagnosis;
  graph: Graph;
  busy?: boolean;
  onAnswer: (question: Question, answer: string) => void;
  onUpdate?: (conceptId: string, status: Status) => void;
};

const labels: Record<Status,string> = {unknown:'미확인',mastered:'습득',needs_learning:'학습 필요'};

export function DiagnosisPanel({diagnosis,graph,busy=false,onAnswer,onUpdate}:Props) {
  const q = diagnosis.question;
  return <section aria-label="지식 진단">
    <h2>{q ? '지식 진단' : '진단 결과'}</h2>
    {q && <div>
      <p>남은 진단 문항 {diagnosis.remaining}개</p>
      <p>{q.prompt}</p>
      {q.options.map(option=><button type="button" key={option} disabled={busy}
        onClick={()=>onAnswer(q,option)}>{option}</button>)}
    </div>}
    {diagnosis.result && <p role="status">{diagnosis.result.correct?'정답':'오답'} · {diagnosis.result.explanation}</p>}
    <h3>개념별 지식 상태</h3>
    {diagnosis.state.mastery.map(item=><div key={item.concept_id}>
      <strong>{graph.nodes.find(n=>n.id===item.concept_id)?.name??item.concept_id}</strong>
      <span> · {labels[item.status]} · 근거 {item.evidence.length}건</span>
      {item.evidence.length>0 && <details><summary>판단 근거</summary><ul>{item.evidence.map((e,i)=><li key={i}>{e.startsWith('manual:')?'사용자 직접 수정':'평가 기록 '+e}</li>)}</ul></details>}
      {!q && onUpdate && <button type="button" disabled={busy}
        onClick={()=>onUpdate(item.concept_id,'needs_learning')}>복습하기</button>}
      {!q && onUpdate && <button type="button" disabled={busy}
        onClick={()=>onUpdate(item.concept_id,'unknown')}>미확인으로 변경</button>}
      {!q && onUpdate && <button type="button" disabled={busy}
        onClick={()=>onUpdate(item.concept_id,'mastered')}>습득으로 변경</button>}
    </div>)}
  </section>;
}
