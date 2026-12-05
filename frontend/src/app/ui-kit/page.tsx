import {notFound} from 'next/navigation';
import UiKitDemo from './UiKitDemo';

// 개발 모드에서만 보이는 컴포넌트 예시 페이지. 배포(production) 화면에는 존재하지 않는다.
export default function UiKitPage() {
  if (process.env.NODE_ENV === 'production') notFound();
  return <UiKitDemo />;
}
