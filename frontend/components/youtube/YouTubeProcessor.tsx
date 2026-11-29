// @ts-nocheck
'use client';

import { useState, useMemo } from 'react';
import { motion } from 'framer-motion';
import { Video, Loader2, CheckCircle, AlertCircle, Link as LinkIcon, Sparkles } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { youtubeAPI } from '@/services/api';
import toast from 'react-hot-toast';
import { useApp } from '@/contexts/AppContext';

interface YouTubeProcessorProps {
  onProcessSuccess?: () => void;
}

export const YouTubeProcessor: React.FC<YouTubeProcessorProps> = ({ onProcessSuccess }) => {
  const [url, setUrl] = useState('');
  const [processing, setProcessing] = useState(false);
  const [status, setStatus] = useState<'idle' | 'processing' | 'success' | 'error'>('idle');
  const [videoInfo, setVideoInfo] = useState<any>(null);
  const { setChatContext, refreshHistory } = useApp();

  const extractVideoId = (rawUrl: string): string | null => {
    const patterns = [
      /(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/v\/|youtube\.com\/.*[?&]v=)([^"&?\/\s]{11})/,
      /youtube\.com\/shorts\/([^"&?\/\s]{11})/,
      /youtube\.com\/live\/([^"&?\/\s]{11})/,
    ];

    for (const pattern of patterns) {
      const match = rawUrl.match(pattern);
      if (match && match[1]) {
        return match[1];
      }
    }

    if (/^[a-zA-Z0-9_-]{11}$/.test(rawUrl.trim())) {
      return rawUrl.trim();
    }

    return null;
  };

  const previewVideoId = useMemo(() => (url.trim() ? extractVideoId(url) : null), [url]);

  const handleProcess = async () => {
    if (!url.trim()) {
      toast.error('Please enter a YouTube URL');
      return;
    }

    const videoId = extractVideoId(url);
    if (!videoId) {
      toast.error('Invalid YouTube URL');
      return;
    }

    setProcessing(true);
    setStatus('processing');

    try {
      const response = await youtubeAPI.process(url, false);
      const isAlreadyProcessed = response.data?.from_cache === true;

      setVideoInfo(response.data);
      setStatus('success');
      setProcessing(false);

      if (isAlreadyProcessed) {
        toast.success('This video is already processed and ready to use!', {
          duration: 4000,
          icon: '✅',
        });
      } else {
        toast.success('Video processed successfully!');
      }

      if (onProcessSuccess) onProcessSuccess();
      refreshHistory();

      if (response.data?.youtube_video_id) {
        setChatContext({ videoId: response.data.youtube_video_id });
      }

      setTimeout(
        () => {
          setStatus('idle');
          setUrl('');
          setVideoInfo(null);
          setProcessing(false);
        },
        isAlreadyProcessed ? 4000 : 3000
      );
    } catch (error: any) {
      setStatus('error');
      setProcessing(false);

      if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
        toast.error(
          'Video processing timed out. The video may be too long or the server is taking too long.',
          { duration: 8000 }
        );
        return;
      }

      if (error.code === 'ERR_NETWORK' || error.message?.includes('Network Error')) {
        toast.error('Network error occurred. Please check your internet connection.', {
          duration: 6000,
        });
        return;
      }

      let errorMessage = 'Failed to process video';
      if (error.response?.data?.detail) {
        errorMessage = error.response.data.detail;
      } else if (error.response?.status === 504) {
        errorMessage = 'Video processing timed out on the server. Please try again.';
      } else if (error.response?.status === 500) {
        errorMessage = 'Server error occurred during video processing. Please try again later.';
      } else if (error.response?.status === 400) {
        errorMessage = error.response?.data?.detail || 'Invalid request. Please check the video URL.';
      } else if (error.message) {
        errorMessage = error.message;
      }

      if (
        error.response?.status === 409 ||
        errorMessage.toLowerCase().includes('already') ||
        errorMessage.toLowerCase().includes('duplicate')
      ) {
        toast.error('This video is already processed. You can use it directly!', { duration: 5000 });
        setStatus('idle');
        setProcessing(false);
      } else {
        toast.error(errorMessage, { duration: 8000 });
      }
    }
  };

  return (
    <Card className="lg:sticky lg:top-20 space-y-5">
      <div>
        <h2 className="text-lg font-bold text-slate-900">Process YouTube Video</h2>
        <p className="text-xs text-slate-500 mt-0.5">
          Paste a lecture URL or video ID to transcribe &amp; index locally
        </p>
      </div>

      <div className="space-y-4">
        <Input
          placeholder="https://www.youtube.com/watch?v=..."
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          disabled={processing}
          leftIcon={<LinkIcon className="w-4 h-4" />}
        />

        {/* Live Thumbnail Preview when URL is valid */}
        {previewVideoId && status === 'idle' && (
          <div className="rounded-xl overflow-hidden border border-slate-200 bg-slate-950 relative aspect-video">
            <img
              src={`https://img.youtube.com/vi/${previewVideoId}/mqdefault.jpg`}
              alt="YouTube Preview"
              className="w-full h-full object-cover opacity-90"
            />
            <div className="absolute bottom-2 left-2 px-2.5 py-1 rounded-lg bg-slate-900/80 text-white text-[11px] font-mono">
              ID: {previewVideoId}
            </div>
          </div>
        )}

        <Button
          onClick={handleProcess}
          disabled={processing || !url.trim()}
          variant="primary"
          size="md"
          className="w-full bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-700 hover:to-violet-700"
        >
          {processing ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Processing Video...
            </>
          ) : (
            <>
              <Sparkles className="w-4 h-4" />
              Process Video
            </>
          )}
        </Button>

        {status === 'processing' && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="p-4 bg-indigo-50 rounded-xl border border-indigo-200"
          >
            <div className="flex items-start gap-3">
              <Loader2 className="w-5 h-5 text-indigo-600 animate-spin flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold text-sm text-indigo-950">Processing video...</p>
                <p className="text-xs text-indigo-700 mt-0.5 leading-relaxed">
                  Downloading audio, running Whisper transcription, and indexing semantic chunks.
                </p>
              </div>
            </div>
          </motion.div>
        )}

        {status === 'success' && videoInfo && (
          <motion.div
            initial={{ opacity: 0, scale: 0.97 }}
            animate={{ opacity: 1, scale: 1 }}
            className={`p-4 rounded-xl border ${
              videoInfo.from_cache
                ? 'bg-indigo-50 border-indigo-200'
                : 'bg-emerald-50 border-emerald-200'
            }`}
          >
            <div className="flex items-start gap-3">
              <CheckCircle
                className={`w-5 h-5 flex-shrink-0 mt-0.5 ${
                  videoInfo.from_cache ? 'text-indigo-600' : 'text-emerald-600'
                }`}
              />
              <div className="flex-1 min-w-0">
                <p
                  className={`font-semibold text-sm mb-1 ${
                    videoInfo.from_cache ? 'text-indigo-950' : 'text-emerald-950'
                  }`}
                >
                  {videoInfo.from_cache ? 'Video Already Processed!' : 'Video Processed!'}
                </p>
                {videoInfo.title && (
                  <p
                    className={`text-xs mb-1 truncate ${
                      videoInfo.from_cache ? 'text-indigo-700' : 'text-emerald-700'
                    }`}
                  >
                    {videoInfo.title}
                  </p>
                )}
                {(videoInfo.total_chunks || videoInfo.chunking?.chunks_count) && (
                  <p
                    className={`text-[11px] font-medium ${
                      videoInfo.from_cache ? 'text-indigo-600' : 'text-emerald-600'
                    }`}
                  >
                    {videoInfo.chunking?.chunks_count || videoInfo.total_chunks || 0} transcript chunks indexed
                  </p>
                )}
              </div>
            </div>
          </motion.div>
        )}

        {status === 'error' && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="p-4 bg-rose-50 rounded-xl border border-rose-200"
          >
            <div className="flex items-center gap-2.5">
              <AlertCircle className="w-5 h-5 text-rose-600 flex-shrink-0" />
              <p className="text-xs font-medium text-rose-700">
                Failed to process video. Please verify the URL and try again.
              </p>
            </div>
          </motion.div>
        )}

        <div className="pt-4 border-t border-slate-100">
          <p className="text-xs text-slate-500 leading-relaxed">
            <strong className="text-slate-700">Note:</strong> Processing duration scales with video length. Audio is transcribed locally and split into searchable vector segments.
          </p>
        </div>
      </div>
    </Card>
  );
};
