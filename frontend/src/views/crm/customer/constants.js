// 业务枚举 → 展示文案/颜色的映射。与后端 backend/app/models/crm.py 保持一致。
// 状态色语义规范见 docs/06：info=中性 warning=进行中 success=完成 danger=失败/重点

export const STATUS_MAP = {
  lead: { label: '潜在', type: 'info' },
  following: { label: '跟进中', type: 'warning' },
  won: { label: '已成交', type: 'success' },
  lost: { label: '已流失', type: 'danger' }
};

export const LEVEL_MAP = {
  A: { label: 'A 级（重点）', type: 'danger' },
  B: { label: 'B 级', type: 'warning' },
  C: { label: 'C 级', type: 'info' }
};

export const FOLLOW_TYPE_MAP = {
  phone: '电话',
  visit: '拜访',
  email: '邮件',
  wechat: '微信',
  other: '其他'
};
