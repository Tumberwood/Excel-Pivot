import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 120000,
})

export function uploadFile(file, onProgress) {
  const form = new FormData()
  form.append('file', file)
  return api.post('/uploads', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (evt) => {
      if (onProgress && evt.total) onProgress(Math.round((evt.loaded * 100) / evt.total))
    }
  }).then(r => r.data)
}

export function getSession(sessionId) {
  return api.get(`/uploads/${sessionId}`).then(r => r.data)
}

export function selectSheet(sessionId, sheetName, headerRow = null) {
  return api.post(`/uploads/${sessionId}/select-sheet`, { sheet_name: sheetName, header_row: headerRow }).then(r => r.data)
}

export function previewData(sessionId, { sheetName, page = 1, pageSize = 50 }) {
  return api.get(`/uploads/${sessionId}/preview`, { params: { sheet_name: sheetName, page, page_size: pageSize } }).then(r => r.data)
}

export function computePivot(sessionId, payload) {
  return api.post(`/pivot/${sessionId}/compute`, payload).then(r => r.data)
}

export async function exportPivot(sessionId, payload) {
  const res = await api.post(`/pivot/${sessionId}/export`, payload, { responseType: 'blob' })
  return res
}

export function listReports(uploadSessionId) {
  return api.get('/reports', { params: uploadSessionId ? { upload_session_id: uploadSessionId } : {} }).then(r => r.data)
}

export function createReport(payload) {
  return api.post('/reports', payload).then(r => r.data)
}

export function updateReport(id, payload) {
  return api.put(`/reports/${id}`, payload).then(r => r.data)
}

export function deleteReport(id) {
  return api.delete(`/reports/${id}`).then(r => r.data)
}

export function getHealth() {
  return api.get('/health').then(r => r.data)
}

export default api
