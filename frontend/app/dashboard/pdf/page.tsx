'use client';

import { PDFUpload } from '@/components/pdf/PDFUpload';
import { PDFList } from '@/components/pdf/PDFList';
import { useState } from 'react';

export default function PDFPage() {
  const [refreshKey, setRefreshKey] = useState(0);

  return (
      <div className="w-full">
        <div className="mb-6 lg:mb-8">
          <h1 className="text-3xl lg:text-4xl font-bold text-gray-900 mb-2 bg-gradient-to-r from-primary-600 to-secondary-600 bg-clip-text text-transparent">
            PDF Document Intelligence
          </h1>
          <p className="text-base lg:text-lg text-gray-600">
            Upload academic PDFs and ask questions with AI-powered context retrieval
          </p>
        </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 lg:gap-6">
        <div className="lg:col-span-1">
          <PDFUpload onUploadSuccess={() => setRefreshKey(prev => prev + 1)} />
        </div>
        <div className="lg:col-span-2">
          <PDFList key={refreshKey} />
        </div>
      </div>
    </div>
  );
}

