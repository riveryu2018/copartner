// frontend/src/components/RightPanel/RightPanel.tsx

import { MemberList } from './MemberList';
import { DiscussionOutcome } from './DiscussionOutcome';
import { AgentWorkStream } from '../Agent';
import { useAppState } from '../../hooks';

export function RightPanel() {
  const { currentUserId } = useAppState();

  return (
    <div className="flex flex-col h-full overflow-y-auto">
      <MemberList />

      <div className="border-t border-gray-200">
        <AgentWorkStream agentId={currentUserId || ''} />
      </div>

      <div className="border-t border-gray-200">
        <DiscussionOutcome />
      </div>
    </div>
  );
}
