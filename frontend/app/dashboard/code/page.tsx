'use client';

import { useEffect } from 'react';
import { useApp } from '@/contexts/AppContext';
import { CodeReview } from '@/components/code/CodeReview';
import { ChatInterface } from '@/components/chat/ChatInterface';
import { Code2, Sparkles } from 'lucide-react';

export default function CodeReviewPage() {
  const { setActiveTab } = useApp();

  useEffect(() => {
    setActiveTab('code');
  }, [setActiveTab]);

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight flex items-center gap-2.5">
            <Code2 className="w-6 h-6 text-indigo-600" />
            AI Code Review Studio
          </h1>
          <p className="text-xs sm:text-sm text-slate-500">
            Analyze code structure, uncover bugs, and ask follow-up refactoring questions
          </p>
        </div>
      </div>

      <div className="h-[calc(100vh-12rem)] min-h-[560px] flex flex-col lg:flex-row gap-5 w-full overflow-hidden">
        {/* Left Column: Code Editor */}
        <div className="flex-1 min-w-0 lg:w-1/2 flex flex-col h-full bg-white border border-slate-200/80 rounded-2xl shadow-sm overflow-hidden">
          <CodeReview />
        </div>

        {/* Right Column: AI Review Chat */}
        <div className="flex-1 min-w-0 lg:w-1/2 flex flex-col h-full bg-white border border-slate-200/80 rounded-2xl shadow-sm overflow-hidden">
          <div className="bg-white border-b border-slate-200/80 px-5 py-3.5 flex items-center justify-between shrink-0">
            <div className="flex items-center gap-2.5">
              <Sparkles className="w-4 h-4 text-indigo-600" />
              <h2 className="text-sm font-bold text-slate-800 tracking-wide">AI Review Assistant</h2>
              <span className="px-2 py-0.5 rounded-full bg-emerald-50 border border-emerald-200 text-[10px] text-emerald-700 font-bold uppercase tracking-wider">
                Ready
              </span>
            </div>
          </div>
          <div className="flex-1 overflow-hidden relative bg-slate-50/40 p-2 sm:p-3">
            <ChatInterface />
          </div>
        </div>
      </div>
    </div>
  );
}
