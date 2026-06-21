import type { Agent } from '../../types';

export interface MentionOption {
  value: string;
  agent: Agent;
  alias?: boolean;
}

export function buildMentionOptions(
  agents: Agent[],
  currentUserId: string | null,
  isGroup: boolean,
  query: string,
  teamAgentId?: string | null,
): MentionOption[] {
  if (!isGroup) return [];

  const normalizedQuery = query.trim().toLowerCase();
  const currentAgent = currentUserId ? agents.find((agent) => agent.user_id === currentUserId) : null;
  const options: MentionOption[] = agents
    .filter((agent) => (
      (agent.user_id !== currentUserId && agent.user_id !== 'user_team_agent') ||
      agent.id === teamAgentId
    ))
    .map((agent) => ({ value: agent.name, agent }));
  const withAlias = currentAgent ? [{ value: '我的 Agent', agent: currentAgent, alias: true }, ...options] : options;

  if (!normalizedQuery) return withAlias;
  return withAlias.filter((option) => (
    option.value.toLowerCase().includes(normalizedQuery) ||
    option.agent.name.toLowerCase().includes(normalizedQuery)
  ));
}
