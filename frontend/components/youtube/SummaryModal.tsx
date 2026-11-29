// @ts-nocheck
'use client';

import { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Loader2, FileCheck } from 'lucide-react';

interface SummaryModalProps {
  isOpen: boolean;
  onClose: () => void;
  videoTitle?: string;
  videoDuration?: number;
  estimatedTime: number;
  summaryType?: 'short' | 'medium' | 'detailed';
}

export const SummaryModal: React.FC<SummaryModalProps> = ({
  isOpen,
  videoTitle,
  estimatedTime,
  summaryType,
}) => {
  const [elapsedTime, setElapsedTime] = useState(0);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    if (isOpen) {
      setElapsedTime(0);
      intervalRef.current = setInterval(() => {
        setElapsedTime((prev) => prev + 1);
      }, 1000);
    } else {
      const audioElements = document.querySelectorAll('audio');
      audioElements.forEach((audio) => {
        audio.pause();
        audio.currentTime = 0;
      });
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
      setElapsedTime(0);
    }

    return () => {
      const audioElements = document.querySelectorAll('audio');
      audioElements.forEach((audio) => {
        audio.pause();
        audio.currentTime = 0;
      });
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
  const formattedSummaryType = summaryType
    ? `${summaryType.charAt(0).toUpperCase()}${summaryType.slice(1)}`
    : 'Selected';

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50"
            onClick={(e: any) => {
              e.preventDefault();
              e.stopPropagation();
            }}
          />

          <div
            className="fixed inset-0 z-50 flex items-center justify-center p-4 pointer-events-none"
            onClick={(e: any) => {
              e.preventDefault();
              e.stopPropagation();
            }}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.94 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.94 }}
              className="bg-white rounded-3xl shadow-2xl border border-slate-200 max-w-md w-full p-7 relative pointer-events-auto"
              onClick={(e: any) => e.stopPropagation()}
            >
              <div className="text-center">
                <div className="mx-auto w-14 h-14 bg-indigo-50 border border-indigo-100 rounded-2xl flex items-center justify-center mb-4">
                  <FileCheck className="w-7 h-7 text-indigo-600" />
                </div>

                <h2 className="text-xl font-bold text-slate-900 mb-1.5">
                  Generating {formattedSummaryType} Summary
                </h2>

                {videoTitle && (
                  <p className="text-xs sm:text-sm text-slate-500 mb-6 line-clamp-2">
                    {videoTitle}
                  </p>
                )}

                <div className="relative w-32 h-32 mx-auto mb-6">
                  <svg className="w-32 h-32 transform -rotate-90">
                    <circle
                      cx="64"
                      cy="64"
                      r="56"
                      stroke="#e2e8f0"
                      strokeWidth="8"
                      fill="none"
                    />
                    <circle
                      cx="64"
                      cy="64"
                      r="56"
                      stroke="#4f46e5"
                      strokeWidth="8"
                      fill="none"
                      strokeDasharray={`${2 * Math.PI * 56}`}
                      strokeDashoffset={`${2 * Math.PI * 56 * (1 - progress / 100)}`}
                      strokeLinecap="round"
                      className="transition-all duration-1000 ease-linear"
                    />
                  </svg>

                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="text-center">
                      <div className="text-2xl font-extrabold text-slate-900">
                        {formatTime(elapsedTime)}
                      </div>
                      <div className="text-[11px] text-slate-400">elapsed</div>
                      {estimatedTime > 0 && (
                        <div className="text-[10px] text-slate-400 mt-0.5">
                          Est. {formatTime(estimatedTime)}
                        </div>
                      )}
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-center gap-2 mb-3">
                  <Loader2 className="w-4 h-4 text-indigo-600 animate-spin" />
                  <p className="text-sm font-medium text-slate-700">
                    Synthesizing transcript insights...
                  </p>
                </div>

                <p className="text-xs text-slate-400">
                  Local model inference time varies with video length.
                </p>
              </div>
            </motion.div>
          </div>
        </>
      )}
    </AnimatePresence>
  );
};
