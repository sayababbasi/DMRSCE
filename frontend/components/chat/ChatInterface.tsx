'use client';

import { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Send, Loader2, FileText, Youtube, Sparkles, ChevronUp } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { useApp, ChatMessage } from '@/contexts/AppContext';
import { chatAPI, pdfAPI, youtubeAPI } from '@/services/api';
import { VoiceRecorder } from '@/components/voice/VoiceRecorder';
import { VoicePlayer } from '@/components/voice/VoicePlayer';
import toast from 'react-hot-toast';
import { format } from 'date-fns';

export const ChatInterface = () => {
  const { messages, addMessage, setMessages, currentChatContext, user } = useApp();
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [lastResponse, setLastResponse] = useState<string>('');
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [hasMoreMessages, setHasMoreMessages] = useState(false);
  const [historyOffset, setHistoryOffset] = useState(0);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const messagesTopRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const scrollToTop = () => {
    messagesTopRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Track previous context to detect changes
  const prevContextRef = useRef<{ videoId?: string; pdfId?: number } | null>(null);

  // Load chat history when context changes - video shows video context, PDF shows PDF context
  useEffect(() => {
    // Clear messages immediately when context changes
    const currentVideoId = currentChatContext?.videoId;
    const currentPdfId = currentChatContext?.pdfId;
    const prevVideoId = prevContextRef.current?.videoId;
    const prevPdfId = prevContextRef.current?.pdfId;

    // If context changed (different video/PDF), clear messages first
    if (currentVideoId !== prevVideoId || currentPdfId !== prevPdfId) {
      setMessages([]);
      setHistoryOffset(0);
      setHasMoreMessages(false);
      prevContextRef.current = { videoId: currentVideoId, pdfId: currentPdfId };
    }

    if (user?.id) {
      if (currentChatContext?.videoId) {
        // Load YouTube video chat history for THIS specific video
        loadChatHistory();
      } else if (currentChatContext?.pdfId) {
        // For PDF, clear messages as PDF history API doesn't exist yet
        setMessages([]);
        setHistoryOffset(0);
        setHasMoreMessages(false);
      } else {
        // Clear messages if no context
        setMessages([]);
        setHistoryOffset(0);
        setHasMoreMessages(false);
      }
    }
  }, [currentChatContext?.videoId, currentChatContext?.pdfId, user?.id]);

  const loadChatHistory = async (offset: number = 0, append: boolean = false) => {
    if (!currentChatContext?.videoId || !user?.id) return;

    setLoadingHistory(true);
    try {
      // Load last 10 messages by default (limit=10, offset=0 for latest)
      const limit = 10;
      const response = await youtubeAPI.getQAHistory(user.id, currentChatContext.videoId, limit, offset);
      const history = response.data.history || [];
      const totalCount = response.data.total_count || 0;
      
      // Only load messages if history exists
      if (history.length > 0 && totalCount > 0) {
        // Convert history to ChatMessage format
        const chatMessages: ChatMessage[] = history.flatMap((item: any) => [
          {
            id: `user-${item.id}`,
            role: 'user' as const,
            content: item.question,
            timestamp: new Date(item.created_at),
          },
          {
            id: `assistant-${item.id}`,
            role: 'assistant' as const,
            content: item.answer,
            timestamp: new Date(item.created_at),
            sources: item.sources || [],
          },
        ]);

        // Reverse messages so newest appears at bottom (API returns DESC order)
        const reversedMessages = [...chatMessages].reverse();

        if (append) {
          // Prepend older messages for pagination
          setMessages(prev => [...reversedMessages, ...prev]);
        } else {
          // Replace with latest 10 messages (newest at bottom)
          setMessages(reversedMessages);
        }

        // Check if there are more messages (pagination)
        const currentLoaded = offset + history.length;
        setHasMoreMessages(currentLoaded < totalCount);
        setHistoryOffset(currentLoaded);
      } else {
        // No history exists - clear messages
        if (!append) {
          setMessages([]);
        }
        setHasMoreMessages(false);
        setHistoryOffset(0);
      }
    } catch (error: any) {
      console.error('Failed to load chat history:', error);
      // If 404 or no history, clear messages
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

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: input,
      timestamp: new Date(),
    };

    addMessage(userMessage);
    setInput('');
    setIsLoading(true);

    try {
      let response;
      
      if (currentChatContext?.pdfId) {
        response = await pdfAPI.qa(input, currentChatContext.pdfId, true);
      } else if (currentChatContext?.videoId) {
        response = await youtubeAPI.qa(input, currentChatContext.videoId, true);
      } else {
        response = await chatAPI.send(input, currentChatContext || undefined);
      }

      const responseText = response.data.answer || response.data.response || 'No response generated';
      const assistantMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: responseText,
        timestamp: new Date(),
        sources: response.data.sources || [],
      };

      addMessage(assistantMessage);
      setLastResponse(responseText);
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to get response');
      const errorMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date(),
      };
      addMessage(errorMessage);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
      <div className="flex flex-col h-full bg-white rounded-2xl shadow-xl border border-gray-200 overflow-hidden">
      {/* Messages Area - Scrollable inside chat box only */}
      <div className="flex-1 overflow-y-auto p-6 space-y-4 relative min-h-0">
        {/* Load More Button */}
        {hasMoreMessages && (
          <div className="sticky top-0 z-10 flex justify-center mb-4">
            <Button
              onClick={loadMoreMessages}
              disabled={loadingHistory}
              variant="outline"
              size="sm"
              className="bg-white shadow-md"
            >
              {loadingHistory ? (
                <Loader2 className="w-4 h-4 animate-spin mr-2" />
              ) : (
                <ChevronUp className="w-4 h-4 mr-2" />
              )}
              Load Older Messages
            </Button>
          </div>
        )}
        <div ref={messagesTopRef} />
        {loadingHistory && messages.length === 0 && (
          <div className="flex justify-center py-8">
            <Loader2 className="w-6 h-6 animate-spin text-primary-600" />
          </div>
        )}
        {messages.length === 0 && !loadingHistory ? (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <div className="w-20 h-20 bg-gradient-to-br from-primary-500 to-secondary-500 rounded-2xl flex items-center justify-center mb-4">
              <Sparkles className="w-10 h-10 text-white" />
            </div>
            <h3 className="text-xl font-semibold text-gray-900 mb-2">Start a Conversation</h3>
            <p className="text-gray-600 max-w-md">
              Ask questions about your uploaded PDFs or processed YouTube videos. 
              I'll provide context-aware answers based on your documents.
            </p>
            {currentChatContext && (
              <div className="mt-4 p-3 bg-primary-50 rounded-lg">
                <p className="text-sm text-primary-700">
                  {currentChatContext.pdfId ? (
                    <>📄 Context: PDF Document</>
                  ) : (
                    <>🎥 Context: YouTube Video</>
                  )}
                </p>
              </div>
            )}
          </div>
        ) : (
          <AnimatePresence>
            {messages.map((message) => (
              <motion.div
                key={message.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[80%] rounded-2xl px-4 py-3 ${
                    message.role === 'user'
                      ? 'bg-primary-600 text-white'
                      : 'bg-gray-100 text-gray-900'
                  }`}
                >
                  <p className="whitespace-pre-wrap">{message.content}</p>
                  {message.sources && message.sources.length > 0 && (
                    <div className="mt-2 pt-2 border-t border-gray-300">
                      <p className="text-xs font-semibold mb-1">Sources:</p>
                      {message.sources.map((source, idx) => (
                        <div key={idx} className="text-xs opacity-80">
                          {source.type === 'pdf' ? (
                            <FileText className="inline w-3 h-3 mr-1" />
                          ) : (
                            <Youtube className="inline w-3 h-3 mr-1" />
                          )}
                          {source.reference}
                        </div>
                      ))}
                    </div>
                  )}
                  <p className="text-xs opacity-70 mt-1">
                    {format(message.timestamp, 'HH:mm')}
                  </p>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>
        )}
        {isLoading && (
          <div className="flex justify-start">
            <div className="bg-gray-100 rounded-2xl px-4 py-3">
              <Loader2 className="w-5 h-5 animate-spin text-primary-600" />
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="border-t border-gray-200 p-4 bg-gray-50">
        <div className="flex items-end gap-2 mb-2">
          <div className="flex-1 relative">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Type your message..."
              className="w-full px-4 py-3 pr-12 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 resize-none text-gray-900 placeholder:text-gray-400 bg-white"
              rows={1}
              style={{ minHeight: '48px', maxHeight: '120px' }}
            />
          </div>
          <VoiceRecorder onTranscribe={(text) => setInput(text)} />
          <Button
            onClick={handleSend}
            disabled={!input.trim() || isLoading}
            variant="primary"
            className="px-6"
          >
            <Send className="w-5 h-5" />
          </Button>
        </div>
        {lastResponse && (
          <div className="flex justify-end">
            <VoicePlayer text={lastResponse} />
          </div>
        )}
      </div>
    </div>
  );
};

