<template>
  <el-dialog
    v-model="visible"
    :title="isEdit ? '编辑客户资料' : '新建客户'"
    width="580px"
    @open="initForm"
  >
    <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
      <el-form-item label="客户名称" prop="name">
        <el-input v-model="form.name" placeholder="公司全称" />
      </el-form-item>
      <el-form-item label="行业">
        <el-input v-model="form.industry" />
      </el-form-item>
      <el-form-item label="等级">
        <el-radio-group v-model="form.level">
          <el-radio-button v-for="(v, k) in LEVEL_MAP" :key="k" :value="k">{{ k }}</el-radio-button>
        </el-radio-group>
      </el-form-item>
      <el-form-item label="来源">
        <el-input v-model="form.source" placeholder="如：展会 / 官网表单" />
      </el-form-item>
      <el-form-item label="年营收(万元)">
        <el-input-number v-model="form.annual_revenue" :min="0" :controls="false" placeholder="选填" style="width: 180px" />
      </el-form-item>
      <el-form-item label="地址">
        <el-input v-model="form.address" />
      </el-form-item>
      <el-form-item label="备注">
        <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="内部备注，客户不可见" />
      </el-form-item>

      <!-- 主联系人仅新建时提供（后端单事务创建客户+联系人）；编辑走详情页联系人区 -->
      <template v-if="!isEdit">
        <el-divider content-position="left">主联系人（选填）</el-divider>
        <el-form-item label="姓名">
          <el-input v-model="form.contact.name" />
        </el-form-item>
        <el-form-item label="职位">
          <el-input v-model="form.contact.title" />
        </el-form-item>
        <el-form-item label="电话">
          <el-input v-model="form.contact.phone" />
        </el-form-item>
      </template>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
/**
 * 客户表单对话框 —— 新建/编辑共用（与用户管理页同一模式）。
 * customer 传 null 为新建，传对象为编辑（打开时回显字段）。
 * 保存成功 emit('saved', 新数据)，由父组件决定刷新列表或详情。
 */
import { reactive, ref, computed } from 'vue';
import { ElMessage } from 'element-plus';
import { createCustomer, updateCustomer } from '@/api/crm';
import { LEVEL_MAP } from '../constants';

const visible = defineModel({ type: Boolean });

const props = defineProps({
  customer: { type: Object, default: null }
});

const emit = defineEmits(['saved']);

const isEdit = computed(() => !!props.customer);
const formRef = ref();
const saving = ref(false);
const form = reactive({});
const rules = {
  name: [{ required: true, message: '请输入客户名称', trigger: 'blur' }]
};

function initForm() {
  const c = props.customer;
  Object.assign(form, {
    name: c?.name || '',
    industry: c?.industry || '',
    level: c?.level || 'C',
    source: c?.source || '',
    annual_revenue: c?.annual_revenue ?? null,
    address: c?.address || '',
    remark: c?.remark || '',
    contact: { name: '', title: '', phone: '' }
  });
}
initForm();

async function submit() {
  await formRef.value.validate();
  saving.value = true;
  try {
    const payload = {
      name: form.name,
      industry: form.industry,
      level: form.level,
      source: form.source,
      annual_revenue: form.annual_revenue,
      address: form.address,
      remark: form.remark
    };
    let saved;
    if (isEdit.value) {
      saved = await updateCustomer(props.customer.id, payload);
    } else {
      payload.contacts = form.contact.name ? [{ ...form.contact, is_primary: true }] : [];
      saved = await createCustomer(payload);
    }
    ElMessage.success(isEdit.value ? '已保存' : '创建成功');
    visible.value = false;
    emit('saved', saved.data);
  } finally {
    saving.value = false;
  }
}
</script>
