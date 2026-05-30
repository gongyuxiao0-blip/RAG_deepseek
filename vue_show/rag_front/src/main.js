// import { createApp } from 'vue'
// import './style.css'
// import App from './App.vue'

// createApp(App).mount('#app')

import { createApp } from "vue";
import "./style.css";
// 原来：import App from './App.vue'
import App from "./views/KnowledgeBase.vue"; // 直接指向你的目标组件

createApp(App).mount("#app");
