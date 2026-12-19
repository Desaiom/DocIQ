import { useRef, useState } from 'react';
import { Upload, FileUp, AlertCircle } from 'lucide-react';
import Spinner from '../common/Spinner';

export default function DocumentUpload({ onUpload, uploading }) {
  const inputRef = useRef(null);
  const [dragActive, setDragActive] = useState(false);
  const [localError, setLocalError] = useState('');

  const handleFile = (file) => {
    setLocalError('');
    if (!file) return;
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setLocalError('Only PDF files (.pdf) are supported.');
      return;
    }
    onUpload(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragActive(false);
    const file = e.dataTransfer.files?.[0];
    handleFile(file);
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={handleDrop}
        onClick={() => !uploading && inputRef.current?.click()}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-6 py-8 text-center transition ${
          dragActive
            ? 'border-brand-500 bg-brand-50/60'
            : 'border-slate-300 hover:border-brand-400 hover:bg-slate-50'
        } ${uploading ? 'pointer-events-none opacity-70' : ''}`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,application/pdf"
          className="hidden"
          onChange={(e) => {
            handleFile(e.target.files?.[0]);
            e.target.value = '';
          }}
        />
        {uploading ? (
          <>
            <Spinner size="lg" className="mb-3" />
            <p className="text-sm font-medium text-slate-900">
              Uploading and indexing PDF...
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Extracting text, generating embeddings, and storing in ChromaDB
            </p>
          </>
        ) : (
          <>
            <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-brand-50 text-brand-600">
              <FileUp className="h-6 w-6" />
            </div>
            <p className="text-sm font-semibold text-slate-900">
              Click to upload or drag &amp; drop a PDF
            </p>
            <p className="mt-1 text-xs text-slate-500">
              PDF documents up to 20 MB
            </p>
            <span className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-xs font-medium text-white shadow-sm">
              <Upload className="h-3.5 w-3.5" />
              Select PDF File
            </span>
          </>
        )}
      </div>

      {localError && (
        <div className="mt-3 flex items-center gap-2 rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{localError}</span>
        </div>
      )}
    </div>
  );
}
