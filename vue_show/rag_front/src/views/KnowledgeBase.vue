<template>
  <div class="kb-page">
    <div class="left-panel">
      <KbUpload @uploaded="handleUploaded" />

      <KbDocumentList ref="docListRef" @select="handleSelectDocument" />
    </div>

    <div class="right-panel">
      <KbChat :selected-document="selectedDocument" />
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import KbUpload from "../components/KbUpload.vue";
import KbDocumentList from "../components/KbDocumentList.vue";
import KbChat from "../components/KbChat.vue";

const selectedDocument = ref(null);
const docListRef = ref(null);

const handleUploaded = () => {
  docListRef.value?.loadDocuments();
};

const handleSelectDocument = (doc) => {
  selectedDocument.value = doc;
};
</script>

<style scoped>
.kb-page {
  display: flex;
  gap: 20px;
  padding: 20px;
  height: 100vh;
  box-sizing: border-box;
}

.left-panel {
  width: 360px;
}

.right-panel {
  flex: 1;
}
</style>
