import { readFileSync } from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';

const appStateSource = readFileSync(new URL('../src/hooks/useAppState.ts', import.meta.url), 'utf8');
const mainPageSource = readFileSync(new URL('../src/pages/MainPage.tsx', import.meta.url), 'utf8');
const chatPanelSource = readFileSync(new URL('../src/components/Chat/ChatPanel.tsx', import.meta.url), 'utf8');
const outcomeSource = readFileSync(new URL('../src/components/RightPanel/DiscussionOutcome.tsx', import.meta.url), 'utf8');
const streamingCardSource = readFileSync(new URL('../src/components/Chat/AgentStreamingMessageCard.tsx', import.meta.url), 'utf8');
const expandableSource = readFileSync(new URL('../src/components/Markdown/ExpandableMarkdown.tsx', import.meta.url), 'utf8');

test('app state tracks session task started and completed events', () => {
  assert.match(appStateSource, /sessionTasks/);
  assert.match(appStateSource, /setSessionTaskActive/);
  assert.match(mainPageSource, /session_task\.started/);
  assert.match(mainPageSource, /session_task\.completed/);
});

test('ask agents button disables while session task is active', () => {
  assert.match(chatPanelSource, /sessionTasks/);
  assert.match(chatPanelSource, /ask_agents/);
  assert.match(chatPanelSource, /Agent 讨论中/);
  assert.match(chatPanelSource, /disabled=\{[^}]*isAskAgentsActive/);
});

test('discussion outcome button disables while generation task is active', () => {
  assert.match(outcomeSource, /sessionTasks/);
  assert.match(outcomeSource, /generate_outcome/);
  assert.match(outcomeSource, /整理中/);
  assert.match(outcomeSource, /disabled=\{[^}]*isGenerateOutcomeActive/);
});

test('streaming agent replies use ExpandableMarkdown modal with live content', () => {
  assert.match(streamingCardSource, /ExpandableMarkdown/);
  assert.match(streamingCardSource, /isStreaming=\{work\.isActive\}/);
  assert.match(streamingCardSource, /forceExpandable/);
  assert.match(expandableSource, /forceExpandable/);
  assert.match(expandableSource, /isStreaming/);
  assert.match(expandableSource, /完整回复（生成中）/);
});
