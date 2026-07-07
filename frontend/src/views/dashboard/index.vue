<template>
  <div class="page-container">
    <el-card shadow="never">
      <h3 style="margin-top: 0">👋 {{ greeting }}，{{ userStore.nickname }}</h3>
      <div class="text-secondary">
        角色：{{ userStore.roles.join('、') }} ·
        本模板已内置认证、权限、审计、分页、文件、CRM 业务示例，代码即文档。
      </div>
    </el-card>

    <!-- CRM 概览（消费后端 group by 统计接口） -->
    <el-row :gutter="16" class="mt16">
      <el-col v-for="card in statusCards" :key="card.status" :xs="12" :sm="6">
        <el-card shadow="hover">
          <div class="text-secondary">{{ card.label }}客户</div>
          <div class="stat-value">{{ card.count }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="mt16">
      <template #header>
        <SvgIcon name="money" size="16px" class="mr6" />销售业绩排行（按负责人统计：JOIN + GROUP BY 示例）
      </template>
      <el-table :data="stats?.by_owner || []" stripe>
        <el-table-column type="index" label="#" width="60" align="center" />
        <el-table-column prop="owner_name" label="负责人" />
        <el-table-column prop="customer_count" label="客户数" align="center" />
        <el-table-column prop="won_count" label="成交数" align="center" />
        <el-table-column prop="follow_up_count" label="跟进次数" align="center" />
        <el-table-column label="成交率" align="center">
          <template #default="{ row }">
            <el-progress
              :percentage="row.customer_count ? Math.round((row.won_count / row.customer_count) * 100) : 0"
            />
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue';
import { useUserStore } from '@/stores/user';
import { getCustomerStats } from '@/api/crm';
import { STATUS_MAP } from '@/views/crm/customer/constants';

// keep-alive 缓存要求组件 name 与路由 name 一致
defineOptions({ name: 'Dashboard' });

const userStore = useUserStore();
const stats = ref(null);

const greeting = computed(() => {
  const hour = new Date().getHours();
  if (hour < 12) return '上午好';
  if (hour < 18) return '下午好';
  return '晚上好';
});

const statusCards = computed(() => {
  const counts = Object.fromEntries((stats.value?.by_status || []).map(s => [s.status, s.count]));
  return Object.entries(STATUS_MAP).map(([status, v]) => ({
    status,
    label: v.label,
    count: counts[status] || 0
  }));
});

onMounted(async () => {
  const res = await getCustomerStats();
  stats.value = res.data;
});
</script>

<style lang="scss" scoped>
.mt16 {
  margin-top: 16px;
}

.stat-value {
  font-size: 26px;
  font-weight: 600;
  margin-top: 4px;
}

.mr6 {
  margin-right: 6px;
}
</style>
