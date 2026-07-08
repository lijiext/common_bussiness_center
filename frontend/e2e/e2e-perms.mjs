/** 个人中心权限点分组展示验证 */
import { chromium } from 'playwright-core';

const BASE = 'http://localhost:5173';
const results = [];
const errors = [];

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1366, height: 850 } });
page.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
page.on('console', m => { if (['warning', 'error'].includes(m.type()) && !m.text().includes('favicon')) errors.push(`[${m.type()}] ${m.text().slice(0, 200)}`); });

async function step(name, fn) {
  try { await fn(); results.push(`✅ ${name}`); }
  catch (e) { results.push(`❌ ${name}: ${e.message.split('\n')[0]}`); }
}

async function login(u, p) {
  await page.goto(`${BASE}/login`);
  await page.waitForSelector('input[placeholder="用户名"]');
  await page.fill('input[placeholder="用户名"]', u);
  await page.fill('input[placeholder="密码"]', p);
  await page.click('button:has-text("登 录")');
  await page.waitForURL(url => !url.href.includes('/login'), { timeout: 8000 });
}

// admin：应有 系统管理/客户管理/通用能力 三组，总数 17
await login('admin', 'admin123456');
await page.goto(`${BASE}/profile`);
await page.waitForSelector('.perm-group', { timeout: 8000 });
await page.waitForTimeout(400);

await step('admin 权限点分为三组且组名中文', async () => {
  const groups = await page.$$eval('.perm-group', els =>
    els.map(el => ({
      title: el.querySelector('.perm-group-title').textContent.replace(/\s+/g, ''),
      tags: [...el.querySelectorAll('.el-tag')].map(t => t.textContent.trim())
    }))
  );
  if (groups.length !== 3) throw new Error(`组数=${groups.length}`);
  const titles = groups.map(g => g.title).join('|');
  for (const t of ['系统管理（9）', '客户管理（6）', '通用能力（2）']) {
    if (!titles.includes(t)) throw new Error(`缺分组 ${t}，实际=${titles}`);
  }
  const total = groups.reduce((n, g) => n + g.tags.length, 0);
  if (total !== 17) throw new Error(`tag 总数=${total}`);
});

await step('组内标签省略模块前缀', async () => {
  const crmTags = await page.$$eval('.perm-group', els => {
    const g = els.find(el => el.textContent.includes('客户管理'));
    return [...g.querySelectorAll('.el-tag')].map(t => t.textContent.trim());
  });
  if (crmTags.some(t => t.startsWith('crm:'))) throw new Error(`未省略前缀: ${crmTags[0]}`);
  if (!crmTags.includes('customer:create')) throw new Error(`标签=${crmTags.join(',')}`);
});
await page.screenshot({ path: 'shots/11-perms-admin.png' });

// editor：只有 客户管理/通用能力 两组，无系统管理
await step('editor 只有两组（无系统管理）', async () => {
  await page.click('.user-info');
  await page.waitForTimeout(300);
  await page.click('text=退出登录');
  await page.waitForSelector('.el-message-box', { timeout: 5000 });
  await page.click('.el-message-box__btns button.el-button--primary');
  await page.waitForURL(/login/, { timeout: 8000 });
  await login('editor', 'editor123456');
  await page.goto(`${BASE}/profile`);
  await page.waitForSelector('.perm-group', { timeout: 8000 });
  await page.waitForTimeout(400);
  const titles = await page.$$eval('.perm-group-title', els => els.map(e => e.textContent.replace(/\s+/g, '')));
  if (titles.length !== 2) throw new Error(`组数=${titles.length}: ${titles.join('|')}`);
  if (titles.some(t => t.includes('系统管理'))) throw new Error('editor 不应有系统管理组');
});
await page.screenshot({ path: 'shots/12-perms-editor.png' });

console.log(results.join('\n'));
const real = [...new Set(errors)];
console.log(real.length ? '--- 浏览器告警 ---\n' + real.slice(0, 6).join('\n') : '--- 零 console 告警 ---');
await browser.close();
