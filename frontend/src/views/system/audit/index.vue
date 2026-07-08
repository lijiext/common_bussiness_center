<template>
  <div class="page-container">
    <div class="filter-bar">
      <!-- 时间范围：本地时区选择，构建参数时转 UTC ISO 与后端存储对齐 -->
      <el-date-picker
        v-model="timeRange"
        type="datetimerange"
        range-separator="至"
        start-placeholder="开始时间"
        end-placeholder="结束时间"
        :shortcuts="TIME_SHORTCUTS"
        style="width: 360px"
        @change="handleSearch"
      />
      <el-input
        v-model="query.username"
        placeholder="操作人"
        clearable
        style="width: 130px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      />
      <el-input
        v-model="query.action"
        placeholder="操作（如 登录）"
        clearable
        style="width: 150px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      />
      <el-select v-model="query.method" placeholder="方法" clearable style="width: 110px" @change="handleSearch">
        <el-option v-for="m in ['POST', 'PUT', 'PATCH', 'DELETE']" :key="m" :label="m" :value="m" />
      </el-select>
      <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>

      <div class="flex-spacer" />

      <el-button :loading="exporting" :icon="Download" @click="handleExport">导出 CSV</el-button>
    </div>

    <el-table v-loading="loading" :data="items" border stripe style="width: 100%">
      <el-table-column prop="id" label="ID" width="60" align="center" />
      <el-table-column label="时间" width="150" align="center">
        <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column prop="username" label="操作人" width="90" show-overflow-tooltip>
        <template #default="{ row }">{{ row.username || '—' }}</template>
      </el-table-column>
      <el-table-column prop="action" label="操作" min-width="110" show-overflow-tooltip />
      <el-table-column prop="method" label="方法" width="90" align="center">
        <template #default="{ row }">
          <el-tag :type="methodType(row.method)" effect="plain" size="small">{{ row.method }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="path" label="路径" min-width="150" show-overflow-tooltip />
      <el-table-column prop="params" label="参数（已脱敏）" min-width="150" show-overflow-tooltip />
      <el-table-column prop="ip" label="IP" width="110" show-overflow-tooltip />
      <el-table-column label="状态" width="66" align="center">
        <template #default="{ row }">
          <el-tag :type="row.status_code < 400 ? 'success' : 'danger'" size="small">
            {{ row.status_code }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="duration_ms" label="耗时" width="74" align="center">
        <template #default="{ row }">{{ row.duration_ms }}ms</template>
      </el-table-column>
    </el-table>

    <Pagination
      v-model:page="query.page"
      v-model:page-size="query.page_size"
      :total="total"
      @change="fetchList"
    />
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue';
import { Search, Download } from '@element-plus/icons-vue';
import { listAuditLogs, exportAuditLogs } from '@/api/audit';
import { formatDateTime } from '@/utils/format';
import Pagination from '@/components/Pagination.vue';

defineOptions({ name: 'SystemAudit' });

const loading = ref(false);
const items = ref([]);
const total = ref(0);
const timeRange = ref(null); // [Date, Date] | null
const query = reactive({ page: 1, page_size: 20, username: '', action: '', method: '' });

const TIME_SHORTCUTS = [
  { text: '今天', value: () => [new Date(new Date().setHours(0, 0, 0, 0)), new Date()] },
  { text: '近 24 小时', value: () => [new Date(Date.now() - 24 * 3600 * 1000), new Date()] },
  { text: '近 7 天', value: () => [new Date(Date.now() - 7 * 24 * 3600 * 1000), new Date()] }
];

function methodType(method) {
  return { POST: 'primary', PUT: 'warning', PATCH: 'warning', DELETE: 'danger' }[method] || 'info';
}

/** 列表与导出共用：空值剔除 + 本地时间 → UTC ISO */
function buildParams(extra = {}) {
  const params = Object.fromEntries(
    Object.entries({ ...query, ...extra }).filter(([, v]) => v !== '' && v != null)
  );
  if (timeRange.value?.[0]) {
    params.start_time = timeRange.value[0].toISOString();
    params.end_time = timeRange.value[1].toISOString();
  }
  return params;
}

async function fetchList() {
  loading.value = true;
  try {
    const res = await listAuditLogs(buildParams());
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

// ---- CSV 导出：后端按筛选条件生成（上限 1 万条），blob 触发浏览器下载 ----
const exporting = ref(false);

async function handleExport() {
  exporting.value = true;
  try {
    const res = await exportAuditLogs(buildParams({ page: undefined, page_size: undefined }));
    // 文件名取自后端 Content-Disposition，取不到时兜底
    const disposition = res.headers['content-disposition'] || '';
    const filename = disposition.match(/filename=([^;]+)/)?.[1] || 'audit-logs.csv';
    const url = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  } finally {
    exporting.value = false;
  }
}

onMounted(fetchList);
</script>

<style scoped>
.flex-spacer {
  flex: 1;
}
</style>
