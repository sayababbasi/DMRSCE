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
      
      // Check if video was already processed (from_cache = true)
      const isAlreadyProcessed = response.data?.from_cache === true;
      
      setVideoInfo(response.data);
      setStatus('success');
      setProcessing(false); // Clear processing state immediately on success
      
      // Show appropriate message based on whether video was already processed
      if (isAlreadyProcessed) {
        toast.success('This video is already processed and ready to use!', {
          duration: 4000,
          icon: '✅',
        });
      } else {
        toast.success('Video processed successfully!');
      }
      
      if (onProcessSuccess) onProcessSuccess();
      
      // Set chat context
      if (response.data?.youtube_video_id) {
        setChatContext({ videoId: response.data.youtube_video_id });
      }
      
      // Reset after 4 seconds if already processed (give user more time to read message)
      // Reset after 3 seconds for new processing
      setTimeout(() => {
        setStatus('idle');
        setUrl('');
        setVideoInfo(null);
        setProcessing(false); // Ensure processing is cleared (safety check)
      }, isAlreadyProcessed ? 4000 : 3000);
    } catch (error: any) {
      setStatus('error');
      setProcessing(false);
      
      // Check for timeout errors
      if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
        const timeoutMessage = 'Video processing timed out. The video may be too long or the server is taking too long. Please try again or contact support.';
        toast.error(timeoutMessage, {
          duration: 8000,
        });
        return;
      }
      
      // Check for network errors
      if (error.code === 'ERR_NETWORK' || error.message?.includes('Network Error')) {
        const networkMessage = 'Network error occurred. Please check your internet connection and try again.';
        toast.error(networkMessage, {
          duration: 6000,
        });
        return;
      }
      
      // Check for specific error messages from backend
      let errorMessage = 'Failed to process video';
      
      if (error.response?.data?.detail) {
        errorMessage = error.response.data.detail;
      } else if (error.response?.status === 504) {
        errorMessage = 'Video processing timed out on the server. The video may be too long. Please try again.';
      } else if (error.response?.status === 500) {
        errorMessage = 'Server error occurred during video processing. Please try again later.';
      } else if (error.response?.status === 400) {
        errorMessage = error.response?.data?.detail || 'Invalid request. Please check the video URL.';
      } else if (error.message) {
        errorMessage = error.message;
      }
      
      // Handle duplicate/already processed errors more gracefully
      if (error.response?.status === 409 || 
          errorMessage.toLowerCase().includes('already') ||
          errorMessage.toLowerCase().includes('duplicate')) {
        toast.error('This video is already processed. You can use it directly!', {
          duration: 5000,
        });
        setStatus('idle');
        setProcessing(false); // Ensure processing is cleared
      } else {
        toast.error(errorMessage, {
          duration: 8000,
        });
      }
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
            className={`p-4 rounded-lg border ${
              videoInfo.from_cache
                ? 'bg-blue-50 border-blue-200'
                : 'bg-green-50 border-green-200'
            }`}
          >
            <div className="flex items-start gap-3">
              <CheckCircle 
                className={`w-5 h-5 flex-shrink-0 mt-0.5 ${
                  videoInfo.from_cache ? 'text-blue-600' : 'text-green-600'
                }`} 
              />
              <div className="flex-1">
                <p className={`font-medium mb-1 ${
                  videoInfo.from_cache ? 'text-blue-900' : 'text-green-900'
                }`}>
                  {videoInfo.from_cache 
                    ? 'Video Already Processed!' 
                    : 'Video processed!'}
                </p>
                {videoInfo.message && (
                  <p className={`text-sm mb-2 ${
                    videoInfo.from_cache ? 'text-blue-700' : 'text-green-700'
                  }`}>
                    {videoInfo.message}
                  </p>
                )}
                {videoInfo.title && (
                  <p className={`text-sm mb-2 ${
                    videoInfo.from_cache ? 'text-blue-700' : 'text-green-700'
                  }`}>
                    {videoInfo.title}
                  </p>
                )}
                {(videoInfo.total_chunks || videoInfo.chunking?.chunks_count) && (
                  <p className={`text-xs ${
                    videoInfo.from_cache ? 'text-blue-600' : 'text-green-600'
                  }`}>
                    {(videoInfo.chunking?.chunks_count || videoInfo.total_chunks) || 0} transcript chunks indexed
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

