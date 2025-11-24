'use client';

import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { motion } from 'framer-motion';
import { Upload, FileText, X, CheckCircle } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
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
  const { setChatContext } = useApp();

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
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
      
      // Optionally set chat context
      if (response.data?.pdf_id) {
        setChatContext({ pdfId: response.data.pdf_id });
      }
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Upload failed');
      setUploadedFile(null);
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  }, [onUploadSuccess, setChatContext]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
    },
    maxFiles: 1,
    disabled: uploading,
  });

  return (
    <Card className="sticky top-4">
      <div className="mb-4">
        <h2 className="text-xl font-bold text-gray-900 mb-1">Upload PDF</h2>
        <p className="text-sm text-gray-600">Upload academic research papers</p>
      </div>

      {uploadedFile ? (
        <div className="space-y-4">
          <div className="flex items-center gap-3 p-4 bg-primary-50 rounded-lg border border-primary-200">
            <FileText className="w-8 h-8 text-primary-600" />
            <div className="flex-1">
              <p className="font-medium text-gray-900">{uploadedFile.name}</p>
              <p className="text-sm text-gray-600">
                {(uploadedFile.size / 1024 / 1024).toFixed(2)} MB
              </p>
            </div>
            <button
              onClick={() => setUploadedFile(null)}
              className="p-1 hover:bg-primary-100 rounded"
            >
              <X className="w-5 h-5 text-gray-600" />
            </button>
          </div>

          {uploading && (
            <div className="space-y-2">
              <div className="flex justify-between text-sm text-gray-600">
                <span>Uploading...</span>
                <span>{uploadProgress}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <motion.div
                  className="bg-primary-600 h-2 rounded-full"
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
          className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all duration-200 ${
            isDragActive
              ? 'border-primary-500 bg-primary-50'
              : 'border-gray-300 hover:border-primary-400 hover:bg-gray-50'
          } ${uploading ? 'opacity-50 cursor-not-allowed' : ''}`}
        >
          <input {...getInputProps()} />
          <motion.div
            animate={isDragActive ? { scale: 1.05 } : { scale: 1 }}
            className="flex flex-col items-center"
          >
            <div className="w-16 h-16 bg-primary-100 rounded-full flex items-center justify-center mb-4">
              <Upload className="w-8 h-8 text-primary-600" />
            </div>
            {isDragActive ? (
              <p className="text-primary-600 font-medium">Drop the PDF here</p>
            ) : (
              <>
                <p className="text-gray-700 font-medium mb-1">
                  Drag & drop a PDF file here
                </p>
                <p className="text-sm text-gray-500">or click to browse</p>
                <p className="text-xs text-gray-400 mt-2">Max size: 50MB</p>
              </>
            )}
          </motion.div>
        </div>
      )}
    </Card>
  );
};

