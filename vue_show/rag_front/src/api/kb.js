import axios from "axios";

const BASE_URL = "http://localhost:8000";

//创建 axios 实例,便于统一管理
const request = axios.create({
  baseURL: BASE_URL,
  timeout: 60000,
});

export function uploadKbFile(file) {
  //创建表单数据对象（上传文件必须用这个格式）
  const formData = new FormData();
  formData.append("file", file);

  return request.post("/api/kb/upload", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });
}

export function getDocumentList() {
  return request.get("/api/kb/documents");
}

export function askKbQuestion(data) {
  return request.post("/api/kb/chat", data);
}

export function deleteDocument(documentId) {
  return request.delete(`/api/kb/documents/${documentId}`);
}

export async function askKbQuestionStream(data, onEvent) {
  const response = await fetch(`${BASE_URL}/api/kb/chat/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    throw new Error(`HTTP error: ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");

  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();

    if (done) break;

    buffer += decoder.decode(value, {
      stream: true,
    });

    const lines = buffer.split("\n");

    buffer = lines.pop() || "";

    for (const line of lines) {
      if (!line.trim()) continue;

      const event = JSON.parse(line);
      onEvent(event);
    }
  }

  if (buffer.trim()) {
    const event = JSON.parse(buffer);
    onEvent(event);
  }
}

export function runRagasEval(data) {
  return request.post("/api/kb/eval/ragas", data);
}
