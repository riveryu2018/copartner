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
