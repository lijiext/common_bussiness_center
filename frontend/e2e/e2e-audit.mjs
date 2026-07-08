/** 审计日志：时间/操作人/操作筛选 + 操作人完整性 + CSV 导出 */
import { chromium } from 'playwright-core';
import { readFileSync } from 'node:fs';

const BASE = 'http://localhost:5173';
const results = [];
const errors = [];

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 850 } });
page.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
page.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });

async function step(name, fn) {
  try { await fn(); results.push(`✅ ${name}`); }
  catch (e) { results.push(`❌ ${name}: ${e.message.split('\n')[0]}`); }
}

// 登录 → 制造一次登出+重登（产生带操作人的登出记录）
await page.goto(`${BASE}/login`);
await page.waitForSelector('input[placeholder="用户名"]');
await page.click('button:has-text("登 录")');
await page.waitForURL(/dashboard/, { timeout: 8000 });
await page.click('.user-info');
await page.waitForTimeout(300);
await page.click('text=退出登录');
await page.waitForSelector('.el-message-box', { timeout: 5000 });
await page.click('.el-message-box__btns button.el-button--primary');
await page.waitForURL(/login/, { timeout: 8000 });
await page.click('button:has-text("登 录")');
await page.waitForURL(u => !u.href.includes('login'), { timeout: 8000 });

await page.goto(`${BASE}/system/audit`);
await page.waitForSelector('table', { timeout: 8000 });
await page.waitForTimeout(600);

await step('筛选栏含时间范围/操作人/操作/方法', async () => {
  const bar = await page.textContent('.filter-bar');
  const hasPicker = await page.locator('.filter-bar .el-date-editor').count();
  const hasAction = await page.locator('input[placeholder*="操作（如"]').count();
  if (!hasPicker || !hasAction || !bar.includes('导出 CSV')) throw new Error('筛选控件缺失');
});

await step('登出记录有操作人 admin', async () => {
  await page.fill('input[placeholder*="操作（如"]', '登出');
  await page.click('button:has-text("查询")');
  await page.waitForTimeout(600);
  // 只校验修复后新产生的记录（历史数据无法回溯补操作人）：最新一条登出必须记到 admin
  const firstRow = await page.textContent('.el-table__body tr >> nth=0');
  if (!firstRow.includes('登出') || !firstRow.includes('admin')) throw new Error(`首行=${firstRow.slice(0, 80)}`);
});

await step('操作人筛选 editor 只出 editor 记录', async () => {
  await page.fill('input[placeholder*="操作（如"]', '');
  await page.fill('input[placeholder="操作人"]', 'editor');
  await page.click('button:has-text("查询")');
  await page.waitForTimeout(600);
  const bad = await page.$$eval('.el-table__body tr', trs =>
    trs.filter(tr => !tr.cells[2].textContent.includes('editor')).length);
  if (bad > 0) throw new Error(`混入他人记录 ${bad} 条`);
  await page.fill('input[placeholder="操作人"]', '');
});

await step('时间快捷"今天"筛选生效', async () => {
  await page.click('.filter-bar .el-date-editor');
  await page.waitForSelector('.el-picker-panel__sidebar', { timeout: 3000 });
  const before = await page.textContent('.el-pagination__total');
  await page.click('.el-picker-panel__sidebar button:has-text("今天")');
  await page.waitForTimeout(700);
  const total = await page.textContent('.el-pagination__total');
  if (!/\d/.test(total)) throw new Error(`total=${total}`);
  // 所有行时间应为今天（本地）
  const today = new Date().toLocaleDateString('zh-CN', { hour12: false });
  const badRows = await page.$$eval('.el-table__body tr', (trs, today) =>
    trs.filter(tr => !tr.cells[1].textContent.includes(today)).length, today);
  if (badRows > 0) throw new Error(`有 ${badRows} 行不在今天`);
});

await step('CSV 导出（带筛选条件）内容正确', async () => {
  await page.fill('input[placeholder*="操作（如"]', '登录');
  await page.click('button:has-text("查询")');
  await page.waitForTimeout(500);
  const downloadPromise = page.waitForEvent('download', { timeout: 8000 });
  await page.click('button:has-text("导出 CSV")');
  const download = await downloadPromise;
  const path = await download.path();
  const content = readFileSync(path, 'utf-8');
  const lines = content.trim().split('\n');
  if (!lines[0].includes('操作人') || !lines[0].includes('时间(UTC)')) throw new Error(`表头=${lines[0]}`);
  if (lines.length < 2) throw new Error('无数据行');
  if (!lines[1].includes('登录')) throw new Error(`数据行未按条件过滤: ${lines[1]}`);
  console.log(`   CSV: ${download.suggestedFilename()}，${lines.length - 1} 行数据，首行: ${lines[1].slice(0, 90)}`);
});

await page.screenshot({ path: 'shots/10-audit.png' });
console.log(results.join('\n'));
const real = [...new Set(errors)].filter(e => !e.includes('favicon'));
if (real.length) { console.log('--- 浏览器错误 ---'); console.log(real.slice(0, 8).join('\n')); }
await browser.close();
