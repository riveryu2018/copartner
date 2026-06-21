import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import test from 'node:test';
import assert from 'node:assert/strict';
import ts from 'typescript';

async function importTs(relativePath) {
  const sourceUrl = new URL(relativePath, import.meta.url);
  const source = readFileSync(sourceUrl, 'utf8');
  const compiled = ts.transpileModule(source, {
    compilerOptions: {
      module: ts.ModuleKind.ES2022,
      target: ts.ScriptTarget.ES2022,
      verbatimModuleSyntax: true,
    },
  }).outputText;
  const dir = mkdtempSync(join(tmpdir(), 'teamagent2-test-'));
  const modulePath = join(dir, 'module.mjs');
  writeFileSync(modulePath, compiled);
  return import(pathToFileURL(modulePath).href);
}

test('group mention options show the current user agent only as 我的 Agent', async () => {
  const { buildMentionOptions } = await importTs('../src/components/Chat/mentionOptions.ts');
  const agents = [
    { id: 'agent-a', user_id: 'user-a', name: 'Alice Agent' },
    { id: 'agent-b', user_id: 'user-b', name: 'Bob Agent' },
  ];

  const options = buildMentionOptions(agents, 'user-a', true, '');

  assert.deepEqual(options.map((option) => option.value), ['我的 Agent', 'Bob Agent']);
  assert.equal(options[0].agent.id, 'agent-a');
  assert.equal(options[0].alias, true);
});

test('group mention options include the session Team Agent', async () => {
  const { buildMentionOptions } = await importTs('../src/components/Chat/mentionOptions.ts');
  const agents = [
    { id: 'agent-a', user_id: 'user-a', name: 'Alice Agent' },
    { id: 'team-agent', user_id: 'user_team_agent', name: 'Design Review Team Agent' },
  ];

  const options = buildMentionOptions(agents, 'user-a', true, '', 'team-agent');

  assert.deepEqual(options.map((option) => option.value), ['我的 Agent', 'Design Review Team Agent']);
});

test('group mention options exclude Team Agents from other sessions', async () => {
  const { buildMentionOptions } = await importTs('../src/components/Chat/mentionOptions.ts');
  const agents = [
    { id: 'agent-a', user_id: 'user-a', name: 'Alice Agent' },
    { id: 'team-agent-current', user_id: 'user_team_agent', name: 'Current Team Agent' },
    { id: 'team-agent-other', user_id: 'user_team_agent', name: 'Other Team Agent' },
  ];

  const options = buildMentionOptions(agents, 'user-a', true, '', 'team-agent-current');

  assert.deepEqual(options.map((option) => option.value), ['我的 Agent', 'Current Team Agent']);
});
