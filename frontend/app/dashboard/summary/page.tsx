'use client';

import { SummaryView } from '@/components/summary/SummaryView';

export default function SummaryPage() {
  return (
    <div className="w-full max-w-5xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
          AI Summaries
        </h1>
        <p className="text-sm sm:text-base text-slate-500 mt-1">
          Explore Short, Medium, and Detailed summaries with key points, voice synthesis, and export
        </p>
      </div>
      <SummaryView />
    </div>
  );
}
