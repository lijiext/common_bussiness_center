<template>
  <div class="login-page">
    <el-card class="login-card">
      <h2 class="title">{{ title }}</h2>

      <el-form ref="formRef" :model="form" :rules="rules" @keyup.enter="handleLogin">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="用户名" size="large">
            <template #prefix><el-icon><User /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item prop="password">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="密码"
            size="large"
            show-password
          >
            <template #prefix><el-icon><Lock /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-button type="primary" size="large" class="submit" :loading="loading" @click="handleLogin">
          登 录
        </el-button>
      </el-form>

      <div class="tips text-secondary">
        <div>管理员：admin / admin123456（全部功能）</div>
        <div>业务员：editor / editor123456（仅客户管理）</div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useUserStore } from '@/stores/user';

const title = import.meta.env.VITE_APP_TITLE;
const route = useRoute();
const router = useRouter();
const userStore = useUserStore();

const formRef = ref();
const loading = ref(false);
const form = reactive({ username: 'admin', password: 'admin123456' });
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
};

async function handleLogin() {
  await formRef.value.validate();
  loading.value = true;
  try {
    await userStore.login(form);
    // 登录前想访问的页面存在 query.redirect 里（导航守卫写入），登录后跳回
    router.push(route.query.redirect ? decodeURIComponent(route.query.redirect) : '/');
  } finally {
    loading.value = false;
  }
}
</script>

<style lang="scss" scoped>
.login-page {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #2d3a4b 0%, #1f2d3d 100%);

  .login-card {
    width: 380px;
    padding: 12px 8px;

    .title {
      text-align: center;
      margin: 8px 0 24px;
    }

    .submit {
      width: 100%;
      margin-top: 4px;
    }

    .tips {
      margin-top: 18px;
      line-height: 1.8;
    }
  }
}
</style>
