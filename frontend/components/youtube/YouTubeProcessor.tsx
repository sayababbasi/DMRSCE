'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { Youtube, Loader2, CheckCircle, AlertCircle } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { youtubeAPI } from '@/services/api';
import toast from 'react-hot-toast';
import { useApp } from '@/contexts/AppContext';
import { useRouter } from 'next/navigation';

interface YouTubeProcessorProps {
  onProcessSuccess?: () => void;
}

export const YouTubeProcessor: React.FC<YouTubeProcessorProps> = ({ onProcessSuccess }) => {
  const [url, setUrl] = useState('');
  const [processing, setProcessing] = useState(false);
  const [status, setStatus] = useState<'idle' | 'processing' | 'success' | 'error'>('idle');
  const [videoInfo, setVideoInfo] = useState<any>(null);
  const { setChatContext } = useApp();
  const router = useRouter();

  const extractVideoId = (url: string): string | null => {
    // More flexible regex to handle various YouTube URL formats
    const patterns = [
      /(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/v\/|youtube\.com\/.*[?&]v=)([^"&?\/\s]{11})/,
      /youtube\.com\/shorts\/([^"&?\/\s]{11})/,
      /youtube\.com\/live\/([^"&?\/\s]{11})/,
    ];
    
    for (const pattern of patterns) {
      const match = url.match(pattern);
      if (match && match[1]) {
        return match[1];
      }
    }
    
    // If no match, check if it's already a video ID (11 characters)
    if (/^[a-zA-Z0-9_-]{11}$/.test(url.trim())) {
      return url.trim();
    }
    
    return null;
  };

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
      
      setVideoInfo(response.data);
      setStatus('success');
      toast.success('Video processed successfully!');
      
      if (onProcessSuccess) onProcessSuccess();
      
      // Set chat context
      if (response.data?.youtube_video_id) {
        setChatContext({ videoId: response.data.youtube_video_id });
      }
      
      // Reset after 3 seconds
      setTimeout(() => {
        setStatus('idle');
        setUrl('');
        setVideoInfo(null);
      }, 3000);
    } catch (error: any) {
      setStatus('error');
      toast.error(error.response?.data?.detail || 'Failed to process video');
    } finally {
      setProcessing(false);
    }
  };

  return (
    <Card className="sticky top-4">
      <div className="mb-4">
        <h2 className="text-xl font-bold text-gray-900 mb-1">Process YouTube Video</h2>
        <p className="text-sm text-gray-600">Enter a YouTube lecture URL</p>
      </div>

      <div className="space-y-4">
        <Input
          placeholder="https://www.youtube.com/watch?v=..."
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          disabled={processing}
        />

        <Button
          onClick={handleProcess}
          disabled={processing || !url.trim()}
          isLoading={processing}
          variant="primary"
          size="sm"
          className="w-full"
        >
          {processing ? (
            <>
              <Loader2 className="w-5 h-5 mr-2 animate-spin" />
              Processing...
            </>
          ) : (
            <div className="flex w-full flex-col items-center justify-center gap-1">
              <Youtube className="w-5 h-5" />
              <span className="text-sm font-medium">Process Video</span>
            </div>
          )}
        </Button>

        {status === 'processing' && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="p-4 bg-blue-50 rounded-lg border border-blue-200"
          >
            <div className="flex items-center gap-3">
              <Loader2 className="w-5 h-5 text-blue-600 animate-spin" />
              <div>
                <p className="font-medium text-blue-900">Processing video...</p>
                <p className="text-sm text-blue-700">
                  Downloading audio, transcribing, and indexing...
                </p>
              </div>
            </div>
          </motion.div>
        )}

        {status === 'success' && videoInfo && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="p-4 bg-green-50 rounded-lg border border-green-200"
          >
            <div className="flex items-start gap-3">
              <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
              <div className="flex-1">
                <p className="font-medium text-green-900 mb-1">Video processed!</p>
                {videoInfo.title && (
                  <p className="text-sm text-green-700 mb-2">{videoInfo.title}</p>
                )}
                {videoInfo.total_chunks && (
                  <p className="text-xs text-green-600">
                    {videoInfo.total_chunks} transcript chunks indexed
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
            className="p-4 bg-red-50 rounded-lg border border-red-200"
          >
            <div className="flex items-center gap-3">
              <AlertCircle className="w-5 h-5 text-red-600" />
              <p className="text-sm text-red-700">Failed to process video. Please try again.</p>
            </div>
          </motion.div>
        )}

        <div className="pt-4 border-t border-gray-200">
          <p className="text-xs text-gray-500">
            <strong>Note:</strong> Processing may take a few minutes depending on video length.
            The system will download audio, transcribe it, and create searchable chunks.
          </p>
        </div>
      </div>
    </Card>
  );
};

