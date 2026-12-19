import api from './api';

export const documentService = {
  async list() {
    const { data } = await api.get('/documents/');
    return data;
  },

  async get(documentId) {
    const { data } = await api.get(`/documents/${documentId}`);
    return data;
  },

  async upload(file, onUploadProgress) {
    const formData = new FormData();
    formData.append('file', file);
    const { data } = await api.post('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress,
    });
    return data;
  },

  async remove(documentId) {
    await api.delete(`/documents/${documentId}`);
  },
};
