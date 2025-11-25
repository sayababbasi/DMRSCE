'use client';

import { useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { ChatInterface } from '@/components/chat/ChatInterface';
import { useApp } from '@/contexts/AppContext';
import { youtubeAPI, pdfAPI } from '@/services/api';
import { Youtube, FileText, Loader2 } from 'lucide-react';
import toast from 'react-hot-toast';

export default function ChatPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { currentChatContext, setChatContext } = useApp();
  const [resourceInfo, setResourceInfo] = useState<{
    title?: string;
    subtitle?: string;
    thumbnail_url?: string;
    type: 'pdf' | 'youtube';
  } | null>(null);
  const [loading, setLoading] = useState(true);

  const videoId = searchParams.get('video');
  const pdfId = searchParams.get('pdf');

  useEffect(() => {
    if (!videoId && !pdfId) {
      toast.error('No resource selected for chat');
      router.push('/dashboard');
      return;
    }

    // Set chat context immediately - video shows video context, PDF shows PDF context
    if (videoId) {
      setChatContext({ videoId });
    } else if (pdfId) {
      setChatContext({ pdfId: Number(pdfId) });
    }

    // Load resource info
    const loadResourceInfo = async () => {
      try {
        if (videoId) {
          const response = await youtubeAPI.list();
          const videos = response.data.videos || [];
          const video = videos.find((v: any) => v.video_id === videoId);
          
          if (video) {
            setResourceInfo({
              title: video.title,
              subtitle: video.channel_name,
              thumbnail_url: video.thumbnail_url,
              type: 'youtube',
            });
          }
        } else if (pdfId) {
          const response = await pdfAPI.get(Number(pdfId));
          const pdf = response.data;
          
          if (pdf) {
            setResourceInfo({
              title: pdf.filename || 'PDF Document',
              subtitle: `Uploaded ${pdf.uploaded_at ? new Date(pdf.uploaded_at).toLocaleDateString() : ''}`,
              type: 'pdf',
            });
          }
        }
      } catch (error: any) {
        console.error('Failed to load resource info:', error);
        toast.error('Failed to load resource information');
      } finally {
        setLoading(false);
      }
    };

    loadResourceInfo();
  }, [videoId, pdfId, setChatContext, router]);

  if (!videoId && !pdfId) {
    return null;
  }

  return (
    <div className="flex flex-col h-[calc(100vh-120px)] w-full">
      {/* Header with Heading */}
      <div className="mb-4 lg:mb-6 flex-shrink-0">
        <h1 className="text-3xl lg:text-4xl font-bold text-gray-900 mb-2 bg-gradient-to-r from-primary-600 to-secondary-600 bg-clip-text text-transparent">
          AI Chat Engine
        </h1>
        <div className="flex items-center gap-3 mt-4">
          {loading ? (
            <Loader2 className="w-5 h-5 animate-spin text-primary-600" />
          ) : (
            <>
              {resourceInfo?.thumbnail_url && (
                <div className="w-10 h-10 rounded-lg overflow-hidden bg-gray-100 flex-shrink-0">
                  <img
                    src={resourceInfo.thumbnail_url}
                    alt="Thumbnail"
                    className="w-full h-full object-cover"
                  />
                </div>
              )}
              {resourceInfo?.type === 'pdf' && !resourceInfo.thumbnail_url && (
                <div className="w-10 h-10 rounded-lg bg-primary-100 flex items-center justify-center flex-shrink-0">
                  <FileText className="w-5 h-5 text-primary-600" />
                </div>
              )}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  {resourceInfo?.type === 'youtube' ? (
                    <Youtube className="w-4 h-4 text-red-600 flex-shrink-0" />
                  ) : resourceInfo?.type === 'pdf' ? (
                    <FileText className="w-4 h-4 text-primary-600 flex-shrink-0" />
                  ) : null}
                  {resourceInfo?.title ? (
                    <p className="text-base lg:text-lg text-gray-600 truncate">
                      {resourceInfo.title}
                    </p>
                  ) : null}
                </div>
                {resourceInfo?.subtitle && (
                  <p className="text-sm text-gray-500 truncate mt-1">
                    {resourceInfo.subtitle}
                  </p>
                )}
              </div>
            </>
          )}
        </div>
      </div>

      {/* Full Screen Chat Interface - No page scroll, only chat box scrolls */}
      <div className="flex-1 overflow-hidden min-h-0">
        <ChatInterface />
      </div>
    </div>
  );
}

