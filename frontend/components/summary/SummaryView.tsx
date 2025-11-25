'use client';

import { useState, useEffect } from 'react';
import { useSearchParams } from 'next/navigation';
import { motion } from 'framer-motion';
import { FileText, Youtube, Loader2, Download, CheckCircle2, Clock } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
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
  const [summaryData, setSummaryData] = useState<SummaryData | null>(null);
  const [loading, setLoading] = useState(false);
  const [type, setType] = useState<'pdf' | 'youtube' | null>(null);
  const [id, setId] = useState<string | null>(null);
  const [requestedSummaryType, setRequestedSummaryType] = useState<'short' | 'medium' | 'detailed'>('medium');

  useEffect(() => {
    const pdfId = searchParams.get('pdf');
    const videoId = searchParams.get('video');
    const summaryTypeParam = (searchParams.get('type') as 'short' | 'medium' | 'detailed' | null) || 'medium';
    
    if (pdfId) {
      setType('pdf');
      setId(pdfId);
      loadPDFSummary(parseInt(pdfId));
    } else if (videoId) {
      setType('youtube');
      setId(videoId);
      setRequestedSummaryType(summaryTypeParam);
      loadVideoSummary(videoId, summaryTypeParam);
    }
  }, [searchParams]);

  const loadPDFSummary = async (pdfId: number) => {
    setLoading(true);
    try {
      const response = await pdfAPI.summarize(pdfId, 'medium');
      const data = response.data;
      setSummaryData({
        summary: data.summary || data.text || 'No summary available',
        key_points: data.key_points || [],
        sections: data.sections || [],
        summary_type: data.summary_type || 'medium',
        model: data.model,
        tokens_used: data.tokens_used
      });
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to load summary');
      setSummaryData(null);
    } finally {
      setLoading(false);
    }
  };

  const loadVideoSummary = async (videoId: string, summaryType: 'short' | 'medium' | 'detailed') => {
    setLoading(true);
    try {
      const response = await youtubeAPI.getSummary(videoId, summaryType);
      const data = response.data;
      setSummaryData({
        summary: data.summary || data.text || 'No summary available',
        key_points: data.key_points || [],
        sections: data.sections || [],
        summary_type: data.summary_type || summaryType,
        video_title: data.video_title,
        model: data.model,
        tokens_used: data.tokens_used
      });
    } catch (error: any) {
      if (error.response?.status === 404) {
        toast.error('No saved summary for this video and summary type. Please generate one first.');
      } else {
        toast.error(error.response?.data?.detail || 'Failed to load summary');
      }
      setSummaryData(null);
    } finally {
      setLoading(false);
    }
  };

  const formatTime = (seconds: number): string => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const formatKeyPoint = (point: string): string => {
    if (!point) return '';
    
    let formatted = point
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/\*\*/g, '')
      .replace(/\*/g, '')
      .replace(/\s{2,}/g, ' ')
      .trim();
    
    return `<strong class="font-bold text-gray-900">${formatted}</strong>`;
  };

  const formatSummaryText = (text: string): string => {
    if (!text) return '';
    
    let formatted = text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
    
    formatted = formatted.replace(/^##\s+(.+)$/gm, '<strong class="text-xl font-bold text-gray-900 block mt-6 mb-3">$1</strong>');
    formatted = formatted.replace(/^###\s+(.+)$/gm, '<strong class="text-lg font-bold text-gray-900 block mt-4 mb-2">$1</strong>');
    formatted = formatted.replace(/\*\*(.+?)\*\*/g, '<strong class="font-bold text-gray-900">$1</strong>');
    formatted = formatted.replace(/^(\d+)\.\s+(.+)$/gm, '<li class="ml-6 mb-2 list-decimal"><span class="ml-2">$2</span></li>');
    formatted = formatted.replace(/^[-•*]\s+(.+)$/gm, '<li class="ml-6 mb-2 list-disc"><span class="ml-2">$1</span></li>');
    
    const lines = formatted.split('\n');
    const result: string[] = [];
    let currentParagraph: string[] = [];
    let inList = false;
    
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].trim();
      const isListItem = line.startsWith('<li');
      const isEmpty = !line;
      
      if (isEmpty) {
        if (currentParagraph.length > 0) {
          if (inList) {
            result.push(`<ul class="my-3 space-y-1">${currentParagraph.join('\n')}</ul>`);
          } else {
            result.push(`<p class="mb-4 leading-relaxed">${currentParagraph.join(' ')}</p>`);
          }
          currentParagraph = [];
          inList = false;
        }
      } else if (isListItem) {
        if (!inList && currentParagraph.length > 0) {
          result.push(`<p class="mb-4 leading-relaxed">${currentParagraph.join(' ')}</p>`);
          currentParagraph = [];
        }
        inList = true;
        currentParagraph.push(line);
      } else {
        if (inList && currentParagraph.length > 0) {
          result.push(`<ul class="my-3 space-y-1">${currentParagraph.join('\n')}</ul>`);
          currentParagraph = [];
          inList = false;
        }
        currentParagraph.push(line);
      }
    }
    
    if (currentParagraph.length > 0) {
      if (inList) {
        result.push(`<ul class="my-3 space-y-1">${currentParagraph.join('\n')}</ul>`);
      } else {
        result.push(`<p class="mb-4 leading-relaxed">${currentParagraph.join(' ')}</p>`);
      }
    }
    
    return result.length > 0 ? result.join('') : `<p class="mb-4 leading-relaxed">${formatted}</p>`;
  };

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

  if (loading) {
    return (
      <Card>
        <div className="flex flex-col items-center justify-center py-12">
          <Loader2 className="w-12 h-12 text-primary-600 animate-spin mb-4" />
          <p className="text-gray-600">Generating summary...</p>
        </div>
      </Card>
    );
  }

  if (!summaryData && !loading) {
    return (
      <Card>
        <div className="text-center py-12">
          {type === 'pdf' ? (
            <FileText className="w-16 h-16 text-gray-300 mx-auto mb-4" />
          ) : (
            <Youtube className="w-16 h-16 text-gray-300 mx-auto mb-4" />
          )}
          <p className="text-gray-600 mb-2">No summary available</p>
          <p className="text-sm text-gray-500">
            {type === 'youtube'
              ? `Select "Summarize" on your video and choose the ${requestedSummaryType} option to create it.`
              : 'Select a document or video to generate a summary'}
          </p>
        </div>
      </Card>
    );
  }

  if (!summaryData) return null;

  return (
    <Card>
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          {type === 'pdf' ? (
            <FileText className="w-6 h-6 text-primary-600" />
          ) : (
            <Youtube className="w-6 h-6 text-secondary-600" />
          )}
          <div>
            <h2 className="text-2xl font-bold text-gray-900">
              {type === 'pdf' ? 'PDF Summary' : 'Video Summary'}
            </h2>
            {summaryData.video_title && (
              <p className="text-sm text-gray-600 mt-1">{summaryData.video_title}</p>
            )}
            <p className="text-xs text-gray-500">
              Summary type: <span className="capitalize font-semibold text-gray-700">{summaryData.summary_type || requestedSummaryType}</span>
            </p>
          </div>
        </div>
        <Button
          variant="outline"
          onClick={handleDownload}
          disabled={!summaryData}
        >
          <Download className="w-4 h-4" />
          <span>Download</span>
        </Button>
      </div>

      <div className="space-y-6">
        <div className="bg-gray-50 rounded-lg p-6 border border-gray-200">
          <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
            <FileText className="w-5 h-5 text-primary-600" />
            Summary
          </h3>
          <div 
            className="text-gray-800 leading-relaxed prose prose-sm max-w-none"
            dangerouslySetInnerHTML={{ __html: formatSummaryText(summaryData.summary) }}
          />
        </div>

        {summaryData.key_points && summaryData.key_points.length > 0 && (
          <div className="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl p-6 border-2 border-blue-200 shadow-sm">
            <h3 className="text-xl font-bold text-gray-900 mb-5 flex items-center gap-2">
              <div className="p-2 bg-blue-600 rounded-lg">
                <CheckCircle2 className="w-5 h-5 text-white" />
              </div>
              <span>Key Points</span>
              <span className="ml-auto text-sm font-normal text-gray-600 bg-white px-3 py-1 rounded-full">
                {summaryData.key_points.length} points
              </span>
            </h3>
            <div className="grid gap-3 md:grid-cols-1">
              {summaryData.key_points.map((point, idx) => (
                <motion.div
                  key={idx}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: idx * 0.05 }}
                  className="bg-white rounded-lg p-4 border border-blue-100 hover:border-blue-300 hover:shadow-md transition-all"
                >
                  <div className="flex items-start gap-3">
                    <div className="flex-shrink-0 w-8 h-8 bg-gradient-to-br from-blue-500 to-indigo-600 text-white rounded-lg flex items-center justify-center text-sm font-bold shadow-sm">
                      {idx + 1}
                    </div>
                    <div 
                      className="text-gray-800 leading-relaxed flex-1"
                      dangerouslySetInnerHTML={{ __html: formatKeyPoint(point) }}
                    />
                  </div>
                </motion.div>
              ))}
            </div>
          </div>
        )}

        {summaryData.sections && summaryData.sections.length > 0 && (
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

        {(summaryData.model || summaryData.tokens_used) && (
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
  );
};

