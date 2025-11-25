'use client';

import { Sparkles } from 'lucide-react';

export default function DashboardPage() {
  return (
    <div className="flex w-full items-center justify-center py-10">
      <div className="flex w-full max-w-3xl flex-col items-center rounded-3xl border border-primary-100 bg-white/80 px-6 py-14 text-center shadow-xl backdrop-blur">
        <div className="flex h-24 w-24 items-center justify-center rounded-2xl bg-gradient-to-br from-primary-600 to-secondary-500 shadow-2xl">
          <Sparkles className="h-10 w-10 text-white" />
        </div>

        <h1 className="mt-8 text-3xl font-extrabold text-gray-900 lg:text-4xl">
          Deep-Multimodal Retrieval, Summarization & Q/A Chat Engine (D-MRSCE)
        </h1>

        <p className="mt-6 max-w-2xl text-lg leading-relaxed text-gray-600">
          A focused workspace for transforming academic PDFs and YouTube lectures into grounded insights,
          summaries, and responses that stay true to their sources.
        </p>
        <p className="mt-3 max-w-2xl text-lg leading-relaxed text-gray-600">
          Keep research private, context-aware, and organized, while the chat experience stays hidden until
          you're ready to dive deeper.
        </p>
      </div>
    </div>
  );
}
