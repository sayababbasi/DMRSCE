'use client';

import { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import {
  Video,
  Search,
  MessageSquare,
  FileCheck,
  Clock,
  FileText,
  Layers,
  Play,
} from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { CardSkeleton } from '@/components/ui/Skeleton';
import { EmptyState } from '@/components/ui/EmptyState';
import { youtubeAPI } from '@/services/api';
import { useApp } from '@/contexts/AppContext';
import toast from 'react-hot-toast';
import { useRouter } from 'next/navigation';
import Image from 'next/image';
import { SummaryModal } from './SummaryModal';
import { SummaryTypeModal } from './SummaryTypeModal';
import { TranscriptModal } from './TranscriptModal';

interface YouTubeVideo {
  id: number;
  video_id: string;
  title?: string;
  channel_name?: string;
  duration_seconds?: number;
  duration?: number;
  uploaded_at?: string;
  created_at?: string;
  total_chunks?: number;
  total_segments?: number;
  is_transcribed?: boolean;
  thumbnail_url?: string;
}

export const YouTubeList: React.FC = () => {
  const [videos, setVideos] = useState<YouTubeVideo[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [summaryTypeModal, setSummaryTypeModal] = useState<{
    isOpen: boolean;
    videoId: string | null;
    videoTitle?: string;
    videoDuration?: number;
    isChecking?: boolean;
    pendingType?: 'short' | 'medium' | 'detailed' | null;
  }>({
    isOpen: false,
    videoId: null,
    isChecking: false,
    pendingType: null,
  });
  const [summaryModal, setSummaryModal] = useState<{
    isOpen: boolean;
    videoId: string | null;
    videoTitle?: string;
    videoDuration?: number;
    summaryType?: 'short' | 'medium' | 'detailed';
  }>({
    isOpen: false,
    videoId: null,
    summaryType: undefined,
  });
  const [summarizing, setSummarizing] = useState<string | null>(null);
  const [transcriptModal, setTranscriptModal] = useState<{
    isOpen: boolean;
    videoId: string | null;
    videoTitle?: string;
  }>({
    isOpen: false,
    videoId: null,
  });
  const abortControllerRef = useRef<AbortController | null>(null);
  const summaryCacheRef = useRef<Map<string, boolean>>(new Map());
  const { setChatContext } = useApp();
  const router = useRouter();

  useEffect(() => {
    loadVideos();
  }, []);

  const loadVideos = async () => {
    try {
      const response = await youtubeAPI.list();
      let videosData = [];
      if (Array.isArray(response.data)) {
        videosData = response.data;
      } else if (response.data?.videos && Array.isArray(response.data.videos)) {
        videosData = response.data.videos;
      } else if (response.data?.data && Array.isArray(response.data.data)) {
        videosData = response.data.data;
      }

      videosData = videosData.map((video: any) => ({
        ...video,
        video_id: video.video_id || video.youtube_video_id || video.id?.toString(),
        duration_seconds: video.duration_seconds || video.duration,
      }));

      setVideos(videosData);
    } catch (error: any) {
      console.error('Failed to load videos:', error);
      toast.error(error.response?.data?.detail || error.message || 'Failed to load videos');
      setVideos([]);
    } finally {
      setLoading(false);
    }
  };

  const handleChat = (videoId: string) => {
    setChatContext({ videoId });
    router.push(`/dashboard/chat?video=${videoId}`);
  };

  const handleTranscribe = (videoId: string) => {
    const video = videos.find((v) => v.video_id === videoId);
    setTranscriptModal({
      isOpen: true,
      videoId,
      videoTitle: video?.title,
    });
  };

  const calculateEstimatedTime = (
    durationSeconds?: number,
    summaryType: 'short' | 'medium' | 'detailed' = 'medium'
  ): number => {
    if (!durationSeconds) {
      return summaryType === 'short' ? 90 : summaryType === 'medium' ? 120 : 150;
    }
    const durationMinutes = durationSeconds / 60;
    const baseTimePerMinute = { short: 20, medium: 30, detailed: 45 };
    const estimated = Math.ceil(durationMinutes * baseTimePerMinute[summaryType]);
    const minTime = summaryType === 'short' ? 90 : summaryType === 'medium' ? 120 : 150;
    const maxTime = summaryType === 'short' ? 210 : summaryType === 'medium' ? 330 : 630;
    return Math.max(minTime, Math.min(maxTime, estimated));
  };

  const summaryCacheKey = (videoId: string, summaryType: 'short' | 'medium' | 'detailed') =>
    `${videoId}:${summaryType}`;

  const checkSummaryExists = async (
    videoId: string,
    summaryType: 'short' | 'medium' | 'detailed'
  ) => {
    const key = summaryCacheKey(videoId, summaryType);
    if (summaryCacheRef.current.get(key)) return true;

    try {
      await youtubeAPI.getSummary(videoId, summaryType);
      summaryCacheRef.current.set(key, true);
      return true;
    } catch (error: any) {
      if (error?.response?.status === 404) {
        summaryCacheRef.current.delete(key);
        return false;
      }
      throw error;
    }
  };

  const startSummaryGeneration = (
    videoId: string,
    type: 'short' | 'medium' | 'detailed'
  ) => {
    const video = videos.find((v) => v.video_id === videoId);
    const videoDuration = video?.duration_seconds || video?.duration;

    setSummaryModal({
      isOpen: true,
      videoId,
      videoTitle: video?.title,
      videoDuration,
      summaryType: type,
    });
    setSummarizing(videoId);

    abortControllerRef.current = new AbortController();
    generateSummary(videoId, type);
  };

  const handleSummarizeClick = (videoId: string) => {
    if (summarizing === videoId || summaryTypeModal.isOpen || summaryModal.isOpen) {
      return;
    }
    const video = videos.find((v) => v.video_id === videoId);
    setSummaryTypeModal({
      isOpen: true,
      videoId,
      videoTitle: video?.title,
      videoDuration: video?.duration_seconds || video?.duration,
      isChecking: false,
      pendingType: null,
    });
  };

  const handleSummaryTypeSelect = async (type: 'short' | 'medium' | 'detailed') => {
    const videoId = summaryTypeModal.videoId;
    if (!videoId) return;

    setSummaryTypeModal((prev) => ({ ...prev, isChecking: true, pendingType: type }));

    try {
      const exists = await checkSummaryExists(videoId, type);
      if (exists) {
        toast.success('Showing saved summary');
        setSummaryTypeModal({
          isOpen: false,
          videoId: null,
          isChecking: false,
          pendingType: null,
        });
        router.push(`/dashboard/summary?video=${videoId}&type=${type}`);
        return;
      }

      setSummaryTypeModal({
        isOpen: false,
        videoId: null,
        isChecking: false,
        pendingType: null,
      });
      startSummaryGeneration(videoId, type);
    } catch (error: any) {
      console.error('Failed to check summary status', error);
      toast.error(error?.response?.data?.detail || 'Failed to check summary status');
      setSummaryTypeModal((prev) => ({ ...prev, isChecking: false, pendingType: null }));
    }
  };

  const generateSummary = async (
    videoId: string,
    summaryType: 'short' | 'medium' | 'detailed'
  ) => {
    try {
      await youtubeAPI.summarize(videoId, summaryType, {
        saveHistory: true,
        signal: abortControllerRef.current?.signal,
      });

      setSummaryModal({ isOpen: false, videoId: null, summaryType: undefined });
      setSummarizing(null);
      toast.success('Summary generated and saved!');
      summaryCacheRef.current.set(summaryCacheKey(videoId, summaryType), true);
      router.push(`/dashboard/summary?video=${videoId}&type=${summaryType}`);
    } catch (error: any) {
      const isAborted =
        error.name === 'AbortError' ||
        error.code === 'ERR_CANCELED' ||
        abortControllerRef.current?.signal.aborted;

      setSummaryModal({ isOpen: false, videoId: null, summaryType: undefined });
      setSummarizing(null);
      if (!isAborted) {
        toast.error(error.response?.data?.detail || error.message || 'Failed to generate summary');
      }
    }
  };

  const formatDuration = (seconds?: number) => {
    const duration = seconds || 0;
    if (!duration) return 'N/A';
    const hours = Math.floor(duration / 3600);
    const minutes = Math.floor((duration % 3600) / 60);
    const secs = duration % 60;
    if (hours > 0) {
      return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }
    return `${minutes}:${secs.toString().padStart(2, '0')}`;
  };

  const filteredVideos = videos.filter(
    (video) =>
      video.title?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      video.channel_name?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  if (loading) {
    return <CardSkeleton rows={4} />;
  }

  return (
    <Card>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-5">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Processed Videos</h2>
          <p className="text-xs text-slate-500">
            {videos.length} {videos.length === 1 ? 'video' : 'videos'} in your library
          </p>
        </div>
      </div>

      <div className="mb-5">
        <Input
          placeholder="Search videos by title or channel..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          leftIcon={<Search className="w-4 h-4" />}
        />
      </div>

      {filteredVideos.length === 0 ? (
        <EmptyState
          icon={Video}
          title={searchQuery ? 'No matching videos found' : 'No videos processed yet'}
          description={
            searchQuery
              ? 'Try a different video title or channel keyword.'
              : 'Paste a YouTube lecture URL on the left to transcribe and analyze it.'
          }
        />
      ) : (
        <div className="space-y-4 max-h-[calc(100vh-300px)] overflow-y-auto pr-1 custom-scrollbar">
          {filteredVideos.map((video) => {
            const MotionDiv = motion.div as any;
            return (
            <MotionDiv
              key={video.id}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="border border-slate-200/80 rounded-2xl overflow-hidden hover:border-indigo-200 hover:shadow-md transition-all bg-white p-4"
            >
              <div className="flex flex-col sm:flex-row gap-4">
                {video.video_id ? (
                  <div
                    className="relative w-full sm:w-40 aspect-video sm:aspect-auto sm:h-24 bg-slate-900 rounded-xl overflow-hidden flex-shrink-0 cursor-pointer group"
                    onClick={() => router.push(`/dashboard/youtube/${video.video_id}`)}
                  >
                    <Image
                      src={`https://img.youtube.com/vi/${video.video_id}/mqdefault.jpg`}
                      alt={video.title || 'Video thumbnail'}
                      fill
                      className="object-cover transition-transform duration-300 group-hover:scale-105"
                      unoptimized
                    />
                    <div className="absolute inset-0 bg-slate-950/20 group-hover:bg-slate-950/10 flex items-center justify-center transition-colors">
                      <div className="w-9 h-9 rounded-full bg-white/90 text-slate-900 flex items-center justify-center shadow-md">
                        <Play className="w-4 h-4 ml-0.5" />
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="w-full sm:w-40 h-24 bg-slate-100 rounded-xl flex items-center justify-center flex-shrink-0">
                    <Video className="w-8 h-8 text-slate-400" />
                  </div>
                )}

                <div className="flex-1 min-w-0">
                  <h3
                    className="font-bold text-sm sm:text-base text-slate-900 mb-1 line-clamp-2 cursor-pointer hover:text-indigo-600 transition-colors"
                    onClick={() => router.push(`/dashboard/youtube/${video.video_id}`)}
                  >
                    {video.title || `Video ${video.video_id}`}
                  </h3>
                  {video.channel_name && (
                    <p className="text-xs font-medium text-slate-500 mb-2">{video.channel_name}</p>
                  )}
                  <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500">
                    <span className="inline-flex items-center gap-1">
                      <Clock className="w-3.5 h-3.5 text-slate-400" />
                      {formatDuration(video.duration_seconds || video.duration)}
                    </span>
                    {video.total_chunks && (
                      <span className="inline-flex items-center gap-1">
                        <Layers className="w-3.5 h-3.5 text-slate-400" />
                        {video.total_chunks} chunks
                      </span>
                    )}
                    {video.is_transcribed && (
                      <span className="px-2 py-0.5 bg-emerald-50 text-emerald-700 border border-emerald-200 rounded-full text-[11px] font-semibold">
                        Transcribed
                      </span>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center gap-2 mt-3.5">
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => handleChat(video.video_id)}
                      title="Chat with this video"
                    >
                      <MessageSquare className="w-3.5 h-3.5" />
                      Chat
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleSummarizeClick(video.video_id)}
                      disabled={summarizing === video.video_id || summaryModal.isOpen}
                      title="Generate summary"
                    >
                      <FileCheck className="w-3.5 h-3.5" />
                      {summarizing === video.video_id ? 'Generating...' : 'Summarize'}
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleTranscribe(video.video_id)}
                      title="View transcript"
                    >
                      <FileText className="w-3.5 h-3.5" />
                      Transcript
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => router.push(`/dashboard/youtube/${video.video_id}`)}
                      className="text-indigo-600 hover:text-indigo-700 hover:bg-indigo-50"
                      title="View Details & Watch"
                    >
                      <Video className="w-3.5 h-3.5" />
                      Watch
                    </Button>
                  </div>
                </div>
              </div>
            </MotionDiv>
            );
          })}
        </div>
      )}

      {/* Summary & Transcript Modals */}
      <SummaryTypeModal
        isOpen={summaryTypeModal.isOpen}
        onClose={() =>
          setSummaryTypeModal({
            isOpen: false,
            videoId: null,
            isChecking: false,
            pendingType: null,
          })
        }
        onSelect={handleSummaryTypeSelect}
        videoTitle={summaryTypeModal.videoTitle}
        videoDuration={summaryTypeModal.videoDuration}
        isProcessingSelection={summaryTypeModal.isChecking}
        pendingType={summaryTypeModal.pendingType}
      />
      <SummaryModal
        isOpen={summaryModal.isOpen}
        onClose={() => {}}
        videoTitle={summaryModal.videoTitle}
        videoDuration={summaryModal.videoDuration}
        estimatedTime={
          summaryModal.videoId
            ? calculateEstimatedTime(
                summaryModal.videoDuration,
                summaryModal.summaryType || 'medium'
              )
            : 120
        }
        summaryType={summaryModal.summaryType}
      />
      <TranscriptModal
        isOpen={transcriptModal.isOpen}
        onClose={() => setTranscriptModal({ isOpen: false, videoId: null })}
        videoId={transcriptModal.videoId || ''}
        videoTitle={transcriptModal.videoTitle}
      />
    </Card>
  );
};
