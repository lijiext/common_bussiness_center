/** 端到端冒烟：真实浏览器跑通 登录 → 首页 → 客户列表 → 详情 → 系统管理 → 权限差异 */
import { chromium } from 'playwright-core';

const BASE = 'http://localhost:5173';
const results = [];
const errors = [];

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', headless: true });
const page = await browser.newPage();
page.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
page.on('console', msg => {
  if (msg.type() === 'error') errors.push(`console: ${msg.text()}`);
});

async function step(name, fn) {
  try {
    await fn();
    results.push(`✅ ${name}`);
  } catch (e) {
    results.push(`❌ ${name}: ${e.message.split('\n')[0]}`);
  }
}

// 1. 登录页渲染
await step('登录页渲染', async () => {
  await page.goto(`${BASE}/crm/customer`); // 未登录访问业务页 → 应跳登录
  await page.waitForURL(/\/login/, { timeout: 8000 });
  await page.waitForSelector('input[placeholder="用户名"]');
});

// 2. admin 登录 → 应回到 redirect 指定的客户列表
await step('admin 登录并跳回原目标页', async () => {
  await page.click('button:has-text("登 录")');
  await page.waitForURL(/\/crm\/customer/, { timeout: 8000 });
});

// 3. 客户列表数据（多表联查字段）
await step('客户列表渲染联查数据', async () => {
  await page.waitForSelector('table .el-link', { timeout: 8000 });
  const text = await page.textContent('.el-table');
  if (!text.includes('销售小王')) throw new Error('未见负责人列数据');
});

// 4. 侧边栏（admin 应有系统管理）
await step('admin 可见系统管理菜单', async () => {
  await page.waitForSelector('.sidebar-container');
  await page.waitForTimeout(300);
  const menu = await page.evaluate(() => document.querySelector('.sidebar-container').innerText);
  if (!menu.includes('系统管理')) throw new Error(`缺系统管理，menu=${menu.replace(/\n/g, ' ')}`);
  if (!menu.includes('客户列表')) throw new Error('缺客户列表');
});

// 5. 详情页
await step('客户详情（联系人+跟进时间线）', async () => {
  await page.click('table .el-link >> nth=0');
  await page.waitForSelector('.el-timeline, .el-empty', { timeout: 8000 });
  const body = await page.textContent('.page-container');
  if (!body.includes('联系人（')) throw new Error('联系人区未渲染');
});

// 6. 面包屑 + 标签页
await step('面包屑与标签页工作', async () => {
  const crumb = await page.textContent('.el-breadcrumb');
  if (!crumb.includes('客户详情')) throw new Error(`面包屑=${crumb}`);
  const tags = await page.textContent('.tags-view');
  if (!tags.includes('客户详情') || !tags.includes('首页')) throw new Error(`标签=${tags}`);
});

// 7. 用户管理页
await step('用户管理页渲染', async () => {
  await page.goto(`${BASE}/system/user`);
  await page.waitForSelector('table', { timeout: 8000 });
  const text = await page.textContent('.el-table');
  if (!text.includes('admin')) throw new Error('用户列表为空');
});

// 8. 审计日志页
await step('审计日志页渲染', async () => {
  await page.goto(`${BASE}/system/audit`);
  await page.waitForSelector('table', { timeout: 8000 });
  const text = await page.textContent('.el-table');
  if (!text.includes('登录')) throw new Error('审计记录为空');
});

// 9. 登出 → editor 登录：权限差异
await step('editor 登录后菜单/按钮权限差异', async () => {
  await page.click('.user-info');
  await page.waitForTimeout(400);
  await page.click('text=退出登录');
  await page.waitForSelector('.el-message-box', { timeout: 5000 });
  await page.click('.el-message-box__btns button.el-button--primary');
  await page.waitForURL(/\/login/, { timeout: 8000 });
  await page.waitForTimeout(400);
  await page.fill('input[placeholder="用户名"]', 'editor');
  await page.fill('input[placeholder="密码"]', 'editor123456');
  await page.click('button:has-text("登 录")');
  // 登出时 redirect 记住了 /system/audit，editor 无权限 → 正确落到 404
  await page.waitForURL(u => !u.href.includes('/login'), { timeout: 8000 });
  await page.goto(`${BASE}/`);
  await page.waitForSelector('.sidebar-container', { timeout: 8000 });
  await page.waitForTimeout(500);
  const menu = await page.evaluate(() => document.querySelector('.sidebar-container').innerText);
  if (menu.includes('系统管理')) throw new Error('editor 不应看到系统管理');
  if (!menu.includes('客户列表')) throw new Error('editor 应看到客户列表');
});

// 10. editor 数据权限：列表只有自己的客户
await step('editor 只见自己名下客户（数据权限）', async () => {
  await page.goto(`${BASE}/crm/customer`);
  await page.waitForSelector('table .el-link', { timeout: 8000 });
  await page.waitForTimeout(300);
  const text = await page.textContent('.el-table');
  if (text.includes('上海蓝海')) throw new Error('看到了他人客户');
});

// 11. 直接访问无权限路由 → 404
await step('editor 访问 /system/user 落到 404', async () => {
  await page.goto(`${BASE}/system/user`);
  await page.waitForTimeout(800);
  // 兜底路由改为直接渲染 404 视图（URL 保留原路径，便于用户看清哪个地址无权限）
  const body = await page.textContent('body');
  if (!body.includes('404')) throw new Error(`页面未显示 404`);
});

console.log(results.join('\n'));
const realErrors = errors.filter(e => !e.includes('favicon') && !e.includes('DevTools'));
if (realErrors.length) {
  console.log('\n--- 浏览器错误 ---');
  console.log([...new Set(realErrors)].slice(0, 10).join('\n'));
}
await browser.close();
