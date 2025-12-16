'use client';

import { useState, useRef, useEffect } from 'react';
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
  const isMounted = useRef(true);

  // Cleanup function - stop audio when component unmounts or text changes
  useEffect(() => {
    isMounted.current = true;
    return () => {
      isMounted.current = false;
      // Component unmounting - stop audio immediately
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current.currentTime = 0;
        audioRef.current = null;
      }
      setIsPlaying(false);
      setIsLoading(false);
    };
  }, []);

  // Stop audio if text changes while playing
  useEffect(() => {
    if (audioRef.current && isPlaying) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      audioRef.current = null;
      setIsPlaying(false);
    }
  }, [text]);

  // Language detection removed - defaulting to English only


  const handleStop = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      setIsPlaying(false);
    }
  };

  const handlePlay = async () => {
    if (!text.trim()) {
      toast.error('No text to speak');
      return;
    }

    if (isPlaying && audioRef.current) {
      handleStop();
      return;
    }

    setIsLoading(true);
    try {
      // Changed to use English directly without detection
      const response = await speechAPI.synthesize(text, undefined, "en", undefined);

      // Check if component is still mounted after async call
      if (!isMounted.current) return;

      const audioData = response.data.audio || response.data.audio_url;

      if (!audioData) {
        toast.error('No audio data received');
        setIsLoading(false);
        return;
      }

      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current = null;
      }

      const audio = new Audio(audioData);
      audioRef.current = audio;

      // Backend already slows audio by 67% for clarity
      // No need for additional frontend slowing
      audio.playbackRate = 1.0;  // Normal playback (backend handles slowing)

      audio.onplay = () => {
        if (isMounted.current) {
          setIsPlaying(true);
          setIsLoading(false);
        }
      };

      audio.onended = () => {
        if (isMounted.current) {
          setIsPlaying(false);
          audioRef.current = null;
        }
      };

      audio.onpause = () => {
        if (isMounted.current) {
          setIsPlaying(false);
        }
      };

      audio.onerror = (e) => {
        if (isMounted.current) {
          setIsPlaying(false);
          setIsLoading(false);
          audioRef.current = null;
          toast.error('Failed to play audio');
          console.error('Audio playback error:', e);
        }
      };

      // Final check before playing
      if (isMounted.current) {
        await audio.play();
      }
    } catch (error: any) {
      if (isMounted.current) {
        setIsLoading(false);
        toast.error(error.response?.data?.detail || 'Failed to synthesize speech');
        console.error('TTS synthesis error:', error);
      }
    }
  };

  return (
    <Button
      variant="outline"
      size="sm"
      onClick={isPlaying ? handleStop : handlePlay}
      disabled={isLoading || !text.trim()}
      className="flex items-center gap-2"
      title={isPlaying ? "Stop playback" : "Play audio"}
    >
      {isLoading ? (
        <Loader2 className="w-4 h-4 animate-spin" />
      ) : isPlaying ? (
        <VolumeX className="w-4 h-4" />
      ) : (
        <Volume2 className="w-4 h-4" />
      )}
      {isLoading ? 'Loading...' : isPlaying ? 'Stop' : 'Speak'}
    </Button>
  );
};
