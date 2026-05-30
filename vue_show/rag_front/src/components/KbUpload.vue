<template>
  <div class="upload-card">
    <h3>上传知识库文档</h3>

    <input
      type="file"
      accept=".pdf,.docx,.md,.txt"
      @change="handleFileChange"
    />

    <button @click="handleUpload" :disabled="uploading">
      {{ uploading ? "上传处理中..." : "上传并入库" }}
    </button>

    <p v-if="message">{{ message }}</p>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { uploadKbFile } from "../api/kb";

const emit = defineEmits(["uploaded"]);

const selectedFile = ref(null);
const uploading = ref(false);
const message = ref("");

const handleFileChange = (event) => {
  selectedFile.value = event.target.files[0];
};

const handleUpload = async () => {
  if (!selectedFile.value) {
    message.value = "请先选择文件";
    return;
  }

  uploading.value = true;
  message.value = "";

  try {
    const res = await uploadKbFile(selectedFile.value);

    if (res.data.code === 200) {
      message.value = `上传成功，切片数量：${res.data.data.chunk_count}`;
      emit("uploaded", res.data.data);
    } else {
      message.value = res.data.msg || "上传失败";
    }
  } catch (error) {
    console.error(error);
    message.value = error.response?.data?.detail || "上传失败";
  } finally {
    uploading.value = false;
  }
};
</script>

<style scoped>
.upload-card {
  padding: 16px;
  border: 1px solid #ddd;
  border-radius: 10px;
  margin-bottom: 16px;
}

button {
  margin-left: 12px;
  padding: 6px 14px;
  cursor: pointer;
}
</style>
