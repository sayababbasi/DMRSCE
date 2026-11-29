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

  const detectLanguage = (text: string): string => {
    if (!text || !text.trim()) {
      return 'en';
    }

    // Urdu Unicode ranges
    const urduPattern = /[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]/;
    // Hindi Unicode ranges
    const hindiPattern = /[\u0900-\u097F\u1CD0-\u1CFF\uA8E0-\uA8FF]/;

    // Check for Urdu characters
    if (urduPattern.test(text)) {
      return 'ur';
    }

    // Check for Hindi characters
    if (hindiPattern.test(text)) {
      return 'hi';
    }

    // Check for common Urdu words (Roman Urdu)
    const romanUrduWords = ['hai', 'hain', 'ho', 'hoga', 'hogi', 'tha', 'thi', 'the', 'kya', 'kia',
      'ky', 'ka', 'ki', 'ke', 'ko', 'se', 'mein', 'aur', 'ya', 'to', 'bhi',
      'bahut', 'zyada', 'kam', 'han', 'nahi', 'nahin', 'ji', 'yeh', 'woh',
      'yahan', 'wahan', 'ab', 'lekin', 'magar', 'par', 'tak', 'kyun',
      'kis', 'kaun', 'kab', 'kahan', 'kaise', 'mera', 'meri', 'mere'];
    const textLower = text.toLowerCase();
    const urduWordCount = romanUrduWords.filter(word => textLower.includes(word)).length;

    if (urduWordCount >= 2) {
      return 'ur';
    }

    return 'en';
  };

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
      const language = detectLanguage(text);
      // Use backend's default speaker (speaker 1 = clearer voice)
      // Don't specify speaker_idx to use backend's default setting
      const response = await speechAPI.synthesize(text, undefined, language, undefined);

      // Check if component is still mounted after async call
      if (!isMounted.current) return;

      // Debug: log the response
      console.log('TTS Response:', response);
      console.log('TTS Response data:', response.data);
      console.log('TTS Response data type:', typeof response.data);
      console.log('Is Blob?:', response.data instanceof Blob);

      // Backend returns audio file as blob
      const audioBlob = response.data;

      if (!audioBlob || !(audioBlob instanceof Blob)) {
        console.error('Invalid audio data:', audioBlob);
        toast.error('No audio data received');
        setIsLoading(false);
        return;
      }

      // Create object URL from blob
      const audioUrl = URL.createObjectURL(audioBlob);


      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current = null;
      }

      const audio = new Audio(audioUrl);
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
          // Clean up object URL to prevent memory leaks
          URL.revokeObjectURL(audioUrl);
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
          // Clean up object URL
          URL.revokeObjectURL(audioUrl);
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
