<template>
  <div class="page-container">
    <el-row :gutter="16">
      <el-col :md="10" :xs="24">
        <el-card shadow="never">
          <template #header>个人信息</template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="昵称">{{ userStore.nickname }}</el-descriptions-item>
            <el-descriptions-item label="角色">{{ userStore.roles.join('、') }}</el-descriptions-item>
            <el-descriptions-item label="权限点">
              <el-tag v-for="perm in userStore.perms" :key="perm" size="small" effect="plain" class="perm-tag">
                {{ perm }}
              </el-tag>
              <span v-if="userStore.roles.includes('admin')" class="text-secondary">admin 拥有全部权限</span>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>

        <!-- 文件上传下载示例（对接 /files 接口） -->
        <el-card shadow="never" class="mt16">
          <template #header>文件上传示例</template>
          <input ref="fileInput" type="file" style="display: none" @change="handleFileChange" />
          <el-button v-permission="'common:file:upload'" :loading="uploading" @click="fileInput.click()">
            选择文件上传
          </el-button>
          <div v-if="uploaded" class="mt12">
            <el-link type="primary" @click="handleDownload">
              {{ uploaded.original_name }}（{{ formatFileSize(uploaded.size) }}，点击下载）
            </el-link>
          </div>
        </el-card>
      </el-col>

      <el-col :md="14" :xs="24">
        <el-card shadow="never">
          <template #header>修改密码</template>
          <el-form ref="pwdFormRef" :model="pwdForm" :rules="pwdRules" label-width="90px" style="max-width: 420px">
            <el-form-item label="原密码" prop="old_password">
              <el-input v-model="pwdForm.old_password" type="password" show-password />
            </el-form-item>
            <el-form-item label="新密码" prop="new_password">
              <el-input v-model="pwdForm.new_password" type="password" show-password placeholder="至少 8 位" />
            </el-form-item>
            <el-form-item label="确认密码" prop="confirm">
              <el-input v-model="pwdForm.confirm" type="password" show-password />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="changing" @click="submitPassword">修改密码</el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue';
import { ElMessage } from 'element-plus';
import { useUserStore } from '@/stores/user';
import { changePassword } from '@/api/auth';
import { uploadFile, downloadFile } from '@/api/file';
import { formatFileSize } from '@/utils/format';

defineOptions({ name: 'Profile' });

const userStore = useUserStore();

// ---- 修改密码 ----
const pwdFormRef = ref();
const changing = ref(false);
const pwdForm = reactive({ old_password: '', new_password: '', confirm: '' });
const pwdRules = {
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 8, message: '至少 8 位', trigger: 'blur' }
  ],
  confirm: [
    {
      validator: (rule, value, callback) => {
        if (value !== pwdForm.new_password) return callback(new Error('两次输入不一致'));
        callback();
      },
      trigger: 'blur'
    }
  ]
};

async function submitPassword() {
  await pwdFormRef.value.validate();
  changing.value = true;
  try {
    await changePassword({ old_password: pwdForm.old_password, new_password: pwdForm.new_password });
    ElMessage.success('密码已修改，下次登录使用新密码');
    Object.assign(pwdForm, { old_password: '', new_password: '', confirm: '' });
  } finally {
    changing.value = false;
  }
}

// ---- 文件上传下载 ----
const fileInput = ref();
const uploading = ref(false);
const uploaded = ref(null);

async function handleFileChange(event) {
  const file = event.target.files[0];
  if (!file) return;
  uploading.value = true;
  try {
    const res = await uploadFile(file);
    uploaded.value = res.data;
    ElMessage.success('上传成功');
  } finally {
    uploading.value = false;
    event.target.value = ''; // 允许重复选择同一文件
  }
}

async function handleDownload() {
  const res = await downloadFile(uploaded.value.id);
  // blob → 触发浏览器下载
  const url = URL.createObjectURL(res.data);
  const a = document.createElement('a');
  a.href = url;
  a.download = uploaded.value.original_name;
  a.click();
  URL.revokeObjectURL(url);
}
</script>

<style scoped>
.mt16 {
  margin-top: 16px;
}

.mt12 {
  margin-top: 12px;
}

.perm-tag {
  margin: 0 4px 4px 0;
}
</style>
