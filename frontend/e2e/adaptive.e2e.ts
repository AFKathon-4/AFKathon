import { expect, test } from '@playwright/test';

test('적응형 예시에서 오답으로 선수 개념이 추가되고 답변을 확인한 뒤 다음 단계로 이동한다', async ({ page }) => {
  await page.goto('/');
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  await button('AI 로드맵 예시 체험').click();
  await expect(page.getByText('현재 진단 · Pod')).toBeVisible();
  await button('전체 그래프 보여주기').click();
  const graph = page.getByRole('region', { name: '전체 그래프' });
  await expect(graph.locator('.react-flow__node')).toHaveCount(2);
  await button('외부 요청을 전달하는 주소예요').click();
  await expect(page.getByText('그래프에 추가: 컨테이너')).toBeVisible();
  await expect(page.getByText('현재 학습 · 컨테이너')).toBeVisible();
  await expect(graph.locator('.react-flow__node')).toHaveCount(3);
  await button('컨테이너').click();
  await expect(page.getByText('컨테이너 · 습득 확인')).toBeVisible();
  await expect(page.getByText('현재 학습 · Pod')).toBeVisible();
});
