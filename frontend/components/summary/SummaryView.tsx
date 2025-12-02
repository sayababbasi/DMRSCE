'use client';

import { useState, useEffect } from 'react';
import { useSearchParams } from 'next/navigation';
import { motion } from 'framer-motion';
import { FileText, Youtube, Loader2, Download, CheckCircle2, Clock } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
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
  const [summaryData, setSummaryData] = useState<SummaryData | null>(null);
  const [loading, setLoading] = useState(false);
  const [type, setType] = useState<'pdf' | 'youtube' | null>(null);
  const [id, setId] = useState<string | null>(null);
  const [requestedSummaryType, setRequestedSummaryType] = useState<'short' | 'medium' | 'detailed'>('medium');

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

  // Cleanup audio when component unmounts
  useEffect(() => {
    return () => {
      const audioElements = document.querySelectorAll('audio');
      audioElements.forEach((audio) => {
        audio.pause();
        audio.currentTime = 0;
      });
    };
  }, []);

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
    
    let cleanedText = text
      .split('\n')
      .map(line => {
        const trimmed = line.trim();
        if (trimmed.startsWith('*') && !trimmed.startsWith('**')) {
          const cleaned = line.replace(/^\s*\*\s*/, '');
          if (cleaned.trim() === '') {
            return null;
          }
          return cleaned;
        }
        return line;
      })
      .filter(line => {
        if (line === null) return false;
        const trimmed = line.trim();
        if (trimmed === '' || trimmed === '*') {
          return false;
        }
        return true;
      })
      .join('\n');
    
    let formatted = cleanedText
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
    
    const initialLines = formatted.split('\n');
    const headingProcessedLines: string[] = [];
    let previousHeading = '';
    
    for (let i = 0; i < initialLines.length; i++) {
      const line = initialLines[i].trim();
      const nextLine = i < initialLines.length - 1 ? initialLines[i + 1]?.trim() : '';
      
      let cleanLine = line.replace(/^\*\*?\s*/, '').replace(/\*\*/g, '').trim();
      
      const isHeading = cleanLine.length > 0 && cleanLine.length < 80 && 
                       (cleanLine.endsWith(':') || 
                        (cleanLine.length < 50 && nextLine && nextLine.length > 20));
      
      if (isHeading && cleanLine === previousHeading) {
        continue;
      }
      
      if (isHeading && !line.startsWith('<') && !line.match(/^\d+\./)) {
        const headingText = cleanLine.replace(/[:]$/, '').trim();
        const finalHeading = headingText
          .replace(/^\*\*?\s*/, '')
          .replace(/\*\*/g, '')
          .replace(/^\*\s*/, '')
          .trim();
        
        if (!finalHeading || finalHeading === previousHeading) {
          continue;
        }
        
        previousHeading = cleanLine;
        
        headingProcessedLines.push(`<h4 class="text-lg font-bold text-gray-900 mt-6 mb-3 pb-2 border-b border-gray-200 first:mt-0">${finalHeading}</h4>`);
      } else {
        let cleanedContent = line;
        if (line.trim().startsWith('**')) {
          cleanedContent = line.replace(/^\s*\*\*\s*/, '');
        } else if (line.trim().startsWith('*')) {
          cleanedContent = line.replace(/^\s*\*\s*/, '');
        }
        cleanedContent = cleanedContent.replace(/\*\*/g, '');
        headingProcessedLines.push(cleanedContent);
      }
    }
    
    formatted = headingProcessedLines.join('\n');
    
    formatted = formatted.replace(/^##\s+(.+)$/gm, (match, content) => {
      const cleanContent = content.replace(/^\*\*?\s*/, '').replace(/\*\*/g, '').trim();
      return `<h3 class="text-2xl font-bold text-gray-900 block mt-8 mb-4 pb-3 border-b-2 border-gray-300 first:mt-0">${cleanContent}</h3>`;
    });
    formatted = formatted.replace(/^###\s+(.+)$/gm, (match, content) => {
      const cleanContent = content.replace(/^\*\*?\s*/, '').replace(/\*\*/g, '').trim();
      return `<h4 class="text-xl font-semibold text-gray-800 block mt-6 mb-3 pb-2 border-b border-gray-200 first:mt-0">${cleanContent}</h4>`;
    });
    formatted = formatted.replace(/^####\s+(.+)$/gm, (match, content) => {
      const cleanContent = content.replace(/^\*\*?\s*/, '').replace(/\*\*/g, '').trim();
      return `<h5 class="text-lg font-semibold text-gray-800 block mt-4 mb-2 first:mt-0">${cleanContent}</h5>`;
    });
    
    formatted = formatted.replace(/\*\*(.+?)\*\*/g, '<strong class="font-semibold text-gray-900">$1</strong>');
    formatted = formatted.replace(/(?<!\*)\*([^*\n]+?)\*(?!\*)/g, '<em class="italic text-gray-700">$1</em>');
    formatted = formatted.replace(/^\*\*\s+/gm, '');
    formatted = formatted.replace(/^\*\s+/gm, '');
    formatted = formatted.replace(/\s+\*\s+/g, ' ');
    
    const finalLines = formatted.split('\n');
    const result: string[] = [];
    let currentParagraph: string[] = [];
    let inList = false;
    let listType: 'ul' | 'ol' | null = null;
    let lastHeadingText = '';
    let orderedListCounter = 0;
    let listStartCounter = 0;
    
    for (let i = 0; i < finalLines.length; i++) {
      const line = finalLines[i].trim();
      const isHeading = line.startsWith('<h3') || line.startsWith('<h4') || line.startsWith('<h5');
      const isEmpty = !line;
      
      if (isHeading) {
        const headingMatch = line.match(/>([^<]+)</);
        if (headingMatch) {
          const headingText = headingMatch[1].trim();
          if (headingText.toLowerCase() === lastHeadingText.toLowerCase()) {
            continue;
          }
          lastHeadingText = headingText;
        }
      }
      
      const numberedListMatch = line.match(/^(\d+)\.\s+(.+)$/);
      const bulletMatch = line.match(/^[−\-•]\s+(.+)$/);
      
      // Detect list type
      const isOrderedListItem = numberedListMatch !== null;
      const isUnorderedListItem = bulletMatch !== null;
      const isListItem = isOrderedListItem || isUnorderedListItem;
      
      if (isHeading) {
        if (inList && currentParagraph.length > 0) {
          const listTag = listType === 'ol' ? 'ol' : 'ul';
          const startAttr = listType === 'ol' && listStartCounter > 0 ? ` start="${listStartCounter}"` : '';
          result.push(`<${listTag} class="my-4 space-y-2 ml-6 list-outside"${startAttr}>${currentParagraph.join('\n')}</${listTag}>`);
          currentParagraph = [];
          inList = false;
          listType = null;
          listStartCounter = 0;
        } else if (currentParagraph.length > 0) {
          result.push(`<p class="mb-4 leading-relaxed text-gray-800 text-base">${currentParagraph.join(' ')}</p>`);
          currentParagraph = [];
        }
        result.push(line);
      } else if (isEmpty) {
        if (currentParagraph.length > 0) {
          if (inList) {
            const listTag = listType === 'ol' ? 'ol' : 'ul';
            const startAttr = listType === 'ol' && listStartCounter > 0 ? ` start="${listStartCounter}"` : '';
            result.push(`<${listTag} class="my-4 space-y-2 ml-6 list-outside"${startAttr}>${currentParagraph.join('\n')}</${listTag}>`);
            listType = null;
            listStartCounter = 0;
          } else {
            result.push(`<p class="mb-4 leading-relaxed text-gray-800 text-base">${currentParagraph.join(' ')}</p>`);
          }
          currentParagraph = [];
          inList = false;
        }
        result.push('<div class="h-2"></div>');
      } else if (isListItem) {
        if (!inList && currentParagraph.length > 0) {
          result.push(`<p class="mb-4 leading-relaxed text-gray-800 text-base">${currentParagraph.join(' ')}</p>`);
          currentParagraph = [];
        }
        
        if (isOrderedListItem) {
          if (!inList) {
            listStartCounter = orderedListCounter + 1;
          }
          orderedListCounter++;
          const itemContent = numberedListMatch![2].trim();
          currentParagraph.push(`<li class="ml-6 mb-2 list-decimal text-gray-800"><span class="ml-2">${itemContent}</span></li>`);
          inList = true;
          listType = 'ol';
        } else if (isUnorderedListItem) {
          const itemContent = bulletMatch![1].trim();
          currentParagraph.push(`<li class="ml-6 mb-2 list-disc text-gray-800"><span class="ml-2">${itemContent}</span></li>`);
          inList = true;
          listType = 'ul';
        }
      } else {
        const numberedListMatch = line.match(/^(\d+)\.\s+(.+)$/);
        const bulletMatch = line.match(/^[−\-•]\s+(.+)$/);
        
        if (numberedListMatch) {
          if (inList && listType !== 'ol') {
            const listTag = listType === 'ul' ? 'ul' : 'ol';
            result.push(`<${listTag} class="my-4 space-y-2 ml-6 list-outside">${currentParagraph.join('\n')}</${listTag}>`);
            currentParagraph = [];
            inList = false;
            listType = null;
            listStartCounter = 0;
          }
          if (!inList) {
            listStartCounter = orderedListCounter + 1;
          }
          orderedListCounter++;
          const itemContent = numberedListMatch[2].trim();
          currentParagraph.push(`<li class="ml-6 mb-2 list-decimal text-gray-800"><span class="ml-2">${itemContent}</span></li>`);
          inList = true;
          listType = 'ol';
        } else if (bulletMatch) {
          if (inList && listType !== 'ul') {
            const listTag = listType === 'ol' ? 'ol' : 'ul';
            const startAttr = listType === 'ol' && listStartCounter > 0 ? ` start="${listStartCounter}"` : '';
            result.push(`<${listTag} class="my-4 space-y-2 ml-6 list-outside"${startAttr}>${currentParagraph.join('\n')}</${listTag}>`);
            currentParagraph = [];
            inList = false;
            listType = null;
            listStartCounter = 0;
          }
          const itemContent = bulletMatch[1].trim();
          currentParagraph.push(`<li class="ml-6 mb-2 list-disc text-gray-800"><span class="ml-2">${itemContent}</span></li>`);
          inList = true;
          listType = 'ul';
        } else {
          if (inList && currentParagraph.length > 0) {
            const listTag = listType === 'ol' ? 'ol' : 'ul';
            const startAttr = listType === 'ol' && listStartCounter > 0 ? ` start="${listStartCounter}"` : '';
            result.push(`<${listTag} class="my-4 space-y-2 ml-6 list-outside"${startAttr}>${currentParagraph.join('\n')}</${listTag}>`);
            currentParagraph = [];
            inList = false;
            listType = null;
            listStartCounter = 0;
          }
          currentParagraph.push(line);
        }
      }
    }
    
    if (currentParagraph.length > 0) {
      if (inList) {
        const listTag = listType === 'ol' ? 'ol' : 'ul';
        const startAttr = listType === 'ol' && listStartCounter > 0 ? ` start="${listStartCounter}"` : '';
        result.push(`<${listTag} class="my-4 space-y-2 ml-6 list-outside"${startAttr}>${currentParagraph.join('\n')}</${listTag}>`);
      } else {
        result.push(`<p class="mb-4 leading-relaxed text-gray-800 text-base">${currentParagraph.join(' ')}</p>`);
      }
    }
    
    // Return formatted content with proper wrapper
    return result.length > 0 ? `<div class="summary-content">${result.join('')}</div>` : `<div class="prose prose-lg max-w-none"><p class="mb-4 leading-relaxed text-gray-800 text-base">${formatted}</p></div>`;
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
        <div className="flex items-center gap-2">
          {summaryData.summary && (
            <VoicePlayer text={summaryData.summary} />
          )}
          <Button
            variant="outline"
            size="sm"
            onClick={handleDownload}
            disabled={!summaryData}
          >
            <Download className="w-4 h-4" />
            <span>Download</span>
          </Button>
        </div>
      </div>

      <div className="space-y-6">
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
            dangerouslySetInnerHTML={{ __html: formatSummaryText(summaryData.summary) }}
          />
        </div>

        {summaryData.key_points && summaryData.key_points.length > 0 && (() => {
          const summaryTextLower = (summaryData.summary || '').toLowerCase();
          const uniqueKeyPoints = summaryData.key_points.filter((point, idx) => {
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

