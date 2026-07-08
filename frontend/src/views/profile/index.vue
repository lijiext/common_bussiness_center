<template>
  <div class="page-container">
    <el-row :gutter="16">
      <el-col :md="10" :xs="24">
        <el-card shadow="never">
          <template #header>个人信息</template>

          <!-- 头像 + 昵称 + 角色：居中信息头，避免 descriptions 标签列被长内容挤压 -->
          <div class="profile-head">
            <el-avatar :size="72" class="profile-avatar">{{ userStore.nickname.slice(0, 1) }}</el-avatar>
            <div class="profile-name">{{ userStore.nickname }}</div>
            <div>
              <el-tag v-for="role in userStore.roles" :key="role" type="primary" effect="plain" class="mr4">
                {{ role }}
              </el-tag>
            </div>
          </div>

          <el-divider content-position="left">
            权限点（{{ userStore.perms.length }}）
            <span v-if="userStore.roles.includes('admin')" class="text-secondary">· admin 拥有全部权限</span>
          </el-divider>
          <!-- 按模块分组展示（权限编码为 模块:资源:动作，取第一段分组；组内省略模块前缀） -->
          <div v-for="group in groupedPerms" :key="group.module" class="perm-group">
            <div class="perm-group-title">
              {{ group.label }}
              <span class="text-secondary">（{{ group.perms.length }}）</span>
            </div>
            <div class="perm-list">
              <el-tag v-for="perm in group.perms" :key="perm" size="small" effect="plain" class="perm-tag">
                {{ perm.slice(group.module.length + 1) }}
              </el-tag>
            </div>
          </div>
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
import { computed, reactive, ref } from 'vue';
import { ElMessage } from 'element-plus';
import { useUserStore } from '@/stores/user';
import { changePassword } from '@/api/auth';
import { uploadFile, downloadFile } from '@/api/file';
import { formatFileSize } from '@/utils/format';

defineOptions({ name: 'Profile' });

const userStore = useUserStore();

// ---- 权限点按模块分组 ----
// 模块中文名与后端 scripts/seed.py 的 module 字段对应，新模块未配映射时回退显示编码
const MODULE_LABELS = { system: '系统管理', crm: '客户管理', common: '通用能力' };

const groupedPerms = computed(() => {
  const groups = {};
  for (const perm of userStore.perms) {
    const module = perm.split(':')[0];
    (groups[module] ??= []).push(perm);
  }
  return Object.entries(groups).map(([module, perms]) => ({
    module,
    label: MODULE_LABELS[module] || module,
    perms
  }));
});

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

.mr4 {
  margin-right: 4px;
}

.profile-head {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 8px 0 16px;
}

.profile-avatar {
  font-size: 28px;
  background: var(--el-color-primary);
  color: #fff;
}

.profile-name {
  font-size: 18px;
  font-weight: 600;
}

.perm-group {
  margin-bottom: 12px;
}

.perm-group-title {
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 6px;
}

.perm-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.perm-tag {
  margin: 0;
}
</style>
