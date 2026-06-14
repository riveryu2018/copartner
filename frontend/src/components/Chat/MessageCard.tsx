import type { Message } from '../../types';
import { useAppState } from '../../hooks';

interface MessageCardProps {
  message: Message;
}

export function MessageCard({ message }: MessageCardProps) {
  const { users, agents } = useAppState();
  const isHuman = message.author_type === 'human';
  const author = isHuman
    ? users.find((u) => u.id === message.author_id)
    : agents.find((a) => a.id === message.author_id);
  const authorName = author?.name ?? '未知';
  const timestamp = new Date(message.created).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });

  return (
    <article className={`rounded-3xl border p-4 shadow-sm ${isHuman ? 'border-slate-200 bg-white' : 'border-indigo-100 bg-indigo-50/80'}`}>
      <div className="flex gap-3">
        <div className={`flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-2xl text-sm font-bold text-white ${isHuman ? 'bg-slate-700' : 'bg-indigo-600'}`}>
          {authorName.charAt(0)}
        </div>
        <div className="min-w-0 flex-1">
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <span className="font-semibold text-slate-950">{authorName}</span>
            <span className="text-xs text-slate-400">{timestamp}</span>
            {!isHuman && <span className="rounded-full bg-white px-2 py-0.5 text-xs font-medium text-indigo-700">Personal Agent</span>}
          </div>
          <div className="whitespace-pre-wrap break-words text-sm leading-6 text-slate-800">{message.content}</div>
        </div>
      </div>
    </article>
  );
}
