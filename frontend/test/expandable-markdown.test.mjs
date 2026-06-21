import { readFileSync } from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';

const expandableSource = readFileSync(new URL('../src/components/Markdown/ExpandableMarkdown.tsx', import.meta.url), 'utf8');
const messageCardSource = readFileSync(new URL('../src/components/Chat/MessageCard.tsx', import.meta.url), 'utf8');

test('ExpandableMarkdown renders long content through an Ant Design Modal', () => {
  assert.match(expandableSource, /Modal/);
  assert.match(expandableSource, /MarkdownContent/);
  assert.match(expandableSource, /previewLines\s*=\s*8/);
});

test('MessageCard uses ExpandableMarkdown only for group agent messages', () => {
  assert.match(messageCardSource, /ExpandableMarkdown/);
  assert.match(messageCardSource, /currentSession\?\.type === 'group'/);
  assert.match(messageCardSource, /!isHuman && isGroup/);
});
