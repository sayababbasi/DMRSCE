'use client';

import { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Loader2, FileCheck } from 'lucide-react';
import { Button } from '@/components/ui/Button';

interface SummaryModalProps {
  isOpen: boolean;
  onClose: () => void;
  onCancel: () => void;
  videoTitle?: string;
  videoDuration?: number; // in seconds
  estimatedTime: number; // in seconds
  summaryType?: 'short' | 'medium' | 'detailed';
}

export const SummaryModal: React.FC<SummaryModalProps> = ({
  isOpen,
  onClose,
  onCancel,
  videoTitle,
  videoDuration,
  estimatedTime,
  summaryType,
}) => {
  const [elapsedTime, setElapsedTime] = useState(0);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    if (isOpen) {
      setElapsedTime(0);
      
      // Start elapsed timer
      intervalRef.current = setInterval(() => {
        setElapsedTime((prev) => prev + 1);
      }, 1000);
    } else {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
      setElapsedTime(0);
    }

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [isOpen, estimatedTime]);

  const formatTime = (seconds: number): string => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const progress = estimatedTime > 0 ? Math.min(100, (elapsedTime / estimatedTime) * 100) : 0;
  const formattedSummaryType = summaryType ? `${summaryType.charAt(0).toUpperCase()}${summaryType.slice(1)}` : 'Selected';

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop - Click disabled (prevents closing) */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black bg-opacity-50 z-50"
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
            }} // Prevent closing on backdrop click
          />
          
          {/* Modal */}
          <div 
            className="fixed inset-0 z-50 flex items-center justify-center p-4 pointer-events-none"
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
            }}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.9 }}
              className="bg-white rounded-2xl shadow-2xl max-w-md w-full p-6 relative pointer-events-auto"
              onClick={(e) => e.stopPropagation()}
            >
              {/* Close button (disabled during processing) */}
              <button
                onClick={onCancel}
                className="absolute top-4 right-4 p-2 hover:bg-gray-100 rounded-lg transition-colors"
                aria-label="Cancel"
              >
                <X className="w-5 h-5 text-gray-500" />
              </button>

              <div className="text-center">
                {/* Icon */}
                <div className="mx-auto w-16 h-16 bg-primary-100 rounded-full flex items-center justify-center mb-4">
                  <FileCheck className="w-8 h-8 text-primary-600" />
                </div>

                {/* Title */}
                <h2 className="text-2xl font-bold text-gray-900 mb-2">
                  Generating {formattedSummaryType} Summary
                </h2>

                {videoTitle && (
                  <p className="text-sm text-gray-600 mb-6 line-clamp-2">
                    {videoTitle}
                  </p>
                )}

                {/* Circular Timer */}
                <div className="relative w-32 h-32 mx-auto mb-6">
                  <svg className="w-32 h-32 transform -rotate-90">
                    {/* Background circle */}
                    <circle
                      cx="64"
                      cy="64"
                      r="56"
                      stroke="#e5e7eb"
                      strokeWidth="8"
                      fill="none"
                    />
                    {/* Progress circle */}
                    <circle
                      cx="64"
                      cy="64"
                      r="56"
                      stroke="#3b82f6"
                      strokeWidth="8"
                      fill="none"
                      strokeDasharray={`${2 * Math.PI * 56}`}
                      strokeDashoffset={`${2 * Math.PI * 56 * (1 - progress / 100)}`}
                      strokeLinecap="round"
                      className="transition-all duration-1000 ease-linear"
                    />
                  </svg>
                  
                  {/* Time text in center */}
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="text-center">
                      <div className="text-3xl font-bold text-gray-900">
                        {formatTime(elapsedTime)}
                      </div>
                      <div className="text-xs text-gray-500 mt-1">elapsed</div>
                      {estimatedTime > 0 && (
                        <div className="text-[11px] text-gray-400 mt-1">
                          Est. {formatTime(estimatedTime)}
                        </div>
                      )}
                    </div>
                  </div>
                </div>

                {/* Loading indicator */}
                <div className="flex items-center justify-center gap-2 mb-6">
                  <Loader2 className="w-5 h-5 text-primary-600 animate-spin" />
                  <p className="text-sm text-gray-600">
                    Processing video transcript...
                  </p>
                </div>

                {/* Cancel Button */}
                <Button
                  onClick={onCancel}
                  variant="outline"
                  className="w-full"
                >
                  Cancel Summary Generation
                </Button>

                <p className="text-xs text-gray-500 mt-4">
                  This may take a few minutes depending on video length
                </p>
              </div>
            </motion.div>
          </div>
        </>
      )}
    </AnimatePresence>
  );
};

