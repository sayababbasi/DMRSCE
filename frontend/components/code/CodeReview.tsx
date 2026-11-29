import React, { useState } from 'react';
import { useApp } from '@/contexts/AppContext';
import { Button } from '@/components/ui/Button';
import { codeAPI } from '@/services/api';
import toast from 'react-hot-toast';
import { Loader2, Code2, Trash2, Send, Sparkles, TerminalSquare } from 'lucide-react';
import Editor from '@monaco-editor/react';
import { motion } from 'framer-motion';

const MotionDiv = motion.div as any;

const LANGUAGES = [
  'Auto-Detect',
  'Python',
  'JavaScript',
  'TypeScript',
  'C++',
  'Java',
  'C#',
  'PHP',
  'Go',
  'Rust',
  'Ruby',
  'SQL',
  'HTML/CSS',
  'Other'
];

const MONACO_LANGUAGES: Record<string, string> = {
  'Auto-Detect': 'plaintext',
  'Python': 'python',
  'JavaScript': 'javascript',
  'TypeScript': 'typescript',
  'C++': 'cpp',
  'Java': 'java',
  'C#': 'csharp',
  'PHP': 'php',
  'Go': 'go',
  'Rust': 'rust',
  'Ruby': 'ruby',
  'SQL': 'sql',
  'HTML/CSS': 'html',
  'Other': 'plaintext'
};

export const CodeReview = () => {
  const [code, setCode] = useState('');
  const [language, setLanguage] = useState('Auto-Detect');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  
  const { setChatContext, addMessage, setMessages } = useApp();

  const handleReviewCode = async () => {
    if (!code.trim()) {
      toast.error('Please paste some code before reviewing.');
      return;
    }

    if (code.length > 50000) {
      toast.error('Your code is very long. Results may be truncated. Consider splitting into smaller sections.');
    }

    setIsAnalyzing(true);
    const codeId = Date.now().toString(); // Generate a unique ID for this session
    
    setChatContext({ codeId });
    setMessages([]); // Clear chat for new session

    const userMsg = {
      id: Date.now().toString(),
      role: 'user' as const,
      content: `Please review this code (${language}):\n\n\`\`\`\n${code}\n\`\`\``,
      timestamp: new Date()
    };
    addMessage(userMsg);

    try {
      // First message to backend includes the code
      const response = await codeAPI.review(code, language === 'Auto-Detect' ? 'auto' : language, []);
      
      const assistantMsg = {
        id: (Date.now() + 1).toString(),
        role: 'assistant' as const,
        content: response.data.answer || 'No response generated.',
        timestamp: new Date()
      };
      
      addMessage(assistantMsg);
    } catch (error: any) {
      console.error('Code review failed:', error);
      toast.error(error.response?.data?.detail || 'Failed to review code. Please try again.');
      
      const errorMsg = {
        id: (Date.now() + 1).toString(),
        role: 'assistant' as const,
        content: 'I encountered an error while reviewing your code. Please try again.',
        timestamp: new Date()
      };
      addMessage(errorMsg);
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleClear = () => {
    setCode('');
    setLanguage('Auto-Detect');
    setMessages([]);
    setChatContext(null);
  };

  return (
    <MotionDiv 
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="flex flex-col h-full bg-white"
    >
      {/* Header Area */}
      <div className="bg-white border-b border-gray-200 px-4 py-3 flex items-center justify-between">
        <div className="flex items-center gap-4">
          <div className="flex items-center space-x-2 px-3 py-1.5">
            <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Input Code</span>
          </div>
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="bg-white border border-gray-300 rounded-lg px-3 py-1.5 text-sm text-slate-700 font-medium focus:outline-none focus:ring-2 focus:ring-indigo-500/50 cursor-pointer shadow-sm hover:bg-slate-50"
          >
            {LANGUAGES.map(lang => (
              <option key={lang} value={lang}>{lang}</option>
            ))}
          </select>
        </div>
        
        <div className="flex items-center gap-2">
          <button 
            onClick={() => {
              navigator.clipboard.writeText(code);
              toast.success('Code copied to clipboard');
            }}
            className="p-1.5 text-slate-400 hover:text-indigo-600 hover:bg-indigo-50 rounded-lg transition-colors border border-transparent hover:border-indigo-100"
            title="Copy Code"
          >
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
          </button>
          <button 
            onClick={handleClear}
            className="p-1.5 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors border border-transparent hover:border-red-100"
            title="Clear Code"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Editor Area */}
      <div className="flex-1 relative bg-white">
        <Editor
          height="100%"
          language={MONACO_LANGUAGES[language] || 'plaintext'}
          theme="vs-light"
          value={code}
          onChange={(value) => setCode(value || '')}
          options={{
            minimap: { enabled: false },
            fontSize: 14,
            fontFamily: "'JetBrains Mono', 'Fira Code', 'Courier New', monospace",
            padding: { top: 16, bottom: 16 },
            scrollBeyondLastLine: false,
            smoothScrolling: true,
            cursorBlinking: "smooth",
            cursorSmoothCaretAnimation: "on",
            formatOnPaste: true,
            suggestOnTriggerCharacters: true,
            lineHeight: 1.6,
          }}
          loading={
            <div className="flex items-center justify-center h-full text-slate-500 gap-2">
              <Loader2 className="w-5 h-5 animate-spin" />
              <span className="text-sm font-medium">Initializing Workspace...</span>
            </div>
          }
        />
        
        {/* Empty State Overlay */}
        {!code && (
          <div className="absolute inset-0 pointer-events-none flex items-center justify-center">
            <div className="text-center space-y-3 opacity-40">
              <Code2 className="w-12 h-12 mx-auto text-slate-400" />
              <p className="text-sm font-medium text-slate-500 tracking-wide">
                Paste your code here to begin analysis
              </p>
            </div>
          </div>
        )}
      </div>

      {/* Footer / Actions Area */}
      <div className="bg-white border-t border-gray-200 p-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Button
            onClick={handleClear}
            variant="outline"
            disabled={isAnalyzing || !code}
            className="text-slate-600 hover:text-slate-900 border-gray-300 hover:bg-slate-50 bg-white"
          >
            Clear
          </Button>
          <Button
            onClick={handleReviewCode}
            disabled={isAnalyzing || !code.trim()}
            className="bg-indigo-600 hover:bg-indigo-700 text-white shadow-sm px-6 transition-all"
          >
            {isAnalyzing ? (
              <div className="flex items-center gap-2">
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Reviewing...</span>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4" />
                <span className="font-semibold tracking-wide">Review code</span>
              </div>
            )}
          </Button>
        </div>
      </div>
    </MotionDiv>
  );
};
