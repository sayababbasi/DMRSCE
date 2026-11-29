// @ts-nocheck
'use client';

import { motion, AnimatePresence } from 'framer-motion';
import { X, FileText, Clock, Sparkles, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';

interface SummaryTypeModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSelect: (type: 'short' | 'medium' | 'detailed') => void;
  videoTitle?: string;
  videoDuration?: number;
  isProcessingSelection?: boolean;
  pendingType?: 'short' | 'medium' | 'detailed' | null;
}

export const SummaryTypeModal: React.FC<SummaryTypeModalProps> = ({
  isOpen,
  onClose,
  onSelect,
  videoTitle,
  videoDuration,
  isProcessingSelection = false,
  pendingType = null,
}) => {
  const formatDuration = (seconds?: number): string => {
    if (!seconds) return 'Unknown';
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const getEstimatedTime = (type: 'short' | 'medium' | 'detailed'): number => {
    if (!videoDuration) return 120;
    const durationMinutes = videoDuration / 60;
    const baseTimePerMinute = { short: 20, medium: 30, detailed: 45 };
    const estimated = Math.ceil(durationMinutes * baseTimePerMinute[type]);
    const minTime = type === 'short' ? 90 : type === 'medium' ? 120 : 150;
    const maxTime = type === 'short' ? 210 : type === 'medium' ? 330 : 630;
    return Math.max(minTime, Math.min(maxTime, estimated));
  };

  const summaryTypes = [
    {
      type: 'short' as const,
      title: 'Short Summary',
      description: 'Quick executive overview with essential takeaways',
      icon: Clock,
      color: 'bg-teal-50 text-teal-600 border border-teal-100',
      estimatedTime: getEstimatedTime('short'),
    },
    {
      type: 'medium' as const,
      title: 'Medium Summary',
      description: 'Balanced coverage of main themes and insights',
      icon: FileText,
      color: 'bg-indigo-50 text-indigo-600 border border-indigo-100',
      estimatedTime: getEstimatedTime('medium'),
    },
    {
      type: 'detailed' as const,
      title: 'Detailed Summary',
      description: 'Comprehensive breakdown with section-level depth',
      icon: Sparkles,
      color: 'bg-rose-50 text-rose-600 border border-rose-100',
      estimatedTime: getEstimatedTime('detailed'),
    },
  ];

  const formatTime = (seconds: number): string => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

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
              initial={{ opacity: 0, scale: 0.95, y: 12 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 12 }}
              className="bg-white rounded-3xl shadow-2xl border border-slate-200 max-w-lg w-full p-6 sm:p-7 relative pointer-events-auto"
              onClick={(e: any) => e.stopPropagation()}
            >
              <button
                onClick={onClose}
                className="absolute top-4 right-4 p-2 hover:bg-slate-100 rounded-xl transition-colors text-slate-400 hover:text-slate-600"
                aria-label="Close"
              >
                <X className="w-5 h-5" />
              </button>

              <div className="text-center mb-6 pr-6">
                <h2 className="text-xl sm:text-2xl font-bold text-slate-900 mb-1.5">
                  Select Summary Depth
                </h2>
                {videoTitle && (
                  <p className="text-sm text-slate-600 mb-1 line-clamp-2">{videoTitle}</p>
                )}
                {videoDuration && (
                  <p className="text-xs font-medium text-slate-400">
                    Video Duration: {formatDuration(videoDuration)}
                  </p>
                )}
              </div>

              <div className="space-y-3">
                {summaryTypes.map((summaryType) => {
                  const Icon = summaryType.icon;
                  const isPending = pendingType === summaryType.type && isProcessingSelection;
                  return (
                    <motion.button
                      key={summaryType.type}
                      onClick={() => onSelect(summaryType.type)}
                      whileHover={{ scale: isProcessingSelection ? 1 : 1.01 }}
                      whileTap={{ scale: isProcessingSelection ? 1 : 0.99 }}
                      disabled={isProcessingSelection}
                      className={`w-full p-4 border rounded-2xl transition-all text-left ${
                        isProcessingSelection
                          ? 'border-slate-200 bg-slate-50 cursor-not-allowed opacity-75'
                          : 'border-slate-200 hover:border-indigo-400 hover:bg-indigo-50/40'
                      }`}
                    >
                      <div className="flex items-start gap-4">
                        <div className={`p-3 rounded-xl ${summaryType.color}`}>
                          {isPending ? (
                            <Loader2 className="w-5 h-5 animate-spin" />
                          ) : (
                            <Icon className="w-5 h-5" />
                          )}
                        </div>
                        <div className="flex-1">
                          <div className="flex items-center justify-between mb-1">
                            <h3 className="font-bold text-sm sm:text-base text-slate-900">
                              {summaryType.title}
                            </h3>
                            <span className="text-xs font-semibold text-slate-500 bg-slate-100 px-2.5 py-0.5 rounded-full">
                              ~{formatTime(summaryType.estimatedTime)}
                            </span>
                          </div>
                          <p className="text-xs sm:text-sm text-slate-600">
                            {summaryType.description}
                          </p>
                        </div>
                      </div>
                    </motion.button>
                  );
                })}
              </div>

              <div className="mt-6 pt-4 border-t border-slate-100">
                <Button onClick={onClose} variant="outline" className="w-full">
                  Cancel
                </Button>
              </div>
            </motion.div>
          </div>
        </>
      )}
    </AnimatePresence>
  );
};
