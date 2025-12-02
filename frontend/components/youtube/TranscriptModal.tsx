'use client';

import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Loader2, FileText, Youtube, User, Calendar, Clock, Eye, ThumbsUp } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { youtubeAPI } from '@/services/api';
import { VoicePlayer } from '@/components/voice/VoicePlayer';
import toast from 'react-hot-toast';

interface TranscriptModalProps {
  isOpen: boolean;
  onClose: () => void;
  videoId: string;
  videoTitle?: string;
}

interface VideoDetails {
  title?: string;
  description?: string;
  channel_name?: string;
  channel_id?: string;
  duration_seconds?: number;
  view_count?: number;
  like_count?: number;
  published_at?: string;
  video_url?: string;
}

interface TranscriptSegment {
  id?: number;
  segment_index?: number;
  segment_text?: string;
  start_time?: number;
  end_time?: number;
  confidence?: number;
}

export const TranscriptModal: React.FC<TranscriptModalProps> = ({
  isOpen,
  onClose,
  videoId,
  videoTitle,
}) => {
  const [loading, setLoading] = useState(false);
  const [videoDetails, setVideoDetails] = useState<VideoDetails | null>(null);
  const [transcriptSegments, setTranscriptSegments] = useState<TranscriptSegment[]>([]);
  const [fullTranscript, setFullTranscript] = useState<string>('');

  useEffect(() => {
    if (isOpen && videoId) {
      loadTranscriptData();
    }
  }, [isOpen, videoId]);

  // Stop all audio when modal closes
  useEffect(() => {
    if (!isOpen) {
      // Stop all audio elements when modal closes
      const audioElements = document.querySelectorAll('audio');
      audioElements.forEach((audio) => {
        audio.pause();
        audio.currentTime = 0;
      });
    }
  }, [isOpen]);

  const loadTranscriptData = async () => {
    setLoading(true);
    try {
      const [videoResponse, transcriptResponse] = await Promise.all([
        youtubeAPI.getVideo(videoId),
        youtubeAPI.getTranscript(videoId).catch(() => null),
      ]);

      if (videoResponse.data?.video) {
        setVideoDetails(videoResponse.data.video);
      }

      if (transcriptResponse && transcriptResponse.data) {
        const transcriptData = transcriptResponse.data;
        if (transcriptData.segments) {
          setTranscriptSegments(transcriptData.segments);
          const fullText = transcriptData.segments
            .map((seg: TranscriptSegment) => seg.segment_text || '')
            .filter((text: string) => text.trim())
            .join(' ');
          setFullTranscript(fullText || transcriptData.full_text || '');
        } else if (transcriptData.full_text) {
          setFullTranscript(transcriptData.full_text);
        }
      }
    } catch (error: any) {
      console.error('Failed to load transcript:', error);
      toast.error(error.response?.data?.detail || 'Failed to load transcript');
    } finally {
      setLoading(false);
    }
  };

  const formatTime = (seconds?: number): string => {
    if (!seconds) return '00:00';
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);
    if (hours > 0) {
      return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }
    return `${minutes}:${secs.toString().padStart(2, '0')}`;
  };

  const formatDate = (dateString?: string): string => {
    if (!dateString) return 'N/A';
    try {
      const date = new Date(dateString);
      return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
      });
    } catch {
      return dateString;
    }
  };

  const formatNumber = (num?: number): string => {
    if (!num) return '0';
    if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
    if (num >= 1000) return `${(num / 1000).toFixed(1)}K`;
    return num.toString();
  };

  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 bg-black bg-opacity-50"
          onClick={onClose}
        />
        
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          exit={{ opacity: 0, scale: 0.95 }}
          className="relative bg-white rounded-2xl shadow-2xl max-w-6xl w-full max-h-[90vh] flex flex-col z-10"
          onClick={(e) => e.stopPropagation()}
        >
          <div className="flex items-center justify-between p-6 border-b border-gray-200 sticky top-0 bg-white rounded-t-2xl z-10">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-primary-100 rounded-lg">
                <FileText className="w-6 h-6 text-primary-600" />
              </div>
              <div>
                <h2 className="text-2xl font-bold text-gray-900">Video Transcript</h2>
                <p className="text-sm text-gray-600">{videoTitle || videoDetails?.title || 'Loading...'}</p>
              </div>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={onClose}
              className="p-2"
            >
              <X className="w-5 h-5" />
            </Button>
          </div>

          <div className="flex-1 overflow-y-auto p-6">
            {loading ? (
              <div className="flex flex-col items-center justify-center py-12">
                <Loader2 className="w-12 h-12 text-primary-600 animate-spin mb-4" />
                <p className="text-gray-600">Loading transcript...</p>
              </div>
            ) : (
              <div className="space-y-6">
                {videoDetails && (
                  <Card className="p-6 bg-gradient-to-br from-blue-50 to-indigo-50 border-2 border-blue-200">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <h3 className="text-lg font-bold text-gray-900 mb-4 flex items-center gap-2">
                          <Youtube className="w-5 h-5 text-red-600" />
                          Video Information
                        </h3>
                        <div className="space-y-3">
                          {videoDetails.title && (
                            <div>
                              <p className="text-xs font-semibold text-gray-600 uppercase tracking-wide mb-1">Title</p>
                              <p className="text-base font-semibold text-gray-900">{videoDetails.title}</p>
                            </div>
                          )}
                          {videoDetails.channel_name && (
                            <div>
                              <p className="text-xs font-semibold text-gray-600 uppercase tracking-wide mb-1 flex items-center gap-1">
                                <User className="w-3 h-3" />
                                Channel
                              </p>
                              <p className="text-base text-gray-800">{videoDetails.channel_name}</p>
                            </div>
                          )}
                          {videoDetails.published_at && (
                            <div>
                              <p className="text-xs font-semibold text-gray-600 uppercase tracking-wide mb-1 flex items-center gap-1">
                                <Calendar className="w-3 h-3" />
                                Published
                              </p>
                              <p className="text-base text-gray-800">{formatDate(videoDetails.published_at)}</p>
                            </div>
                          )}
                        </div>
                      </div>
                      <div>
                        <h3 className="text-lg font-bold text-gray-900 mb-4 flex items-center gap-2">
                          <Clock className="w-5 h-5 text-primary-600" />
                          Statistics
                        </h3>
                        <div className="space-y-3">
                          {videoDetails.duration_seconds && (
                            <div>
                              <p className="text-xs font-semibold text-gray-600 uppercase tracking-wide mb-1">Duration</p>
                              <p className="text-base text-gray-800">{formatTime(videoDetails.duration_seconds)}</p>
                            </div>
                          )}
                          {videoDetails.view_count !== undefined && (
                            <div>
                              <p className="text-xs font-semibold text-gray-600 uppercase tracking-wide mb-1 flex items-center gap-1">
                                <Eye className="w-3 h-3" />
                                Views
                              </p>
                              <p className="text-base text-gray-800">{formatNumber(videoDetails.view_count)}</p>
                            </div>
                          )}
                          {videoDetails.like_count !== undefined && (
                            <div>
                              <p className="text-xs font-semibold text-gray-600 uppercase tracking-wide mb-1 flex items-center gap-1">
                                <ThumbsUp className="w-3 h-3" />
                                Likes
                              </p>
                              <p className="text-base text-gray-800">{formatNumber(videoDetails.like_count)}</p>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                    {videoDetails.description && (
                      <div className="mt-4 pt-4 border-t border-blue-200">
                        <p className="text-xs font-semibold text-gray-600 uppercase tracking-wide mb-2">Description</p>
                        <p className="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed">
                          {videoDetails.description}
                        </p>
                      </div>
                    )}
                  </Card>
                )}

                <div className="bg-white rounded-lg border border-gray-200 p-6">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-xl font-bold text-gray-900 flex items-center gap-2">
                      <FileText className="w-5 h-5 text-primary-600" />
                      Full Transcript
                    </h3>
                    {fullTranscript && (
                      <VoicePlayer text={fullTranscript} />
                    )}
                  </div>
                  
                  {transcriptSegments.length > 0 ? (
                    <div className="space-y-4">
                      {transcriptSegments.map((segment, idx) => (
                        <div
                          key={segment.id || idx}
                          className="border-l-4 border-primary-500 pl-4 py-2 hover:bg-gray-50 transition-colors rounded-r"
                        >
                          <div className="flex items-start justify-between gap-4">
                            <div className="flex-1">
                              <p className="text-sm text-gray-600 mb-1">
                                {formatTime(segment.start_time)} - {formatTime(segment.end_time)}
                              </p>
                              <p className="text-base text-gray-900 leading-relaxed">
                                {segment.segment_text}
                              </p>
                            </div>
                            {segment.confidence && (
                              <div className="text-xs text-gray-500">
                                {Math.round(segment.confidence * 100)}%
                              </div>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : fullTranscript ? (
                    <div className="prose prose-lg max-w-none">
                      <p className="text-base text-gray-900 leading-relaxed whitespace-pre-wrap">
                        {fullTranscript}
                      </p>
                    </div>
                  ) : (
                    <div className="text-center py-12">
                      <FileText className="w-16 h-16 text-gray-300 mx-auto mb-4" />
                      <p className="text-gray-600">No transcript available for this video</p>
                      <p className="text-sm text-gray-500 mt-2">
                        The video may not have been transcribed yet.
                      </p>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
};

