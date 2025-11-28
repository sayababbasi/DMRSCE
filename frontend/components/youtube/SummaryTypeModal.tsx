'use client';

import { motion, AnimatePresence } from 'framer-motion';
import { X, FileText, Clock, Sparkles, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';

interface SummaryTypeModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSelect: (type: 'short' | 'medium' | 'detailed') => void;
  videoTitle?: string;
  videoDuration?: number; // in seconds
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
    if (!videoDuration) return 120; // Default 2 minutes
    
    const durationMinutes = videoDuration / 60;
    
    // Base time per minute of video
    const baseTimePerMinute = {
      short: 20,    // 20 seconds per minute
      medium: 30,   // 30 seconds per minute
      detailed: 45   // 45 seconds per minute
    };
    
    const estimated = Math.ceil(durationMinutes * baseTimePerMinute[type]);
    
    // Minimum and maximum bounds (increased by 30 seconds)
    const minTime = type === 'short' ? 90 : type === 'medium' ? 120 : 150;
    const maxTime = type === 'short' ? 210 : type === 'medium' ? 330 : 630;
    
    return Math.max(minTime, Math.min(maxTime, estimated));
  };

  const summaryTypes = [
    {
      type: 'short' as const,
      title: 'Short Summary',
      description: 'Quick overview with key points',
      icon: Clock,
      color: 'bg-blue-100 text-blue-600',
      estimatedTime: getEstimatedTime('short'),
    },
    {
      type: 'medium' as const,
      title: 'Medium Summary',
      description: 'Balanced summary with main topics',
      icon: FileText,
      color: 'bg-green-100 text-green-600',
      estimatedTime: getEstimatedTime('medium'),
    },
    {
      type: 'detailed' as const,
      title: 'Detailed Summary',
      description: 'Comprehensive summary with all details',
      icon: Sparkles,
      color: 'bg-purple-100 text-purple-600',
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
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black bg-opacity-50 z-50"
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
            }}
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
              className="bg-white rounded-2xl shadow-2xl max-w-lg w-full p-6 relative pointer-events-auto"
              onClick={(e) => e.stopPropagation()}
            >
              {/* Close button */}
              <button
                onClick={onClose}
                className="absolute top-4 right-4 p-2 hover:bg-gray-100 rounded-lg transition-colors"
                aria-label="Close"
              >
                <X className="w-5 h-5 text-gray-500" />
              </button>

              <div className="text-center mb-6">
                <h2 className="text-2xl font-bold text-gray-900 mb-2">
                  Select Summary Type
                </h2>
                {videoTitle && (
                  <p className="text-sm text-gray-600 mb-1 line-clamp-2">
                    {videoTitle}
                  </p>
                )}
                {videoDuration && (
                  <p className="text-xs text-gray-500">
                    Duration: {formatDuration(videoDuration)}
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
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      disabled={isProcessingSelection}
                      className={`w-full p-4 border-2 rounded-xl transition-all text-left ${
                        isProcessingSelection
                          ? 'border-gray-200 bg-gray-50 cursor-not-allowed'
                          : 'border-gray-200 hover:border-primary-500 hover:bg-primary-50'
                      }`}
                    >
                      <div className="flex items-start gap-4">
                        <div className={`p-3 rounded-lg ${summaryType.color}`}>
                          {isPending ? (
                            <Loader2 className="w-6 h-6 animate-spin" />
                          ) : (
                            <Icon className="w-6 h-6" />
                          )}
                        </div>
                        <div className="flex-1">
                          <div className="flex items-center justify-between mb-1">
                            <h3 className="font-semibold text-gray-900">
                              {summaryType.title}
                            </h3>
                            <span className="text-xs text-gray-500 bg-gray-100 px-2 py-1 rounded">
                              ~{formatTime(summaryType.estimatedTime)}
                            </span>
                          </div>
                          <p className="text-sm text-gray-600">
                            {summaryType.description}
                          </p>
                        </div>
                      </div>
                    </motion.button>
                  );
                })}
              </div>

              <div className="mt-6 pt-4 border-t border-gray-200">
                <Button
                  onClick={onClose}
                  variant="outline"
                  className="w-full"
                >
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

