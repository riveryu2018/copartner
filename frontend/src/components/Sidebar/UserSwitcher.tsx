// frontend/src/components/Sidebar/UserSwitcher.tsx

import { useAppState } from '../../hooks';

export function UserSwitcher() {
  const { users, currentUserId, setCurrentUser } = useAppState();

  const currentUser = users.find((u) => u.id === currentUserId);

  return (
    <div className="p-4 border-b border-gray-200">
      <label className="block text-xs font-medium text-gray-500 mb-2">
        当前用户
      </label>
      <select
        value={currentUserId || ''}
        onChange={(e) => setCurrentUser(e.target.value || null)}
        className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
      >
        <option value="">选择用户...</option>
        {users.map((user) => (
          <option key={user.id} value={user.id}>
            {user.name}
          </option>
        ))}
      </select>
      {currentUser && (
        <div className="mt-2 text-xs text-gray-500">
          {currentUser.role && <span>角色: {currentUser.role}</span>}
        </div>
      )}
    </div>
  );
}
