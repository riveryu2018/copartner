// frontend/src/components/Layout/ThreeColumnLayout.tsx

import type { ReactNode } from 'react';

interface ThreeColumnLayoutProps {
  left: ReactNode;
  center: ReactNode;
  right: ReactNode;
}

export function ThreeColumnLayout({ left, center, right }: ThreeColumnLayoutProps) {
  return (
    <div className="flex h-screen w-screen bg-gray-50">
      {/* Left sidebar - User switcher + Session list */}
      <div className="w-64 bg-white border-r border-gray-200 flex-shrink-0">
        {left}
      </div>

      {/* Center - Messages */}
      <div className="flex-1 flex flex-col min-w-0">
        {center}
      </div>

      {/* Right sidebar - Members + Discussion outcome */}
      <div className="w-80 bg-white border-l border-gray-200 flex-shrink-0">
        {right}
      </div>
    </div>
  );
}
