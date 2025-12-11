'use client';

import { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Youtube, Search, MessageSquare, FileCheck, Clock, ExternalLink, FileText } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { youtubeAPI } from '@/services/api';
import { useApp } from '@/contexts/AppContext';
import toast from 'react-hot-toast';
import { useRouter, useSearchParams } from 'next/navigation';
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
  const [highlightedVideoId, setHighlightedVideoId] = useState<string | null>(null);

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
  const { setChatContext, user } = useApp();
  const router = useRouter();
  const searchParams = useSearchParams();

  useEffect(() => {
    loadVideos();
  }, []);

  // Handle highlighting and scrolling when videos are loaded and ID param exists
  useEffect(() => {
    const targetVideoId = searchParams.get('id');
    if (!loading && videos.length > 0 && targetVideoId) {
      // Find the video (targetVideoId is the youtube string ID, e.g. dQw4w9WgXcQ)
      const targetVideo = videos.find(v => v.video_id === targetVideoId);

      if (targetVideo) {
        setHighlightedVideoId(targetVideoId);

        // Short delay to ensure DOM is ready
        setTimeout(() => {
          const element = document.getElementById(`video-${targetVideoId}`);
          if (element) {
            element.scrollIntoView({ behavior: 'smooth', block: 'center' });

            // Remove highlight after 3 seconds
            setTimeout(() => {
              setHighlightedVideoId(null);
              // Optional: Clear URL param without reload
              // router.replace('/dashboard/youtube', { scroll: false });
            }, 3000);
          }
        }, 100);
      }
    }
  }, [loading, videos, searchParams]);

  const loadVideos = async () => {
    try {
      const response = await youtubeAPI.list();
      // Backend returns array directly
      let videosData = [];
      if (Array.isArray(response.data)) {
        videosData = response.data;
      } else if (response.data?.videos && Array.isArray(response.data.videos)) {
        videosData = response.data.videos;
      } else if (response.data?.data && Array.isArray(response.data.data)) {
        videosData = response.data.data;
      }

      // Ensure all videos have proper structure
      videosData = videosData.map((video: any) => ({
        ...video,
        video_id: video.video_id || video.youtube_video_id || video.id?.toString(),
        duration_seconds: video.duration_seconds || video.duration,
      }));

      setVideos(videosData);
    } catch (error: any) {
      console.error('Failed to load videos:', error);
      const errorMsg = error.response?.data?.detail || error.message || 'Failed to load videos';
      toast.error(errorMsg);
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
    const video = videos.find(v => v.video_id === videoId);
    setTranscriptModal({
      isOpen: true,
      videoId,
      videoTitle: video?.title,
    });
  };

  const calculateEstimatedTime = (durationSeconds?: number, summaryType: 'short' | 'medium' | 'detailed' = 'medium'): number => {
    if (!durationSeconds) {
      return summaryType === 'short' ? 90 : summaryType === 'medium' ? 120 : 150;
    }

    const durationMinutes = durationSeconds / 60;

    // Base time per minute of video
    const baseTimePerMinute = {
      short: 20,    // 20 seconds per minute
      medium: 30,   // 30 seconds per minute
      detailed: 45   // 45 seconds per minute
    };

    const estimated = Math.ceil(durationMinutes * baseTimePerMinute[summaryType]);

    // Minimum and maximum bounds (increased by 30 seconds)
    const minTime = summaryType === 'short' ? 90 : summaryType === 'medium' ? 120 : 150;
    const maxTime = summaryType === 'short' ? 210 : summaryType === 'medium' ? 330 : 630;

    return Math.max(minTime, Math.min(maxTime, estimated));
  };

  const summaryCacheKey = (videoId: string, summaryType: 'short' | 'medium' | 'detailed') =>
    `${videoId}:${summaryType}`;

  const checkSummaryExists = async (videoId: string, summaryType: 'short' | 'medium' | 'detailed') => {
    const key = summaryCacheKey(videoId, summaryType);
    if (summaryCacheRef.current.get(key)) {
      return true;
    }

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
    type: 'short' | 'medium' | 'detailed',
  ) => {
    const video = videos.find(v => v.video_id === videoId);
    const videoDuration = video?.duration_seconds || video?.duration;
    const estimatedTime = calculateEstimatedTime(videoDuration, type);

    setSummaryModal({
      isOpen: true,
      videoId,
      videoTitle: video?.title,
      videoDuration,
      videoDurationSeconds: videoDuration,
      summaryType: type,
    } as any); // Type cast for videoDurationSeconds if not strictly in interface
    setSummarizing(videoId);

    abortControllerRef.current = new AbortController();
    generateSummary(videoId, type);
  };

  const handleSummarizeClick = (videoId: string) => {
    // Prevent multiple simultaneous requests
    if (summarizing === videoId || summaryTypeModal.isOpen || summaryModal.isOpen) {
      return;
    }

    const video = videos.find(v => v.video_id === videoId);

    // Open summary type selection modal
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

    setSummaryTypeModal(prev => ({
      ...prev,
      isChecking: true,
      pendingType: type,
    }));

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
      setSummaryTypeModal(prev => ({
        ...prev,
        isChecking: false,
        pendingType: null,
      }));
    }
  };

  const generateSummary = async (videoId: string, summaryType: 'short' | 'medium' | 'detailed') => {
    try {
      // Call API with abort signal
      const response = await youtubeAPI.summarize(
        videoId,
        summaryType,
        {
          saveHistory: true,
          signal: abortControllerRef.current?.signal,
        }
      );

      // Close modal and show success
      setSummaryModal({ isOpen: false, videoId: null, summaryType: undefined });
      setSummarizing(null);
      toast.success('Summary generated and saved!');
      summaryCacheRef.current.set(summaryCacheKey(videoId, summaryType), true);

      // Navigate to summary page
      router.push(`/dashboard/summary?video=${videoId}&type=${summaryType}`);
    } catch (error: any) {
      // Only show error if not cancelled
      const isAborted = error.name === 'AbortError' ||
        error.code === 'ERR_CANCELED' ||
        (abortControllerRef.current?.signal.aborted);

      if (!isAborted) {
        setSummaryModal({ isOpen: false, videoId: null, summaryType: undefined });
        setSummarizing(null);
        const message = error.response?.data?.detail || error.message || 'Failed to generate summary';
        toast.error(message);
      } else {
        // Silently handle cancellation
        setSummaryModal({ isOpen: false, videoId: null, summaryType: undefined });
        setSummarizing(null);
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

  const filteredVideos = videos.filter((video) =>
  (video.title?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    video.channel_name?.toLowerCase().includes(searchQuery.toLowerCase()))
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
          <h2 className="text-xl font-bold text-gray-900">Processed Videos</h2>
          <span className="text-sm text-gray-600">{videos.length} videos</span>
        </div>
        <Input
          placeholder="Search videos..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="mb-4"
        />
      </div>

      {filteredVideos.length === 0 ? (
        <div className="text-center py-12">
          <Youtube className="w-16 h-16 text-gray-300 mx-auto mb-4" />
          <p className="text-gray-600 mb-2">
            {searchQuery ? 'No videos found' : 'No videos processed yet'}
          </p>
          <p className="text-sm text-gray-500">
            {searchQuery ? 'Try a different search term' : 'Process your first YouTube video to get started'}
          </p>
        </div>
      ) : (
        <div className="space-y-4 max-h-[calc(100vh-350px)] overflow-y-auto pr-2 custom-scrollbar">
          {filteredVideos.map((video) => (
            <motion.div
              key={video.id}
              id={`video-${video.video_id}`} // Add ID for scrolling
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className={`border rounded-lg overflow-hidden transition-all duration-300 ${highlightedVideoId === video.video_id
                  ? 'border-primary-500 shadow-xl ring-2 ring-primary-500 ring-offset-2 scale-[1.02]'
                  : 'border-gray-200 hover:shadow-md'
                }`}
            >
              <div className="flex gap-4 p-4">
                {video.video_id ? (
                  <div className="relative w-32 h-24 bg-gray-200 rounded-lg overflow-hidden flex-shrink-0">
                    <Image
                      src={`https://img.youtube.com/vi/${video.video_id}/mqdefault.jpg`}
                      alt={video.title || 'Video thumbnail'}
                      fill
                      className="object-cover"
                      unoptimized
                      onError={(e) => {
                        // Fallback to placeholder if image fails to load
                        const target = e.target as HTMLImageElement;
                        target.style.display = 'none';
                        if (target.parentElement) {
                          target.parentElement.innerHTML = '<div class="w-full h-full flex items-center justify-center"><svg class="w-8 h-8 text-gray-400" fill="currentColor" viewBox="0 0 24 24"><path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/></svg></div>';
                        }
                      }}
                    />
                  </div>
                ) : (
                  <div className="w-32 h-24 bg-gray-200 rounded-lg flex items-center justify-center flex-shrink-0">
                    <Youtube className="w-8 h-8 text-gray-400" />
                  </div>
                )}

                <div className="flex-1 min-w-0">
                  <h3 className="font-semibold text-gray-900 mb-1 line-clamp-2">
                    {video.title || `Video ${video.video_id}`}
                  </h3>
                  {video.channel_name && (
                    <p className="text-sm text-gray-600 mb-2">{video.channel_name}</p>
                  )}
                  <div className="flex items-center gap-4 text-sm text-gray-600">
                    <span className="flex items-center gap-1">
                      <Clock className="w-4 h-4" />
                      {formatDuration(video.duration_seconds || video.duration)}
                    </span>
                    {video.total_chunks && (
                      <span>{video.total_chunks} chunks</span>
                    )}
                    {video.is_transcribed && (
                      <span className="px-2 py-0.5 bg-green-100 text-green-700 rounded text-xs font-medium">
                        Transcribed
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2 mt-3">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleChat(video.video_id)}
                      title="Chat with this video"
                    >
                      <MessageSquare className="w-4 h-4 mr-1" />
                      Chat
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleSummarizeClick(video.video_id)}
                      disabled={summarizing === video.video_id || summaryModal.isOpen}
                      title="Generate summary"
                    >
                      <FileCheck className="w-4 h-4 mr-1" />
                      {summarizing === video.video_id ? 'Generating...' : 'Summarize'}
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleTranscribe(video.video_id)}
                      title="View transcript"
                    >
                      <FileText className="w-4 h-4 mr-1" />
                      Transcribe
                    </Button>
                    <a
                      href={`https://www.youtube.com/watch?v=${video.video_id}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-primary-600 hover:text-primary-700 text-sm font-medium flex items-center gap-1"
                      title="Watch on YouTube"
                    >
                      <ExternalLink className="w-4 h-4" />
                      Watch
                    </a>
                  </div>
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      )}

      {/* Summary Modal */}
      <SummaryTypeModal
        isOpen={summaryTypeModal.isOpen}
        onClose={() => setSummaryTypeModal({ isOpen: false, videoId: null, isChecking: false, pendingType: null })}
        onSelect={handleSummaryTypeSelect}
        videoTitle={summaryTypeModal.videoTitle}
        videoDuration={summaryTypeModal.videoDuration}
        isProcessingSelection={summaryTypeModal.isChecking}
        pendingType={summaryTypeModal.pendingType}
      />
      <SummaryModal
        isOpen={summaryModal.isOpen}
        onClose={() => { }}
        videoTitle={summaryModal.videoTitle}
        videoDuration={summaryModal.videoDuration}
        estimatedTime={summaryModal.videoId ? calculateEstimatedTime(summaryModal.videoDuration, summaryModal.summaryType || 'medium') : 120}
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
