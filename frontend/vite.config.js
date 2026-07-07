import { fileURLToPath, URL } from 'node:url';
import { defineConfig, loadEnv } from 'vite';
import vue from '@vitejs/plugin-vue';

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');

  return {
    plugins: [vue()],
    resolve: {
      // '@/xxx' → 'src/xxx'，与 jsconfig.json 保持一致（IDE 跳转）
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url))
      }
    },
    server: {
      port: 5173,
      // 开发代理：/api/* 转发到后端，绕开浏览器跨域限制
      // 生产环境由 Nginx 做同样的转发（见 docs/07）
      proxy: {
        '/api': {
          target: env.VITE_PROXY_TARGET || 'http://localhost:8000',
          changeOrigin: true
        }
      }
    },
    build: {
      // 手动分包：第三方库单独成 chunk，业务代码变更不影响库缓存
      rollupOptions: {
        output: {
          manualChunks: {
            vendor: ['vue', 'vue-router', 'pinia', 'axios'],
            'element-plus': ['element-plus', '@element-plus/icons-vue']
          }
        }
      }
    }
  };
});
