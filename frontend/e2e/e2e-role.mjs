/** 角色管理：翻页 + 权限大类全选 E2E */
import { chromium } from 'playwright-core';

const BASE = 'http://localhost:5173';
const API = 'http://localhost:8000/api/v1';
const results = [];
const errors = [];

// 先用 API 造 22 个临时角色，让列表真正出现第二页
const login = await fetch(`${API}/auth/login`, {
  method: 'POST', headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ username: 'admin', password: 'admin123456' })
}).then(r => r.json());
const TOKEN = login.data.token;
const authHeaders = { 'Content-Type': 'application/json', Authorization: `Bearer ${TOKEN}` };
const tempIds = [];
for (let i = 1; i <= 22; i++) {
  const res = await fetch(`${API}/roles`, {
    method: 'POST', headers: authHeaders,
    body: JSON.stringify({ code: `temp_role_${String(i).padStart(2, '0')}`, name: `临时角色${i}` })
  }).then(r => r.json());
  if (res.code === 0) tempIds.push(res.data.id);
}
console.log(`预置临时角色 ${tempIds.length} 个`);

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1366, height: 850 } });
page.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
page.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });

async function step(name, fn) {
  try { await fn(); results.push(`✅ ${name}`); }
  catch (e) { results.push(`❌ ${name}: ${e.message.split('\n')[0]}`); }
}

await page.goto(`${BASE}/login`);
await page.waitForSelector('input[placeholder="用户名"]');
await page.click('button:has-text("登 录")');
await page.waitForURL(/dashboard/, { timeout: 8000 });
await page.goto(`${BASE}/system/role`);
await page.waitForSelector('table', { timeout: 8000 });
await page.waitForTimeout(500);

await step('分页组件显示总数且第一页 20 条', async () => {
  const totalText = await page.textContent('.el-pagination__total');
  if (!totalText.includes('24')) throw new Error(`总数=${totalText}`);
  const rows = await page.$$('.el-table__body tr');
  if (rows.length !== 20) throw new Error(`行数=${rows.length}`);
});

await step('翻到第二页显示剩余 4 条', async () => {
  await page.click('.el-pagination .el-pager li:has-text("2")');
  await page.waitForTimeout(600);
  const rows = await page.$$('.el-table__body tr');
  if (rows.length !== 4) throw new Error(`第二页行数=${rows.length}`);
});

await step('关键字搜索"临时"命中 22 条并重置回第一页', async () => {
  await page.fill('input[placeholder="角色编码 / 名称"]', '临时');
  await page.click('button:has-text("查询")');
  await page.waitForTimeout(600);
  const totalText = await page.textContent('.el-pagination__total');
  if (!totalText.includes('22')) throw new Error(`总数=${totalText}`);
  await page.fill('input[placeholder="角色编码 / 名称"]', '');
  await page.click('button:has-text("查询")');
  await page.waitForTimeout(400);
});

await step('新建对话框：点 crm 大类全选 → 6 个子项全勾', async () => {
  await page.click('button:has-text("新建角色")');
  await page.waitForSelector('.el-dialog .perm-group', { timeout: 3000 });
  await page.click('.perm-group:has-text("crm") .module-check');
  await page.waitForTimeout(300);
  const counter = await page.textContent('.perm-group:has-text("crm") .module-check');
  if (!counter.includes('6/6')) throw new Error(`计数=${counter.trim()}`);
  const checked = await page.$$eval('.perm-group:has-text("crm") .perm-items .el-checkbox.is-checked', els => els.length);
  if (checked !== 6) throw new Error(`勾选子项=${checked}`);
});

await step('取消一个子项 → 大类变半选态', async () => {
  await page.click('.perm-group:has-text("crm") .perm-items .el-checkbox:has-text("客户-删除")');
  await page.waitForTimeout(300);
  const indeterminate = await page.$$eval(
    '.perm-group:has-text("crm") .module-check .el-checkbox__input.is-indeterminate', els => els.length
  );
  const counter = await page.textContent('.perm-group:has-text("crm") .module-check');
  if (indeterminate !== 1 || !counter.includes('5/6')) throw new Error(`半选=${indeterminate} 计数=${counter.trim()}`);
});

await step('再点大类 → 全选补齐；保存成功且列表显示"等 6 项"', async () => {
  await page.click('.perm-group:has-text("crm") .module-check');
  await page.waitForTimeout(200);
  await page.fill('.el-dialog input[placeholder*="小写"]', 'e2e_sales');
  const inputs = await page.$$('.el-dialog .el-input__inner');
  await inputs[1].fill('E2E销售角色');
  await page.click('.el-dialog__footer button:has-text("保存")');
  await page.waitForSelector('.el-message--success', { timeout: 5000 });
  await page.fill('input[placeholder="角色编码 / 名称"]', 'e2e_sales');
  await page.click('button:has-text("查询")');
  await page.waitForTimeout(500);
  const row = await page.textContent('.el-table__body');
  if (!row.includes('等 6 项')) throw new Error(`行内容=${row.slice(0, 120)}`);
});

await step('编辑回显：crm 全选态、system 未选', async () => {
  await page.click('tr:has-text("e2e_sales") button:has-text("编辑")');
  await page.waitForSelector('.el-dialog .perm-group', { timeout: 3000 });
  const crm = await page.textContent('.perm-group:has-text("crm") .module-check');
  const sys = await page.textContent('.perm-group:has-text("system") .module-check');
  if (!crm.includes('6/6') || !sys.includes('0/')) throw new Error(`crm=${crm.trim()} sys=${sys.trim()}`);
  await page.keyboard.press('Escape');
});

console.log(results.join('\n'));

// 清理：临时角色 + e2e_sales
const listRes = await fetch(`${API}/roles?page=1&page_size=100&keyword=e2e_sales`, { headers: authHeaders }).then(r => r.json());
const cleanupIds = [...tempIds, ...listRes.data.items.map(r => r.id)];
for (const id of cleanupIds) {
  await fetch(`${API}/roles/${id}`, { method: 'DELETE', headers: authHeaders });
}
console.log(`清理角色 ${cleanupIds.length} 个`);

const real = [...new Set(errors)].filter(e => !e.includes('favicon'));
if (real.length) { console.log('--- 浏览器错误 ---'); console.log(real.slice(0, 8).join('\n')); }
await browser.close();
