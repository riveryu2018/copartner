// frontend/src/pages/MainPage.tsx

import { useEffect } from 'react';
import { ThreeColumnLayout } from '../components/Layout/ThreeColumnLayout';
import { useAppState } from '../hooks';
import { apiClient } from '../api';

export function MainPage() {
  const { setBootstrapData, currentSessionId } = useAppState();

  useEffect(() => {
    // Load bootstrap data on mount
    apiClient.getBootstrap().then((data) => {
      setBootstrapData(data);
    }).catch((error) => {
      console.error('Failed to load bootstrap data:', error);
    });
  }, [setBootstrapData]);

  return (
    <ThreeColumnLayout
      left={
        <div className="p-4">
          <h2 className="text-lg font-semibold mb-4">Sessions</h2>
          <p className="text-sm text-gray-500">Left sidebar placeholder</p>
        </div>
      }
      center={
        <div className="flex items-center justify-center h-full">
          <div className="text-center">
            <h1 className="text-2xl font-bold text-gray-800 mb-2">
              Personal Agent Demo
            </h1>
            <p className="text-gray-600">
              {currentSessionId ? `Session: ${currentSessionId}` : 'Select a session to start'}
            </p>
          </div>
        </div>
      }
      right={
        <div className="p-4">
          <h2 className="text-lg font-semibold mb-4">Members</h2>
          <p className="text-sm text-gray-500">Right sidebar placeholder</p>
        </div>
      }
    />
  );
}
