'use client';

import { useState, useRef, useEffect } from 'react';
import {
  Send,
  Loader2,
  FileText,
  Video,
  Sparkles,
  ChevronUp,
  AlertCircle,
  Copy,
  Check,
  ChevronDown,
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { useApp, ChatMessage } from '@/contexts/AppContext';
import { pdfAPI, youtubeAPI, codeAPI } from '@/services/api';
import { VoiceRecorder } from '@/components/voice/VoiceRecorder';
import { VoicePlayer } from '@/components/voice/VoicePlayer';
import { CodeReviewMessage } from '@/components/code/CodeReviewMessage';
import toast from 'react-hot-toast';
import { format } from 'date-fns';

export const ChatInterface = () => {
  const { messages, addMessage, setMessages, currentChatContext } = useApp();
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [hasMoreMessages, setHasMoreMessages] = useState(false);
  const [historyOffset, setHistoryOffset] = useState(0);
  const [openSourceIndex, setOpenSourceIndex] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const messagesTopRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const prevContextRef = useRef<{ videoId?: string; pdfId?: number; codeId?: string } | null>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    const currentVideoId = currentChatContext?.videoId;
    const currentPdfId = currentChatContext?.pdfId;
    const currentCodeId = currentChatContext?.codeId;
    const prevVideoId = prevContextRef.current?.videoId;
    const prevPdfId = prevContextRef.current?.pdfId;
    const prevCodeId = prevContextRef.current?.codeId;

    if (currentVideoId !== prevVideoId || currentPdfId !== prevPdfId || currentCodeId !== prevCodeId) {
      const audioElements = document.querySelectorAll('audio');
      audioElements.forEach((audio) => {
        audio.pause();
        audio.currentTime = 0;
      });

      setMessages([]);
      setHistoryOffset(0);
      setHasMoreMessages(false);
      prevContextRef.current = { videoId: currentVideoId, pdfId: currentPdfId, codeId: currentCodeId };
    }

    if (currentChatContext?.videoId || currentChatContext?.pdfId) {
      loadChatHistory();
    } else if (!currentChatContext?.codeId) {
      setMessages([]);
      setHistoryOffset(0);
      setHasMoreMessages(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentChatContext?.videoId, currentChatContext?.pdfId]);

  const loadChatHistory = async (offset: number = 0, append: boolean = false) => {
    if (!currentChatContext?.videoId && !currentChatContext?.pdfId) return;

    setLoadingHistory(true);
    try {
      const limit = 10;
      let response;
      if (currentChatContext.videoId) {
        response = await youtubeAPI.getQAHistory(undefined, currentChatContext.videoId, limit, offset);
      } else {
        response = await pdfAPI.getQAHistory(currentChatContext.pdfId, limit, offset);
      }

      const history = response.data.history || [];
      const totalCount = response.data.total_count || 0;

      if (history.length > 0 && totalCount > 0) {
        const chatMessages: ChatMessage[] = [];

        for (const item of history) {
          chatMessages.push({
            id: `user-${item.id}`,
            role: 'user' as const,
            content: item.question,
            timestamp: new Date(item.created_at),
          });
          chatMessages.push({
            id: `assistant-${item.id}`,
            role: 'assistant' as const,
            content: item.answer,
            timestamp: new Date(item.created_at),
            sources: item.sources || [],
          });
        }

        const reversedMessages: ChatMessage[] = [];
        for (let i = chatMessages.length - 2; i >= 0; i -= 2) {
          reversedMessages.push(chatMessages[i]);
          reversedMessages.push(chatMessages[i + 1]);
        }

        if (append) {
          setMessages((prev) => [...reversedMessages, ...prev]);
        } else {
          setMessages(reversedMessages);
        }

        const currentLoaded = offset + history.length;
        setHasMoreMessages(currentLoaded < totalCount);
        setHistoryOffset(currentLoaded);
      } else {
        if (!append) {
          setMessages([]);
        }
        setHasMoreMessages(false);
        setHistoryOffset(0);
      }
    } catch (error: any) {
      console.error('Failed to load chat history:', error);
      if (error.response?.status === 404 || !append) {
        setMessages([]);
      }
      setHasMoreMessages(false);
      setHistoryOffset(0);
    } finally {
      setLoadingHistory(false);
    }
  };

  const loadMoreMessages = () => {
    if (hasMoreMessages && !loadingHistory) {
      loadChatHistory(historyOffset, true);
    }
  };

  const handleCopy = (id: string, content: string) => {
    navigator.clipboard.writeText(content);
    setCopiedId(id);
    toast.success('Copied to clipboard');
    setTimeout(() => setCopiedId(null), 1800);
  };

  const handleSend = async (messageText?: string) => {
    const textToSubmit = (messageText || input).trim();
    if (!textToSubmit || isLoading) return;

    if (!currentChatContext) {
      toast.error('Please select a video, PDF, or code snippet to ask questions about');
      return;
    }

    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: textToSubmit,
      timestamp: new Date(),
    };

    addMessage(userMessage);
    if (!messageText) setInput('');
    setIsLoading(true);

    try {
      const formattedHistory = messages
        .map((m) => ({
          role: m.role,
          content: m.content,
        }))
        .slice(-10);

      let response;
      if (currentChatContext?.pdfId) {
        response = await pdfAPI.ask(
          textToSubmit,
          undefined,
          currentChatContext.pdfId,
          undefined,
          formattedHistory
        );
      } else if (currentChatContext?.videoId) {
        response = await youtubeAPI.qa(
          textToSubmit,
          currentChatContext.videoId,
          true,
          true,
          formattedHistory
        );
      } else if (currentChatContext?.codeId) {
        const allMessages = [
          ...messages.map((m) => ({ role: m.role, content: m.content })),
          { role: 'user', content: textToSubmit },
        ];
        response = await codeAPI.review(undefined, 'auto', allMessages);
      } else {
        throw new Error('No context available');
      }

      const responseText = response.data.answer || response.data.response;
      let finalMessage = 'No response generated';

      if (response.data?.data_not_found) {
        finalMessage =
          responseText ||
          'No relevant data found. Please try rephrasing your question or check if the source has been processed.';
      } else if (responseText && responseText.trim() !== '') {
        finalMessage = responseText;
      } else {
        finalMessage = 'No response generated. Please try again.';
      }

      const assistantMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: finalMessage,
        timestamp: new Date(),
        sources: response.data.sources || [],
      };

      addMessage(assistantMessage);

      if (currentChatContext?.videoId || currentChatContext?.pdfId) {
        setTimeout(() => {
          loadChatHistory(0, false);
        }, 500);
      }
    } catch (error: any) {
      console.error('QA Error:', error);

      let errorMessage = 'Failed to get response';
      if (error.response?.status === 404) {
        errorMessage = 'Context not found. Please try again.';
      } else if (error.response?.status === 400) {
        errorMessage = error.response?.data?.detail || 'Invalid request. Please check your question.';
      } else if (error.response?.status === 500) {
        errorMessage = 'Server error. Please try again in a moment.';
      } else if (error.response?.data?.detail) {
        errorMessage = error.response.data.detail;
      } else if (error.message) {
        errorMessage = error.message;
      }

      const errorChatMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `Sorry, I encountered an error: ${errorMessage}. Please try rephrasing your question or try again later.`,
        timestamp: new Date(),
      };
      addMessage(errorChatMessage);
    } finally {
      setIsLoading(false);
      if (inputRef.current) {
        inputRef.current.focus();
      }
    }
  };

  const suggestions = currentChatContext?.pdfId
    ? [
        'What are the main findings in this document?',
        'Summarize the key takeaways of this PDF.',
        'Explain the core terminology used here.',
      ]
    : currentChatContext?.codeId
    ? [
        'Can you explain the time and space complexity?',
        'Suggest edge cases or unit tests for this code.',
        'How can I make this snippet more maintainable?',
      ]
    : [
        'What are the main topics discussed in this video?',
        'Summarize the key points of this video.',
        'Provide a conclusion based on this transcript.',
      ];

  return (
    <div className="flex flex-col h-full bg-white rounded-2xl shadow-sm border border-slate-200/80 overflow-hidden relative">
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-4 lg:p-6 space-y-5 relative min-h-0 custom-scrollbar bg-slate-50/30">
        {/* Load More Button */}
        {hasMoreMessages && (
          <div className="sticky top-0 z-10 flex justify-center mb-3">
            <Button
              onClick={loadMoreMessages}
              disabled={loadingHistory}
              variant="outline"
              size="sm"
              className="bg-white/95 backdrop-blur-sm shadow-sm rounded-full px-4 text-xs font-semibold"
            >
              {loadingHistory ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin mr-1 text-indigo-600" />
              ) : (
                <ChevronUp className="w-3.5 h-3.5 mr-1 text-slate-500" />
              )}
              Load Older Messages
            </Button>
          </div>
        )}

        <div ref={messagesTopRef} />

        {loadingHistory && messages.length === 0 && (
          <div className="flex flex-col items-center justify-center py-16">
            <Loader2 className="w-8 h-8 animate-spin text-indigo-600" />
            <p className="text-xs text-slate-500 mt-2.5 font-medium">Retrieving chat history...</p>
          </div>
        )}

        {messages.length === 0 && !loadingHistory ? (
          <div className="flex flex-col items-center justify-center h-full text-center max-w-lg mx-auto px-4 py-8">
            <div className="w-14 h-14 bg-gradient-to-br from-indigo-600 to-violet-600 rounded-2xl flex items-center justify-center mb-5 shadow-lg shadow-indigo-200">
              <Sparkles className="w-7 h-7 text-white" />
            </div>

            <h3 className="text-xl font-bold text-slate-900 mb-2">Start Your RAG Conversation</h3>
            <p className="text-slate-500 text-sm mb-7 leading-relaxed">
              Ask questions about your active resource. Our local pipeline retrieves semantic context and cites exact source snippets.
            </p>

            {currentChatContext ? (
              <div className="w-full space-y-2.5">
                <p className="text-[11px] font-bold text-slate-400 uppercase tracking-wider text-left">
                  Suggested Prompts
                </p>
                <div className="grid grid-cols-1 gap-2">
                  {suggestions.map((prompt, idx) => (
                    <button
                      key={idx}
                      onClick={() => handleSend(prompt)}
                      className="text-left px-4 py-3 bg-white hover:bg-indigo-50/60 border border-slate-200 hover:border-indigo-300 rounded-xl text-xs text-slate-700 hover:text-indigo-700 transition-all font-medium shadow-sm flex items-center justify-between group"
                    >
                      <span>&quot;{prompt}&quot;</span>
                      <CornerIcon />
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="flex items-center gap-3 p-4 bg-amber-50 rounded-2xl border border-amber-200 text-amber-800 max-w-md">
                <AlertCircle className="w-5 h-5 flex-shrink-0 text-amber-600" />
                <p className="text-xs text-left font-medium">
                  No active document, video, or code context. Select a resource from your library to enable chat.
                </p>
              </div>
            )}
          </div>
        ) : (
          <div className="space-y-5">
            {messages.map((message) => {
              const isUser = message.role === 'user';
              return (
                <div
                  key={message.id}
                  className={`flex w-full ${isUser ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`max-w-[85%] sm:max-w-[78%] rounded-2xl px-4 py-3.5 flex flex-col relative ${
                      isUser
                        ? 'bg-gradient-to-br from-indigo-600 to-violet-600 text-white shadow-md shadow-indigo-200/60 rounded-tr-sm'
                        : 'bg-white text-slate-800 border border-slate-200/90 shadow-sm rounded-tl-sm'
                    }`}
                  >
                    {currentChatContext?.codeId && !isUser && message.content.includes('## ') ? (
                      <CodeReviewMessage content={message.content} />
                    ) : (
                      <p className="text-sm leading-relaxed whitespace-pre-wrap">{message.content}</p>
                    )}

                    {/* Sources Section */}
                    {message.sources && message.sources.length > 0 && (
                      <div
                        className={`mt-3 pt-3 border-t ${
                          isUser ? 'border-indigo-400/30' : 'border-slate-100'
                        }`}
                      >
                        <p
                          className={`text-[10px] font-bold uppercase tracking-wider mb-2 ${
                            isUser ? 'text-indigo-100' : 'text-slate-400'
                          }`}
                        >
                          Verified Sources ({message.sources.length})
                        </p>

                        <div className="grid grid-cols-1 gap-1.5">
                          {message.sources.map((source, idx) => {
                            const sourceId = `${message.id}-source-${idx}`;
                            const isOpen = openSourceIndex === sourceId;
                            const isPdf = source.type === 'pdf';
                            const sourceRef =
                              source.reference || (source as any).timestamp || `Chunk ${idx + 1}`;

                            return (
                              <div
                                key={idx}
                                className={`rounded-xl border overflow-hidden transition-all duration-200 ${
                                  isOpen
                                    ? 'bg-slate-50 border-indigo-200'
                                    : 'bg-slate-50/60 border-slate-200/70 hover:bg-slate-50'
                                }`}
                              >
                                <button
                                  onClick={() => setOpenSourceIndex(isOpen ? null : sourceId)}
                                  className="w-full flex items-center justify-between px-3 py-2 text-left gap-2"
                                >
                                  <div className="flex items-center gap-2 text-xs text-slate-700 font-semibold truncate">
                                    {isPdf ? (
                                      <FileText className="w-3.5 h-3.5 text-teal-600 flex-shrink-0" />
                                    ) : (
                                      <Video className="w-3.5 h-3.5 text-rose-500 flex-shrink-0" />
                                    )}
                                    <span className="truncate">{sourceRef}</span>
                                  </div>
                                  <span className="inline-flex items-center gap-1 text-[10px] font-bold text-indigo-600 bg-indigo-50 px-2 py-0.5 rounded-full border border-indigo-100 flex-shrink-0">
                                    {isOpen ? 'Hide' : 'Snippet'}
                                    <ChevronDown
                                      className={`w-3 h-3 transition-transform ${
                                        isOpen ? 'rotate-180' : ''
                                      }`}
                                    />
                                  </span>
                                </button>

                                {isOpen && source.text && (
                                  <div className="px-3 pb-3 pt-2 border-t border-slate-200/70 bg-white">
                                    <p className="text-xs text-slate-600 italic leading-relaxed">
                                      &quot;{source.text}&quot;
                                    </p>
                                  </div>
                                )}
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    )}

                    <div className="flex items-center justify-between mt-2.5 gap-4">
                      <span
                        className={`text-[10px] font-medium ${
                          isUser ? 'text-indigo-200' : 'text-slate-400'
                        }`}
                      >
                        {format(message.timestamp, 'hh:mm a')}
                      </span>
                      {!isUser && (
                        <div className="flex items-center gap-1.5">
                          <button
                            onClick={() => handleCopy(message.id, message.content)}
                            className="p-1.5 rounded-lg text-slate-400 hover:text-indigo-600 hover:bg-indigo-50 transition-colors"
                            title="Copy answer"
                          >
                            {copiedId === message.id ? (
                              <Check className="w-3.5 h-3.5 text-emerald-600" />
                            ) : (
                              <Copy className="w-3.5 h-3.5" />
                            )}
                          </button>
                          <div className="scale-90 origin-right">
                            <VoicePlayer text={message.content} />
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {isLoading && (
          <div className="flex justify-start">
            <div className="bg-white rounded-2xl rounded-tl-sm px-4 py-3 border border-slate-200 shadow-sm flex items-center gap-2.5">
              <Loader2 className="w-4 h-4 animate-spin text-indigo-600" />
              <span className="text-xs font-semibold text-slate-500">
                Retrieving context &amp; generating answer...
              </span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="border-t border-slate-200/80 p-3.5 sm:p-4 bg-white flex-shrink-0 flex flex-col gap-2">
        {!currentChatContext && (
          <div className="p-3 bg-amber-50 border border-amber-200/70 rounded-xl flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-amber-600 flex-shrink-0" />
            <p className="text-xs text-amber-800 font-medium">
              Please select a video, PDF, or code snippet to start asking questions.
            </p>
          </div>
        )}

        <div className="flex items-end gap-2">
          <div className="flex-1 relative bg-slate-50 border border-slate-200 rounded-xl hover:border-indigo-200 focus-within:bg-white focus-within:border-indigo-500 focus-within:ring-2 focus-within:ring-indigo-500/15 transition-all">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSend();
                }
              }}
              placeholder={
                currentChatContext
                  ? 'Ask a question... (Enter to send, Shift+Enter for new line)'
                  : 'Select a resource first...'
              }
              disabled={!currentChatContext || isLoading}
              className="w-full px-4 py-3 resize-none text-sm text-slate-800 placeholder:text-slate-400 bg-transparent disabled:cursor-not-allowed outline-none border-none focus:ring-0"
              rows={1}
              style={{ minHeight: '46px', maxHeight: '130px' }}
            />
          </div>

          <div className="flex items-center gap-1.5 flex-shrink-0">
            <VoiceRecorder
              onTranscribe={(text) => setInput(text)}
              disabled={!currentChatContext || isLoading}
            />

            <Button
              onClick={() => handleSend()}
              disabled={!input.trim() || isLoading || !currentChatContext}
              variant="primary"
              className="px-4 h-[46px] rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-700 hover:to-violet-700 text-white shadow-sm"
              title={!currentChatContext ? 'Select a context first' : 'Send message'}
            >
              {isLoading ? (
                <Loader2 className="w-4 h-4 animate-spin text-white" />
              ) : (
                <Send className="w-4 h-4 text-white" />
              )}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
};

const CornerIcon = () => (
  <svg
    className="w-3.5 h-3.5 text-slate-300 group-hover:text-indigo-500 transition-colors duration-200 flex-shrink-0"
    fill="none"
    viewBox="0 0 24 24"
    strokeWidth="2.5"
    stroke="currentColor"
  >
    <path strokeLinecap="round" strokeLinejoin="round" d="M13.5 4.5 21 12m0 0-7.5 7.5M21 12H3" />
  </svg>
);
