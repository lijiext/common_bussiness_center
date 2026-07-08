/** 诊断：全量 console（warn+error）+ 联系人对话框显示问题复现 */
import { chromium } from 'playwright-core';

const BASE = 'http://localhost:5173';
const logs = [];
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1366, height: 850 } });
page.on('console', m => {
  if (['warning', 'error'].includes(m.type()) && !m.text().includes('favicon')) {
    logs.push(`[${m.type()}] ${m.text().slice(0, 300)}`);
  }
});
page.on('pageerror', e => logs.push(`[pageerror] ${e.message.slice(0, 300)}`));

function dump(tag) {
  console.log(`\n===== ${tag} =====`);
  console.log(logs.length ? [...new Set(logs)].join('\n') : '(无告警)');
  logs.length = 0;
}

// 场景1：未登录直接访问深层业务路由（冷启动+动态路由未挂载）
await page.goto(`${BASE}/crm/customer`);
await page.waitForTimeout(1200);
dump('场景1 未登录访问 /crm/customer');

// 场景2：登录
await page.click('button:has-text("登 录")');
await page.waitForURL(/crm\/customer/, { timeout: 8000 });
await page.waitForTimeout(800);
dump('场景2 登录跳回');

// 场景3：已登录状态 F5 刷新深层路由
await page.reload();
await page.waitForSelector('table', { timeout: 8000 });
await page.waitForTimeout(800);
dump('场景3 F5 刷新 /crm/customer');

// 场景4：详情页 + 打开联系人对话框
await page.click('table .el-link >> nth=0');
await page.waitForSelector('.el-timeline, .el-empty', { timeout: 8000 });
await page.waitForTimeout(500);
await page.click('button:has-text("新增")');
await page.waitForTimeout(800);
const dialogVisible = await page.evaluate(() => {
  const dialogs = [...document.querySelectorAll('.el-dialog')];
  return dialogs.map(d => ({
    title: d.querySelector('.el-dialog__header')?.textContent?.trim(),
    display: getComputedStyle(d.closest('.el-overlay') || d).display,
    width: d.getBoundingClientRect().width,
    height: d.getBoundingClientRect().height
  }));
});
console.log('\n联系人对话框状态:', JSON.stringify(dialogVisible));
await page.screenshot({ path: 'shots/d1-contact-dialog.png' });
dump('场景4 详情页+联系人对话框');

// 场景5：标签页刷新（redirect 路由）
await page.click('.tags-view .tag:has-text("客户详情")', { button: 'right' });
await page.waitForTimeout(300);
await page.click('.context-menu li:has-text("刷新")');
await page.waitForTimeout(1000);
dump('场景5 redirect 刷新');

// 场景6：登出再登录 editor
await page.click('.user-info');
await page.waitForTimeout(300);
await page.click('text=退出登录');
await page.waitForSelector('.el-message-box', { timeout: 5000 });
await page.click('.el-message-box__btns button.el-button--primary');
await page.waitForURL(/login/, { timeout: 8000 });
await page.waitForTimeout(500);
await page.fill('input[placeholder="用户名"]', 'editor');
await page.fill('input[placeholder="密码"]', 'editor123456');
await page.click('button:has-text("登 录")');
await page.waitForTimeout(1500);
dump('场景6 登出→editor 登录');

await browser.close();
