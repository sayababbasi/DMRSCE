// @ts-nocheck
'use client';

import { useState, useEffect, useRef } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';
import { motion } from 'framer-motion';
import { FileText, Video, Loader2, Download, CheckCircle2, Clock, RefreshCw, ArrowLeft, MessageSquare } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { ConfirmModal } from '@/components/ui/ConfirmModal';
import { VoicePlayer } from '@/components/voice/VoicePlayer';
import { pdfAPI, youtubeAPI } from '@/services/api';
import toast from 'react-hot-toast';

interface SummaryData {
  summary: string;
  key_points?: string[];
  sections?: Array<{
    section_index?: number;
    summary: string;
    start_time?: number;
    end_time?: number;
  }>;
  summary_type?: string;
  video_title?: string;
  model?: string;
  tokens_used?: number;
}

export const SummaryView = () => {
  const searchParams = useSearchParams();
  const router = useRouter();
  const [summaryData, setSummaryData] = useState<SummaryData | null>(null);
  const [loading, setLoading] = useState(false);
  const [type, setType] = useState<'pdf' | 'youtube' | null>(null);
  const [id, setId] = useState<string | null>(null);
  const [requestedSummaryType, setRequestedSummaryType] = useState<'short' | 'medium' | 'detailed'>('medium');
  const [confirmRegenOpen, setConfirmRegenOpen] = useState(false);

  // Client-side cache for short, medium, and detailed summary variations
  const cachedSummariesRef = useRef<Record<'short' | 'medium' | 'detailed', SummaryData | null>>({
    short: null,
    medium: null,
    detailed: null,
  });
  const lastIdRef = useRef<string | null>(null);
  const pollIntervalRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    const pdfId = searchParams.get('pdf');
    const videoId = searchParams.get('video');
    const summaryTypeParam = (searchParams.get('type') as 'short' | 'medium' | 'detailed' | null) || 'medium';

    // Stop all audio when summary changes
    const audioElements = document.querySelectorAll('audio');
    audioElements.forEach((audio) => {
      audio.pause();
      audio.currentTime = 0;
    });

    const currentId = pdfId || videoId;
    // Clear client-side cache if switching to a different document/video
    if (currentId !== lastIdRef.current) {
      cachedSummariesRef.current = {
        short: null,
        medium: null,
        detailed: null,
      };
      lastIdRef.current = currentId;
    }

    if (pdfId) {
      setType('pdf');
      setId(pdfId);
      setRequestedSummaryType(summaryTypeParam);
      
      // Load from client cache if available, otherwise fetch/generate
      if (cachedSummariesRef.current[summaryTypeParam]) {
        setSummaryData(cachedSummariesRef.current[summaryTypeParam]);
      } else {
        loadPDFSummary(parseInt(pdfId), summaryTypeParam);
      }
    } else if (videoId) {
      setType('youtube');
      setId(videoId);
      setRequestedSummaryType(summaryTypeParam);
      
      // Load from client cache if available, otherwise fetch/generate
      if (cachedSummariesRef.current[summaryTypeParam]) {
        setSummaryData(cachedSummariesRef.current[summaryTypeParam]);
      } else {
        loadVideoSummary(videoId, summaryTypeParam);
      }
    }
  }, [searchParams]);

  // Cleanup audio when component unmounts
  useEffect(() => {
    return () => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
      }
      const audioElements = document.querySelectorAll('audio');
      audioElements.forEach((audio) => {
        audio.pause();
        audio.currentTime = 0;
      });
    };
  }, []);

  const loadPDFSummary = async (pdfId: number, summaryType: 'short' | 'medium' | 'detailed' = 'medium', force = false) => {
    if (!force && cachedSummariesRef.current[summaryType]) {
      setSummaryData(cachedSummariesRef.current[summaryType]);
      return;
    }
    setLoading(true);
    try {
      const response = await pdfAPI.summarize(pdfId, summaryType, undefined, force);
      
      if (response.status === 202 || response.data?.status === 'processing') {
        if (pollIntervalRef.current) clearInterval(pollIntervalRef.current);
        pollIntervalRef.current = setInterval(async () => {
          try {
            const pollRes = await pdfAPI.summarize(pdfId, summaryType, undefined, false);
            if (pollRes.status === 200 && pollRes.data?.status !== 'processing') {
              if (pollIntervalRef.current) clearInterval(pollIntervalRef.current);
              const data = pollRes.data;
              const newSummary = {
                summary: data.summary || data.text || 'No summary available',
                key_points: data.key_points || [],
                sections: data.sections || [],
                summary_type: data.summary_type || summaryType,
                model: data.model,
                tokens_used: data.tokens_used
              };
              setSummaryData(newSummary);
              cachedSummariesRef.current[summaryType] = newSummary;
              setLoading(false);
            }
          } catch (e) {
            console.error("Polling error", e);
          }
        }, 5000);
        return; // Return early, keeping loading state true
      }

      const data = response.data;
      const newSummary = {
        summary: data.summary || data.text || 'No summary available',
        key_points: data.key_points || [],
        sections: data.sections || [],
        summary_type: data.summary_type || summaryType,
        model: data.model,
        tokens_used: data.tokens_used
      };
      setSummaryData(newSummary);
      cachedSummariesRef.current[summaryType] = newSummary;
      setLoading(false);
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to load summary');
      setSummaryData(null);
      setLoading(false);
    }
  };

  const loadVideoSummary = async (videoId: string, summaryType: 'short' | 'medium' | 'detailed', force = false) => {
    if (!force && cachedSummariesRef.current[summaryType]) {
      setSummaryData(cachedSummariesRef.current[summaryType]);
      return;
    }
    setLoading(true);

    const handlePoll = (vId: string, sType: string, tId?: string) => {
      if (pollIntervalRef.current) clearInterval(pollIntervalRef.current);
      pollIntervalRef.current = setInterval(async () => {
        try {
          const pollRes = await youtubeAPI.getSummary(vId, sType);
          if (pollRes.status === 200 && pollRes.data?.status !== 'processing') {
            if (pollIntervalRef.current) clearInterval(pollIntervalRef.current);
            if (tId) toast.success('Summary generated!', { id: tId });
            const data = pollRes.data;
            const newSummary = {
              summary: data.summary || data.text || 'No summary available',
              key_points: data.key_points || [],
              sections: data.sections || [],
              summary_type: data.summary_type || sType,
              video_title: data.video_title,
              model: data.model,
              tokens_used: data.tokens_used
            };
            setSummaryData(newSummary);
            cachedSummariesRef.current[sType as 'short' | 'medium' | 'detailed'] = newSummary;
            setLoading(false);
          }
        } catch (e: any) {
          if (e.response?.status !== 404) {
            console.error("Polling error", e);
          }
        }
      }, 5000);
    };

    try {
      let response;
      if (force) {
        response = await youtubeAPI.summarize(videoId, summaryType, { force: true });
        if (response.status === 202 || response.data?.status === 'processing') {
          handlePoll(videoId, summaryType);
          return;
        }
      } else {
        try {
          response = await youtubeAPI.getSummary(videoId, summaryType);
          if (response.status === 202 || response.data?.status === 'processing') {
            handlePoll(videoId, summaryType);
            return;
          }
        } catch (err: any) {
          if (err.response?.status === 404) {
            const toastId = toast.loading('Generating summary in background...');
            try {
              response = await youtubeAPI.summarize(videoId, summaryType, { saveHistory: true });
              if (response.status === 202 || response.data?.status === 'processing') {
                handlePoll(videoId, summaryType, toastId);
                return;
              }
              toast.success('Summary generated!', { id: toastId });
            } catch (genErr: any) {
              toast.error(genErr.response?.data?.detail || 'Failed to generate summary', { id: toastId });
              setLoading(false);
              throw genErr;
            }
          } else {
            setLoading(false);
            throw err;
          }
        }
      }
      const data = response.data;
      const newSummary = {
        summary: data.summary || data.text || 'No summary available',
        key_points: data.key_points || [],
        sections: data.sections || [],
        summary_type: data.summary_type || summaryType,
        video_title: data.video_title,
        model: data.model,
        tokens_used: data.tokens_used
      };
      setSummaryData(newSummary);
      cachedSummariesRef.current[summaryType] = newSummary;
      setLoading(false);
    } catch (error: any) {
      if (error.response?.status !== 404) {
        toast.error(error.response?.data?.detail || 'Failed to load summary');
      }
      setSummaryData(null);
      setLoading(false);
    }
  };

  const handleTypeChange = (newType: 'short' | 'medium' | 'detailed') => {
    if (newType === requestedSummaryType) return;
    
    setRequestedSummaryType(newType);
    
    const params = new URLSearchParams(searchParams.toString());
    params.set('type', newType);
    router.push(`/dashboard/summary?${params.toString()}`);
    
    if (type === 'pdf' && id) {
      loadPDFSummary(parseInt(id), newType);
    } else if (type === 'youtube' && id) {
      loadVideoSummary(id, newType);
    }
  };

  const handleRegenerate = () => {
    if (!id || !type) return;
    setConfirmRegenOpen(true);
  };

  const confirmRegenerate = () => {
    if (!id || !type) return;
    setConfirmRegenOpen(false);
    cachedSummariesRef.current[requestedSummaryType] = null;

    if (type === 'pdf') {
      loadPDFSummary(parseInt(id), requestedSummaryType, true);
    } else if (type === 'youtube') {
      loadVideoSummary(id, requestedSummaryType, true);
    }
  };

  const formatTime = (seconds: number): string => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const parseKeyPoint = (point: string): { heading?: string; subPoints: string[] } => {
    if (!point) return { subPoints: [] };

    let cleaned = point
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .trim();

    const lines = cleaned.split('\n').map(l => l.trim()).filter(l => l);

    if (lines.length === 0) return { subPoints: [] };

    const asteriskHeadingMatch = lines[0].match(/^\*\s*(.+?)(?::\s*(.+))?$/);
    if (asteriskHeadingMatch) {
      let heading = asteriskHeadingMatch[1].trim();
      heading = heading.replace(/\*\*/g, '').replace(/^\*\s*/, '').trim();
      const rest = asteriskHeadingMatch[2]?.trim() || '';

      if (lines.length > 1) {
        const subPoints = lines.slice(1)
          .map(l => {
            let cleaned = l.replace(/^[-•*]\s+/, '').trim();
            cleaned = cleaned.replace(/\*\*/g, '');
            const headingPattern = heading.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
            const cleanHeadingPattern = headingPattern.replace(/^\*\*?\s*/, '').replace(/\*\*/g, '').trim();

            if (cleaned.toLowerCase().trim() === cleanHeadingPattern.toLowerCase().trim()) {
              return '';
            }
            if (cleaned.match(new RegExp(`^\\*?\\s*${cleanHeadingPattern}\\s*:?\\s*$`, 'i'))) {
              return '';
            }
            if (cleaned.match(new RegExp(`^\\*\\s*${cleanHeadingPattern}`, 'i'))) {
              return '';
            }
            return cleaned;
          })
          .filter(l => {
            if (!l || l.length === 0) return false;
            const trimmed = l.trim();
            if (trimmed.toLowerCase() === heading.toLowerCase().trim()) return false;
            return true;
          });
        return { heading, subPoints };
      }

      if (rest) {
        const subPoints = rest
          .split(/[,;]|\sand\s/i)
          .map(p => p.trim().replace(/\*\*/g, ''))
          .filter(p => {
            if (!p || p.length === 0) return false;
            if (p.trim().toLowerCase() === heading.toLowerCase().trim()) return false;
            return true;
          });
        return { heading, subPoints: subPoints.length > 0 ? subPoints : [] };
      }

      return { heading, subPoints: [] };
    }

    const colonMatch = lines[0].match(/^(.+?):\s*(.+)$/);
    if (colonMatch) {
      let heading = colonMatch[1].trim();
      heading = heading.replace(/^\*\s*/, '').replace(/\*\*/g, '').trim();
      const pointsText = colonMatch[2].trim();
      const subPoints = pointsText
        .split(/[,;]|\sand\s/i)
        .map(p => p.trim().replace(/\*\*/g, ''))
        .filter(p => p.length > 0);

      return { heading, subPoints };
    }

    if (lines.length > 1) {
      let firstLine = lines[0];
      firstLine = firstLine.replace(/^\*\s*/, '').trim();
      const isHeading = !firstLine.match(/^[-•*]\s+/) &&
        (firstLine.endsWith(':') || firstLine.length < 60);

      if (isHeading) {
        let heading = firstLine.replace(/[:]$/, '').trim();
        heading = heading.replace(/\*\*/g, '').trim();
        const subPoints = lines.slice(1)
          .map(l => {
            let cleaned = l.replace(/^[-•*]\s+/, '').trim();
            cleaned = cleaned.replace(/\*\*/g, '');
            const headingPattern = heading.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
            if (cleaned.match(new RegExp(`^\\*?\\s*${headingPattern}\\s*:?\\s*$`, 'i'))) {
              return '';
            }
            if (cleaned.match(new RegExp(`^\\*\\s*${headingPattern}`, 'i'))) {
              return '';
            }
            return cleaned;
          })
          .filter(l => {
            if (l.length === 0) return false;
            const trimmed = l.trim();
            if (trimmed === heading.trim()) return false;
            if (trimmed.match(new RegExp(`^\\*\\s*${heading.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*:?$`, 'i'))) {
              return false;
            }
            return true;
          });

        return { heading, subPoints };
      }
    }

    const markdownBoldMatch = point.match(/^\s*\*\*(.+?)\*\*\s*(.+)?/);
    if (markdownBoldMatch) {
      let heading = markdownBoldMatch[1].trim();
      heading = heading.replace(/^\*\s*/, '').trim();
      const rest = markdownBoldMatch[2]?.trim() || '';

      if (rest.includes('\n')) {
        const subPoints = rest
          .split('\n')
          .map(l => l.replace(/^[-•*]\s+/, '').trim().replace(/\*\*/g, ''))
          .filter(l => l.length > 0);
        return { heading, subPoints };
      }

      const subPoints = rest
        .split(/[,;]|\sand\s/i)
        .map(p => p.trim().replace(/\*\*/g, ''))
        .filter(p => p.length > 0);

      return { heading, subPoints: subPoints.length > 0 ? subPoints : [] };
    }

    if (lines.length === 1) {
      const singleLine = lines[0];
      const asteriskMatch = singleLine.match(/^\*\s*(.+)$/);
      if (asteriskMatch) {
        const content = asteriskMatch[1].trim().replace(/\*\*/g, '').replace(/\*/g, '');
        if (content.length > 100 && content.includes(',')) {
          return { subPoints: [content] };
        }
        return { heading: content, subPoints: [] };
      }
    }

    const singlePoint = cleaned
      .replace(/^\*\s*/, '')
      .replace(/\*\*/g, '')
      .replace(/<strong>/g, '')
      .replace(/<\/strong>/g, '')
      .trim();
    return { subPoints: [singlePoint] };
  };

  const formatSummaryText = (text: string): string => {
    if (!text) return '';

    // Helper for bold and italic styling
    const formatInlineStyles = (txt: string): string => {
      return txt
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/\*\*(.+?)\*\*/g, '<strong class="font-bold text-slate-900">$1</strong>')
        .replace(/\*(.+?)\*/g, '<em class="italic text-slate-600">$1</em>');
    };

    // Split text into lines
    const lines = text.split('\n');
    const processedLines: string[] = [];
    let inList = false;
    let listItems: string[] = [];

    // Helper to flush current list
    const flushList = () => {
      if (listItems.length > 0) {
        processedLines.push(`<ul class="my-4 space-y-3 pl-1">${listItems.join('\n')}</ul>`);
        listItems = [];
        inList = false;
      }
    };

    for (let i = 0; i < lines.length; i++) {
      let line = lines[i].trim();

      // 1. Skip horizontal dividers and empty lines
      if (line === '' || /^[-*_]{3,}$/.test(line)) {
        flushList();
        continue;
      }

      // 2. Skip redundant LLM headers
      const upperLine = line.toUpperCase().replace(/[^A-Z\s]/g, '').trim();
      if (
        upperLine === 'SUMMARY PARAGRAPH' ||
        upperLine === 'KEY POINTS' ||
        upperLine === 'SUMMARY' ||
        upperLine === 'INTRODUCTION' ||
        upperLine === 'CONCLUSION'
      ) {
        flushList();
        continue;
      }

      // 3. Detect lists (bullet points)
      // Matches: - item, * item, • item, or numbered list like 1. item
      const bulletMatch = line.match(/^[-•*·]\s+(.+)$/);
      const numberMatch = line.match(/^(\d+)\.\s+(.+)$/);

      if (bulletMatch || numberMatch) {
        inList = true;
        let content = bulletMatch ? bulletMatch[1] : numberMatch![2];
        
        // Format inline formatting inside the list item
        content = formatInlineStyles(content);

        if (bulletMatch) {
          listItems.push(
            `<li class="flex items-start gap-3 text-slate-700 text-[15px] leading-relaxed">
              <span class="flex-shrink-0 w-2 h-2 rounded-full bg-blue-500 mt-2 shadow-sm shadow-blue-500/30"></span>
              <span class="flex-1">${content}</span>
            </li>`
          );
        } else {
          // Numbered item
          const num = numberMatch![1];
          listItems.push(
            `<li class="flex items-start gap-3 text-slate-700 text-[15px] leading-relaxed">
              <span class="flex-shrink-0 flex items-center justify-center w-5 h-5 rounded-full bg-blue-100 text-blue-600 text-xs font-bold mt-0.5">${num}</span>
              <span class="flex-1">${content}</span>
            </li>`
          );
        }
        continue;
      }

      // If we got here and were in a list, we've hit a non-list line, so flush the list
      flushList();

      // 4. Detect Headings
      // Matches markdown # Heading, ## Heading, etc. or lines ending in colon (e.g. "Main Concepts:")
      const headingMatch = line.match(/^(#{1,6})\s+(.+)$/);
      const colonHeadingMatch = line.length < 80 && line.endsWith(':') && !line.startsWith('http') && !line.includes('://');

      if (headingMatch || colonHeadingMatch) {
        let level = 3;
        let content = '';

        if (headingMatch) {
          level = Math.min(6, headingMatch[1].length);
          content = headingMatch[2].trim();
        } else {
          // If it ends with colon, clean the colon and treat as h4
          level = 4;
          content = line.slice(0, -1).trim();
        }

        // Clean bold/italics markers from heading content
        content = content.replace(/\*\*?/g, '');

        if (level === 1 || level === 2) {
          processedLines.push(
            `<h3 class="text-xl font-bold text-slate-800 mt-6 mb-3 pb-2 border-b border-slate-100 flex items-center gap-2">
              <span class="w-1.5 h-5 rounded bg-blue-600"></span>
              ${content}
            </h3>`
          );
        } else {
          processedLines.push(
            `<h4 class="text-lg font-bold text-slate-800 mt-5 mb-2.5 flex items-center gap-2">
              <span class="w-1.5 h-4.5 rounded bg-indigo-500"></span>
              ${content}
            </h4>`
          );
        }
        continue;
      }

      // 5. Normal paragraphs
      let formattedLine = formatInlineStyles(line);
      processedLines.push(`<p class="mb-4 text-slate-700 text-[15px] leading-relaxed">${formattedLine}</p>`);
    }

    // Flush any remaining list items at the end
    flushList();

    return `<div class="summary-view-content space-y-2">${processedLines.join('\n')}</div>`;
  };;

  const handleDownload = () => {
    if (!summaryData) return;

    let content = '';

    if (summaryData.video_title) {
      content += `Video: ${summaryData.video_title}\n\n`;
    }

    content += `SUMMARY\n`;
    content += `${'='.repeat(50)}\n\n`;
    content += `${summaryData.summary}\n\n`;

    if (summaryData.key_points && summaryData.key_points.length > 0) {
      content += `\nKEY POINTS\n`;
      content += `${'='.repeat(50)}\n\n`;
      summaryData.key_points.forEach((point, idx) => {
        content += `${idx + 1}. ${point}\n`;
      });
      content += '\n';
    }

    if (summaryData.sections && summaryData.sections.length > 0) {
      content += `\nSECTIONS\n`;
      content += `${'='.repeat(50)}\n\n`;
      summaryData.sections.forEach((section, idx) => {
        const sectionNum = section.section_index || idx + 1;
        const timeRange = section.start_time !== undefined && section.end_time !== undefined
          ? ` [${formatTime(section.start_time)} - ${formatTime(section.end_time)}]`
          : '';
        content += `Section ${sectionNum}${timeRange}:\n`;
        content += `${section.summary}\n\n`;
      });
    }

    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `summary-${type}-${id}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    toast.success('Summary downloaded');
  };

  return (
    <>
    <Card>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6 pb-5 border-b border-slate-100">
        <div className="flex items-center gap-3.5 min-w-0">
          <button
            onClick={() => router.push(type === 'pdf' ? '/dashboard/pdf' : '/dashboard/youtube')}
            className="p-2 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-600 transition-colors flex-shrink-0"
            title="Back to library"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <div className={`w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 ${type === 'pdf' ? 'bg-teal-50 text-teal-600' : 'bg-rose-50 text-rose-600'}`}>
            {type === 'pdf' ? (
              <FileText className="w-5 h-5" />
            ) : (
              <Video className="w-5 h-5" />
            )}
          </div>
          <div className="min-w-0">
            <h2 className="text-lg sm:text-xl font-bold text-slate-900">
              {type === 'pdf' ? 'PDF Summary' : 'Video Summary'}
            </h2>
            {summaryData?.video_title && (
              <p className="text-xs sm:text-sm text-slate-500 truncate">{summaryData.video_title}</p>
            )}
            <p className="text-xs text-slate-400">
              Depth: <span className="capitalize font-semibold text-indigo-600">{summaryData?.summary_type || requestedSummaryType}</span>
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {id && type && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => router.push(type === 'pdf' ? `/dashboard/chat?pdf=${id}` : `/dashboard/chat?video=${id}`)}
            >
              <MessageSquare className="w-4 h-4" />
              <span>Chat</span>
            </Button>
          )}
          {summaryData?.summary && summaryData.summary !== 'No summary available' && (
            <VoicePlayer text={summaryData.summary} />
          )}
          <Button
            variant="outline"
            size="sm"
            onClick={handleDownload}
            disabled={!summaryData || loading || summaryData.summary === 'No summary available'}
          >
            <Download className="w-4 h-4" />
            <span>Export</span>
          </Button>
        </div>
      </div>

      {/* Summary Controls (Type selector & Regenerate) */}
      <div className="flex flex-wrap items-center justify-between gap-4 p-3.5 mb-6 bg-slate-50 rounded-2xl border border-slate-200/80">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-bold uppercase tracking-wider text-slate-500 mr-1">Depth:</span>
          <div className="inline-flex p-1 rounded-xl bg-white border border-slate-200 gap-1">
            {(['short', 'medium', 'detailed'] as const).map((t) => (
              <button
                key={t}
                onClick={() => handleTypeChange(t)}
                disabled={loading}
                className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold capitalize transition-all ${
                  requestedSummaryType === t
                    ? 'bg-indigo-600 text-white shadow-sm'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
                } disabled:opacity-50`}
              >
                {t}
              </button>
            ))}
          </div>
        </div>
        <Button
          variant="danger"
          size="sm"
          onClick={handleRegenerate}
          disabled={loading}
          className="flex items-center gap-2"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Regenerate</span>
        </Button>
      </div>

      <div className="space-y-6 relative">
        {loading && (
          <div className="absolute inset-0 bg-white/70 backdrop-blur-[2px] z-10 flex flex-col items-center justify-center rounded-xl min-h-[300px]">
            <Loader2 className="w-12 h-12 text-primary-600 animate-spin mb-4" />
            <p className="text-gray-700 font-semibold text-lg">Generating {requestedSummaryType} summary...</p>
            <p className="text-gray-500 text-sm mt-1 mb-4">This may take a moment</p>
          </div>
        )}
        
        {(!summaryData || summaryData.summary === 'No summary available') && !loading ? (
          <div className="bg-white rounded-lg p-8 border border-gray-200 shadow-sm text-center py-12 min-h-[300px] flex flex-col items-center justify-center">
            {type === 'pdf' ? (
              <FileText className="w-16 h-16 text-gray-300 mx-auto mb-4" />
            ) : (
              <Video className="w-16 h-16 text-gray-300 mx-auto mb-4" />
            )}
            <p className="text-gray-600 mb-2">No summary available</p>
            <p className="text-sm text-gray-500">
              {type === 'youtube'
                ? `Select "Summarize" on your video and choose the ${requestedSummaryType} option to create it.`
                : 'Select a document or video to generate a summary'}
            </p>
          </div>
        ) : (!summaryData && loading) ? (
          <div className="bg-white rounded-lg p-8 border border-gray-200 shadow-sm min-h-[300px]">
            {/* Empty block to give the absolute loader some space */}
          </div>
        ) : (
          <div className="bg-white rounded-lg p-8 border border-gray-200 shadow-sm">
            <h3 className="text-2xl font-bold text-gray-900 mb-6 flex items-center gap-3">
              <FileText className="w-6 h-6 text-primary-600" />
              Summary
            </h3>
            <div
              className="text-gray-800 leading-relaxed prose prose-lg max-w-none
                prose-headings:font-bold prose-headings:text-gray-900
                prose-p:text-gray-800 prose-p:mb-4 prose-p:leading-7
                prose-strong:text-gray-900 prose-strong:font-semibold
                prose-ul:my-4 prose-ul:ml-6 prose-ul:list-disc
                prose-ol:my-4 prose-ol:ml-6 prose-ol:list-decimal
                prose-li:mb-2 prose-li:text-gray-700"
              style={{
                fontSize: '16px',
                lineHeight: '1.75',
                color: '#1f2937'
              }}
              dangerouslySetInnerHTML={{ __html: formatSummaryText(summaryData?.summary || '') }}
            />
          </div>
        )}

        {summaryData?.key_points && summaryData.key_points.length > 0 && (() => {
          const summaryTextLower = (summaryData.summary || '').toLowerCase();
          const uniqueKeyPoints = summaryData.key_points!.filter((point, idx) => {
            const pointText = point.toLowerCase().trim();
            const cleanPointText = pointText.replace(/[.*+?^${}()|[\]\\-•]/g, '').trim();

            if (cleanPointText.length < 10) return false;

            const meaningfulContent = cleanPointText
              .replace(/^\d+\.\s*/, '')
              .replace(/\(.*?\)/g, '')
              .replace(/^.*?:\s*/, '')
              .trim();

            if (meaningfulContent.length < 5) return false;

            const isDuplicate = summaryTextLower.includes(meaningfulContent.substring(0, 50));

            const isSimilarToPrevious = (summaryData.key_points || []).slice(0, idx).some(prevPoint => {
              const prevClean = prevPoint.toLowerCase()
                .replace(/[.*+?^${}()|[\]\\-•]/g, '')
                .replace(/^\d+\.\s*/, '')
                .replace(/\(.*?\)/g, '')
                .replace(/^.*?:\s*/, '')
                .trim();
              return prevClean.length > 10 &&
                (prevClean.includes(meaningfulContent.substring(0, 30)) ||
                  meaningfulContent.includes(prevClean.substring(0, 30)));
            });

            return !isDuplicate && !isSimilarToPrevious;
          });

          if (uniqueKeyPoints.length === 0) return null;

          return (
            <div className="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl p-6 border-2 border-blue-200 shadow-sm">
              <div className="mb-5 pb-3 border-b-2 border-blue-200">
                <h3 className="text-2xl font-bold text-gray-900 flex items-center gap-3">
                  <div className="p-2 bg-blue-600 rounded-lg shadow-md">
                    <CheckCircle2 className="w-5 h-5 text-white" />
                  </div>
                  <span className="text-gray-900">Key Points</span>
                  <span className="ml-auto text-sm font-medium text-gray-600 bg-white px-3 py-1.5 rounded-full border border-blue-200">
                    {uniqueKeyPoints.length} {uniqueKeyPoints.length === 1 ? 'point' : 'points'}
                  </span>
                </h3>
              </div>
              <div className="space-y-4">
                {uniqueKeyPoints.map((point, idx) => {
                  const parsed = parseKeyPoint(point);

                  return (
                    <motion.div
                      key={idx}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: idx * 0.05 }}
                      // @ts-expect-error - Framer motion type mismatch with React 19
                      className="bg-white rounded-lg p-5 border border-blue-100 hover:border-blue-300 hover:shadow-lg transition-all"
                    >
                      {parsed.heading ? (
                        <div className="space-y-3">
                          <h4
                            className="text-lg font-bold text-gray-900 mb-2 leading-tight"
                            style={{
                              fontWeight: 700,
                              fontSize: '1.125rem',
                              lineHeight: '1.75rem',
                              color: '#111827'
                            }}
                            dangerouslySetInnerHTML={{
                              __html: parsed.heading
                                .replace(/^\*\s*/, '')
                                .replace(/\*\*(.+?)\*\*/g, '<strong style="font-weight: 700;">$1</strong>')
                                .replace(/\*/g, '')
                                .replace(/<strong>/g, '<strong style="font-weight: 700;">')
                            }}
                          />
                          {parsed.subPoints.length > 0 ? (
                            <div className="ml-1 space-y-2.5">
                              {parsed.subPoints.map((subPoint, subIdx) => {
                                let cleanSubPoint = subPoint
                                  .replace(/\*\*/g, '')
                                  .replace(/^\*\s*/, '')
                                  .replace(/&amp;/g, '&')
                                  .replace(/&lt;/g, '<')
                                  .replace(/&gt;/g, '>')
                                  .trim();

                                if (!parsed.heading) return null;
                                const headingPattern = parsed.heading
                                  .replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
                                  .replace(/\*\*/g, '')
                                  .replace(/\*/g, '')
                                  .trim();

                                if (cleanSubPoint.match(new RegExp(`^\\*?\\s*${headingPattern}\\s*:?\\s*$`, 'i'))) {
                                  return null;
                                }

                                if (cleanSubPoint.match(new RegExp(`^\\*?\\s*${headingPattern}`, 'i'))) {
                                  cleanSubPoint = cleanSubPoint.replace(new RegExp(`^\\*?\\s*${headingPattern}\\s*:?\\s*`, 'i'), '').trim();
                                  if (!cleanSubPoint || cleanSubPoint.length < 5) {
                                    return null;
                                  }
                                }

                                if (!cleanSubPoint) return null;

                                return (
                                  <div key={subIdx} className="flex items-start gap-3">
                                    <div className="flex-shrink-0 mt-2">
                                      <div className="w-1.5 h-1.5 rounded-full bg-blue-500" />
                                    </div>
                                    <p
                                      className="text-gray-700 leading-relaxed flex-1 text-sm"
                                      dangerouslySetInnerHTML={{ __html: cleanSubPoint }}
                                    />
                                  </div>
                                );
                              })}
                            </div>
                          ) : (
                            (() => {
                              const remainingContent = point
                                .replace(new RegExp(`^\\*\\s*${parsed.heading.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}`, 'i'), '')
                                .replace(/^[:]\s*/, '')
                                .trim()
                                .replace(/^\*\s*/, '')
                                .replace(/\*\*/g, '');

                              if (remainingContent && remainingContent.length > 10) {
                                return (
                                  <div className="ml-1 space-y-2.5">
                                    <div className="flex items-start gap-3">
                                      <div className="flex-shrink-0 mt-2">
                                        <div className="w-1.5 h-1.5 rounded-full bg-blue-500" />
                                      </div>
                                      <p
                                        className="text-gray-700 leading-relaxed flex-1 text-sm"
                                        dangerouslySetInnerHTML={{ __html: remainingContent }}
                                      />
                                    </div>
                                  </div>
                                );
                              }
                              return null;
                            })()
                          )}
                        </div>
                      ) : (
                        <div className="flex items-start gap-3">
                          <div className="flex-shrink-0 mt-1.5">
                            <div className="w-2 h-2 rounded-full bg-blue-500" />
                          </div>
                          <p
                            className="text-gray-800 leading-relaxed flex-1"
                            dangerouslySetInnerHTML={{
                              __html: (parsed.subPoints[0] || point)
                                .replace(/^\*\s*/, '')
                                .replace(/\*\*/g, '')
                                .replace(/\*/g, '')
                            }}
                          />
                        </div>
                      )}
                    </motion.div>
                  );
                })}
              </div>
            </div>
          );
        })()}

        {summaryData?.sections && summaryData.sections.length > 0 && (
          <div className="bg-green-50 rounded-lg p-6 border border-green-200">
            <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
              <Clock className="w-5 h-5 text-green-600" />
              Sections
            </h3>
            <div className="space-y-4">
              {summaryData.sections.map((section, idx) => {
                const sectionNum = section.section_index || idx + 1;
                const timeRange = section.start_time !== undefined && section.end_time !== undefined
                  ? `${formatTime(section.start_time)} - ${formatTime(section.end_time)}`
                  : null;

                return (
                  <div key={idx} className="bg-white rounded-lg p-4 border border-green-200">
                    <div className="flex items-center justify-between mb-2">
                      <h4 className="text-lg font-bold text-gray-900">
                        Section {sectionNum}
                      </h4>
                      {timeRange && (
                        <span className="text-sm text-gray-600 bg-gray-100 px-2 py-1 rounded">
                          {timeRange}
                        </span>
                      )}
                    </div>
                    <p className="text-gray-800 leading-relaxed">
                      {section.summary}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {(summaryData?.model || summaryData?.tokens_used) && (
          <div className="flex items-center gap-4 text-sm text-gray-500 pt-4 border-t border-gray-200">
            {summaryData.model && (
              <span>Model: <strong className="text-gray-700">{summaryData.model}</strong></span>
            )}
            {summaryData.tokens_used && (
              <span>Tokens: <strong className="text-gray-700">{summaryData.tokens_used.toLocaleString()}</strong></span>
            )}
            {summaryData.summary_type && (
              <span>Type: <strong className="text-gray-700 capitalize">{summaryData.summary_type}</strong></span>
            )}
          </div>
        )}
      </div>
    </Card>
    <ConfirmModal
      isOpen={confirmRegenOpen}
      onClose={() => setConfirmRegenOpen(false)}
      onConfirm={confirmRegenerate}
      title="Regenerate AI Summary?"
      message="This will run the local AI model again for the selected depth and replace the saved cached summary."
      confirmText="Regenerate"
      variant="primary"
    />
    </>
  );
};

