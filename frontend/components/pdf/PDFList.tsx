'use client';

import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { FileText, Search, MessageSquare, FileCheck, Trash2, ExternalLink } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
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
  const { setChatContext } = useApp();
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
    router.push('/dashboard');
    toast.success('Chat context set to this PDF');
  };

  const handleSummarize = async (pdfId: number) => {
    try {
      toast.loading('Generating summary...');
      const response = await pdfAPI.summarize(pdfId, 'medium');
      toast.dismiss();
      toast.success('Summary generated!');
      // You can show summary in a modal or navigate to summary page
    } catch (error: any) {
      toast.dismiss();
      toast.error(error.response?.data?.detail || 'Failed to generate summary');
    }
  };

  const filteredPDFs = pdfs.filter((pdf) =>
    pdf.filename.toLowerCase().includes(searchQuery.toLowerCase())
  );

  if (loading) {
    return (
      <Card>
        <div className="flex items-center justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
        </div>
      </Card>
    );
  }

  return (
    <Card>
      <div className="mb-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold text-gray-900">Your PDFs</h2>
          <span className="text-sm text-gray-600">{pdfs.length} documents</span>
        </div>
        <Input
          placeholder="Search PDFs..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="mb-4"
        />
      </div>

      {filteredPDFs.length === 0 ? (
        <div className="text-center py-12">
          <FileText className="w-16 h-16 text-gray-300 mx-auto mb-4" />
          <p className="text-gray-600 mb-2">
            {searchQuery ? 'No PDFs found' : 'No PDFs uploaded yet'}
          </p>
          <p className="text-sm text-gray-500">
            {searchQuery ? 'Try a different search term' : 'Upload your first PDF to get started'}
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {filteredPDFs.map((pdf) => (
            <motion.div
              key={pdf.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow"
            >
              <div className="flex items-start justify-between">
                <div className="flex items-start gap-3 flex-1">
                  <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center flex-shrink-0">
                    <FileText className="w-6 h-6 text-primary-600" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="font-semibold text-gray-900 truncate">{pdf.filename}</h3>
                    <div className="flex items-center gap-4 mt-1 text-sm text-gray-600">
                      <span>
                        {new Date(pdf.uploaded_at).toLocaleDateString()}
                      </span>
                      {pdf.total_chunks && (
                        <span>{pdf.total_chunks} chunks</span>
                      )}
                      {pdf.file_size && (
                        <span>{(pdf.file_size / 1024 / 1024).toFixed(2)} MB</span>
                      )}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-2 ml-4">
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleChat(pdf.id)}
                    title="Chat with this PDF"
                  >
                    <MessageSquare className="w-4 h-4" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleSummarize(pdf.id)}
                    title="Generate summary"
                  >
                    <FileCheck className="w-4 h-4" />
                  </Button>
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      )}
    </Card>
  );
};

