<template>
  <div v-loading="loading" class="app-container">
    <template v-if="customer">
      <!-- 基本信息 -->
      <el-card shadow="never" class="section">
        <template #header>
          <div class="card-header">
            <span class="title">{{ customer.name }}</span>
            <div>
              <el-tag :type="LEVEL_MAP[customer.level]?.type" effect="plain" class="mr8">{{ customer.level }} 级</el-tag>
              <el-tag :type="STATUS_MAP[customer.status]?.type">{{ STATUS_MAP[customer.status]?.label }}</el-tag>
            </div>
          </div>
        </template>
        <el-descriptions :column="3" border>
          <el-descriptions-item label="行业">{{ customer.industry || '—' }}</el-descriptions-item>
          <el-descriptions-item label="来源">{{ customer.source || '—' }}</el-descriptions-item>
          <el-descriptions-item label="负责人">{{ customer.owner_name }}</el-descriptions-item>
          <el-descriptions-item label="年营收（万元）">{{ customer.annual_revenue ?? '—' }}</el-descriptions-item>
          <el-descriptions-item label="地址" :span="2">{{ customer.address || '—' }}</el-descriptions-item>
          <el-descriptions-item label="备注" :span="3">{{ customer.remark || '—' }}</el-descriptions-item>
        </el-descriptions>
        <div class="mt12">
          <span class="label">状态流转：</span>
          <el-button
            v-for="(v, k) in STATUS_MAP"
            :key="k"
            :type="customer.status === k ? v.type : 'default'"
            :disabled="customer.status === k"
            size="small"
            @click="changeStatus(k)"
          >{{ v.label }}</el-button>
        </div>
      </el-card>

      <el-row :gutter="16">
        <!-- 联系人 -->
        <el-col :md="10" :xs="24">
          <el-card shadow="never" class="section">
            <template #header>
              <div class="card-header">
                <span>联系人（{{ customer.contacts.length }}）</span>
                <el-button type="primary" size="small" @click="contactVisible = true">新增</el-button>
              </div>
            </template>
            <el-table :data="customer.contacts" size="small">
              <el-table-column prop="name" label="姓名" width="90">
                <template #default="{ row }">
                  {{ row.name }} <el-tag v-if="row.is_primary" size="small" type="success">主</el-tag>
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
                <el-button type="primary" size="small" @click="followVisible = true">写跟进</el-button>
              </div>
            </template>
            <el-timeline v-if="customer.follow_ups.length">
              <el-timeline-item
                v-for="f in customer.follow_ups"
                :key="f.id"
                :timestamp="`${formatTime(f.followed_at)} · ${f.user_name} · ${FOLLOW_TYPE_MAP[f.type] || f.type}`"
                placement="top"
              >
                <div>{{ f.content }}</div>
                <div v-if="f.next_plan" class="next-plan">下一步：{{ f.next_plan }}</div>
              </el-timeline-item>
            </el-timeline>
            <el-empty v-else description="暂无跟进记录" :image-size="60" />
          </el-card>
        </el-col>
      </el-row>

      <!-- 新增联系人 -->
      <el-dialog v-model="contactVisible" title="新增联系人" width="480px">
        <el-form :model="contactForm" label-width="70px">
          <el-form-item label="姓名" required>
            <el-input v-model="contactForm.name" />
          </el-form-item>
          <el-form-item label="职位">
            <el-input v-model="contactForm.title" />
          </el-form-item>
          <el-form-item label="电话">
            <el-input v-model="contactForm.phone" />
          </el-form-item>
          <el-form-item label="邮箱">
            <el-input v-model="contactForm.email" />
          </el-form-item>
          <el-form-item label="主联系人">
            <el-switch v-model="contactForm.is_primary" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="contactVisible = false">取消</el-button>
          <el-button type="primary" @click="submitContact">保存</el-button>
        </template>
      </el-dialog>

      <!-- 写跟进 -->
      <el-dialog v-model="followVisible" title="写跟进" width="520px">
        <el-form :model="followForm" label-width="80px">
          <el-form-item label="跟进方式">
            <el-radio-group v-model="followForm.type">
              <el-radio-button v-for="(label, k) in FOLLOW_TYPE_MAP" :key="k" :value="k">{{ label }}</el-radio-button>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="跟进内容" required>
            <el-input v-model="followForm.content" type="textarea" :rows="4" placeholder="沟通要点、客户反馈…" />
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
import { getCustomer, updateCustomer, addContact, addFollowUp } from '@/api/crm';
import { STATUS_MAP, LEVEL_MAP, FOLLOW_TYPE_MAP } from './constants';

defineOptions({ name: 'CrmCustomerDetail' });

const route = useRoute();
const customerId = Number(route.params.id);
const loading = ref(false);
const customer = ref(null);

function formatTime(value) {
  if (!value) return '';
  return new Date(value + 'Z').toLocaleString('zh-CN', { hour12: false });
}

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
  // 非法流转（如 已成交→潜在）由后端状态机拦截并提示
  await updateCustomer(customerId, { status });
  ElMessage.success('状态已更新');
  fetchDetail();
}

// ---- 联系人 ----
const contactVisible = ref(false);
const contactForm = reactive({ name: '', title: '', phone: '', email: '', is_primary: false });

async function submitContact() {
  if (!contactForm.name) {
    ElMessage.warning('请填写联系人姓名');
    return;
  }
  await addContact(customerId, { ...contactForm });
  ElMessage.success('联系人已添加');
  contactVisible.value = false;
  Object.assign(contactForm, { name: '', title: '', phone: '', email: '', is_primary: false });
  fetchDetail();
}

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

<style scoped>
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
.label {
  color: #909399;
  font-size: 13px;
}
.next-plan {
  color: #909399;
  font-size: 13px;
  margin-top: 4px;
}
</style>
