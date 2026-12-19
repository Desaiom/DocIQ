import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Bot, User, FileText, ChevronDown, ChevronUp } from 'lucide-react';
import { formatDateTime } from '../../utils/formatters';

export default function ChatMessage({ message }) {
  const [showSources, setShowSources] = useState(false);
  const isUser = message.role === 'user';
  const sources = message.sources || [];

  return (
    <div
      className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}
    >
      {!isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-brand-600 text-white shadow-sm">
          <Bot className="h-4 w-4" />
        </div>
      )}

      <div
        className={`max-w-3xl rounded-2xl px-4 py-3 shadow-sm ${
          isUser
            ? 'bg-brand-600 text-white'
            : 'border border-slate-200 bg-white text-slate-800'
        }`}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap text-sm leading-relaxed">
            {message.content}
          </p>
        ) : (
          <div className="prose-chat text-sm">
            <ReactMarkdown>{message.content}</ReactMarkdown>
          </div>
        )}

        {!isUser && sources.length > 0 && (
          <div className="mt-3 border-t border-slate-100 pt-2.5">
            <button
              type="button"
              onClick={() => setShowSources((prev) => !prev)}
              className="inline-flex items-center gap-1.5 text-xs font-medium text-brand-600 hover:text-brand-700"
            >
              <FileText className="h-3.5 w-3.5" />
              {sources.length} source {sources.length === 1 ? 'reference' : 'references'}
              {showSources ? (
                <ChevronUp className="h-3.5 w-3.5" />
              ) : (
                <ChevronDown className="h-3.5 w-3.5" />
              )}
            </button>

            {showSources && (
              <div className="mt-2 space-y-2">
                {sources.map((src, idx) => (
                  <div
                    key={`${src.document_id}-${src.page}-${idx}`}
                    className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-xs"
                  >
                    <div className="flex items-center justify-between font-medium text-slate-700">
                      <span className="truncate">{src.filename}</span>
                      <span className="shrink-0 rounded bg-brand-50 px-1.5 py-0.5 text-[11px] text-brand-700">
                        Page {src.page}
                      </span>
                    </div>
                    <p className="mt-1.5 text-slate-600 leading-relaxed">
                      {src.snippet}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        <div
          className={`mt-1.5 text-[10px] ${
            isUser ? 'text-brand-100 text-right' : 'text-slate-400'
          }`}
        >
          {formatDateTime(message.created_at)}
        </div>
      </div>

      {isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-slate-200 text-slate-700">
          <User className="h-4 w-4" />
        </div>
      )}
    </div>
  );
}
