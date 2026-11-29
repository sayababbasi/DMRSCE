import React from 'react';
import { Search, Bug, CheckCircle2, Lightbulb, BarChart3, Copy, Check } from 'lucide-react';
import { useState } from 'react';
import Editor from '@monaco-editor/react';

interface CodeReviewMessageProps {
  content: string;
}

const parseSections = (text: string) => {
  // Split by '## ' which indicates a new section
  const parts = text.split('## ');
  
  const sections = parts.filter(p => p.trim() !== '').map(part => {
    // Extract title and body
    const lines = part.split('\n');
    let titleLine = lines[0].trim();
    const bodyLines = lines.slice(1);
    
    // Remove emojis from title for cleaner mapping if needed, but we keep them for now
    // Title is usually "🔍 Code Overview", "❌ Errors & Bugs Found", etc.
    let type = 'unknown';
    let icon = <Search className="w-4 h-4" />;
    let colorClass = "text-slate-600 bg-slate-50 border-slate-200";
    let iconColor = "text-slate-500";
    let badgeText = "";
    
    if (titleLine.includes('Overview') || titleLine.includes('🔍')) {
      type = 'overview';
      icon = <Search className="w-4 h-4" />;
      colorClass = "border-blue-100 bg-white";
      iconColor = "text-blue-500 bg-blue-50";
      titleLine = "Code overview";
    } else if (titleLine.includes('Errors') || titleLine.includes('❌')) {
      type = 'errors';
      icon = <Bug className="w-4 h-4" />;
      colorClass = "border-red-100 bg-white";
      iconColor = "text-red-500 bg-red-50";
      titleLine = "Errors & bugs";
      // Try to parse count
      const lowerBody = bodyLines.join('\n').toLowerCase();
      if (lowerBody.includes('none.') || lowerBody.includes('no critical errors')) {
        badgeText = "0 found";
      } else {
        const matches = bodyLines.join('\n').match(/- /g);
        badgeText = matches ? `${matches.length} found` : "Issues found";
      }
    } else if (titleLine.includes('Fixed') || titleLine.includes('✅')) {
      type = 'fixed';
      icon = <CheckCircle2 className="w-4 h-4" />;
      colorClass = "border-green-100 bg-white";
      iconColor = "text-green-600 bg-green-50";
      titleLine = "Fixed code";
    } else if (titleLine.includes('Suggestions') || titleLine.includes('💡')) {
      type = 'suggestions';
      icon = <Lightbulb className="w-4 h-4" />;
      colorClass = "border-amber-100 bg-white";
      iconColor = "text-amber-600 bg-amber-50";
      titleLine = "Suggestions";
    } else if (titleLine.includes('Score') || titleLine.includes('📊')) {
      type = 'score';
      icon = <BarChart3 className="w-4 h-4" />;
      colorClass = "border-indigo-100 bg-white";
      iconColor = "text-indigo-600 bg-indigo-50";
      titleLine = "Code quality score";
    } else {
      // Fallback
      titleLine = titleLine.replace(/[^\w\s&]/gi, ''); // strip emojis
    }

    return {
      type,
      title: titleLine,
      body: bodyLines.join('\n').trim(),
      colorClass,
      iconColor,
      icon,
      badgeText
    };
  });
  
  return sections;
};

// Component to safely render basic markdown lists and bold text
const FormattedText = ({ text }: { text: string }) => {
  if (!text) return null;
  
  // Extract code blocks if any exist in normal text (outside of Fixed Code section)
  const parts = text.split(/(```[\s\S]*?```)/g);
  
  return (
    <div className="text-[13px] leading-relaxed text-slate-600 space-y-3">
      {parts.map((part, i) => {
        if (part.startsWith('```')) {
          const lines = part.split('\n');
          const content = lines.slice(1, -1).join('\n');
          return (
            <div key={i} className="bg-slate-900 text-slate-200 rounded-lg p-3 font-mono text-xs overflow-x-auto">
              {content}
            </div>
          );
        }
        
        // Handle bold text and lists
        const lines = part.split('\n');
        return (
          <div key={i} className="space-y-1.5">
            {lines.map((line, j) => {
              if (line.trim() === '') return <br key={j} />;
              
              // Simple bold parsing
              const boldParts = line.split(/(\*\*.*?\*\*)/g);
              const lineContent = boldParts.map((bp, k) => {
                if (bp.startsWith('**') && bp.endsWith('**')) {
                  return <strong key={k} className="font-semibold text-slate-800">{bp.slice(2, -2)}</strong>;
                }
                return bp;
              });

              if (line.trim().startsWith('- ')) {
                return (
                  <div key={j} className="flex gap-2 items-start">
                    <span className="text-indigo-400 mt-1.5 text-xs">•</span>
                    <span>{lineContent.map((c, idx) => typeof c === 'string' ? c.replace('- ', '') : c)}</span>
                  </div>
                );
              }
              
              return <p key={j}>{lineContent}</p>;
            })}
          </div>
        );
      })}
    </div>
  );
};

const CodeBlock = ({ content }: { content: string }) => {
  const [copied, setCopied] = useState(false);
  
  // Extract language and code
  let lang = 'python';
  let code = content;
  
  if (content.startsWith('```')) {
    const lines = content.split('\n');
    lang = lines[0].replace('```', '').trim() || 'python';
    code = lines.slice(1, -1).join('\n');
  }

  const handleCopy = () => {
    navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="relative group rounded-xl overflow-hidden border border-slate-200 mt-2">
      <div className="flex items-center justify-between px-4 py-2 bg-slate-50 border-b border-slate-200">
        <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">{lang}</span>
        <button 
          onClick={handleCopy}
          className="p-1.5 text-slate-400 hover:text-indigo-600 hover:bg-indigo-50 rounded-md transition-colors flex items-center gap-1.5"
        >
          {copied ? <Check className="w-3.5 h-3.5 text-green-600" /> : <Copy className="w-3.5 h-3.5" />}
          <span className="text-xs font-medium">{copied ? 'Copied' : 'Copy'}</span>
        </button>
      </div>
      <div className="h-[200px] w-full">
        <Editor
          height="100%"
          language={lang}
          theme="vs-light"
          value={code}
          options={{
            readOnly: true,
            minimap: { enabled: false },
            fontSize: 13,
            fontFamily: "'JetBrains Mono', 'Fira Code', 'Courier New', monospace",
            padding: { top: 12, bottom: 12 },
            scrollBeyondLastLine: false,
            lineNumbers: 'on',
            renderLineHighlight: 'none',
          }}
        />
      </div>
    </div>
  );
};

export const CodeReviewMessage = ({ content }: CodeReviewMessageProps) => {
  // If it doesn't look like a structured review (e.g. follow-up questions), just render it normally
  if (!content.includes('## ')) {
    return <FormattedText text={content} />;
  }

  const sections = parseSections(content);

  return (
    <div className="space-y-4 w-full">
      {sections.map((section, idx) => (
        <div 
          key={idx} 
          className={`rounded-2xl border ${section.colorClass} shadow-sm overflow-hidden flex flex-col transition-all`}
        >
          {/* Card Header */}
          <div className="flex items-center justify-between px-4 py-3 bg-white border-b border-slate-100/50">
            <div className="flex items-center gap-3">
              <div className={`p-1.5 rounded-lg ${section.iconColor}`}>
                {section.icon}
              </div>
              <h3 className="text-sm font-semibold text-slate-800">{section.title}</h3>
            </div>
            {section.badgeText && (
              <span className={`text-[10px] font-bold px-2 py-1 rounded-full uppercase tracking-wider ${
                section.badgeText.includes('0') 
                  ? 'bg-slate-100 text-slate-500' 
                  : 'bg-red-50 text-red-600'
              }`}>
                {section.badgeText}
              </span>
            )}
          </div>
          
          {/* Card Body */}
          <div className="px-4 py-3 bg-white">
            {section.type === 'fixed' ? (
              <CodeBlock content={section.body} />
            ) : (
              <FormattedText text={section.body} />
            )}
          </div>
        </div>
      ))}
    </div>
  );
};
