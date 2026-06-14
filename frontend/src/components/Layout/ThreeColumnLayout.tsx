import type { ReactNode } from 'react';

interface ThreeColumnLayoutProps {
  left: ReactNode;
  center: ReactNode;
  right: ReactNode;
}

export function ThreeColumnLayout({ left, center, right }: ThreeColumnLayoutProps) {
  return (
    <>
      <div className="hidden h-screen w-screen items-center justify-center bg-slate-950 p-8 text-center text-white max-[1279px]:flex">
        <div className="max-w-md rounded-3xl border border-white/10 bg-white/10 p-8 shadow-2xl">
          <h1 className="mb-3 text-2xl font-bold">建议使用桌面浏览器访问以获得最佳体验</h1>
          <p className="text-sm text-slate-200">本 Demo 为 1280px 以上桌面三栏布局设计。</p>
        </div>
      </div>
      <div className="flex h-screen w-screen bg-slate-100 max-[1279px]:hidden">
        <aside className="w-72 flex-shrink-0 border-r border-slate-200 bg-white shadow-sm">{left}</aside>
        <main className="flex min-w-0 flex-1 flex-col">{center}</main>
        <aside className="w-96 flex-shrink-0 border-l border-slate-200 bg-white shadow-sm">{right}</aside>
      </div>
    </>
  );
}
