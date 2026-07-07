<template>
  <div class="page-container">
    <div class="filter-bar">
      <el-input
        v-model="query.keyword"
        placeholder="用户名 / 昵称 / 邮箱"
        clearable
        style="width: 220px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      />
      <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
      <el-button v-permission="'system:user:create'" type="success" :icon="Plus" @click="openDialog()">
        新建用户
      </el-button>
    </div>

    <el-table v-loading="loading" :data="items" border stripe style="width: 100%">
      <el-table-column prop="id" label="ID" width="64" align="center" />
      <el-table-column prop="username" label="用户名" min-width="110" show-overflow-tooltip />
      <el-table-column prop="nickname" label="昵称" min-width="100" show-overflow-tooltip />
      <el-table-column prop="email" label="邮箱" min-width="170" show-overflow-tooltip />
      <el-table-column label="角色" min-width="130">
        <template #default="{ row }">
          <el-tag v-for="role in row.roles" :key="role.id" class="mr4" effect="plain">
            {{ role.name }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="78" align="center">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'">
            {{ row.is_active ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="最近登录" width="160" align="center">
        <template #default="{ row }">{{ formatDateTime(row.last_login_at) || '—' }}</template>
      </el-table-column>
      <el-table-column label="操作" width="120" align="center" fixed="right">
        <template #default="{ row }">
          <el-button v-permission="'system:user:update'" link type="primary" @click="openDialog(row)">
            编辑
          </el-button>
          <el-button v-permission="'system:user:delete'" link type="danger" @click="handleDelete(row)">
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <Pagination
      v-model:page="query.page"
      v-model:page-size="query.page_size"
      :total="total"
      @change="fetchList"
    />

    <!-- 新建/编辑共用一个对话框：editingId 区分两种模式 -->
    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑用户' : '新建用户'" width="520px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" :disabled="!!editingId" placeholder="字母/数字/下划线" />
        </el-form-item>
        <el-form-item :label="editingId ? '重置密码' : '密码'" prop="password">
          <el-input
            v-model="form.password"
            type="password"
            show-password
            :placeholder="editingId ? '留空则不修改' : '至少 8 位'"
          />
        </el-form-item>
        <el-form-item label="昵称">
          <el-input v-model="form.nickname" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="form.email" />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="form.role_ids" multiple style="width: 100%">
            <el-option v-for="role in roles" :key="role.id" :label="role.name" :value="role.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.is_active" active-text="启用" inactive-text="禁用" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { Search, Plus } from '@element-plus/icons-vue';
import { listUsers, createUser, updateUser, deleteUser } from '@/api/user';
import { listRoles } from '@/api/role';
import { formatDateTime } from '@/utils/format';
import Pagination from '@/components/Pagination.vue';

defineOptions({ name: 'SystemUser' });

const loading = ref(false);
const items = ref([]);
const total = ref(0);
const roles = ref([]);
const query = reactive({ page: 1, page_size: 20, keyword: '' });

async function fetchList() {
  loading.value = true;
  try {
    const params = Object.fromEntries(Object.entries(query).filter(([, v]) => v !== ''));
    const res = await listUsers(params);
    items.value = res.data.items;
    total.value = res.data.total;
  } finally {
    loading.value = false;
  }
}

function handleSearch() {
  query.page = 1;
  fetchList();
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`确认删除用户「${row.username}」？`, '提示', { type: 'warning' });
  await deleteUser(row.id);
  ElMessage.success('删除成功');
  fetchList();
}

// ---- 新建/编辑 ----
const dialogVisible = ref(false);
const saving = ref(false);
const editingId = ref(null);
const formRef = ref();
const form = reactive({});
const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { pattern: /^[a-zA-Z0-9_]{2,50}$/, message: '2-50 位字母/数字/下划线', trigger: 'blur' }
  ],
  password: [
    {
      validator: (rule, value, callback) => {
        // 新建必填；编辑留空表示不修改
        if (!editingId.value && !value) return callback(new Error('请输入密码'));
        if (value && value.length < 8) return callback(new Error('至少 8 位'));
        callback();
      },
      trigger: 'blur'
    }
  ]
};

function openDialog(row) {
  editingId.value = row?.id || null;
  Object.assign(form, {
    username: row?.username || '',
    password: '',
    nickname: row?.nickname || '',
    email: row?.email || '',
    role_ids: row ? row.roles.map(r => r.id) : [],
    is_active: row ? row.is_active : true
  });
  dialogVisible.value = true;
}

async function submit() {
  await formRef.value.validate();
  saving.value = true;
  try {
    if (editingId.value) {
      const payload = { ...form };
      delete payload.username; // 用户名不可改
      if (!payload.password) delete payload.password;
      if (!payload.email) delete payload.email;
      await updateUser(editingId.value, payload);
    } else {
      await createUser({ ...form, email: form.email || null });
    }
    ElMessage.success('保存成功');
    dialogVisible.value = false;
    fetchList();
  } finally {
    saving.value = false;
  }
}

onMounted(async () => {
  fetchList();
  // 角色下拉需要全量：企业内角色数量有限，一页 100 足够
  const res = await listRoles({ page: 1, page_size: 100 });
  roles.value = res.data.items;
});
</script>

<style scoped>
.mr4 {
  margin-right: 4px;
}
</style>
