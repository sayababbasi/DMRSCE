// @ts-nocheck
'use client';

import { useState, useEffect, useMemo } from 'react';
import { motion } from 'framer-motion';
import {
  FileText,
  Search,
  MessageSquare,
  FileCheck,
  Trash2,
  Layers,
  Calendar,
  HardDrive,
} from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { CardSkeleton } from '@/components/ui/Skeleton';
import { EmptyState } from '@/components/ui/EmptyState';
import { ConfirmModal } from '@/components/ui/ConfirmModal';
import { pdfAPI } from '@/services/api';
import { useApp } from '@/contexts/AppContext';
import toast from 'react-hot-toast';
import { useRouter } from 'next/navigation';

interface PDFDocument {
  id: number;
  filename: string;
  uploaded_at: string;
  total_chunks?: number;
  file_size?: number;
}

export const PDFList: React.FC = () => {
  const [pdfs, setPdfs] = useState<PDFDocument[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [sortBy, setSortBy] = useState<'newest' | 'name' | 'size'>('newest');
  const [deleteTarget, setDeleteTarget] = useState<PDFDocument | null>(null);
  const [deleting, setDeleting] = useState(false);

  const { setChatContext, refreshHistory } = useApp();
  const router = useRouter();

  useEffect(() => {
    loadPDFs();
  }, []);

  const loadPDFs = async () => {
    try {
      const response = await pdfAPI.list();
      setPdfs(response.data || []);
    } catch (error: any) {
      toast.error('Failed to load PDFs');
    } finally {
      setLoading(false);
    }
  };

  const handleChat = (pdfId: number) => {
    setChatContext({ pdfId });
    router.push(`/dashboard/chat?pdf=${pdfId}`);
  };

  const handleSummarize = (pdf: PDFDocument) => {
    router.push(`/dashboard/summary?pdf=${pdf.id}&type=medium`);
  };

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await pdfAPI.delete(deleteTarget.id);
      toast.success('PDF deleted successfully');
      setDeleteTarget(null);
      loadPDFs();
      refreshHistory();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to delete PDF');
    } finally {
      setDeleting(false);
    }
  };

  const filteredPDFs = useMemo(() => {
    const filtered = pdfs.filter((pdf) =>
      pdf.filename.toLowerCase().includes(searchQuery.toLowerCase())
    );
    return [...filtered].sort((a, b) => {
      if (sortBy === 'name') return a.filename.localeCompare(b.filename);
      if (sortBy === 'size') return (b.file_size || 0) - (a.file_size || 0);
      return new Date(b.uploaded_at).getTime() - new Date(a.uploaded_at).getTime();
    });
  }, [pdfs, searchQuery, sortBy]);

  if (loading) {
    return <CardSkeleton rows={4} />;
  }

  return (
    <>
      <Card>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-5">
          <div>
            <h2 className="text-lg font-bold text-slate-900">Your Documents</h2>
            <p className="text-xs text-slate-500">
              {pdfs.length} {pdfs.length === 1 ? 'document' : 'documents'} indexed
            </p>
          </div>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as any)}
            className="px-3 py-2 rounded-xl border border-slate-200 bg-white text-xs font-semibold text-slate-700 outline-none focus:ring-2 focus:ring-indigo-500/20"
            aria-label="Sort documents"
          >
            <option value="newest">Sort: Newest</option>
            <option value="name">Sort: Name (A–Z)</option>
            <option value="size">Sort: File Size</option>
          </select>
        </div>

        <div className="mb-5">
          <Input
            placeholder="Search PDFs by filename..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            leftIcon={<Search className="w-4 h-4" />}
          />
        </div>

        {filteredPDFs.length === 0 ? (
          <EmptyState
            icon={FileText}
            title={searchQuery ? 'No matching PDFs found' : 'No PDFs uploaded yet'}
            description={
              searchQuery
                ? 'Try adjusting your search keywords.'
                : 'Upload your first research paper or report using the panel on the left.'
            }
          />
        ) : (
          <div className="space-y-3">
            {filteredPDFs.map((pdf) => (
              <motion.div
                key={pdf.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                className="border border-slate-200/80 rounded-2xl p-4 hover:border-indigo-200 hover:shadow-md transition-all bg-white"
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                  <div className="flex items-start gap-3.5 min-w-0 flex-1">
                    <div className="w-11 h-11 bg-teal-50 border border-teal-100 rounded-xl flex items-center justify-center flex-shrink-0">
                      <FileText className="w-5 h-5 text-teal-600" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <h3 className="font-semibold text-sm sm:text-base text-slate-900 truncate">
                        {pdf.filename}
                      </h3>
                      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 mt-1.5 text-xs text-slate-500">
                        <span className="inline-flex items-center gap-1">
                          <Calendar className="w-3.5 h-3.5 text-slate-400" />
                          {new Date(pdf.uploaded_at).toLocaleDateString()}
                        </span>
                        {pdf.total_chunks && (
                          <span className="inline-flex items-center gap-1">
                            <Layers className="w-3.5 h-3.5 text-slate-400" />
                            {pdf.total_chunks} chunks
                          </span>
                        )}
                        {pdf.file_size && (
                          <span className="inline-flex items-center gap-1">
                            <HardDrive className="w-3.5 h-3.5 text-slate-400" />
                            {(pdf.file_size / 1024 / 1024).toFixed(2)} MB
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 flex-shrink-0 self-end sm:self-center">
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => handleChat(pdf.id)}
                      title="Chat with this PDF"
                    >
                      <MessageSquare className="w-3.5 h-3.5" />
                      Chat
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleSummarize(pdf)}
                      title="Generate summary"
                    >
                      <FileCheck className="w-3.5 h-3.5" />
                      Summary
                    </Button>
                    <button
                      onClick={() => setDeleteTarget(pdf)}
                      className="p-2 rounded-xl text-slate-400 hover:text-rose-600 hover:bg-rose-50 border border-transparent hover:border-rose-200 transition-colors"
                      title="Delete PDF"
                      aria-label={`Delete ${pdf.filename}`}
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </Card>

      <ConfirmModal
        isOpen={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        onConfirm={confirmDelete}
        isLoading={deleting}
        title="Delete PDF Document?"
        message={`Are you sure you want to delete "${deleteTarget?.filename}"? This will permanently remove its vector chunks, chat history, and summaries.`}
        confirmText="Delete PDF"
      />
    </>
  );
};
