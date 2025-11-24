'use client';

import { SummaryView } from '@/components/summary/SummaryView';

export default function SummaryPage() {
  return (
      <div className="w-full max-w-5xl mx-auto">
        <div className="mb-6 lg:mb-8">
          <h1 className="text-3xl lg:text-4xl font-bold text-gray-900 mb-2 bg-gradient-to-r from-primary-600 to-secondary-600 bg-clip-text text-transparent">
            Document Summaries
          </h1>
          <p className="text-base lg:text-lg text-gray-600">
            View AI-generated summaries of your PDFs and YouTube videos
          </p>
        </div>
      <SummaryView />
    </div>
  );
}

