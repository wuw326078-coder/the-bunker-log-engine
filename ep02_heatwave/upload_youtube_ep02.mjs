import path from 'path';
import fs from 'fs';
import { createRequire } from 'module';

const require = createRequire('/Users/wu/.gemini/antigravity/scratch/douyin-crossborder-autopilot/package.json');
const { chromium } = require('playwright-core');

const PROFILE_DIR = '/Users/wu/.gemini/antigravity/scratch/yt-paint-explainer/.youtube_chrome_profile';
const EP2 = '/Users/wu/.gemini/antigravity/scratch/the-bunker-log/ep02_heatwave';

async function uploadOne(page, { tag, file, title, desc }) {
  await page.goto('https://studio.youtube.com/channel/UCYOn7aHVuPdkRZ2qWk4t7iw/videos', {
    waitUntil: 'domcontentloaded',
    timeout: 60000,
  });
  await page.waitForTimeout(4500);
  const skipBtn = page.locator('a, button').filter({ hasText: /跳至 YOUTUBE 工作室|Continue to Studio/i }).first();
  if (await skipBtn.count()) {
    await skipBtn.click({ force: true }).catch(() => {});
    await page.waitForTimeout(4500);
  }

  const createBtn = page.locator('#create-icon, ytcp-button#create-icon, button[aria-label*="Create"], button[aria-label*="创建"]').first();
  await createBtn.click({ force: true });
  await page.waitForTimeout(1000);
  const uploadItem = page.locator('tp-yt-paper-item, ytcp-ve').filter({ hasText: /Upload videos|上传视频/ }).first();
  await uploadItem.click({ force: true });
  await page.waitForTimeout(2000);

  const fileIn = page.locator('input[type="file"][name="Filedata"], ytcp-uploads-file-picker input[type="file"]').first();
  await fileIn.setInputFiles(file);
  console.log(`[${tag}] Uploading ${(fs.statSync(file).size / 1e6).toFixed(1)} MB...`);
  await page.waitForTimeout(6000);

  const textboxes = page.locator('#textbox[contenteditable="true"]');
  await textboxes.first().waitFor({ state: 'visible', timeout: 45000 });
  await textboxes.first().click();
  await page.keyboard.press('Meta+A');
  await page.keyboard.press('Backspace');
  await page.keyboard.insertText(title);
  await page.waitForTimeout(600);

  if (await textboxes.count() >= 2) {
    await textboxes.nth(1).click();
    await page.keyboard.press('Meta+A');
    await page.keyboard.press('Backspace');
    await page.keyboard.insertText(desc);
  }
  await page.waitForTimeout(800);

  const draftUrl = await page.evaluate(() => {
    const dlg = document.querySelector('ytcp-uploads-dialog') || document;
    const a = dlg.querySelector('a[href*="youtu.be/"], a[href*="youtube.com/shorts/"]');
    return a ? a.href : '';
  });
  console.log(`[${tag}] DRAFT_URL: ${draftUrl}`);

  const notKids = page.locator('tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"], tp-yt-paper-radio-button[name="NOT_MADE_FOR_KIDS"]').first();
  if (await notKids.count()) {
    await notKids.scrollIntoViewIfNeeded();
    await notKids.click({ force: true });
    await page.waitForTimeout(600);
  }

  for (let step = 0; step < 3; step++) {
    const nextBtn = page.locator('#next-button').first();
    if (await nextBtn.isVisible()) {
      await nextBtn.click({ force: true });
      await page.waitForTimeout(1600);
    }
  }

  const pubRadio = page.locator('tp-yt-paper-radio-button[name="PUBLIC"]').first();
  if (await pubRadio.count()) {
    await pubRadio.click({ force: true });
    await page.waitForTimeout(800);
  }

  for (let i = 0; i < 150; i++) {
    const prog = await page.evaluate(() => {
      const dlg = document.querySelector('ytcp-uploads-dialog');
      if (!dlg) return '';
      const el = dlg.querySelector('.progress-label, span.progress-label, ytcp-video-upload-progress');
      return el ? el.innerText.replace(/\s+/g, ' ').trim() : '';
    });
    if (i % 5 === 0) console.log(`  [${tag} ${i * 3}s] ${prog}`);
    const uploading = prog.includes('正在上传') || prog.includes('Uploading');
    const done =
      prog.includes('上传完毕') || prog.includes('Upload complete') ||
      prog.includes('检查完毕') || prog.includes('Checks complete') ||
      prog.includes('标清') || prog.includes('高清') || prog.includes('处理') || prog.includes('Processing');
    if (!uploading && done) {
      console.log(`  [${tag}] UPLOAD_COMPLETE: ${prog}`);
      break;
    }
    await page.waitForTimeout(3000);
  }

  await page.locator('#done-button').first().click({ force: true });
  await page.waitForTimeout(7000);
  const liveUrl = await page.evaluate(() => {
    const a = document.querySelector('ytcp-video-share-dialog a[href*="youtu"], a[href*="youtube.com/shorts/"], a[href*="youtu.be/"]');
    return a ? a.href : '';
  });
  await page.screenshot({ path: path.join(EP2, `yt_published_${tag}.png`) });
  console.log(`EP02_PUBLISHED [${tag}]: ${liveUrl || draftUrl}`);
  return liveUrl || draftUrl;
}

async function main() {
  const chapters = fs.readFileSync(path.join(EP2, 'chapters.txt'), 'utf8').trim();
  const ctx = await chromium.launchPersistentContext(PROFILE_DIR, {
    executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    headless: true,
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36',
    viewport: { width: 1440, height: 960 },
    args: [
      '--disable-blink-features=AutomationControlled',
      '--no-sandbox',
      '--disable-background-timer-throttling',
      '--disable-renderer-backgrounding',
    ],
  });
  const page = ctx.pages()[0] || await ctx.newPage();

  const ep2Url = await uploadOne(page, {
    tag: 'ep02_full',
    file: path.join(EP2, 'ep02_heatwave_50c_16x9_1080p.mp4'),
    title: 'How You Would Survive 30 Days Without Power at 50°C',
    desc: [
      "It's July 19th on the Dakota prairie. At 2:18 PM, every air conditioner dies at once—and the shade hits 50°C for 30 days.",
      '',
      'Watch Episode 1 (-40°C Winter Grid Collapse): https://youtu.be/vfzFYUW-FYo',
      '',
      'CHAPTERS:',
      chapters,
      '',
      'FOLLOW THE BUNKER LOG:',
      '• YouTube: https://www.youtube.com/@SketchyLedgerTV',
      '• TikTok: https://www.tiktok.com/@ajjd697',
      '• Facebook: https://www.facebook.com/profile.php?id=61597581933221',
      '• AACE Studio (Custom Animation): https://wuw326078-coder.github.io/aace-studio/',
      '',
      'BUSINESS & CUSTOM ANIMATION INQUIRIES:',
      '• WhatsApp: https://wa.me/8615059692521',
      '• Telegram: https://t.me/+85270763285',
      '',
      '#survival #heatwave #blackout #animatedstory #thebunkerlog #wetbulb #gridcollapse',
    ].join('\n'),
  });

  await uploadOne(page, {
    tag: 'ep02_short',
    file: path.join(EP2, 'ep02_heatwave_50c_vertical_9x16.mp4'),
    title: 'How You Survive 50°C Without AC or Power (30 Days) #shorts',
    desc: [
      `Watch the full 12-minute survival story here: ${ep2Url}`,
      'Watch Episode 1 (-40°C Winter Blackout): https://youtu.be/vfzFYUW-FYo',
      '',
      'In winter you can always add another coat. At 50°C, why running a fan can kill you—and how you actually survive 30 days without power.',
      '',
      '#shorts #survival #heatwave #blackout #animatedstory #thebunkerlog',
    ].join('\n'),
  });

  await ctx.close();
}

main().catch((e) => { console.error(e); process.exit(1); });
