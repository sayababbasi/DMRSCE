'use client';

import { useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { ChatInterface } from '@/components/chat/ChatInterface';
import { useApp } from '@/contexts/AppContext';
import { youtubeAPI, pdfAPI } from '@/services/api';
import { Video, FileText, Loader2, Sparkles, ArrowLeft, FileCheck } from 'lucide-react';
import toast from 'react-hot-toast';

export default function ChatPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { setChatContext } = useApp();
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

    if (videoId) {
      setChatContext({ videoId });
    } else if (pdfId) {
      setChatContext({ pdfId: Number(pdfId) });
    }

    const loadResourceInfo = async () => {
      try {
        if (videoId) {
          const response = await youtubeAPI.list();
          const videos = Array.isArray(response.data)
            ? response.data
            : response.data?.videos || response.data?.data || [];
          const video = videos.find(
            (v: any) => v.video_id === videoId || v.youtube_video_id === videoId
          );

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
              subtitle: `Uploaded ${
                pdf.uploaded_at ? new Date(pdf.uploaded_at).toLocaleDateString() : ''
              }`,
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
    <div className="flex flex-col h-[calc(100vh-7.5rem)] w-full bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
      {/* Header */}
      <div className="px-4 sm:px-6 py-3.5 flex-shrink-0 border-b border-slate-200/80 bg-white flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            onClick={() => router.push(videoId ? '/dashboard/youtube' : '/dashboard/pdf')}
            className="p-2 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-600 transition-colors"
            title="Back to library"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <div>
            <h1 className="text-lg sm:text-xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-indigo-600" />
              <span>AI Chat Workspace</span>
            </h1>
            <p className="text-xs text-slate-500">
              Grounded RAG Q&amp;A with verifiable citations and voice support
            </p>
          </div>
        </div>

        {/* Context Resource Pill + Summary Quick Switch */}
        <div className="flex flex-wrap items-center gap-2">
          {!loading && resourceInfo && (
            <div className="flex items-center gap-2.5 bg-slate-50 px-3 py-1.5 rounded-xl border border-slate-200/80 max-w-full md:max-w-sm">
              {resourceInfo.thumbnail_url ? (
                <div className="w-7 h-7 rounded-lg overflow-hidden bg-slate-200 flex-shrink-0">
                  <img
                    src={resourceInfo.thumbnail_url}
                    alt="Thumbnail"
                    className="w-full h-full object-cover"
                  />
                </div>
              ) : (
                <div
                  className={`w-7 h-7 rounded-lg flex items-center justify-center flex-shrink-0 border ${
                    resourceInfo.type === 'pdf'
                      ? 'bg-teal-50 border-teal-200 text-teal-600'
                      : 'bg-rose-50 border-rose-200 text-rose-600'
                  }`}
                >
                  {resourceInfo.type === 'pdf' ? (
                    <FileText className="w-3.5 h-3.5" />
                  ) : (
                    <Video className="w-3.5 h-3.5" />
                  )}
                </div>
              )}

              <div className="flex-1 min-w-0 text-left">
                <span className="text-xs font-semibold text-slate-800 truncate block">
                  {resourceInfo.title}
                </span>
                {resourceInfo.subtitle && (
                  <span className="text-[10px] text-slate-500 block truncate">
                    {resourceInfo.subtitle}
                  </span>
                )}
              </div>
            </div>
          )}

          {loading && (
            <div className="flex items-center gap-2 bg-slate-50 px-3 py-1.5 rounded-xl border border-slate-200">
              <Loader2 className="w-3.5 h-3.5 animate-spin text-indigo-600" />
              <span className="text-xs text-slate-500">Loading context...</span>
            </div>
          )}

          <button
            onClick={() =>
              router.push(
                videoId
                  ? `/dashboard/summary?video=${videoId}&type=medium`
                  : `/dashboard/summary?pdf=${pdfId}&type=medium`
              )
            }
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 hover:border-indigo-200 hover:bg-indigo-50 text-xs font-semibold text-slate-700 hover:text-indigo-700 transition-colors"
          >
            <FileCheck className="w-3.5 h-3.5" />
            Summary
          </button>
        </div>
      </div>

      {/* Chat Interface */}
      <div className="flex-1 overflow-hidden min-h-0 p-2 sm:p-4 bg-slate-50/50">
        <ChatInterface />
      </div>
    </div>
  );
}
