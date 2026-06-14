// frontend/src/components/Sidebar/LeftSidebar.tsx

import { UserSwitcher } from './UserSwitcher';
import { SessionList } from './SessionList';

export function LeftSidebar() {
  return (
    <div className="flex flex-col h-full">
      <UserSwitcher />
      <SessionList />
    </div>
  );
}
