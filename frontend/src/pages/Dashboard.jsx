import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FileText,
  Menu,
  MessageSquare,
  Plus,
  AlertCircle,
  CheckCircle2,
  Trash2,
} from 'lucide-react';
import Sidebar from '../components/common/Sidebar';
import Spinner from '../components/common/Spinner';
import DocumentUpload from '../components/documents/DocumentUpload';
import DocumentCard from '../components/documents/DocumentCard';
import { documentService } from '../services/documentService';
import { chatService } from '../services/chatService';
import { getErrorMessage } from '../services/api';
import { formatDateTime } from '../utils/formatters';

export default function Dashboard() {
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [documents, setDocuments] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  const loadData = useCallback(async () => {
    try {
      const [docRes, sessionRes] = await Promise.all([
        documentService.list(),
        chatService.listSessions(),
      ]);
      setDocuments(docRes.documents || []);
      setSessions(sessionRes || []);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load dashboard data.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleUpload = async (file) => {
    setError('');
    setSuccessMsg('');
    setUploading(true);
    try {
      const uploaded = await documentService.upload(file);
      setDocuments((prev) => [uploaded, ...prev]);
      if (uploaded.status === 'Completed') {
        setSuccessMsg(
          `'${uploaded.filename}' processed (${uploaded.page_count} pages, ${uploaded.chunk_count} chunks).`
        );
      } else {
        setError(
          uploaded.error_message ||
            `'${uploaded.filename}' failed processing.`
        );
      }
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to upload PDF.'));
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteDocument = async (documentId) => {
    setError('');
    setDeletingId(documentId);
    try {
      await documentService.remove(documentId);
      setDocuments((prev) => prev.filter((d) => d.id !== documentId));
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to delete document.'));
    } finally {
      setDeletingId(null);
    }
  };

  const handleChatWithDocument = async (doc) => {
    try {
      const session = await chatService.createSession({
        title: `Chat: ${doc.filename}`,
        documentIds: [doc.id],
      });
      navigate(`/chat/${session.id}`);
    } catch (err) {
      setError(getErrorMessage(err, 'Could not start chat session.'));
    }
  };

  const handleNewChat = async () => {
    try {
      const session = await chatService.createSession({
        title: 'New Chat',
        documentIds: [],
      });
      navigate(`/chat/${session.id}`);
    } catch (err) {
      setError(getErrorMessage(err, 'Could not start chat session.'));
    }
  };

  const handleDeleteSession = async (e, sessionId) => {
    e.stopPropagation();
    try {
      await chatService.deleteSession(sessionId);
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to delete chat session.'));
    }
  };

  const completedCount = documents.filter((d) => d.status === 'Completed').length;

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="flex flex-1 flex-col overflow-hidden">
        <header className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="text-lg font-semibold text-slate-900">Dashboard</h1>
          </div>

          <button
            onClick={handleNewChat}
            className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-3.5 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-brand-700"
          >
            <Plus className="h-4 w-4" />
            New Chat
          </button>
        </header>

        <main className="flex-1 overflow-y-auto p-4 sm:p-6">
          <div className="mx-auto max-w-6xl space-y-6">
            {error && (
              <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {successMsg && (
              <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
                <CheckCircle2 className="h-4 w-4 shrink-0" />
                <span>{successMsg}</span>
              </div>
            )}

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
                  Total Documents
                </p>
                <p className="mt-1 text-2xl font-bold text-slate-900">
                  {documents.length}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
                  Indexed &amp; Ready
                </p>
                <p className="mt-1 text-2xl font-bold text-emerald-600">
                  {completedCount}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
                  Chat Sessions
                </p>
                <p className="mt-1 text-2xl font-bold text-brand-600">
                  {sessions.length}
                </p>
              </div>
            </div>

            <DocumentUpload onUpload={handleUpload} uploading={uploading} />

            {loading ? (
              <div className="flex justify-center py-12">
                <Spinner size="lg" />
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
                <section className="lg:col-span-2 space-y-4">
                  <div className="flex items-center justify-between">
                    <h2 className="text-base font-semibold text-slate-900">
                      Your PDF Documents
                    </h2>
                    <span className="text-xs text-slate-500">
                      {documents.length} files
                    </span>
                  </div>

                  {documents.length === 0 ? (
                    <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
                      <FileText className="mx-auto mb-3 h-10 w-10 text-slate-300" />
                      <p className="text-sm font-medium text-slate-700">
                        No documents uploaded yet
                      </p>
                      <p className="mt-1 text-xs text-slate-500">
                        Upload a PDF above to start indexing and asking questions.
                      </p>
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                      {documents.map((doc) => (
                        <DocumentCard
                          key={doc.id}
                          document={doc}
                          onDelete={handleDeleteDocument}
                          onChatWithDoc={handleChatWithDocument}
                          deleting={deletingId === doc.id}
                        />
                      ))}
                    </div>
                  )}
                </section>

                <section className="space-y-4">
                  <div className="flex items-center justify-between">
                    <h2 className="text-base font-semibold text-slate-900">
                      Recent Chats
                    </h2>
                    <button
                      onClick={() => navigate('/chat')}
                      className="text-xs font-medium text-brand-600 hover:text-brand-700"
                    >
                      Open Chat
                    </button>
                  </div>

                  <div className="rounded-xl border border-slate-200 bg-white divide-y divide-slate-100 shadow-sm">
                    {sessions.length === 0 ? (
                      <div className="p-6 text-center text-xs text-slate-500">
                        No chat sessions yet. Click &quot;New Chat&quot; to begin.
                      </div>
                    ) : (
                      sessions.slice(0, 8).map((session) => (
                        <div
                          key={session.id}
                          onClick={() => navigate(`/chat/${session.id}`)}
                          className="flex cursor-pointer items-center justify-between gap-3 p-3.5 transition hover:bg-slate-50"
                        >
                          <div className="flex items-center gap-3 min-w-0">
                            <MessageSquare className="h-4 w-4 shrink-0 text-brand-600" />
                            <div className="min-w-0">
                              <p className="truncate text-sm font-medium text-slate-800">
                                {session.title}
                              </p>
                              <p className="text-[11px] text-slate-400">
                                {formatDateTime(session.updated_at)}
                              </p>
                            </div>
                          </div>
                          <button
                            onClick={(e) => handleDeleteSession(e, session.id)}
                            className="rounded p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                            title="Delete chat"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      ))
                    )}
                  </div>
                </section>
              </div>
            )}
          </div>
        </main>
      </div>
    </div>
  );
}
