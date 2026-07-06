<template>
  <div class="app-container">
    <!-- 统计卡片：按状态汇总 -->
    <el-row :gutter="16" class="stats-row">
      <el-col v-for="item in statCards" :key="item.status" :xs="12" :sm="6">
        <el-card shadow="never">
          <div class="stat-label">{{ item.label }}</div>
          <div class="stat-value">{{ item.count }}</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 筛选区 -->
    <div class="filter-container">
      <el-input
        v-model="query.keyword"
        placeholder="客户名 / 联系人名"
        clearable
        style="width: 220px"
        class="filter-item"
        @keyup.enter="handleSearch"
      />
      <el-select v-model="query.status" placeholder="状态" clearable style="width: 130px" class="filter-item">
        <el-option v-for="(v, k) in STATUS_MAP" :key="k" :label="v.label" :value="k" />
      </el-select>
      <el-select v-model="query.level" placeholder="等级" clearable style="width: 130px" class="filter-item">
        <el-option v-for="(v, k) in LEVEL_MAP" :key="k" :label="v.label" :value="k" />
      </el-select>
      <el-button type="primary" class="filter-item" @click="handleSearch">查询</el-button>
      <el-button type="success" class="filter-item" @click="openCreate">新建客户</el-button>
    </div>

    <!-- 列表：owner_name / contact_count / last_followed_at 均为后端多表联查字段 -->
    <el-table v-loading="loading" :data="items" border stripe style="width: 100%">
      <el-table-column prop="id" label="ID" width="70" align="center" />
      <el-table-column label="客户名称" min-width="200">
        <template #default="{ row }">
          <el-link type="primary" @click="goDetail(row.id)">{{ row.name }}</el-link>
        </template>
      </el-table-column>
      <el-table-column prop="industry" label="行业" width="110" />
      <el-table-column label="等级" width="80" align="center">
        <template #default="{ row }">
          <el-tag :type="LEVEL_MAP[row.level]?.type" effect="plain">{{ row.level }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="STATUS_MAP[row.status]?.type">{{ STATUS_MAP[row.status]?.label || row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="owner_name" label="负责人" width="110" />
      <el-table-column prop="contact_count" label="联系人数" width="90" align="center" />
      <el-table-column prop="follow_up_count" label="跟进次数" width="90" align="center" />
      <el-table-column label="最近跟进" width="170">
        <template #default="{ row }">
          {{ formatTime(row.last_followed_at) || '—' }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="150" align="center">
        <template #default="{ row }">
          <el-button link type="primary" @click="goDetail(row.id)">详情</el-button>
          <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination
      v-model:current-page="query.page"
      v-model:page-size="query.page_size"
      :total="total"
      :page-sizes="[10, 20, 50]"
      layout="total, sizes, prev, pager, next"
      class="pagination"
      @size-change="fetchList"
      @current-change="fetchList"
    />

    <!-- 新建客户对话框（客户 + 主联系人一次创建，对应后端单事务） -->
    <el-dialog v-model="createVisible" title="新建客户" width="560px">
      <el-form ref="createFormRef" :model="createForm" :rules="createRules" label-width="90px">
        <el-form-item label="客户名称" prop="name">
          <el-input v-model="createForm.name" placeholder="公司全称" />
        </el-form-item>
        <el-form-item label="行业">
          <el-input v-model="createForm.industry" />
        </el-form-item>
        <el-form-item label="等级">
          <el-radio-group v-model="createForm.level">
            <el-radio-button v-for="(v, k) in LEVEL_MAP" :key="k" :value="k">{{ k }}</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="来源">
          <el-input v-model="createForm.source" placeholder="如：展会 / 官网表单" />
        </el-form-item>
        <el-divider content-position="left">主联系人（选填）</el-divider>
        <el-form-item label="姓名">
          <el-input v-model="createForm.contact.name" />
        </el-form-item>
        <el-form-item label="职位">
          <el-input v-model="createForm.contact.title" />
        </el-form-item>
        <el-form-item label="电话">
          <el-input v-model="createForm.contact.phone" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="submitCreate">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import { listCustomers, createCustomer, deleteCustomer, getCustomerStats } from '@/api/crm';
import { STATUS_MAP, LEVEL_MAP } from './constants';

defineOptions({ name: 'CrmCustomerList' });

const router = useRouter();
const loading = ref(false);
const items = ref([]);
const total = ref(0);
const stats = ref(null);

const query = reactive({ page: 1, page_size: 20, keyword: '', status: '', level: '' });

const statCards = computed(() => {
  const counts = Object.fromEntries((stats.value?.by_status || []).map(s => [s.status, s.count]));
  return Object.entries(STATUS_MAP).map(([status, v]) => ({
    status, label: v.label, count: counts[status] || 0
  }));
});

function formatTime(value) {
  if (!value) return '';
  // 后端存 UTC，展示转本地时区
  return new Date(value + 'Z').toLocaleString('zh-CN', { hour12: false });
}

async function fetchList() {
  loading.value = true;
  try {
    const params = Object.fromEntries(Object.entries(query).filter(([, v]) => v !== '' && v != null));
    const res = await listCustomers(params);
    items.value = res.data.items;
    total.value = res.data.total;
  } finally {
    loading.value = false;
  }
}

async function fetchStats() {
  const res = await getCustomerStats();
  stats.value = res.data;
}

function handleSearch() {
  query.page = 1;
  fetchList();
}

function goDetail(id) {
  router.push(`/crm/customer/${id}`);
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`确认删除客户「${row.name}」？（软删除，历史数据保留）`, '提示', { type: 'warning' });
  await deleteCustomer(row.id);
  ElMessage.success('删除成功');
  fetchList();
  fetchStats();
}

// ---- 新建 ----
const createVisible = ref(false);
const creating = ref(false);
const createFormRef = ref();
const emptyForm = () => ({
  name: '', industry: '', level: 'C', source: '',
  contact: { name: '', title: '', phone: '' }
});
const createForm = reactive(emptyForm());
const createRules = {
  name: [{ required: true, message: '请输入客户名称', trigger: 'blur' }]
};

function openCreate() {
  Object.assign(createForm, emptyForm());
  createVisible.value = true;
}

async function submitCreate() {
  await createFormRef.value.validate();
  creating.value = true;
  try {
    const payload = {
      name: createForm.name,
      industry: createForm.industry,
      level: createForm.level,
      source: createForm.source,
      contacts: createForm.contact.name
        ? [{ ...createForm.contact, is_primary: true }]
        : []
    };
    await createCustomer(payload);
    ElMessage.success('创建成功');
    createVisible.value = false;
    handleSearch();
    fetchStats();
  } finally {
    creating.value = false;
  }
}

onMounted(() => {
  fetchList();
  fetchStats();
});
</script>

<style scoped>
.stats-row {
  margin-bottom: 16px;
}
.stat-label {
  color: #909399;
  font-size: 13px;
}
.stat-value {
  font-size: 26px;
  font-weight: 600;
  margin-top: 4px;
}
.filter-container {
  margin-bottom: 12px;
}
.filter-item {
  margin-right: 8px;
}
.pagination {
  margin-top: 16px;
  justify-content: flex-end;
}
</style>
