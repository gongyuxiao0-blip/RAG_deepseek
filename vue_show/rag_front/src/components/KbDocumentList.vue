<template>
  <div class="doc-list">
    <h3>文档列表</h3>

    <button @click="loadDocuments">刷新</button>

    <div
      v-for="doc in documents"
      :key="doc.id"
      class="doc-item"
      :class="{ active: selectedDocumentId === doc.id }"
      @click="selectDocument(doc)"
    >
      <div class="doc-name">{{ doc.filename }}</div>
      <div class="doc-meta">
        类型：{{ doc.file_type }} | 状态：{{ doc.status }} | 切片：{{
          doc.chunk_count
        }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { getDocumentList } from "../api/kb";

const emit = defineEmits(["select"]);

const documents = ref([]);
const selectedDocumentId = ref(null);

const loadDocuments = async () => {
  const res = await getDocumentList();

  if (res.data.code === 200) {
    documents.value = res.data.data;
  }
};

const selectDocument = (doc) => {
  selectedDocumentId.value = doc.id;
  emit("select", doc);
};

onMounted(() => {
  loadDocuments();
});

defineExpose({
  loadDocuments,
});
</script>

<style scoped>
.doc-list {
  padding: 16px;
  border: 1px solid #ddd;
  border-radius: 10px;
}

.doc-item {
  padding: 10px;
  margin-top: 8px;
  border-radius: 8px;
  background: #f7f7f7;
  cursor: pointer;
}

.doc-item.active {
  background: #dbeafe;
}

.doc-name {
  font-weight: bold;
}

.doc-meta {
  font-size: 13px;
  color: #666;
  margin-top: 4px;
}
</style>
