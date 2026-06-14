// frontend/src/components/RightPanel/RightPanel.tsx

import { MemberList } from './MemberList';
import { DiscussionOutcome } from './DiscussionOutcome';

export function RightPanel() {
  return (
    <div className="flex flex-col h-full overflow-y-auto">
      <MemberList />
      <div className="border-t border-gray-200">
        <DiscussionOutcome />
      </div>
    </div>
  );
}
