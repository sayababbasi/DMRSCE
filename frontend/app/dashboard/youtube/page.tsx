'use client';

import { YouTubeProcessor } from '@/components/youtube/YouTubeProcessor';
import { YouTubeList } from '@/components/youtube/YouTubeList';
import { useState } from 'react';
import { Video, Layers, CheckCircle2 } from 'lucide-react';
import { useApp } from '@/contexts/AppContext';

export default function YouTubePage() {
  const [refreshKey, setRefreshKey] = useState(0);
  const { videoHistory } = useApp();

  const totalChunks = videoHistory.reduce(
    (acc, v: any) => acc + (v.total_chunks || v.total_segments || 0),
    0
  );
  const transcribedCount = videoHistory.filter((v: any) => v.is_transcribed).length;

  return (
    <div className="w-full space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            YouTube Video Intelligence
          </h1>
          <p className="text-sm sm:text-base text-slate-500 mt-1">
            Transcribe lectures with Whisper, inspect timestamped segments, summarize, and chat
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white border border-slate-200/80 text-xs font-semibold text-slate-700 shadow-sm">
            <Video className="w-4 h-4 text-rose-500" />
            <span>{videoHistory.length} Videos</span>
          </div>
          <div className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white border border-slate-200/80 text-xs font-semibold text-slate-700 shadow-sm">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            <span>{transcribedCount} Transcribed</span>
          </div>
          <div className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white border border-slate-200/80 text-xs font-semibold text-slate-700 shadow-sm">
            <Layers className="w-4 h-4 text-indigo-600" />
            <span>{totalChunks.toLocaleString()} Segments</span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-4">
          <YouTubeProcessor onProcessSuccess={() => setRefreshKey((prev) => prev + 1)} />
        </div>
        <div className="lg:col-span-8">
          <YouTubeList key={refreshKey} />
        </div>
      </div>
    </div>
  );
}
