import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Menu,
  MessageSquare,
  Plus,
  Send,
  Trash2,
  Sparkles,
  AlertCircle,
} from 'lucide-react';
import Sidebar from '../components/common/Sidebar';
import Spinner from '../components/common/Spinner';
import ChatMessage from '../components/chat/ChatMessage';
import DocumentSelector from '../components/chat/DocumentSelector';
import { chatService } from '../services/chatService';
import { documentService } from '../services/documentService';
import { getErrorMessage } from '../services/api';
import { formatDateTime } from '../utils/formatters';

export default function Chat() {
  const { sessionId } = useParams();
  const navigate = useNavigate();

  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sessions, setSessions] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [selectedDocIds, setSelectedDocIds] = useState([]);

  const [input, setInput] = useState('');
  const [loadingInit, setLoadingInit] = useState(true);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');

  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, sending]);

  const loadSidebarData = useCallback(async () => {
    try {
      const [sessionList, docList] = await Promise.all([
        chatService.listSessions(),
        documentService.list(),
      ]);
      setSessions(sessionList || []);
      setDocuments(docList.documents || []);
      return sessionList || [];
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load chat workspace.'));
      return [];
    } finally {
      setLoadingInit(false);
    }
  }, []);

  useEffect(() => {
    loadSidebarData();
  }, [loadSidebarData]);

  useEffect(() => {
    if (!sessionId) {
      setActiveSession(null);
      setMessages([]);
      setSelectedDocIds([]);
      return;
    }

    let cancelled = false;
    const loadSession = async () => {
      setLoadingMessages(true);
      setError('');
      try {
        const detail = await chatService.getSession(sessionId);
        if (!cancelled) {
          setActiveSession(detail.session);
          setMessages(detail.messages || []);
          setSelectedDocIds(detail.session.document_ids || []);
        }
      } catch (err) {
        if (!cancelled) {
          setError(getErrorMessage(err, 'Failed to load chat session.'));
        }
      } finally {
        if (!cancelled) {
          setLoadingMessages(false);
        }
      }
    };

    loadSession();
    return () => {
      cancelled = true;
    };
  }, [sessionId]);

  const handleNewChat = async () => {
    setError('');
    try {
      const created = await chatService.createSession({
        title: 'New Chat',
        documentIds: selectedDocIds,
      });
      setSessions((prev) => [created, ...prev]);
      navigate(`/chat/${created.id}`);
    } catch (err) {
      setError(getErrorMessage(err, 'Could not create chat session.'));
    }
  };

  const handleDeleteSession = async (e, idToDelete) => {
    e.stopPropagation();
    try {
      await chatService.deleteSession(idToDelete);
      setSessions((prev) => prev.filter((s) => s.id !== idToDelete));
      if (sessionId === idToDelete) {
        navigate('/chat');
      }
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to delete session.'));
    }
  };

  const handleDocumentScopeChange = async (newDocIds) => {
    setSelectedDocIds(newDocIds);
    if (activeSession) {
      try {
        const updated = await chatService.updateSession(activeSession.id, {
          documentIds: newDocIds,
        });
        setActiveSession(updated);
        setSessions((prev) =>
          prev.map((s) => (s.id === updated.id ? updated : s))
        );
      } catch (err) {
        setError(getErrorMessage(err, 'Failed to update document selection.'));
      }
    }
  };

  const handleSend = async (e) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || sending) return;

    setError('');
    setSending(true);
    setInput('');

    try {
      let targetSessionId = sessionId;
      if (!targetSessionId) {
        const created = await chatService.createSession({
          title: 'New Chat',
          documentIds: selectedDocIds,
        });
        setSessions((prev) => [created, ...prev]);
        setActiveSession(created);
        targetSessionId = created.id;
        navigate(`/chat/${created.id}`, { replace: true });
      }

      const res = await chatService.sendMessage(targetSessionId, {
        content: trimmed,
        documentIds: selectedDocIds,
      });

      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
      setActiveSession(res.session);
      setSessions((prev) => {
        const filtered = prev.filter((s) => s.id !== res.session.id);
        return [res.session, ...filtered];
      });
    } catch (err) {
      setInput(trimmed);
      setError(getErrorMessage(err, 'Failed to send message.'));
    } finally {
      setSending(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend(e);
    }
  };

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      {/* Chat History Panel */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-slate-200 bg-white md:flex">
        <div className="flex h-16 items-center justify-between border-b border-slate-200 px-4">
          <span className="text-sm font-semibold text-slate-900">
            Chat History
          </span>
          <button
            onClick={handleNewChat}
            className="inline-flex items-center gap-1 rounded-lg bg-brand-50 px-2.5 py-1.5 text-xs font-medium text-brand-700 hover:bg-brand-100"
          >
            <Plus className="h-3.5 w-3.5" />
            New
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {loadingInit ? (
            <div className="flex justify-center py-8">
              <Spinner />
            </div>
          ) : sessions.length === 0 ? (
            <p className="px-3 py-6 text-center text-xs text-slate-400">
              No conversations yet.
            </p>
          ) : (
            sessions.map((s) => {
              const isActive = s.id === sessionId;
              return (
                <div
                  key={s.id}
                  onClick={() => navigate(`/chat/${s.id}`)}
                  className={`group flex cursor-pointer items-center justify-between gap-2 rounded-lg px-3 py-2.5 text-xs transition ${
                    isActive
                      ? 'bg-brand-50 font-medium text-brand-700'
                      : 'text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  <div className="flex items-center gap-2 min-w-0">
                    <MessageSquare className="h-3.5 w-3.5 shrink-0" />
                    <div className="min-w-0">
                      <p className="truncate">{s.title}</p>
                      <p className="text-[10px] text-slate-400">
                        {formatDateTime(s.updated_at)}
                      </p>
                    </div>
                  </div>
                  <button
                    onClick={(e) => handleDeleteSession(e, s.id)}
                    className="rounded p-1 text-slate-400 opacity-0 transition hover:bg-red-50 hover:text-red-600 group-hover:opacity-100"
                    title="Delete chat"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              );
            })
          )}
        </div>
      </aside>

      {/* Main Chat Area */}
      <div className="flex flex-1 flex-col overflow-hidden">
        <header className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-6">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="truncate text-sm font-semibold text-slate-900 sm:text-base">
              {activeSession ? activeSession.title : 'New Conversation'}
            </h1>
          </div>

          <div className="flex items-center gap-2">
            <DocumentSelector
              documents={documents}
              selectedDocIds={selectedDocIds}
              onChange={handleDocumentScopeChange}
              disabled={sending}
            />
            <button
              onClick={handleNewChat}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 md:hidden"
            >
              <Plus className="h-3.5 w-3.5" />
              New
            </button>
          </div>
        </header>

        <div className="flex-1 overflow-y-auto px-4 py-6 sm:px-6">
          <div className="mx-auto max-w-3xl space-y-6">
            {error && (
              <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {loadingMessages ? (
              <div className="flex justify-center py-16">
                <Spinner size="lg" />
              </div>
            ) : messages.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-16 text-center">
                <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
                  <Sparkles className="h-7 w-7" />
                </div>
                <h2 className="text-lg font-semibold text-slate-900">
                  Ask anything about your PDFs
                </h2>
                <p className="mt-1.5 max-w-md text-sm text-slate-500">
                  Select specific documents from the top-right dropdown or query
                  across all your uploaded PDFs with cited page references.
                </p>
              </div>
            ) : (
              messages.map((msg) => <ChatMessage key={msg.id} message={msg} />)
            )}

            {sending && (
              <div className="flex items-center gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-white">
                  <Sparkles className="h-4 w-4 animate-pulse" />
                </div>
                <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-500 shadow-sm">
                  <Spinner size="sm" />
                  <span>Searching documents and generating answer...</span>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        </div>

        <div className="border-t border-slate-200 bg-white p-4 sm:px-6">
          <form
            onSubmit={handleSend}
            className="mx-auto flex max-w-3xl items-end gap-3"
          >
            <textarea
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask a question about your uploaded PDFs..."
              className="max-h-36 flex-1 resize-none rounded-xl border border-slate-300 px-4 py-3 text-sm text-slate-900 outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-500/20"
              disabled={sending}
            />
            <button
              type="submit"
              disabled={!input.trim() || sending}
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm transition hover:bg-brand-700 disabled:opacity-50"
              aria-label="Send message"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
