import path from 'path';
import { createRequire } from 'module';

const require = createRequire('/Users/wu/.gemini/antigravity/scratch/douyin-crossborder-autopilot/package.json');
const { chromium } = require('playwright-core');

const PROFILE_DIR = '/Users/wu/.gemini/antigravity/scratch/yt-paint-explainer/.youtube_chrome_profile';
const V2 = '/Users/wu/.gemini/antigravity/scratch/the-bunker-log/v2_shelter_log';
const BANNER = path.join(V2, 'v2_youtube_banner_2560x1440.jpg');
const AVATAR = path.join(V2, 'v2_avatar_1024.jpg');

async function main() {
  const ctx = await chromium.launchPersistentContext(PROFILE_DIR, {
    executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    headless: true,
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36',
    viewport: { width: 1440, height: 960 },
    args: ['--disable-blink-features=AutomationControlled', '--no-sandbox'],
  });
  const page = ctx.pages()[0] || await ctx.newPage();
  await page.goto('https://studio.youtube.com/channel/UCYOn7aHVuPdkRZ2qWk4t7iw/editing/profile', {
    waitUntil: 'domcontentloaded',
    timeout: 60000,
  });
  await page.waitForTimeout(5500);
  const skipBtn = page.locator('a, button').filter({ hasText: /跳至 YOUTUBE 工作室|Continue to Studio/i }).first();
  if (await skipBtn.count()) {
    await skipBtn.click({ force: true }).catch(() => {});
    await page.waitForTimeout(5500);
  }
  console.log('URL:', page.url());

  const uploadBtns = page.locator('ytcp-button').filter({ hasText: /Upload|Change|上传|更改/ });
  const bCount = await uploadBtns.count();
  console.log('UPLOAD_CHANGE_BTNS:', bCount);

  if (bCount >= 1) {
    const [fc1] = await Promise.all([
      page.waitForEvent('filechooser', { timeout: 8000 }).catch(() => null),
      uploadBtns.nth(0).click({ force: true }),
    ]);
    if (fc1) {
      await fc1.setFiles(BANNER);
      await page.waitForTimeout(2500);
      await page.locator('ytcp-button#done-button, ytcp-button').filter({ hasText: /^Done$|^完成$/ }).last().click({ force: true }).catch(() => {});
      await page.waitForTimeout(2500);
      console.log('V2_BANNER_SET');
    }
  }

  if (bCount >= 2) {
    const [fc2] = await Promise.all([
      page.waitForEvent('filechooser', { timeout: 8000 }).catch(() => null),
      uploadBtns.nth(1).click({ force: true }),
    ]);
    if (fc2) {
      await fc2.setFiles(AVATAR);
      await page.waitForTimeout(2500);
      await page.locator('ytcp-button#done-button, ytcp-button').filter({ hasText: /^Done$|^完成$/ }).last().click({ force: true }).catch(() => {});
      await page.waitForTimeout(2500);
      console.log('V2_AVATAR_SET');
    }
  }

  await page.screenshot({ path: path.join(V2, 'yt_v2_branding_before_pub.png') });
  const pubBtn = page.locator('ytcp-button#publish-button, ytcp-button').filter({ hasText: /^Publish$|^发布$/ }).first();
  if (await pubBtn.count()) {
    await pubBtn.click({ force: true }).catch(() => {});
    await page.waitForTimeout(5500);
    console.log('V2_BRANDING_PUBLISHED');
  }
  await page.screenshot({ path: path.join(V2, 'yt_v2_branding_after_pub.png') });
  await ctx.close();
}

main().catch((e) => { console.error(e); process.exit(1); });
