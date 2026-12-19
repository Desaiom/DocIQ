import api from './api';

export const chatService = {
  async listSessions() {
    const { data } = await api.get('/chat/sessions');
    return data;
  },

  async createSession({ title = 'New Chat', documentIds = [] } = {}) {
    const { data } = await api.post('/chat/sessions', {
      title,
      document_ids: documentIds,
    });
    return data;
  },

  async getSession(sessionId) {
    const { data } = await api.get(`/chat/sessions/${sessionId}`);
    return data;
  },

  async updateSession(sessionId, { title, documentIds }) {
    const payload = {};
    if (title !== undefined) payload.title = title;
    if (documentIds !== undefined) payload.document_ids = documentIds;
    const { data } = await api.patch(`/chat/sessions/${sessionId}`, payload);
    return data;
  },

  async deleteSession(sessionId) {
    await api.delete(`/chat/sessions/${sessionId}`);
  },

  async sendMessage(sessionId, { content, documentIds }) {
    const payload = { content };
    if (documentIds !== undefined) {
      payload.document_ids = documentIds;
    }
    const { data } = await api.post(
      `/chat/sessions/${sessionId}/messages`,
      payload
    );
    return data;
  },
};
