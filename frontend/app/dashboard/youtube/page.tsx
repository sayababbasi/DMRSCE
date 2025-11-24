'use client';

import { YouTubeProcessor } from '@/components/youtube/YouTubeProcessor';
import { YouTubeList } from '@/components/youtube/YouTubeList';
import { useState } from 'react';

export default function YouTubePage() {
  const [refreshKey, setRefreshKey] = useState(0);

  return (
      <div className="w-full">
        <div className="mb-6 lg:mb-8 lg:ml-0">
          <h1 className="text-3xl lg:text-4xl font-bold text-gray-900 mb-2 bg-gradient-to-r from-primary-600 to-secondary-600 bg-clip-text text-transparent">
            YouTube Video Intelligence
          </h1>
          <p className="text-base lg:text-lg text-gray-600">
            Process YouTube lectures and ask questions with AI-powered transcription
          </p>
        </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 lg:gap-6">
        <div className="lg:col-span-1">
          <YouTubeProcessor onProcessSuccess={() => setRefreshKey(prev => prev + 1)} />
        </div>
        <div className="lg:col-span-2">
          <YouTubeList key={refreshKey} />
        </div>
      </div>
    </div>
  );
}

