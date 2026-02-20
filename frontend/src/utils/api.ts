import axios from 'axios';

const API = axios.create({ baseURL: '/api' });

export const uploadFiles = async (resume: File, jobDescription: File) => {
  const form = new FormData();
  form.append('resume', resume);
  form.append('jobDescription', jobDescription);
  const res = await API.post('/upload', form);
  return res.data;
};

export const getSession = async (sessionId: string) => {
  const res = await API.get(`/session/${sessionId}`);
  return res.data;
};

export const sendChat = async (sessionId: string, message: string) => {
  const res = await API.post('/chat', { session_id: sessionId, message });
  return res.data;
};
