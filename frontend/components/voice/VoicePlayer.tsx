'use client';

import { useState, useRef } from 'react';
import { Volume2, VolumeX, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { speechAPI } from '@/services/api';
import toast from 'react-hot-toast';

interface VoicePlayerProps {
  text: string;
}

export const VoicePlayer: React.FC<VoicePlayerProps> = ({ text }) => {
  const [isPlaying, setIsPlaying] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const handlePlay = async () => {
    if (!text.trim()) {
      toast.error('No text to speak');
      return;
    }

    setIsLoading(true);
    try {
      const response = await speechAPI.synthesize(text);
      
      // Assuming the API returns audio data or URL
      const audioUrl = response.data.audio_url || response.data.audio;
      
      if (audioUrl) {
        if (audioRef.current) {
          audioRef.current.pause();
        }
        
        const audio = new Audio(audioUrl);
        audioRef.current = audio;
        
        audio.onplay = () => setIsPlaying(true);
        audio.onended = () => setIsPlaying(false);
        audio.onerror = () => {
          setIsPlaying(false);
          toast.error('Failed to play audio');
        };
        
        await audio.play();
      } else {
        toast.error('No audio data received');
      }
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to synthesize speech');
    } finally {
      setIsLoading(false);
    }
  };

  const handleStop = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      setIsPlaying(false);
    }
  };

  return (
    <div className="flex items-center gap-2">
      {!isPlaying ? (
        <Button
          variant="outline"
          size="sm"
          onClick={handlePlay}
          disabled={isLoading || !text.trim()}
          className="flex items-center gap-2"
        >
          {isLoading ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Volume2 className="w-4 h-4" />
          )}
          Speak
        </Button>
      ) : (
        <Button
          variant="outline"
          size="sm"
          onClick={handleStop}
          className="flex items-center gap-2"
        >
          <VolumeX className="w-4 h-4" />
          Stop
        </Button>
      )}
    </div>
  );
};

