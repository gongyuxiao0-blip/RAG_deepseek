<template>
  <div class="chat-panel">
    <h3>知识库问答</h3>

    <div class="selected-doc">
      当前文档：
      <span v-if="selectedDocument">{{ selectedDocument.filename }}</span>
      <span v-else>全部知识库</span>
    </div>

    <div class="chat-box">
      <div
        v-for="(msg, index) in messages"
        :key="index"
        :class="['message', msg.role]"
      >
        <div class="content">{{ msg.content }}</div>

        <div v-if="msg.rewrittenQuestion" class="rewrite">
          检索问题：{{ msg.rewrittenQuestion }}
        </div>

        <div v-if="msg.sources && msg.sources.length" class="sources">
          <div
            v-for="source in msg.sources"
            :key="source.source_id"
            class="source-card"
          >
            <strong>{{ source.source_id }}</strong>
            <div>文件：{{ source.filename }}</div>
            <div v-if="source.page !== -1">页码：{{ source.page }}</div>
            <div>切片：{{ source.chunk_index }}</div>
            <div
              v-if="
                source.rerank_score !== null &&
                source.rerank_score !== undefined
              "
            >
              rerank分数：{{ Number(source.rerank_score).toFixed(4) }}
            </div>
            <div
              v-if="source.distance !== null && source.distance !== undefined"
            >
              向量距离：{{ Number(source.distance).toFixed(4) }}
            </div>
            <div class="source-content">
              {{ source.content }}
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="input-area">
      <input
        v-model="question"
        placeholder="请输入问题，例如：员工请假流程是什么？"
        @keyup.enter="sendQuestionStream"
      />
      <button @click="sendQuestionStream" :disabled="loading">
        {{ loading ? "生成中..." : "发送" }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { askKbQuestionStream } from "../api/kb";

const props = defineProps({
  selectedDocument: {
    type: Object,
    default: null,
  },
});

const question = ref("");
const loading = ref(false);
const sessionId = ref(null);

const messages = ref([
  {
    role: "assistant",
    content: "你好，我可以基于上传的知识库文档回答问题，并返回引用来源。",
  },
]);

const sendQuestionStream = async () => {
  if (!question.value.trim()) return;

  const userQuestion = question.value;

  messages.value.push({
    role: "user",
    content: userQuestion,
  });

  question.value = "";
  loading.value = true;

  const assistantMsg = {
    role: "assistant",
    content: "",
    sources: [],
    rewrittenQuestion: "",
  };

  messages.value.push(assistantMsg);

  try {
    await askKbQuestionStream(
      {
        question: userQuestion,
        document_id: props.selectedDocument ? props.selectedDocument.id : null,
        session_id: sessionId.value,
      },
      (event) => {
        if (event.event === "session") {
          sessionId.value = event.session_id;
        }

        if (event.event === "rewritten_question") {
          assistantMsg.rewrittenQuestion = event.rewritten_question;
        }

        if (event.event === "sources") {
          assistantMsg.sources = event.sources;
        }

        if (event.event === "delta") {
          assistantMsg.content += event.content;
        }

        if (event.event === "answer") {
          assistantMsg.content = event.content;
        }

        if (event.event === "done") {
          if (!assistantMsg.content && event.answer) {
            assistantMsg.content = event.answer;
          }

          if (event.sources) {
            assistantMsg.sources = event.sources;
          }
        }

        if (event.event === "error") {
          assistantMsg.content = event.message || "请求失败";
        }
      },
    );
  } catch (error) {
    console.error(error);
    assistantMsg.content = "流式请求失败，请检查后端服务。";
  } finally {
    loading.value = false;
  }
};
</script>

<style scoped>
.chat-panel {
  padding: 16px;
  border: 1px solid #ddd;
  border-radius: 10px;
  height: 100%;
}

.selected-doc {
  font-size: 14px;
  color: #555;
  margin-bottom: 12px;
}

.chat-box {
  height: 500px;
  overflow-y: auto;
  border: 1px solid #eee;
  padding: 12px;
  border-radius: 8px;
  background: #fafafa;
}

.message {
  margin-bottom: 14px;
}

.message.user {
  text-align: right;
}

.message.assistant {
  text-align: left;
}

.content {
  display: inline-block;
  max-width: 80%;
  padding: 10px 12px;
  border-radius: 8px;
  background: #e5e7eb;
  white-space: pre-wrap;
  text-align: left;
}

.message.user .content {
  background: #bfdbfe;
}

.rewrite {
  margin-top: 6px;
  font-size: 12px;
  color: #666;
}

.sources {
  margin-top: 8px;
}

.source-card {
  margin-top: 6px;
  padding: 8px;
  border-left: 3px solid #409eff;
  background: #f0f9ff;
  font-size: 13px;
  border-radius: 4px;
}

.source-content {
  margin-top: 4px;
  color: #555;
}

.input-area {
  display: flex;
  margin-top: 12px;
}

.input-area input {
  flex: 1;
  padding: 10px;
}

.input-area button {
  margin-left: 8px;
  padding: 10px 18px;
}
</style>
