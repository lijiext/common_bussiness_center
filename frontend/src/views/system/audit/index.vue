<template>
  <div class="page-container">
    <div class="filter-bar">
      <el-input
        v-model="query.username"
        placeholder="操作人"
        clearable
        style="width: 150px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      />
      <el-input
        v-model="query.path"
        placeholder="接口路径"
        clearable
        style="width: 200px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      />
      <el-select v-model="query.method" placeholder="方法" clearable style="width: 120px">
        <el-option v-for="m in ['POST', 'PUT', 'PATCH', 'DELETE']" :key="m" :label="m" :value="m" />
      </el-select>
      <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
    </div>

    <el-table v-loading="loading" :data="items" border stripe style="width: 100%">
      <el-table-column prop="id" label="ID" width="60" align="center" />
      <el-table-column label="时间" width="150" align="center">
        <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column prop="username" label="操作人" width="120" show-overflow-tooltip>
        <template #default="{ row }">{{ row.username || '（未登录）' }}</template>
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
import { Search } from '@element-plus/icons-vue';
import { listAuditLogs } from '@/api/audit';
import { formatDateTime } from '@/utils/format';
import Pagination from '@/components/Pagination.vue';

defineOptions({ name: 'SystemAudit' });

const loading = ref(false);
const items = ref([]);
const total = ref(0);
const query = reactive({ page: 1, page_size: 20, username: '', path: '', method: '' });

function methodType(method) {
  return { POST: 'primary', PUT: 'warning', PATCH: 'warning', DELETE: 'danger' }[method] || 'info';
}

async function fetchList() {
  loading.value = true;
  try {
    const params = Object.fromEntries(Object.entries(query).filter(([, v]) => v !== ''));
    const res = await listAuditLogs(params);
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

onMounted(fetchList);
</script>
