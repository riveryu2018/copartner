import { readFileSync } from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';

const source = readFileSync(new URL('../src/components/Chat/MessageList.tsx', import.meta.url), 'utf8');

test('message list content spans the available chat width so self messages can touch the right edge', () => {
  assert.match(source, /className="message-list-content"/);
  assert.doesNotMatch(source, /maxWidth:\s*920/);
  assert.doesNotMatch(source, /margin:\s*'0 auto'/);
});
