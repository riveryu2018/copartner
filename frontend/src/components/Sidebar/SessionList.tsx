import { useAppState } from '../../hooks';

export function SessionList() {
  const { sessions, sessionMembers, currentUserId, currentSessionId, setCurrentSession } = useAppState();

  const personalSessions = sessions.filter((session) => (
    session.type === 'personal' && sessionMembers[session.id]?.some((member) => member.user_id === currentUserId)
  ));
  const groupSessions = sessions.filter((session) => session.type === 'group');

  if (!currentUserId) {
    return <div className="p-4 text-center text-sm text-slate-500">请先选择用户</div>;
  }

  const renderSession = (session: { id: string; name: string }) => (
    <button
      key={session.id}
      onClick={() => setCurrentSession(session.id)}
      className={`w-full rounded-2xl px-3 py-2.5 text-left text-sm transition ${
        currentSessionId === session.id
          ? 'bg-slate-950 text-white shadow-sm'
          : 'text-slate-700 hover:bg-slate-100'
      }`}
    >
      {session.name}
    </button>
  );

  return (
    <div className="flex-1 overflow-y-auto p-4">
      <section className="mb-6">
        <h3 className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] text-slate-400">个人空间</h3>
        <div className="space-y-1">{personalSessions.map(renderSession)}</div>
      </section>
      <section>
        <h3 className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] text-slate-400">群组空间</h3>
        <div className="space-y-1">{groupSessions.map(renderSession)}</div>
      </section>
    </div>
  );
}
