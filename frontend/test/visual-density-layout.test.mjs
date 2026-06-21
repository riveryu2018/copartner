import { readFileSync } from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';

const appCss = readFileSync(new URL('../src/App.css', import.meta.url), 'utf8');
const messageCardSource = readFileSync(new URL('../src/components/Chat/MessageCard.tsx', import.meta.url), 'utf8');
const streamingCardSource = readFileSync(new URL('../src/components/Chat/AgentStreamingMessageCard.tsx', import.meta.url), 'utf8');
const rightPanelSource = readFileSync(new URL('../src/components/RightPanel/RightPanel.tsx', import.meta.url), 'utf8');
const outcomeSource = readFileSync(new URL('../src/components/RightPanel/DiscussionOutcome.tsx', import.meta.url), 'utf8');
const chatPanelSource = readFileSync(new URL('../src/components/Chat/ChatPanel.tsx', import.meta.url), 'utf8');

test('message cards use separate meta and bubble layout instead of one large card body', () => {
  assert.match(messageCardSource, /message-bubble/);
  assert.match(messageCardSource, /message-meta/);
  assert.doesNotMatch(messageCardSource, /<Card[\s\S]*className=\{`panel-card message-card/);
  assert.match(streamingCardSource, /message-bubble/);
  assert.match(streamingCardSource, /message-meta/);
});

test('group sessions hide workspace while personal sessions keep it available', () => {
  assert.match(rightPanelSource, /isGroupSession/);
  assert.match(rightPanelSource, /!isGroupSession && currentAgent/);
  assert.match(rightPanelSource, /!isGroupSession && \(/);
});

test('discussion outcome exposes a markdown modal and scrollable preview', () => {
  assert.match(outcomeSource, /Modal/);
  assert.match(outcomeSource, /ExpandAltOutlined/);
  assert.match(outcomeSource, /discussion-outcome-modal/);
  assert.match(outcomeSource, /discussion-outcome-preview/);
  assert.match(outcomeSource, /MarkdownContent/);
});

test('workspace shell fills the viewport without outer padding or rounded frame', () => {
  assert.match(appCss, /\.app-shell\s*\{[\s\S]*height:\s*100vh;[\s\S]*width:\s*100vw;/);
  assert.doesNotMatch(appCss, /\.app-shell\s*\{[\s\S]*padding:\s*18px;[\s\S]*\}/);
  assert.doesNotMatch(appCss, /\.workspace-layout\s*\{[\s\S]*border-radius:\s*30px;[\s\S]*\}/);
  assert.doesNotMatch(appCss, /\.workspace-layout\s*\{[\s\S]*box-shadow:\s*0 28px 80px/);
});

test('chat header uses compact class-based sizing', () => {
  assert.match(chatPanelSource, /className="chat-header"/);
  assert.match(chatPanelSource, /className="chat-header-icon"/);
  assert.match(chatPanelSource, /className="chat-header-title"/);
  assert.doesNotMatch(chatPanelSource, /Title level=\{3\}/);
  assert.doesNotMatch(chatPanelSource, /size="large"/);
});
