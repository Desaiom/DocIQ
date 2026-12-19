import { FileText, MessageSquare, Trash2 } from 'lucide-react';
import StatusBadge from '../common/StatusBadge';
import { formatDateTime, formatFileSize } from '../../utils/formatters';

export default function DocumentCard({ document, onDelete, onChatWithDoc, deleting }) {
  return (
    <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition hover:border-slate-300">
      <div>
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
              <FileText className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <h3
                className="truncate text-sm font-semibold text-slate-900"
                title={document.filename}
              >
                {document.filename}
              </h3>
              <p className="text-xs text-slate-500">
                {formatFileSize(document.file_size)}
                {document.page_count > 0 && ` • ${document.page_count} pages`}
                {document.chunk_count > 0 && ` • ${document.chunk_count} chunks`}
              </p>
            </div>
          </div>
          <StatusBadge status={document.status} />
        </div>

        {document.status === 'Failed' && document.error_message && (
          <p className="mt-2 rounded-md bg-red-50 px-2.5 py-1.5 text-xs text-red-700">
            {document.error_message}
          </p>
        )}
      </div>

      <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
        <span className="text-xs text-slate-400">
          {formatDateTime(document.created_at)}
        </span>
        <div className="flex items-center gap-2">
          {document.status === 'Completed' && (
            <button
              onClick={() => onChatWithDoc(document)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-50 px-2.5 py-1.5 text-xs font-medium text-brand-700 transition hover:bg-brand-100"
            >
              <MessageSquare className="h-3.5 w-3.5" />
              Ask AI
            </button>
          )}
          <button
            onClick={() => onDelete(document.id)}
            disabled={deleting}
            className="inline-flex items-center gap-1 rounded-lg p-1.5 text-slate-400 transition hover:bg-red-50 hover:text-red-600 disabled:opacity-50"
            title="Delete document"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
