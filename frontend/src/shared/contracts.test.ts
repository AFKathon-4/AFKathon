import {expect,test} from 'vitest';
import type {Status} from './contracts';
test('unknown is not mastered',()=>{const status:Status='unknown';expect(status).not.toBe('mastered')});
