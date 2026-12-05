import './ui.css';

/** 로딩 중 상태 문구. 버튼 비활성화는 Button의 loading prop으로 한다. */
export function LoadingState({message = '불러오는 중입니다…'}: {message?: string}) {
  return (
    <p className="kg-loading" role="status" aria-live="polite">
      <span className="kg-loading__dot" aria-hidden="true" />
      {message}
    </p>
  );
}
