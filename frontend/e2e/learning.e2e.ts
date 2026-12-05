import { expect, test } from '@playwright/test';

test('예시 진단에서 학습 오답을 재진단하고 경로를 갱신한다', async ({ page }) => {
  await page.goto('/');
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  await button('예시 데이터로 체험하기').click();
  for (const answer of ['입력마다 출력 하나', '2x', '2x+1']) {
    await button(answer).click();
  }
  await expect(page.getByText(/예상 40분 → 25분/)).toBeVisible();
  await expect(page.getByRole('heading', { name: '선수 관계 그래프' })).toBeVisible();
  await button('합성함수').click();
  await button('x² + 3').click();
  await expect(page.getByText('f(x)=x²에서 f(3)의 값은?')).toBeVisible();
  await button('6').click();
  await expect(page.getByText(/경로 버전 2/)).toBeVisible();
  await expect(page.getByText(/예상 40분 → 30분/)).toBeVisible();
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

test('학습 평가 정답 제출 시 숙련도 갱신과 경로 재계산이 반영된다', async ({ page }) => {
  await page.goto('/');
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  await button('예시 데이터로 체험하기').click();
  for (const answer of ['입력마다 출력 하나', '2x', '2x+1']) {
    await button(answer).click();
  }
  await expect(page.getByText(/예상 40분 → 25분/)).toBeVisible();

  await button('합성함수').click();
  await button('(x + 3)²').click();
  await expect(page.getByText(/정답입니다\./)).toBeVisible();
  await expect(page.getByText(/경로 버전 2/)).toBeVisible();
  await expect(page.getByText(/예상 40분 → 15분/)).toBeVisible();

  await button('연쇄법칙 (목표)').click();
  await button('6(2x + 1)²').click();
  await expect(page.getByText(/경로 버전 3/)).toBeVisible();
});

test('공유 링크 생성 후 수신자 미리보기에서 개인정보 없이 새 진단을 시작할 수 있다', async ({ page }) => {
  await page.goto('/');
  const button = (name: string) => page.getByRole('button', { name, exact: true });
  await button('예시 데이터로 체험하기').click();
  for (const answer of ['입력마다 출력 하나', '2x', '2x+1']) {
    await button(answer).click();
  }

  await button('공유 링크 생성').click();
  await expect(page.getByText(/\/share\//)).toBeVisible();
  await button('공유 미리보기 (수신자 화면)').click();
  await expect(page.getByRole('heading', { name: '공유된 학습 목표' })).toBeVisible();
  await expect(page.getByText(/개인 답변\/숙련도 미포함/)).toBeVisible();

  await button('이 목표로 새 진단 시작하기').click();
  await expect(page.getByRole('heading', { name: '지식 진단' })).toBeVisible();
});

test('개념 카탈로그에서 역전파 선수 관계와 검증 출처를 확인할 수 있다', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: '개념 카탈로그 · 출처 탐색', exact: true }).click();
  const catalog = page.getByRole('region', { name: '지식 그래프 검색' });
  await catalog.getByLabel('목표 개념').fill('역전파');
  await catalog.getByRole('button', { name: '검색', exact: true }).click();
  await expect(catalog.getByRole('heading', { name: '역전파' })).toBeVisible();
  await expect(catalog.getByText(/출처 확인/).first()).toBeVisible();
  await expect(catalog.getByRole('link', { name: '근거 자료' }).first()).toBeVisible();
});

test('심사 로봇 규칙(placeholder · 60개 이하 요소 · 콘솔 무오류 · 모바일 레이아웃)을 충족한다', async ({
  page,
}) => {
  const consoleErrors: string[] = [];
  const pageErrors: string[] = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  page.on('pageerror', (err) => pageErrors.push(err.message));

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');

  // Every visible input must have a placeholder for the judging probe
  const inputs = page.locator('input:visible');
  const inputCount = await inputs.count();
  expect(inputCount).toBeGreaterThan(0);
  for (let i = 0; i < inputCount; i += 1) {
    const placeholder = await inputs.nth(i).getAttribute('placeholder');
    expect(placeholder && placeholder.trim().length > 0).toBe(true);
  }

  // Quick-start target chip works with one click
  await page.getByRole('button', { name: '역전파', exact: true }).click();
  await expect(page.getByRole('heading', { name: '지식 진단' })).toBeVisible();

  // Interactive element count stays within 60-element Browser Probe limit
  const interactiveCount = await page.locator('button, a, input, textarea').count();
  expect(interactiveCount).toBeLessThanOrEqual(60);

  // Mobile viewport must not horizontally overflow
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow).toBeLessThanOrEqual(1);

  expect(consoleErrors).toEqual([]);
  expect(pageErrors).toEqual([]);
});
