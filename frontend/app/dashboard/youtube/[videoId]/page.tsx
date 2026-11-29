'use client';

import { useState, useEffect, useRef } from 'react';
import { useParams, useRouter } from 'next/navigation';
import {
  ArrowLeft,
  MessageSquare,
  FileCheck,
  FileText,
  Clock,
  Video,
  CheckCircle2,
  Layers,
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Skeleton } from '@/components/ui/Skeleton';
import { youtubeAPI } from '@/services/api';
import { useApp } from '@/contexts/AppContext';
import toast from 'react-hot-toast';
import { SummaryModal } from '@/components/youtube/SummaryModal';
import { SummaryTypeModal } from '@/components/youtube/SummaryTypeModal';
import { TranscriptModal } from '@/components/youtube/TranscriptModal';
import { ChatInterface } from '@/components/chat/ChatInterface';

export default function VideoDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { setChatContext } = useApp();

  const videoId =
    typeof params.videoId === 'string'
      ? params.videoId
      : Array.isArray(params.videoId)
      ? params.videoId[0]
      : null;

  const [video, setVideo] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [showChat, setShowChat] = useState(false);

  const [summaryTypeModal, setSummaryTypeModal] = useState<any>({
    isOpen: false,
    videoId: null,
    isChecking: false,
    pendingType: null,
  });
  const [summaryModal, setSummaryModal] = useState<any>({
    isOpen: false,
    videoId: null,
    summaryType: undefined,
  });
  const [summarizing, setSummarizing] = useState<string | null>(null);
  const [transcriptModal, setTranscriptModal] = useState<any>({
    isOpen: false,
    videoId: null,
  });

  const abortControllerRef = useRef<AbortController | null>(null);
  const summaryCacheRef = useRef<Map<string, boolean>>(new Map());

  useEffect(() => {
    if (videoId) {
      loadVideoDetails();
    } else {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [videoId]);

  const loadVideoDetails = async () => {
    try {
      setLoading(true);
      const response = await youtubeAPI.getVideo(videoId as string);
      let videoData = response.data;
      if (response.data?.video) {
        videoData = response.data.video;
      }

      videoData = {
        ...videoData,
        video_id: videoData.video_id || videoData.youtube_video_id || videoData.id?.toString(),
        duration_seconds: videoData.duration_seconds || videoData.duration,
      };

      setVideo(videoData);
    } catch {
      try {
        const listRes = await youtubeAPI.list();
        let videosData = listRes.data;
        if (listRes.data?.videos) videosData = listRes.data.videos;
        if (listRes.data?.data) videosData = listRes.data.data;

        const found = videosData.find(
          (v: any) => v.video_id === videoId || v.youtube_video_id === videoId
        );
        if (found) {
          setVideo({
            ...found,
            video_id: found.video_id || found.youtube_video_id,
            duration_seconds: found.duration_seconds || found.duration,
          });
        } else {
          toast.error('Video not found in your list');
          router.push('/dashboard/youtube');
        }
      } catch {
        router.push('/dashboard/youtube');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleChat = () => {
    if (!videoId) return;
    setChatContext({ videoId });
    setShowChat(true);
    setTimeout(() => {
      document.getElementById('chat-section')?.scrollIntoView({ behavior: 'smooth' });
    }, 100);
  };

  const handleTranscribe = () => {
    if (!videoId) return;
    setTranscriptModal({
      isOpen: true,
      videoId: videoId,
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

  const summaryCacheKey = (vidId: string, summaryType: 'short' | 'medium' | 'detailed') =>
    `${vidId}:${summaryType}`;

  const checkSummaryExists = async (
    vidId: string,
    summaryType: 'short' | 'medium' | 'detailed'
  ) => {
    const key = summaryCacheKey(vidId, summaryType);
    if (summaryCacheRef.current.get(key)) return true;
    try {
      await youtubeAPI.getSummary(vidId, summaryType);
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

  const startSummaryGeneration = (type: 'short' | 'medium' | 'detailed') => {
    if (!videoId) return;
    const videoDuration = video?.duration_seconds || video?.duration;

    setSummaryModal({
      isOpen: true,
      videoId: videoId,
      videoTitle: video?.title,
      videoDuration,
      summaryType: type,
    });
    setSummarizing(videoId);

    abortControllerRef.current = new AbortController();
    generateSummary(videoId, type);
  };

  const handleSummarizeClick = () => {
    if (!videoId) return;
    if (summarizing === videoId || summaryTypeModal.isOpen || summaryModal.isOpen) return;

    setSummaryTypeModal({
      isOpen: true,
      videoId: videoId,
      videoTitle: video?.title,
      videoDuration: video?.duration_seconds || video?.duration,
      isChecking: false,
      pendingType: null,
    });
  };

  const handleSummaryTypeSelect = async (type: 'short' | 'medium' | 'detailed') => {
    const vidId = summaryTypeModal.videoId;
    if (!vidId) return;

    setSummaryTypeModal((prev: any) => ({ ...prev, isChecking: true, pendingType: type }));

    try {
      const exists = await checkSummaryExists(vidId, type);
      if (exists) {
        toast.success('Showing saved summary');
        setSummaryTypeModal({ isOpen: false, videoId: null, isChecking: false, pendingType: null });
        router.push(`/dashboard/summary?video=${vidId}&type=${type}`);
        return;
      }

      setSummaryTypeModal({ isOpen: false, videoId: null, isChecking: false, pendingType: null });
      startSummaryGeneration(type);
    } catch (error: any) {
      console.error('Failed to check summary status', error);
      toast.error(error?.response?.data?.detail || 'Failed to check summary status');
      setSummaryTypeModal((prev: any) => ({ ...prev, isChecking: false, pendingType: null }));
    }
  };

  const generateSummary = async (vidId: string, summaryType: 'short' | 'medium' | 'detailed') => {
    try {
      await youtubeAPI.summarize(vidId, summaryType, {
        saveHistory: true,
        signal: abortControllerRef.current?.signal,
      });

      setSummaryModal({ isOpen: false, videoId: null, summaryType: undefined });
      setSummarizing(null);
      toast.success('Summary generated and saved!');
      summaryCacheRef.current.set(summaryCacheKey(vidId, summaryType), true);
      router.push(`/dashboard/summary?video=${vidId}&type=${summaryType}`);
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

  if (loading) {
    return (
      <div className="max-w-5xl mx-auto space-y-6">
        <Skeleton className="h-9 w-36" />
        <Card className="p-0 overflow-hidden">
          <Skeleton className="w-full aspect-video rounded-none" />
          <div className="p-6 space-y-3">
            <Skeleton className="h-7 w-2/3" />
            <Skeleton className="h-4 w-1/3" />
          </div>
        </Card>
      </div>
    );
  }

  if (!video) {
    return (
      <div className="text-center py-16 flex flex-col items-center justify-center">
        <Video className="w-16 h-16 text-slate-300 mx-auto mb-4" />
        <h2 className="text-xl font-bold text-slate-900 mb-2">Video not found</h2>
        <Button onClick={() => router.push('/dashboard/youtube')} variant="outline">
          <ArrowLeft className="w-4 h-4" /> Back to Videos
        </Button>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <Button variant="outline" size="sm" onClick={() => router.push('/dashboard/youtube')}>
          <ArrowLeft className="w-4 h-4" /> Back to Videos
        </Button>
      </div>

      <Card className="p-0 overflow-hidden">
        {/* Video Player */}
        <div className="w-full aspect-video bg-slate-950 relative overflow-hidden">
          <iframe
            src={`https://www.youtube.com/embed/${videoId}?autoplay=1`}
            title={video.title || 'YouTube video player'}
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
            allowFullScreen
            className="absolute top-0 left-0 w-full h-full border-0"
          />
        </div>

        {/* Video Info and Actions */}
        <div className="p-6 sm:p-8">
          <div className="flex flex-wrap items-center gap-2 mb-3">
            {video.is_transcribed && (
              <Badge variant="emerald" dot>
                <CheckCircle2 className="w-3 h-3" /> Transcribed
              </Badge>
            )}
            <Badge variant="slate">
              <Clock className="w-3 h-3" /> {formatDuration(video.duration_seconds)}
            </Badge>
            {video.total_chunks && (
              <Badge variant="indigo">
                <Layers className="w-3 h-3" /> {video.total_chunks} chunks
              </Badge>
            )}
          </div>

          <h1 className="text-xl sm:text-2xl font-bold text-slate-900 mb-1.5">
            {video.title || `Video ${videoId}`}
          </h1>

          {video.channel_name && (
            <p className="text-sm text-slate-500 font-medium mb-6">{video.channel_name}</p>
          )}

          <div className="flex flex-wrap items-center gap-3 pt-5 border-t border-slate-100">
            <Button
              onClick={handleChat}
              className="bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-700 hover:to-violet-700 text-white"
            >
              <MessageSquare className="w-4 h-4" />
              Chat with Video
            </Button>
            <Button
              variant="outline"
              onClick={handleSummarizeClick}
              disabled={summarizing === video.video_id || summaryModal.isOpen}
            >
              <FileCheck className="w-4 h-4" />
              {summarizing === video.video_id ? 'Generating Summary...' : 'Summarize'}
            </Button>
            <Button variant="outline" onClick={handleTranscribe}>
              <FileText className="w-4 h-4" />
              View Transcript
            </Button>
          </div>
        </div>
      </Card>

      {/* Embedded Chat Section */}
      {showChat && (
        <div id="chat-section">
          <Card className="p-0 overflow-hidden bg-slate-50/40">
            <div className="h-[620px] flex flex-col p-3 sm:p-4">
              <div className="flex items-center justify-between mb-3 px-2">
                <h2 className="text-base font-bold text-slate-800 flex items-center gap-2 truncate">
                  <MessageSquare className="w-4 h-4 text-indigo-600 flex-shrink-0" />
                  <span className="truncate">Chat with {video?.title || 'Video'}</span>
                </h2>
                <Button variant="ghost" size="sm" onClick={() => setShowChat(false)}>
                  Close
                </Button>
              </div>
              <div className="flex-1 overflow-hidden">
                <ChatInterface />
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Modals */}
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
    </div>
  );
}
