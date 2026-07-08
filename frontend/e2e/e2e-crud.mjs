/** 深度 E2E：菜单点击导航 + 系统管理 CRUD 全操作 */
import { chromium } from 'playwright-core';

const BASE = 'http://localhost:5173';
const results = [];
const errors = [];

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
page.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
page.on('console', msg => { if (msg.type() === 'error') errors.push(`console: ${msg.text()}`); });

async function step(name, fn) {
  try { await fn(); results.push(`✅ ${name}`); }
  catch (e) { results.push(`❌ ${name}: ${e.message.split('\n')[0]}`); }
}

// 登录
await page.goto(`${BASE}/login`);
await page.waitForSelector('input[placeholder="用户名"]');
await page.click('button:has-text("登 录")');
await page.waitForURL(/dashboard/, { timeout: 8000 });

// 1. 点击侧边栏"系统管理"展开子菜单
await step('点击展开系统管理子菜单', async () => {
  await page.click('.el-sub-menu__title:has-text("系统管理")');
  await page.waitForSelector('.el-menu--inline', { timeout: 3000 });
  const sub = await page.textContent('.el-menu--inline');
  if (!sub.includes('用户管理')) throw new Error(`子菜单=${sub}`);
});

// 2. 点击"用户管理"菜单项导航
await step('菜单点击导航到用户管理', async () => {
  await page.click('.el-menu--inline .el-menu-item:has-text("用户管理")');
  await page.waitForURL(/system\/user/, { timeout: 5000 });
  await page.waitForSelector('table', { timeout: 5000 });
});

// 3. 新建用户全流程
await step('新建用户', async () => {
  await page.click('button:has-text("新建用户")');
  await page.waitForSelector('.el-dialog', { timeout: 3000 });
  await page.fill('.el-dialog input[placeholder*="字母"]', 'testuser1');
  await page.fill('.el-dialog input[type="password"]', 'test12345678');
  const inputs = await page.$$('.el-dialog .el-input__inner');
  await inputs[2].fill('测试用户');
  // 选择角色
  await page.click('.el-dialog .el-select');
  await page.waitForTimeout(400);
  await page.click('.el-select-dropdown__item:has-text("业务人员")');
  await page.keyboard.press('Escape');
  await page.click('.el-dialog__footer button:has-text("保存")');
  await page.waitForSelector('.el-message--success', { timeout: 5000 });
  await page.waitForTimeout(500);
  const table = await page.textContent('.el-table');
  if (!table.includes('testuser1')) throw new Error('新用户未出现在列表');
});

// 4. 编辑用户
await step('编辑用户', async () => {
  await page.click('tr:has-text("testuser1") button:has-text("编辑")');
  await page.waitForSelector('.el-dialog', { timeout: 3000 });
  const inputs = await page.$$('.el-dialog .el-input__inner');
  await inputs[2].fill('测试用户改');
  await page.click('.el-dialog__footer button:has-text("保存")');
  await page.waitForSelector('.el-message--success', { timeout: 5000 });
});

// 5. 角色管理 CRUD
await step('新建角色', async () => {
  await page.click('.el-menu--inline .el-menu-item:has-text("角色管理")');
  await page.waitForURL(/system\/role/, { timeout: 5000 });
  await page.waitForTimeout(600);
  await page.click('button:has-text("新建角色")');
  await page.waitForSelector('.el-dialog', { timeout: 3000 });
  await page.fill('.el-dialog input[placeholder*="小写"]', 'tester');
  const inputs = await page.$$('.el-dialog .el-input__inner');
  await inputs[1].fill('测试角色');
  await page.click('.el-dialog .el-checkbox:has-text("客户-查询列表")');
  await page.click('.el-dialog__footer button:has-text("保存")');
  await page.waitForSelector('.el-message--success', { timeout: 5000 });
});

// 6. 编辑角色权限
await step('编辑角色', async () => {
  await page.click('tr:has-text("测试角色") button:has-text("编辑")');
  await page.waitForSelector('.el-dialog', { timeout: 3000 });
  await page.click('.el-dialog .el-checkbox:has-text("客户-查看详情")');
  await page.click('.el-dialog__footer button:has-text("保存")');
  await page.waitForSelector('.el-message--success', { timeout: 5000 });
});

// 7. 删除角色与用户
await step('删除角色', async () => {
  await page.click('tr:has-text("测试角色") button:has-text("删除")');
  await page.click('.el-message-box__btns button.el-button--primary');
  await page.waitForSelector('.el-message--success', { timeout: 5000 });
});
await step('删除用户', async () => {
  await page.click('.el-menu--inline .el-menu-item:has-text("用户管理")');
  await page.waitForURL(/system\/user/, { timeout: 5000 });
  await page.waitForTimeout(800);
  await page.click('tr:has-text("testuser1") button:has-text("删除")');
  await page.click('.el-message-box__btns button.el-button--primary');
  await page.waitForSelector('.el-message--success', { timeout: 5000 });
});

// 8. 审计菜单点击
await step('菜单点击导航到审计日志', async () => {
  await page.click('.el-menu--inline .el-menu-item:has-text("审计日志")');
  await page.waitForURL(/system\/audit/, { timeout: 5000 });
  await page.waitForSelector('table', { timeout: 5000 });
});

// 9. CRM 写跟进全流程
await step('CRM 写跟进', async () => {
  await page.click('.el-menu-item:has-text("客户列表")');
  await page.waitForURL(/crm\/customer/, { timeout: 5000 });
  await page.waitForSelector('table .el-link', { timeout: 5000 });
  await page.click('table .el-link >> nth=0');
  await page.waitForSelector('button:has-text("写跟进")', { timeout: 5000 });
  await page.click('button:has-text("写跟进")');
  await page.fill('.el-dialog textarea', 'E2E 自动化跟进');
  await page.click('.el-dialog__footer button:has-text("保存")');
  await page.waitForSelector('.el-message--success', { timeout: 5000 });
});

// 10. 个人中心修改密码表单（不真改，只校验联动）
await step('个人中心页面可用', async () => {
  await page.click('.user-info');
  await page.waitForTimeout(400);
  await page.click('text=个人中心');
  await page.waitForURL(/profile/, { timeout: 5000 });
  await page.waitForSelector('button:has-text("修改密码")', { timeout: 5000 });
});

console.log(results.join('\n'));
const real = [...new Set(errors)].filter(e => !e.includes('favicon'));
if (real.length) { console.log('--- 浏览器错误 ---'); console.log(real.slice(0, 12).join('\n')); }
await browser.close();
