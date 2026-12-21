import path from 'path';
import { createRequire } from 'module';

const require = createRequire('/Users/wu/.gemini/antigravity/scratch/douyin-crossborder-autopilot/package.json');
const { chromium } = require('playwright-core');

const PROFILE_DIR = '/Users/wu/.gemini/antigravity/scratch/yt-paint-explainer/.youtube_chrome_profile';
const V2 = '/Users/wu/.gemini/antigravity/scratch/the-bunker-log/v2_shelter_log';

async function main() {
  const ctx = await chromium.launchPersistentContext(PROFILE_DIR, {
    executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    headless: true,
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36',
    viewport: { width: 1440, height: 960 },
    args: ['--disable-blink-features=AutomationControlled', '--no-sandbox'],
  });
  const page = ctx.pages()[0] || await ctx.newPage();

  for (const tab of ['upload', 'short']) {
    await page.goto(`https://studio.youtube.com/channel/UCYOn7aHVuPdkRZ2qWk4t7iw/videos/${tab}`, {
      waitUntil: 'domcontentloaded',
      timeout: 60000,
    });
    await page.waitForTimeout(5000);
    const skipBtn = page.locator('a, button').filter({ hasText: /跳至 YOUTUBE 工作室|Continue to Studio/i }).first();
    if (await skipBtn.count()) {
      await skipBtn.click({ force: true }).catch(() => {});
      await page.waitForTimeout(4500);
    }

    const rows = page.locator('ytcp-video-row');
    const count = await rows.count();
    let selected = 0;
    for (let i = 0; i < count; i++) {
      const row = rows.nth(i);
      const txt = (await row.innerText().catch(() => '')).replace(/\s+/g, ' ').trim();
      const isBunkerLog = txt.includes('-40°C') || txt.includes('50°C') || txt.includes('Silent Killer') || txt.includes('Knocked') || txt.includes('Bunker Log');
      const isPubOrSched = txt.includes('公开') || txt.includes('已排定时间') || txt.includes('Public') || txt.includes('Scheduled');
      if (isBunkerLog || !isPubOrSched) continue;
      const cb = row.locator('#checkbox-container, ytcp-checkbox-lit, [role="checkbox"]').first();
      if (await cb.count()) {
        await cb.scrollIntoViewIfNeeded().catch(() => {});
        await cb.click({ force: true });
        await page.waitForTimeout(180);
        selected++;
      }
    }
    console.log(`[TAB ${tab}] SELECTED=${selected}`);
    if (selected === 0) continue;

    // Click bulk "修改" button inside ytcp-bulk-actions
    const bulkBar = page.locator('ytcp-bulk-actions').first();
    const editBtn = bulkBar.locator('ytcp-dropdown-trigger, button, .dropdown-trigger, #edit-button').filter({ hasText: /修改|Edit/ }).first();
    await editBtn.click({ force: true });
    await page.waitForTimeout(1500);
    await page.screenshot({ path: path.join(V2, `yt_bulk_menu_${tab}.png`) });

    // Log visible menu items and click the Visibility one
    const items = await page.evaluate(() =>
      Array.from(document.querySelectorAll('tp-yt-paper-item, ytcp-ve, [role="option"], [role="menuitem"]'))
        .map((el) => el.innerText.replace(/\s+/g, ' ').trim())
        .filter((t) => t && t.length < 40)
    );
    console.log(`[TAB ${tab}] MENU_ITEMS:`, items.slice(0, 25));

    const visOpt = page.locator('tp-yt-paper-item, [role="option"], [role="menuitem"]').filter({ hasText: /公开范围|Visibility/ }).first();
    await visOpt.click({ force: true });
    await page.waitForTimeout(1800);
    await page.screenshot({ path: path.join(V2, `yt_after_vis_${tab}.png`) });

    // Inside the newly opened bulk-edit visibility panel, find the select trigger containing 公开/私享/选择
    const valTrigger = page.locator('ytcp-bulk-edit-item ytcp-dropdown-trigger, ytcp-form-select ytcp-dropdown-trigger, ytcp-select ytcp-dropdown-trigger').filter({ hasText: /公开|Public|选择|Select|不公开/ }).last();
    await valTrigger.click({ force: true });
    await page.waitForTimeout(1000);
    const privItem = page.locator('tp-yt-paper-item, [role="option"]').filter({ hasText: /私享|Private/ }).first();
    await privItem.click({ force: true });
    await page.waitForTimeout(1000);
    await page.screenshot({ path: path.join(V2, `yt_bulk_ready_${tab}.png`) });

    // Click 更新视频 / Update videos
    const updBtn = page.locator('ytcp-button, button').filter({ hasText: /^更新视频$|^Update videos$/ }).first();
    await updBtn.click({ force: true });
    await page.waitForTimeout(1800);

    const confirmCb = page.locator('ytcp-confirmation-dialog ytcp-checkbox-lit, tp-yt-paper-dialog ytcp-checkbox-lit, tp-yt-paper-dialog [role="checkbox"]').first();
    if (await confirmCb.count()) {
      await confirmCb.click({ force: true });
      await page.waitForTimeout(600);
    }
    const confirmBtn = page.locator('ytcp-confirmation-dialog ytcp-button, tp-yt-paper-dialog ytcp-button').filter({ hasText: /^更新视频$|^Update videos$/ }).last();
    if (await confirmBtn.count()) {
      await confirmBtn.click({ force: true });
      await page.waitForTimeout(10000);
      console.log(`[TAB ${tab}] BULK_UPDATE_CONFIRMED!`);
    }
    await page.reload({ waitUntil: 'domcontentloaded' });
    await page.waitForTimeout(5000);
    await page.screenshot({ path: path.join(V2, `yt_purified_${tab}.png`) });
  }

  await ctx.close();
}

main().catch((e) => { console.error(e); process.exit(1); });
