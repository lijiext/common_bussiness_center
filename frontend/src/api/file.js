import request from '@/utils/request';

/** 上传文件 @param {File} file */
export function uploadFile(file) {
  const formData = new FormData();
  formData.append('file', file);
  return request.post('/files/upload', formData);
}

/** 下载文件（blob 响应由 request.js 透传，调用方自行保存） */
export function downloadFile(id) {
  return request.get(`/files/${id}/download`, { responseType: 'blob' });
}
