/** 视觉检查 + 新工具功能验证：截图各页面，测远程搜索/Excel 导出 */
import { chromium } from 'playwright-core';

const BASE = 'http://localhost:5173';
const SHOT = './shots';
const results = [];
const errors = [];

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1366, height: 850 } });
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
await page.waitForTimeout(800);
await page.screenshot({ path: `${SHOT}/1-dashboard.png` });

// 客户列表：截图 + 远程搜索 + 导出
await step('客户列表页截图', async () => {
  await page.goto(`${BASE}/crm/customer`);
  await page.waitForSelector('table .el-link', { timeout: 8000 });
  await page.waitForTimeout(600);
  await page.screenshot({ path: `${SHOT}/2-customer-list.png` });
});

await step('负责人远程搜索', async () => {
  await page.click('.el-select:has(.el-select__placeholder:has-text("负责人"))');
  await page.keyboard.type('小王');
  await page.waitForSelector('.el-select-dropdown__item:has-text("销售小王")', { timeout: 5000 });
  await page.click('.el-select-dropdown__item:has-text("销售小王")');
  await page.waitForTimeout(800);
  const text = await page.textContent('.el-table');
  if (!text.includes('杭州云启')) throw new Error('筛选结果不对');
});

await step('Excel 导出触发下载', async () => {
  const downloadPromise = page.waitForEvent('download', { timeout: 8000 });
  await page.click('button:has-text("导出 Excel")');
  const download = await downloadPromise;
  const name = download.suggestedFilename();
  if (!name.endsWith('.xlsx')) throw new Error(`文件名=${name}`);
});

await step('导入对话框与模板下载', async () => {
  await page.click('button:has-text("导入 Excel")');
  await page.waitForSelector('.el-dialog:has-text("批量导入")', { timeout: 3000 });
  const downloadPromise = page.waitForEvent('download', { timeout: 8000 });
  await page.click('.el-dialog .el-link:has-text("下载模板")');
  await download2(downloadPromise);
  await page.keyboard.press('Escape');
});
async function download2(p) { const d = await p; if (!d.suggestedFilename().includes('模板')) throw new Error('模板文件名错误'); }

// 详情页截图
await step('客户详情页截图', async () => {
  await page.goto(`${BASE}/crm/customer/1`);
  await page.waitForSelector('.el-timeline', { timeout: 8000 });
  await page.waitForTimeout(600);
  await page.screenshot({ path: `${SHOT}/3-customer-detail.png` });
});

// 系统管理三页截图（经菜单点击）
await step('用户管理截图', async () => {
  await page.goto(`${BASE}/system/user`);
  await page.waitForSelector('table', { timeout: 8000 });
  await page.waitForTimeout(600);
  await page.screenshot({ path: `${SHOT}/4-system-user.png` });
});
await step('角色管理截图', async () => {
  await page.goto(`${BASE}/system/role`);
  await page.waitForSelector('table', { timeout: 8000 });
  await page.waitForTimeout(600);
  await page.screenshot({ path: `${SHOT}/5-system-role.png` });
});
await step('审计日志截图', async () => {
  await page.goto(`${BASE}/system/audit`);
  await page.waitForSelector('table', { timeout: 8000 });
  await page.waitForTimeout(600);
  await page.screenshot({ path: `${SHOT}/6-system-audit.png` });
});
await step('图标库页（菜单可见+两套图标渲染+点击复制）', async () => {
  await page.goto(`${BASE}/icons`);
  await page.waitForSelector('.icon-grid', { timeout: 8000 });
  await page.waitForTimeout(500);
  const body = await page.textContent('.page-container');
  if (!body.includes('excel')) throw new Error('自定义图标缺失');
  if (!body.includes('Setting')) throw new Error('Element 图标缺失');
  const menu = await page.evaluate(() => document.querySelector('.sidebar-container').innerText);
  if (!menu.includes('图标库')) throw new Error('菜单未显示图标库');
  // 自定义图标区应渲染出真实 svg
  const svgCount = await page.evaluate(() => document.querySelectorAll('.icon-grid .svg-icon svg').length);
  if (svgCount < 4) throw new Error(`自定义 svg 渲染数=${svgCount}`);
  await page.screenshot({ path: `${SHOT}/8-icons.png` });
});

await step('按钮图标已生效', async () => {
  await page.goto(`${BASE}/crm/customer`);
  await page.waitForSelector('table .el-link', { timeout: 8000 });
  const iconButtons = await page.evaluate(() =>
    [...document.querySelectorAll('.filter-bar .el-button .el-icon, .filter-bar .el-button .svg-icon')].length
  );
  if (iconButtons < 3) throw new Error(`筛选区带图标按钮数=${iconButtons}`);
  const menuIcons = await page.evaluate(() =>
    document.querySelectorAll('.el-menu > .el-menu-item .el-icon, .el-menu .el-sub-menu__title .el-icon').length
  );
  if (menuIcons < 3) throw new Error(`菜单图标数=${menuIcons}`);
});

await step('个人中心截图', async () => {
  await page.goto(`${BASE}/profile`);
  await page.waitForSelector('button:has-text("修改密码")', { timeout: 8000 });
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${SHOT}/7-profile.png` });
});

console.log(results.join('\n'));
const real = [...new Set(errors)].filter(e => !e.includes('favicon'));
if (real.length) { console.log('--- 浏览器错误 ---'); console.log(real.slice(0, 10).join('\n')); }
await browser.close();
