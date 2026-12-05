import { defineConfig } from '@playwright/test';

const backendURL = 'http://127.0.0.1:18763';
const baseURL = 'http://127.0.0.1:18765';

export default defineConfig({
  testDir: './e2e',
  testMatch: '**/*.e2e.ts',
  use: { baseURL },
  webServer: [
    {
      cwd: '../backend',
      command: 'python -m uvicorn app.main:app --host 127.0.0.1 --port 18763',
      env: { API_MODE: 'mock', AI_PROVIDER: 'mock' },
      url: backendURL + '/health',
    },
    {
      command: 'node node_modules/next/dist/bin/next dev -H 127.0.0.1 -p 18765',
      env: { BACKEND_URL: backendURL },
      url: baseURL,
      timeout: 120000,
    },
  ],
});
