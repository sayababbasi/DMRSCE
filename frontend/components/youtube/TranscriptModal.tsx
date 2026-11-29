// @ts-nocheck
'use client';

import { useState, useEffect, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  X,
  Loader2,
  FileText,
  Video,
  User,
  Calendar,
  Clock,
  Eye,
  ThumbsUp,
  Search,
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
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
  const [segmentQuery, setSegmentQuery] = useState('');

  useEffect(() => {
    if (isOpen && videoId) {
      setSegmentQuery('');
      loadTranscriptData();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen, videoId]);

  useEffect(() => {
    if (!isOpen) {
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

  const filteredSegments = useMemo(() => {
    if (!segmentQuery.trim()) return transcriptSegments;
    const q = segmentQuery.toLowerCase();
    return transcriptSegments.filter((seg) =>
      (seg.segment_text || '').toLowerCase().includes(q)
    );
  }, [transcriptSegments, segmentQuery]);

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
          className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm"
          onClick={onClose}
        />

        <motion.div
          initial={{ opacity: 0, scale: 0.96 }}
          animate={{ opacity: 1, scale: 1 }}
          exit={{ opacity: 0, scale: 0.96 }}
          className="relative bg-white rounded-3xl shadow-2xl border border-slate-200 max-w-5xl w-full max-h-[90vh] flex flex-col z-10 overflow-hidden"
          onClick={(e: any) => e.stopPropagation()}
        >
          <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100 sticky top-0 bg-white z-10">
            <div className="flex items-center gap-3 min-w-0">
              <div className="p-2.5 bg-indigo-50 border border-indigo-100 rounded-xl flex-shrink-0">
                <FileText className="w-5 h-5 text-indigo-600" />
              </div>
              <div className="min-w-0">
                <h2 className="text-lg sm:text-xl font-bold text-slate-900">Video Transcript</h2>
                <p className="text-xs text-slate-500 truncate">
                  {videoTitle || videoDetails?.title || 'Loading...'}
                </p>
              </div>
            </div>
            <Button variant="ghost" size="sm" onClick={onClose} className="p-2">
              <X className="w-5 h-5" />
            </Button>
          </div>

          <div className="flex-1 overflow-y-auto p-6 custom-scrollbar">
            {loading ? (
              <div className="flex flex-col items-center justify-center py-16">
                <Loader2 className="w-10 h-10 text-indigo-600 animate-spin mb-3" />
                <p className="text-sm font-medium text-slate-500">Loading transcript...</p>
              </div>
            ) : (
              <div className="space-y-6">
                {videoDetails && (
                  <Card className="p-5 bg-slate-50/80 border-slate-200/80">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      <div>
                        <h3 className="text-sm font-bold text-slate-900 mb-3 flex items-center gap-2">
                          <Video className="w-4 h-4 text-rose-500" />
                          Video Metadata
                        </h3>
                        <div className="space-y-2 text-xs">
                          {videoDetails.title && (
                            <div>
                              <span className="text-slate-400 uppercase font-semibold block">
                                Title
                              </span>
                              <span className="text-sm font-semibold text-slate-800">
                                {videoDetails.title}
                              </span>
                            </div>
                          )}
                          {videoDetails.channel_name && (
                            <div className="flex items-center gap-1.5 text-slate-600">
                              <User className="w-3.5 h-3.5 text-slate-400" />
                              <span>{videoDetails.channel_name}</span>
                            </div>
                          )}
                          {videoDetails.published_at && (
                            <div className="flex items-center gap-1.5 text-slate-600">
                              <Calendar className="w-3.5 h-3.5 text-slate-400" />
                              <span>{formatDate(videoDetails.published_at)}</span>
                            </div>
                          )}
                        </div>
                      </div>

                      <div>
                        <h3 className="text-sm font-bold text-slate-900 mb-3 flex items-center gap-2">
                          <Clock className="w-4 h-4 text-indigo-600" />
                          Metrics
                        </h3>
                        <div className="flex flex-wrap gap-3 text-xs">
                          {videoDetails.duration_seconds && (
                            <div className="px-3 py-2 rounded-xl bg-white border border-slate-200">
                              <span className="text-slate-400 block">Duration</span>
                              <span className="font-bold text-slate-800">
                                {formatTime(videoDetails.duration_seconds)}
                              </span>
                            </div>
                          )}
                          {videoDetails.view_count !== undefined && (
                            <div className="px-3 py-2 rounded-xl bg-white border border-slate-200">
                              <span className="text-slate-400 flex items-center gap-1">
                                <Eye className="w-3 h-3" /> Views
                              </span>
                              <span className="font-bold text-slate-800">
                                {formatNumber(videoDetails.view_count)}
                              </span>
                            </div>
                          )}
                          {videoDetails.like_count !== undefined && (
                            <div className="px-3 py-2 rounded-xl bg-white border border-slate-200">
                              <span className="text-slate-400 flex items-center gap-1">
                                <ThumbsUp className="w-3 h-3" /> Likes
                              </span>
                              <span className="font-bold text-slate-800">
                                {formatNumber(videoDetails.like_count)}
                              </span>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  </Card>
                )}

                <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 space-y-4">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
                      <FileText className="w-4 h-4 text-indigo-600" />
                      Transcript Segments
                    </h3>
                    <div className="flex items-center gap-2">
                      {fullTranscript && <VoicePlayer text={fullTranscript} />}
                    </div>
                  </div>

                  {transcriptSegments.length > 0 && (
                    <Input
                      placeholder="Search inside transcript..."
                      value={segmentQuery}
                      onChange={(e) => setSegmentQuery(e.target.value)}
                      leftIcon={<Search className="w-4 h-4" />}
                    />
                  )}

                  {filteredSegments.length > 0 ? (
                    <div className="space-y-3">
                      {filteredSegments.map((segment, idx) => (
                        <div
                          key={segment.id || idx}
                          className="border-l-4 border-indigo-500 pl-4 py-2.5 bg-slate-50/60 hover:bg-indigo-50/40 transition-colors rounded-r-xl"
                        >
                          <div className="flex items-start justify-between gap-4">
                            <div className="flex-1">
                              <span className="inline-block text-[11px] font-mono font-semibold text-indigo-700 bg-indigo-50 px-2 py-0.5 rounded mb-1.5">
                                {formatTime(segment.start_time)} – {formatTime(segment.end_time)}
                              </span>
                              <p className="text-sm text-slate-800 leading-relaxed">
                                {segment.segment_text}
                              </p>
                            </div>
                            {segment.confidence && (
                              <span className="text-[11px] font-semibold text-slate-400">
                                {Math.round(segment.confidence * 100)}%
                              </span>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : fullTranscript ? (
                    <p className="text-sm text-slate-800 leading-relaxed whitespace-pre-wrap">
                      {fullTranscript}
                    </p>
                  ) : (
                    <div className="text-center py-12">
                      <FileText className="w-12 h-12 text-slate-300 mx-auto mb-3" />
                      <p className="text-sm font-semibold text-slate-600">
                        No transcript available
                      </p>
                      <p className="text-xs text-slate-400 mt-1">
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
