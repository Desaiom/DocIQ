import { useState, useRef, useEffect } from 'react';
import { FileText, ChevronDown, Check } from 'lucide-react';

export default function DocumentSelector({
  documents,
  selectedDocIds,
  onChange,
  disabled,
}) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  const completedDocs = documents.filter((d) => d.status === 'Completed');

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (ref.current && !ref.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const toggleDoc = (docId) => {
    if (selectedDocIds.includes(docId)) {
      onChange(selectedDocIds.filter((id) => id !== docId));
    } else {
      onChange([...selectedDocIds, docId]);
    }
  };

  const label =
    selectedDocIds.length === 0
      ? `All Documents (${completedDocs.length})`
      : selectedDocIds.length === 1
      ? completedDocs.find((d) => d.id === selectedDocIds[0])?.filename ||
        '1 Document'
      : `${selectedDocIds.length} Documents Selected`;

  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        disabled={disabled}
        onClick={() => setOpen((prev) => !prev)}
        className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:opacity-50"
      >
        <FileText className="h-3.5 w-3.5 text-brand-600" />
        <span className="max-w-[180px] truncate">{label}</span>
        <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
      </button>

      {open && (
        <div className="absolute right-0 z-30 mt-2 w-72 rounded-xl border border-slate-200 bg-white p-2 shadow-lg">
          <div className="mb-1 flex items-center justify-between px-2 py-1">
            <span className="text-xs font-semibold text-slate-700">
              Document Scope
            </span>
            {selectedDocIds.length > 0 && (
              <button
                type="button"
                onClick={() => onChange([])}
                className="text-xs font-medium text-brand-600 hover:text-brand-700"
              >
                Use All
              </button>
            )}
          </div>

          {completedDocs.length === 0 ? (
            <p className="px-2 py-3 text-xs text-slate-500">
              No processed PDFs available yet.
            </p>
          ) : (
            <div className="max-h-56 space-y-1 overflow-y-auto">
              <button
                type="button"
                onClick={() => onChange([])}
                className={`flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-left text-xs transition ${
                  selectedDocIds.length === 0
                    ? 'bg-brand-50 font-medium text-brand-700'
                    : 'text-slate-700 hover:bg-slate-50'
                }`}
              >
                <span>All Completed Documents</span>
                {selectedDocIds.length === 0 && <Check className="h-3.5 w-3.5" />}
              </button>

              {completedDocs.map((doc) => {
                const selected = selectedDocIds.includes(doc.id);
                return (
                  <button
                    key={doc.id}
                    type="button"
                    onClick={() => toggleDoc(doc.id)}
                    className={`flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-2 text-left text-xs transition ${
                      selected
                        ? 'bg-brand-50 font-medium text-brand-700'
                        : 'text-slate-700 hover:bg-slate-50'
                    }`}
                  >
                    <span className="truncate">{doc.filename}</span>
                    {selected && <Check className="h-3.5 w-3.5 shrink-0" />}
                  </button>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
