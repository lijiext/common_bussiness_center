<template>
  <div class="page-container">
    <!-- 筛选区 -->
    <div class="filter-bar">
      <!-- 关键字：输入防抖自动查询（400ms 停顿后触发，见 utils/debounce.js） -->
      <el-input
        v-model="query.keyword"
        placeholder="客户名 / 联系人名"
        clearable
        style="width: 220px"
        @input="debouncedSearch"
        @clear="handleSearch"
      />
      <el-select v-model="query.status" placeholder="状态" clearable style="width: 120px" @change="handleSearch">
        <el-option v-for="(v, k) in STATUS_MAP" :key="k" :label="v.label" :value="k" />
      </el-select>
      <el-select v-model="query.level" placeholder="等级" clearable style="width: 110px" @change="handleSearch">
        <el-option v-for="(v, k) in LEVEL_MAP" :key="k" :label="v.label" :value="k" />
      </el-select>
      <!-- 负责人：远程搜索示例（输入触发 remote-method 调后端模糊查询）。
           需要用户查询权限，editor 看不到（后端数据权限也只会给自己的客户） -->
      <el-select
        v-permission="'system:user:list'"
        v-model="query.owner_id"
        placeholder="负责人（输入搜索）"
        clearable
        filterable
        remote
        :remote-method="searchOwners"
        :loading="ownerSearching"
        style="width: 180px"
        @change="handleSearch"
      >
        <el-option v-for="u in ownerOptions" :key="u.id" :label="u.nickname || u.username" :value="u.id" />
      </el-select>
      <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
      <el-button v-permission="'crm:customer:create'" type="success" :icon="Plus" @click="createVisible = true">
        新建客户
      </el-button>

      <div class="flex-spacer" />

      <!-- Excel 工具（utils/excel.js）：导出当前筛选结果 / 模板批量导入 -->
      <el-button :loading="exporting" @click="handleExport">
        <SvgIcon name="excel" size="16px" class="mr4" />导出 Excel
      </el-button>
      <el-button v-permission="'crm:customer:create'" :icon="Upload" @click="importVisible = true">
        导入 Excel
      </el-button>
    </div>

    <!-- 列表（owner_name / contact_count / last_followed_at 为后端多表联查字段）。
         列宽策略：短字段给固定 width，长文本列给 min-width 按比例分配剩余空间 -->
    <el-table v-loading="loading" :data="items" border stripe style="width: 100%">
      <el-table-column prop="id" label="ID" width="64" align="center" />
      <el-table-column label="客户名称" min-width="200" show-overflow-tooltip>
        <template #default="{ row }">
          <el-link type="primary" @click="router.push(`/crm/customer/${row.id}`)">
            {{ row.name }}
          </el-link>
        </template>
      </el-table-column>
      <el-table-column prop="industry" label="行业" min-width="90" show-overflow-tooltip />
      <el-table-column label="等级" width="64" align="center">
        <template #default="{ row }">
          <el-tag :type="LEVEL_MAP[row.level]?.type" effect="plain">{{ row.level }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="86" align="center">
        <template #default="{ row }">
          <el-tag :type="STATUS_MAP[row.status]?.type">
            {{ STATUS_MAP[row.status]?.label || row.status }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="owner_name" label="负责人" min-width="90" show-overflow-tooltip />
      <el-table-column prop="contact_count" label="联系人" width="72" align="center" />
      <el-table-column prop="follow_up_count" label="跟进" width="64" align="center" />
      <el-table-column label="最近跟进" width="160" align="center">
        <template #default="{ row }">{{ formatDateTime(row.last_followed_at) || '—' }}</template>
      </el-table-column>
      <el-table-column label="操作" width="120" align="center" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="router.push(`/crm/customer/${row.id}`)">详情</el-button>
          <el-button v-permission="'crm:customer:delete'" link type="danger" @click="handleDelete(row)">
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

    <!-- 新建客户（客户 + 主联系人一次创建，后端单事务落库） -->
    <el-dialog v-model="createVisible" title="新建客户" width="560px" @open="resetCreateForm">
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

    <!-- Excel 批量导入 -->
    <el-dialog v-model="importVisible" title="Excel 批量导入客户" width="520px">
      <div class="import-tips text-secondary">
        表头要求：<b>客户名称</b>（必填）、行业、等级(A/B/C)、来源。
        <el-link type="primary" @click="downloadTemplate">下载模板</el-link>
      </div>
      <input ref="importInput" type="file" accept=".xlsx,.xls" style="display: none" @change="handleImportFile" />
      <el-button class="mt12" :loading="importing" @click="importInput.click()">
        <SvgIcon name="excel" size="16px" class="mr4" />选择 Excel 文件
      </el-button>
      <div v-if="importResult" class="mt12">
        <el-alert
          :type="importResult.fail ? 'warning' : 'success'"
          :title="`导入完成：成功 ${importResult.ok} 条，失败 ${importResult.fail} 条`"
          :closable="false"
        />
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import { Search, Plus, Upload } from '@element-plus/icons-vue';
import { listCustomers, createCustomer, deleteCustomer } from '@/api/crm';
import { listUsers } from '@/api/user';
import { formatDateTime } from '@/utils/format';
import { debounce } from '@/utils/debounce';
import { exportToExcel, parseExcel } from '@/utils/excel';
import Pagination from '@/components/Pagination.vue';
import { STATUS_MAP, LEVEL_MAP } from './constants';

defineOptions({ name: 'CrmCustomerList' });

const router = useRouter();
const loading = ref(false);
const items = ref([]);
const total = ref(0);
const query = reactive({ page: 1, page_size: 20, keyword: '', status: '', level: '', owner_id: null });

function buildParams(overrides = {}) {
  return Object.fromEntries(
    Object.entries({ ...query, ...overrides }).filter(([, v]) => v !== '' && v != null)
  );
}

async function fetchList() {
  loading.value = true;
  try {
    const res = await listCustomers(buildParams());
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

// 防抖：输入停顿 400ms 才发请求，避免每个字符打一次后端
const debouncedSearch = debounce(handleSearch, 400);

async function handleDelete(row) {
  await ElMessageBox.confirm(`确认删除客户「${row.name}」？（软删除，历史数据保留）`, '提示', {
    type: 'warning'
  });
  await deleteCustomer(row.id);
  ElMessage.success('删除成功');
  fetchList();
}

// ---- 负责人远程搜索 ----
const ownerOptions = ref([]);
const ownerSearching = ref(false);

async function searchOwners(keyword) {
  if (!keyword) return;
  ownerSearching.value = true;
  try {
    const res = await listUsers({ page: 1, page_size: 20, keyword });
    ownerOptions.value = res.data.items;
  } finally {
    ownerSearching.value = false;
  }
}

// ---- Excel 导出：按当前筛选条件取全量（上限 1000 条），列定义与表格一致 ----
const exporting = ref(false);
const EXPORT_HEADERS = [
  { label: 'ID', key: 'id' },
  { label: '客户名称', key: 'name' },
  { label: '行业', key: 'industry' },
  { label: '等级', key: 'level' },
  { label: '状态', render: row => STATUS_MAP[row.status]?.label || row.status },
  { label: '来源', key: 'source' },
  { label: '负责人', key: 'owner_name' },
  { label: '联系人数', key: 'contact_count' },
  { label: '跟进次数', key: 'follow_up_count' },
  { label: '最近跟进', render: row => formatDateTime(row.last_followed_at) }
];

const EXPORT_MAX_ROWS = 5000; // 防止误导全库；更大数据量应由后端生成文件

async function handleExport() {
  exporting.value = true;
  try {
    // 后端分页上限 100（PAGE_SIZE_MAX），全量导出需逐页拉取
    const rows = [];
    for (let page = 1; rows.length < EXPORT_MAX_ROWS; page += 1) {
      const res = await listCustomers(buildParams({ page, page_size: 100 }));
      rows.push(...res.data.items);
      if (page * 100 >= res.data.total) break;
    }
    exportToExcel({
      headers: EXPORT_HEADERS,
      rows,
      filename: `客户列表_${new Date().toLocaleDateString('zh-CN')}.xlsx`
    });
  } finally {
    exporting.value = false;
  }
}

// ---- Excel 导入 ----
const importVisible = ref(false);
const importing = ref(false);
const importInput = ref();
const importResult = ref(null);

function downloadTemplate() {
  exportToExcel({
    headers: [
      { label: '客户名称', key: 'name' },
      { label: '行业', key: 'industry' },
      { label: '等级', key: 'level' },
      { label: '来源', key: 'source' }
    ],
    rows: [{ name: '示例科技有限公司', industry: '互联网', level: 'B', source: '展会' }],
    filename: '客户导入模板.xlsx'
  });
}

async function handleImportFile(event) {
  const file = event.target.files[0];
  if (!file) return;
  importing.value = true;
  importResult.value = null;
  try {
    const rows = await parseExcel(file);
    let ok = 0;
    let fail = 0;
    for (const row of rows) {
      const name = String(row['客户名称'] || '').trim();
      if (!name) {
        fail += 1;
        continue;
      }
      try {
        await createCustomer({
          name,
          industry: String(row['行业'] || ''),
          level: ['A', 'B', 'C'].includes(row['等级']) ? row['等级'] : 'C',
          source: String(row['来源'] || '')
        });
        ok += 1;
      } catch {
        fail += 1; // 单行失败不中断（如重名校验等业务错误）
      }
    }
    importResult.value = { ok, fail };
    if (ok) handleSearch();
  } catch (e) {
    ElMessage.error(e.message);
  } finally {
    importing.value = false;
    event.target.value = '';
  }
}

// ---- 新建 ----
const createVisible = ref(false);
const creating = ref(false);
const createFormRef = ref();
const createForm = reactive({});
const createRules = {
  name: [{ required: true, message: '请输入客户名称', trigger: 'blur' }]
};

function resetCreateForm() {
  Object.assign(createForm, {
    name: '',
    industry: '',
    level: 'C',
    source: '',
    contact: { name: '', title: '', phone: '' }
  });
}
resetCreateForm();

async function submitCreate() {
  await createFormRef.value.validate();
  creating.value = true;
  try {
    await createCustomer({
      name: createForm.name,
      industry: createForm.industry,
      level: createForm.level,
      source: createForm.source,
      contacts: createForm.contact.name ? [{ ...createForm.contact, is_primary: true }] : []
    });
    ElMessage.success('创建成功');
    createVisible.value = false;
    handleSearch();
  } finally {
    creating.value = false;
  }
}

onMounted(fetchList);
</script>

<style scoped>
.flex-spacer {
  flex: 1;
}

.mr4 {
  margin-right: 4px;
}

.mt12 {
  margin-top: 12px;
}

.import-tips {
  line-height: 1.8;
}
</style>
