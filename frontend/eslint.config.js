import js from '@eslint/js';
import pluginVue from 'eslint-plugin-vue';

export default [
  js.configs.recommended,
  // essential 级别：只报正确性问题（漏 key、重复属性等），
  // 格式风格不做强制（团队可自行加 prettier 或升级到 flat/recommended）
  ...pluginVue.configs['flat/essential'],
  {
    languageOptions: {
      ecmaVersion: 'latest',
      globals: {
        window: 'readonly',
        document: 'readonly',
        localStorage: 'readonly',
        console: 'readonly',
        setTimeout: 'readonly',
        clearTimeout: 'readonly',
        setInterval: 'readonly',
        clearInterval: 'readonly'
      }
    },
    rules: {
      // 组件名允许单个单词（页面组件如 Login、Dashboard）
      'vue/multi-word-component-names': 'off'
    }
  },
  { ignores: ['dist/', 'node_modules/'] }
];
