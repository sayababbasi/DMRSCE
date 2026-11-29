// @ts-nocheck
'use client';

import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { motion } from 'framer-motion';
import { Upload, FileText, X, ShieldCheck, Loader2 } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { pdfAPI } from '@/services/api';
import toast from 'react-hot-toast';
import { useApp } from '@/contexts/AppContext';

interface PDFUploadProps {
  onUploadSuccess?: () => void;
}

export const PDFUpload: React.FC<PDFUploadProps> = ({ onUploadSuccess }) => {
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const { setChatContext, refreshHistory } = useApp();

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      const file = acceptedFiles[0];
      if (!file) return;

      if (file.type !== 'application/pdf') {
        toast.error('Please upload a PDF file');
        return;
      }

      if (file.size > 50 * 1024 * 1024) {
        toast.error('File size must be less than 50MB');
        return;
      }

      setUploadedFile(file);
      setUploading(true);
      setUploadProgress(0);

      try {
        const response = await pdfAPI.upload(file, (progress) => {
          setUploadProgress(progress);
        });

        toast.success('PDF uploaded and processed successfully!');
        setUploadedFile(null);
        if (onUploadSuccess) onUploadSuccess();
        refreshHistory();

        if (response.data?.document_id) {
          setChatContext({ pdfId: response.data.document_id });
        }
      } catch (error: any) {
        toast.error(error.response?.data?.detail || 'Upload failed');
        setUploadedFile(null);
      } finally {
        setUploading(false);
        setUploadProgress(0);
      }
    },
    [onUploadSuccess, setChatContext, refreshHistory]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
    },
    maxFiles: 1,
    disabled: uploading,
  });

  return (
    <Card className="lg:sticky lg:top-20 space-y-5">
      <div>
        <h2 className="text-lg font-bold text-slate-900">Upload Document</h2>
        <p className="text-xs text-slate-500 mt-0.5">
          Parse, chunk, and embed PDFs into your local Qdrant index
        </p>
      </div>

      {uploadedFile ? (
        <div className="space-y-4">
          <div className="flex items-center gap-3 p-4 bg-indigo-50/70 rounded-xl border border-indigo-200/80">
            <div className="w-10 h-10 rounded-xl bg-indigo-600 text-white flex items-center justify-center flex-shrink-0">
              <FileText className="w-5 h-5" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="font-semibold text-sm text-slate-900 truncate">{uploadedFile.name}</p>
              <p className="text-xs text-slate-500">
                {(uploadedFile.size / 1024 / 1024).toFixed(2)} MB
              </p>
            </div>
            {!uploading && (
              <button
                onClick={() => setUploadedFile(null)}
                className="p-1.5 hover:bg-indigo-100 rounded-lg text-slate-500"
              >
                <X className="w-4 h-4" />
              </button>
            )}
          </div>

          {uploading && (
            <div className="space-y-2 p-4 rounded-xl bg-slate-50 border border-slate-200">
              <div className="flex justify-between text-xs font-semibold text-slate-700">
                <span className="flex items-center gap-2">
                  <Loader2 className="w-3.5 h-3.5 animate-spin text-indigo-600" />
                  {uploadProgress < 100 ? 'Uploading PDF...' : 'Indexing chunks & embeddings...'}
                </span>
                <span>{uploadProgress}%</span>
              </div>
              <div className="w-full bg-slate-200 rounded-full h-2 overflow-hidden">
                <motion.div
                  className="bg-gradient-to-r from-indigo-600 to-violet-600 h-2 rounded-full"
                  initial={{ width: 0 }}
                  animate={{ width: `${uploadProgress}%` }}
                  transition={{ duration: 0.3 }}
                />
              </div>
            </div>
          )}
        </div>
      ) : (
        <div
          {...getRootProps()}
          className={`border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition-all duration-200 ${
            isDragActive
              ? 'border-indigo-500 bg-indigo-50/70'
              : 'border-slate-300 hover:border-indigo-400 hover:bg-slate-50/70'
          } ${uploading ? 'opacity-50 cursor-not-allowed' : ''}`}
        >
          <input {...getInputProps()} />
          <motion.div
            animate={isDragActive ? { scale: 1.04 } : { scale: 1 }}
            className="flex flex-col items-center"
          >
            <div className="w-14 h-14 bg-indigo-50 border border-indigo-100 rounded-2xl flex items-center justify-center mb-4">
              <Upload className="w-6 h-6 text-indigo-600" />
            </div>
            {isDragActive ? (
              <p className="text-indigo-600 font-semibold text-sm">Drop the PDF here</p>
            ) : (
              <>
                <p className="text-slate-800 font-semibold text-sm mb-1">
                  Drag &amp; drop your PDF here
                </p>
                <p className="text-xs text-slate-500">or click to browse local files</p>
                <span className="mt-3 inline-block px-2.5 py-1 rounded-full bg-slate-100 text-[11px] font-medium text-slate-500">
                  PDF format · Up to 50 MB
                </span>
              </>
            )}
          </motion.div>
        </div>
      )}

      <div className="pt-4 border-t border-slate-100 flex items-start gap-2.5 text-xs text-slate-500">
        <ShieldCheck className="w-4 h-4 text-teal-600 flex-shrink-0 mt-0.5" />
        <p className="leading-relaxed">
          Files are parsed and embedded locally into your private vector store for cited Q&amp;A and summarization.
        </p>
      </div>
    </Card>
  );
};
