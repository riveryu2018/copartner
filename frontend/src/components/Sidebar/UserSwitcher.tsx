import { useAppState } from '../../hooks';

export function UserSwitcher() {
  const { users, currentUserId, setCurrentUser } = useAppState();
  const currentUser = users.find((u) => u.id === currentUserId);

  return (
    <div className="border-b border-slate-200 p-4">
      <label className="mb-2 block text-xs font-semibold uppercase tracking-[0.18em] text-slate-400">当前用户</label>
      <select
        value={currentUserId || ''}
        onChange={(e) => setCurrentUser(e.target.value || null)}
        className="w-full rounded-2xl border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-800 shadow-sm outline-none transition focus:border-indigo-300 focus:ring-4 focus:ring-indigo-100"
      >
        <option value="">选择用户...</option>
        {users.map((user) => <option key={user.id} value={user.id}>{user.name}</option>)}
      </select>
      {currentUser?.role && <div className="mt-2 text-xs text-slate-500">{currentUser.role}</div>}
    </div>
  );
}
