<template>
  <div class="page-container">
    <div class="filter-bar">
      <el-input
        v-model="query.keyword"
        placeholder="角色编码 / 名称"
        clearable
        style="width: 200px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      />
      <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
      <el-button v-permission="'system:role:create'" type="success" :icon="Plus" @click="openDialog()">
        新建角色
      </el-button>
    </div>

    <el-table v-loading="loading" :data="items" border stripe style="width: 100%">
      <el-table-column prop="id" label="ID" width="64" align="center" />
      <el-table-column prop="code" label="编码" width="110" />
      <el-table-column prop="name" label="名称" width="130" show-overflow-tooltip />
      <el-table-column prop="description" label="描述" min-width="160" show-overflow-tooltip />
      <el-table-column label="权限点" min-width="260">
        <template #default="{ row }">
          <template v-if="row.code === 'admin'">
            <el-tag type="danger" effect="plain">全部权限</el-tag>
          </template>
          <template v-else>
            <el-tag v-for="perm in row.permissions.slice(0, 4)" :key="perm.id" class="perm-tag" effect="plain">
              {{ perm.name }}
            </el-tag>
            <span v-if="row.permissions.length > 4" class="text-secondary">
              等 {{ row.permissions.length }} 项
            </span>
          </template>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="120" align="center" fixed="right">
        <template #default="{ row }">
          <el-button v-permission="'system:role:update'" link type="primary" @click="openDialog(row)">
            编辑
          </el-button>
          <el-button
            v-if="row.code !== 'admin'"
            v-permission="'system:role:delete'"
            link
            type="danger"
            @click="handleDelete(row)"
          >删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <Pagination
      v-model:page="query.page"
      v-model:page-size="query.page_size"
      :total="total"
      @change="fetchList"
    />

    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑角色' : '新建角色'" width="600px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="编码" prop="code">
          <el-input v-model="form.code" :disabled="!!editingId" placeholder="小写字母/数字/下划线，如 sales" />
        </el-form-item>
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" />
        </el-form-item>
        <el-form-item label="权限点">
          <!-- 按模块分组勾选；大类名本身就是"全选"复选框（部分勾选时显示半选态） -->
          <div v-for="(perms, module) in groupedPermissions" :key="module" class="perm-group">
            <el-checkbox
              :model-value="moduleChecked(perms)"
              :indeterminate="moduleIndeterminate(perms)"
              class="module-check"
              @change="toggleModule(perms, $event)"
            >
              <span class="module-name">{{ module }}</span>
              <span class="text-secondary">（{{ checkedCount(perms) }}/{{ perms.length }}）</span>
            </el-checkbox>
            <el-checkbox-group v-model="form.permission_ids" class="perm-items">
              <el-checkbox v-for="perm in perms" :key="perm.id" :value="perm.id">
                {{ perm.name }}
              </el-checkbox>
            </el-checkbox-group>
          </div>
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
import { computed, onMounted, reactive, ref } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { Search, Plus } from '@element-plus/icons-vue';
import { listRoles, listPermissions, createRole, updateRole, deleteRole } from '@/api/role';
import Pagination from '@/components/Pagination.vue';

defineOptions({ name: 'SystemRole' });

const loading = ref(false);
const items = ref([]);
const total = ref(0);
const permissions = ref([]);
const query = reactive({ page: 1, page_size: 20, keyword: '' });

// computed 派生：权限点按 module 字段分组展示
const groupedPermissions = computed(() => {
  const groups = {};
  for (const perm of permissions.value) {
    (groups[perm.module || '其他'] ??= []).push(perm);
  }
  return groups;
});

async function fetchList() {
  loading.value = true;
  try {
    const params = Object.fromEntries(Object.entries(query).filter(([, v]) => v !== ''));
    const res = await listRoles(params);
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
  await ElMessageBox.confirm(`确认删除角色「${row.name}」？`, '提示', { type: 'warning' });
  await deleteRole(row.id); // 角色下有用户时后端会拒绝并提示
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
  code: [
    { required: true, message: '请输入编码', trigger: 'blur' },
    { pattern: /^[a-z0-9_]{2,50}$/, message: '小写字母/数字/下划线', trigger: 'blur' }
  ],
  name: [{ required: true, message: '请输入名称', trigger: 'blur' }]
};

function openDialog(row) {
  editingId.value = row?.id || null;
  Object.assign(form, {
    code: row?.code || '',
    name: row?.name || '',
    description: row?.description || '',
    permission_ids: row ? row.permissions.map(p => p.id) : []
  });
  dialogVisible.value = true;
}

// ---- 大类快捷全选：勾选状态由"该组已选数量"派生，切换时批量增删该组 id ----
function checkedCount(perms) {
  return perms.filter(p => form.permission_ids.includes(p.id)).length;
}

function moduleChecked(perms) {
  return checkedCount(perms) === perms.length;
}

function moduleIndeterminate(perms) {
  const n = checkedCount(perms);
  return n > 0 && n < perms.length;
}

function toggleModule(perms, checked) {
  const ids = perms.map(p => p.id);
  const others = form.permission_ids.filter(id => !ids.includes(id));
  form.permission_ids = checked ? [...others, ...ids] : others;
}

async function submit() {
  await formRef.value.validate();
  saving.value = true;
  try {
    if (editingId.value) {
      const { code, ...payload } = form; // eslint-disable-line no-unused-vars
      await updateRole(editingId.value, payload);
    } else {
      await createRole({ ...form });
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
  const res = await listPermissions();
  permissions.value = res.data;
});
</script>

<style scoped>
.perm-tag {
  margin: 0 4px 4px 0;
}

.perm-group {
  width: 100%;
  margin-bottom: 6px;
  padding: 6px 10px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 4px;
}

.module-check {
  display: flex;
  align-items: center;
}

.module-name {
  font-weight: 600;
}

.perm-items {
  padding-left: 22px;
}
</style>
