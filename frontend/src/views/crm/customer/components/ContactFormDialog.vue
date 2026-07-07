<template>
  <el-dialog v-model="visible" title="新增联系人" width="480px" @open="resetForm">
    <el-form ref="formRef" :model="form" :rules="rules" label-width="70px">
      <el-form-item label="姓名" prop="name">
        <el-input v-model="form.name" />
      </el-form-item>
      <el-form-item label="职位">
        <el-input v-model="form.title" />
      </el-form-item>
      <el-form-item label="电话">
        <el-input v-model="form.phone" />
      </el-form-item>
      <el-form-item label="邮箱">
        <el-input v-model="form.email" />
      </el-form-item>
      <el-form-item label="主联系人">
        <el-switch v-model="form.is_primary" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
/**
 * 表单对话框子组件 —— 演示两种父子通信手段的配合：
 *
 * 1. defineModel()（Vue 3.4+）：双向绑定对话框开关。
 *    父组件 <ContactFormDialog v-model="contactVisible" />，
 *    子组件里 visible.value = false 会自动同步父组件的 contactVisible。
 *
 * 2. emit('saved')：保存成功后通知父组件刷新数据。
 *    数据流向清晰 —— 子组件不直接改父组件的数据，只"发事件"。
 */
import { reactive, ref } from 'vue';
import { ElMessage } from 'element-plus';
import { addContact } from '@/api/crm';

const visible = defineModel({ type: Boolean });

const props = defineProps({
  customerId: { type: Number, required: true }
});

const emit = defineEmits(['saved']);

const formRef = ref();
const saving = ref(false);
const form = reactive({});
const rules = {
  name: [{ required: true, message: '请填写联系人姓名', trigger: 'blur' }]
};

function resetForm() {
  Object.assign(form, { name: '', title: '', phone: '', email: '', is_primary: false });
}
resetForm();

async function submit() {
  await formRef.value.validate();
  saving.value = true;
  try {
    await addContact(props.customerId, { ...form });
    ElMessage.success('联系人已添加');
    visible.value = false;
    emit('saved');
  } finally {
    saving.value = false;
  }
}
</script>
