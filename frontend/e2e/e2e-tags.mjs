/** 标签页右键菜单 / 刷新 / 全屏按钮 E2E */
import { chromium } from 'playwright-core';

const BASE = 'http://localhost:5173';
const results = [];
const errors = [];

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

// 开三个标签（必须走 SPA 内导航；goto 是整页刷新会重置 pinia）
await page.click('.el-menu .el-menu-item:has-text("客户列表")');
await page.waitForSelector('table .el-link', { timeout: 8000 });
await page.click('.el-menu .el-menu-item:has-text("图标库")');
await page.waitForSelector('.icon-grid', { timeout: 8000 });

await step('标签栏有 3+ 标签', async () => {
  const tags = await page.$$('.tags-view .tag');
  if (tags.length < 3) throw new Error(`标签数=${tags.length}`);
});

await step('右键菜单弹出', async () => {
  await page.click('.tags-view .tag:has-text("客户列表")', { button: 'right' });
  await page.waitForSelector('.context-menu:visible', { timeout: 3000 });
  const menu = await page.textContent('.context-menu');
  for (const t of ['刷新', '关闭', '关闭其他', '关闭全部']) {
    if (!menu.includes(t)) throw new Error(`缺菜单项 ${t}`);
  }
});

await step('刷新（redirect 中转后回到原页）', async () => {
  const before = await page.$$eval('.tags-view .tag', els => els.length);
  await page.click('.context-menu li:has-text("刷新")');
  await page.waitForURL(/crm\/customer/, { timeout: 5000 });
  await page.waitForSelector('table .el-link', { timeout: 8000 });
  await page.waitForTimeout(400);
  const tags = await page.$$eval('.tags-view .tag', els => els.map(e => e.textContent.trim()));
  if (tags.some(t => t.includes('未命名'))) throw new Error(`出现未命名标签: ${tags.join(',')}`);
  if (tags.length !== before) throw new Error(`刷新后标签数 ${before} → ${tags.length}`);
});

await step('关闭其他：只剩 affix 首页 + 当前', async () => {
  await page.click('.tags-view .tag:has-text("客户列表")', { button: 'right' });
  await page.waitForSelector('.context-menu:visible', { timeout: 3000 });
  await page.click('.context-menu li:has-text("关闭其他")');
  await page.waitForTimeout(400);
  const tags = await page.$$eval('.tags-view .tag', els => els.map(e => e.textContent.trim()));
  if (tags.length !== 2) throw new Error(`标签=${tags.join(',')}`);
});

await step('关闭全部：回到首页只剩 affix', async () => {
  await page.click('.tags-view .tag:has-text("客户列表")', { button: 'right' });
  await page.waitForSelector('.context-menu:visible', { timeout: 3000 });
  await page.click('.context-menu li:has-text("关闭全部")');
  await page.waitForURL(/dashboard/, { timeout: 5000 });
  const tags = await page.$$eval('.tags-view .tag', els => els.map(e => e.textContent.trim()));
  if (tags.length !== 1 || !tags[0].includes('首页')) throw new Error(`标签=${tags.join(',')}`);
});

await step('全屏按钮存在且可点击', async () => {
  await page.click('.navbar .action-icon');
  await page.waitForTimeout(300); // headless 下 requestFullscreen 可能被拒，仅验证不报错
});

console.log(results.join('\n'));
const real = [...new Set(errors)].filter(e => !e.includes('favicon') && !e.includes('fullscreen') && !e.includes('Fullscreen'));
if (real.length) { console.log('--- 浏览器错误 ---'); console.log(real.slice(0, 8).join('\n')); }
await browser.close();
