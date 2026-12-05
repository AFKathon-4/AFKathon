import { expect, test } from '@playwright/test';

test('예시 진단에서 학습 오답을 재진단하고 경로를 갱신한다', async ({ page }) => {
  await page.goto('/');
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  await button('예시 데이터로 체험하기').click();
  for (const answer of ['입력마다 출력 하나', '2x', '2x+1']) {
    await button(answer).click();
  }
  await expect(page.getByText(/예상 40분 → 25분/)).toBeVisible();
  await button('합성함수').click();
  await button('x² + 3').click();
  await expect(page.getByText('함수의 정의는?')).toBeVisible();
  await button('입력마다 출력 하나').click();
  await expect(page.getByText(/경로 버전 2/)).toBeVisible();
});

test('미지원 목표 안내 후 예시 진단을 시작할 수 있다', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('목표 개념').fill('unsupported-xyz');
  await page.getByRole('button', { name: '시작', exact: true }).click();
  const alert = page.locator('main').getByRole('alert');
  await expect(alert).toHaveText(/^지원하지 않는 목표입니다\./);
  await page.getByRole('button', { name: '예시 데이터로 체험하기' }).click();
  await expect(page.getByRole('heading', { name: '지식 진단' })).toBeVisible();
  await expect(alert).toHaveCount(0);
});
