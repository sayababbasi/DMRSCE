'use client';

import { PDFUpload } from '@/components/pdf/PDFUpload';
import { PDFList } from '@/components/pdf/PDFList';
import { useState } from 'react';
import { FileText, Layers, HardDrive } from 'lucide-react';
import { useApp } from '@/contexts/AppContext';

export default function PDFPage() {
  const [refreshKey, setRefreshKey] = useState(0);
  const { pdfHistory } = useApp();

  const totalChunks = pdfHistory.reduce((acc, p: any) => acc + (p.total_chunks || 0), 0);
  const totalMb = pdfHistory.reduce((acc, p: any) => acc + (p.file_size || 0), 0) / 1024 / 1024;

  return (
    <div className="w-full space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            PDF Document Library
          </h1>
          <p className="text-sm sm:text-base text-slate-500 mt-1">
            Upload academic papers and query them with verifiable local RAG citations
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white border border-slate-200/80 text-xs font-semibold text-slate-700 shadow-sm">
            <FileText className="w-4 h-4 text-teal-600" />
            <span>{pdfHistory.length} Documents</span>
          </div>
          <div className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white border border-slate-200/80 text-xs font-semibold text-slate-700 shadow-sm">
            <Layers className="w-4 h-4 text-indigo-600" />
            <span>{totalChunks.toLocaleString()} Chunks</span>
          </div>
          <div className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white border border-slate-200/80 text-xs font-semibold text-slate-700 shadow-sm">
            <HardDrive className="w-4 h-4 text-rose-500" />
            <span>{totalMb.toFixed(1)} MB</span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-4">
          <PDFUpload onUploadSuccess={() => setRefreshKey((prev) => prev + 1)} />
        </div>
        <div className="lg:col-span-8">
          <PDFList key={refreshKey} />
        </div>
      </div>
    </div>
  );
}
