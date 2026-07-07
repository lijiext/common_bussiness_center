<template>
  <div v-loading="loading" class="page-container">
    <template v-if="customer">
      <!-- 基本信息 -->
      <el-card shadow="never" class="section">
        <template #header>
          <div class="card-header">
            <span class="title">{{ customer.name }}</span>
            <div>
              <el-tag :type="LEVEL_MAP[customer.level]?.type" effect="plain" class="mr8">
                {{ customer.level }} 级
              </el-tag>
              <el-tag :type="STATUS_MAP[customer.status]?.type" class="mr8">
                {{ STATUS_MAP[customer.status]?.label }}
              </el-tag>
              <el-button
                v-permission="'crm:customer:update'"
                size="small"
                :icon="EditPen"
                @click="editVisible = true"
              >编辑资料</el-button>
            </div>
          </div>
        </template>

        <el-descriptions :column="3" border>
          <el-descriptions-item label="行业">{{ customer.industry || '—' }}</el-descriptions-item>
          <el-descriptions-item label="来源">{{ customer.source || '—' }}</el-descriptions-item>
          <el-descriptions-item label="负责人">{{ customer.owner_name }}</el-descriptions-item>
          <el-descriptions-item label="年营收（万元）">
            {{ customer.annual_revenue ?? '—' }}
          </el-descriptions-item>
          <el-descriptions-item label="地址" :span="2">{{ customer.address || '—' }}</el-descriptions-item>
          <el-descriptions-item label="备注" :span="3">{{ customer.remark || '—' }}</el-descriptions-item>
        </el-descriptions>

        <div class="mt12">
          <span class="text-secondary">状态流转：</span>
          <!-- 非法流转（如 已成交→潜在）由后端状态机拦截，前端不重复实现（单一事实来源） -->
          <el-button
            v-for="(v, k) in STATUS_MAP"
            :key="k"
            v-permission="'crm:customer:update'"
            :type="customer.status === k ? v.type : 'default'"
            :disabled="customer.status === k"
            size="small"
            @click="changeStatus(k)"
          >
            {{ v.label }}
          </el-button>
        </div>
      </el-card>

      <el-row :gutter="16">
        <!-- 联系人 -->
        <el-col :md="10" :xs="24">
          <el-card shadow="never" class="section">
            <template #header>
              <div class="card-header">
                <span>联系人（{{ customer.contacts.length }}）</span>
                <el-button
                  v-permission="'crm:customer:update'"
                  type="primary"
                  size="small"
                  :icon="Plus"
                  @click="contactVisible = true"
                >新增</el-button>
              </div>
            </template>
            <el-table :data="customer.contacts" size="small">
              <el-table-column label="姓名" width="110">
                <template #default="{ row }">
                  {{ row.name }}
                  <el-tag v-if="row.is_primary" size="small" type="success">主</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="title" label="职位" width="100" />
              <el-table-column prop="phone" label="电话" />
              <el-table-column prop="email" label="邮箱" show-overflow-tooltip />
            </el-table>
          </el-card>
        </el-col>

        <!-- 跟进时间线 -->
        <el-col :md="14" :xs="24">
          <el-card shadow="never" class="section">
            <template #header>
              <div class="card-header">
                <span>跟进记录（{{ customer.follow_ups.length }}）</span>
                <el-button
                  v-permission="'crm:customer:follow'"
                  type="primary"
                  size="small"
                  :icon="EditPen"
                  @click="followVisible = true"
                >写跟进</el-button>
              </div>
            </template>
            <el-timeline v-if="customer.follow_ups.length">
              <el-timeline-item
                v-for="f in customer.follow_ups"
                :key="f.id"
                :timestamp="`${formatDateTime(f.followed_at)} · ${f.user_name} · ${FOLLOW_TYPE_MAP[f.type] || f.type}`"
                placement="top"
              >
                <div>{{ f.content }}</div>
                <div v-if="f.next_plan" class="text-secondary">下一步：{{ f.next_plan }}</div>
              </el-timeline-item>
            </el-timeline>
            <el-empty v-else description="暂无跟进记录" :image-size="60" />
          </el-card>
        </el-col>
      </el-row>

      <!-- 编辑客户资料（与列表页新建共用一个表单组件） -->
      <CustomerFormDialog v-model="editVisible" :customer="customer" @saved="fetchDetail" />

      <!-- 新增联系人对话框：ContactForm 抽成子组件演示 defineModel + emit（组件通信示例） -->
      <ContactFormDialog v-model="contactVisible" :customer-id="customerId" @saved="fetchDetail" />

      <!-- 写跟进 -->
      <el-dialog v-model="followVisible" title="写跟进" width="520px">
        <el-form :model="followForm" label-width="80px">
          <el-form-item label="跟进方式">
            <el-radio-group v-model="followForm.type">
              <el-radio-button v-for="(label, k) in FOLLOW_TYPE_MAP" :key="k" :value="k">
                {{ label }}
              </el-radio-button>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="跟进内容" required>
            <el-input
              v-model="followForm.content"
              type="textarea"
              :rows="4"
              placeholder="沟通要点、客户反馈…"
            />
          </el-form-item>
          <el-form-item label="下一步">
            <el-input v-model="followForm.next_plan" placeholder="如：下周出报价方案" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="followVisible = false">取消</el-button>
          <el-button type="primary" @click="submitFollowUp">保存</el-button>
        </template>
      </el-dialog>
    </template>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue';
import { useRoute } from 'vue-router';
import { ElMessage } from 'element-plus';
import { Plus, EditPen } from '@element-plus/icons-vue';
import { getCustomer, updateCustomer, addFollowUp } from '@/api/crm';
import { formatDateTime } from '@/utils/format';
import { STATUS_MAP, LEVEL_MAP, FOLLOW_TYPE_MAP } from './constants';
import ContactFormDialog from './components/ContactFormDialog.vue';
import CustomerFormDialog from './components/CustomerFormDialog.vue';

// 详情页不缓存（meta.noCache 也可以，这里保持组件名与路由名一致即可被 tagsView 管理）
defineOptions({ name: 'CrmCustomerDetail' });

const route = useRoute();
const customerId = Number(route.params.id);
const loading = ref(false);
const customer = ref(null);

async function fetchDetail() {
  loading.value = true;
  try {
    const res = await getCustomer(customerId);
    customer.value = res.data;
  } finally {
    loading.value = false;
  }
}

async function changeStatus(status) {
  await updateCustomer(customerId, { status });
  ElMessage.success('状态已更新');
  fetchDetail();
}

// ---- 编辑资料 / 联系人（表单在各自子组件，这里只管开关） ----
const editVisible = ref(false);
const contactVisible = ref(false);

// ---- 跟进 ----
const followVisible = ref(false);
const followForm = reactive({ type: 'phone', content: '', next_plan: '' });

async function submitFollowUp() {
  if (!followForm.content) {
    ElMessage.warning('请填写跟进内容');
    return;
  }
  await addFollowUp(customerId, { ...followForm });
  ElMessage.success('跟进已记录');
  followVisible.value = false;
  Object.assign(followForm, { type: 'phone', content: '', next_plan: '' });
  fetchDetail();
}

onMounted(fetchDetail);
</script>

<style lang="scss" scoped>
.section {
  margin-bottom: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.title {
  font-size: 18px;
  font-weight: 600;
}

.mr8 {
  margin-right: 8px;
}

.mt12 {
  margin-top: 12px;
}
</style>
