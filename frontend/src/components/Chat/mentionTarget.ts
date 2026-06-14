import type { Agent } from '../../types';

export function findMentionTarget(
  content: string,
  agents: Agent[],
  currentUserId: string | null,
  isGroup: boolean,
): Agent | null {
  if (!isGroup) return null;

  const trimmed = content.trimStart();
  if (trimmed.startsWith('@我的 Agent') && currentUserId) {
    return agents.find((agent) => agent.user_id === currentUserId) ?? null;
  }

  return agents.find((agent) => trimmed.startsWith(`@${agent.name}`)) ?? null;
}
