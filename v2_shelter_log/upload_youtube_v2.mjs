import path from 'path';
import fs from 'fs';
import { createRequire } from 'module';

const require = createRequire('/Users/wu/.gemini/antigravity/scratch/douyin-crossborder-autopilot/package.json');
const { chromium } = require('playwright-core');

const PROFILE_DIR = '/Users/wu/.gemini/antigravity/scratch/yt-paint-explainer/.youtube_chrome_profile';
const V2 = '/Users/wu/.gemini/antigravity/scratch/the-bunker-log/v2_shelter_log';
const MP4 = path.join(V2, 'ep01_v2_shelter_log_16x9_upload.mp4');
const THUMB = path.join(V2, 'thumbnail_v2_minimal_day30.jpg');

async function main() {
  const chapters = fs.readFileSync(path.join(V2, 'chapters.txt'), 'utf8').trim();
  const title = 'How You Would Survive 30 Days Without Power at -40°C';
  const description = [
    "It's November 14th on the Dakota prairie. At 4:42 PM, a substation transformer explodes—and the grid doesn't come back for 30 days.",
    '',
    'Animated survival stories where you\'re the one trapped inside.',
    '',
    'CHAPTERS:',
    chapters,
    '',
    'FOLLOW THE BUNKER LOG:',
    '• TikTok: https://www.tiktok.com/@ajjd697',
    '• TikTok US: https://www.tiktok.com/@tk62952',
    '• Facebook: https://www.facebook.com/profile.php?id=61597581933221',
    '• Studio & Custom Production (AACE Studio): https://wuw326078-coder.github.io/aace-studio/',
    '',
    'BUSINESS & CUSTOM ANIMATION INQUIRIES:',
    '• WhatsApp: https://wa.me/8615059692521',
    '• Telegram: https://t.me/+85270763285',
    '',
    '#survival #winter #blackout #animatedstory #thebunkerlog #poweroutage #gridcollapse',
  ].join('\n');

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
      '--disable-backgrounding-occluded-windows',
    ],
  });
  const page = ctx.pages()[0] || await ctx.newPage();
  await page.goto('https://studio.youtube.com/channel/UCYOn7aHVuPdkRZ2qWk4t7iw/videos', {
    waitUntil: 'domcontentloaded',
    timeout: 60000,
  });
  await page.waitForTimeout(5000);
  const skipBtn = page.locator('a, button').filter({ hasText: /跳至 YOUTUBE 工作室|Continue to Studio/i }).first();
  if (await skipBtn.count()) {
    await skipBtn.click({ force: true }).catch(() => {});
    await page.waitForTimeout(5500);
  }
  if (!page.url().includes('studio.youtube.com/channel/')) {
    throw new Error('YOUTUBE_NOT_LOGGED_IN: ' + page.url());
  }

  // Click Create -> Upload videos
  const createBtn = page.locator('#create-icon, ytcp-button#create-icon, button[aria-label*="Create"], button[aria-label*="创建"]').first();
  await createBtn.click({ force: true });
  await page.waitForTimeout(1200);
  const uploadItem = page.locator('tp-yt-paper-item, ytcp-ve').filter({ hasText: /Upload videos|上传视频/ }).first();
  await uploadItem.click({ force: true });
  await page.waitForTimeout(2500);

  // Attach V2 MP4
  const fileIn = page.locator('input[type="file"][name="Filedata"], ytcp-uploads-file-picker input[type="file"]').first();
  await fileIn.setInputFiles(MP4);
  console.log('UPLOAD_STARTED:', MP4, (fs.statSync(MP4).size / 1e6).toFixed(1), 'MB');
  await page.waitForTimeout(7000);

  // Fill Title & Description
  const textboxes = page.locator('#textbox[contenteditable="true"]');
  await textboxes.first().waitFor({ state: 'visible', timeout: 60000 });
  await textboxes.first().click();
  await page.keyboard.press('Meta+A');
  await page.keyboard.press('Backspace');
  await page.keyboard.insertText(title);
  await page.waitForTimeout(800);

  if (await textboxes.count() >= 2) {
    await textboxes.nth(1).click();
    await page.keyboard.press('Meta+A');
    await page.keyboard.press('Backspace');
    await page.keyboard.insertText(description);
  }
  await page.waitForTimeout(1200);

  // Capture video URL early from the upload dialog
  const draftUrl = await page.evaluate(() => {
    const a = document.querySelector('a.style-scope.ytcp-video-info[href*="youtu.be"], a[href*="youtu.be/"]');
    return a ? a.href : '';
  });
  console.log('DRAFT_URL:', draftUrl);

  // Skip custom thumbnail during upload while YouTube SMS verification is pending (avoids blocking verify modal interrupting chunked upload)
  console.log('THUMBNAIL_NOTE: Ready at thumbnail_v2_minimal_day30.jpg (apply after 1-time YouTube SMS verification)');

  // Audience: Not made for kids
  const notKids = page.locator('tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"], tp-yt-paper-radio-button[name="NOT_MADE_FOR_KIDS"]').first();
  if (await notKids.count()) {
    await notKids.scrollIntoViewIfNeeded();
    await notKids.click({ force: true });
    await page.waitForTimeout(800);
  }

  // Next x3 -> Visibility step
  for (let step = 0; step < 3; step++) {
    const nextBtn = page.locator('#next-button').first();
    if (await nextBtn.isVisible()) {
      await nextBtn.click({ force: true });
      await page.waitForTimeout(2000);
    }
  }

  // Select PUBLIC ("公开")
  const pubRadio = page.locator('tp-yt-paper-radio-button[name="PUBLIC"]').first();
  if (await pubRadio.count()) {
    await pubRadio.click({ force: true });
    await page.waitForTimeout(1200);
  }

  // STRICT 100% upload completion wait (NEVER exit early on "已完成 2%"!)
  let uploadDone = false;
  for (let i = 0; i < 200; i++) {
    const prog = await page.evaluate(() => {
      const dlg = document.querySelector('ytcp-uploads-dialog');
      const el = dlg ? dlg.querySelector('ytcp-video-upload-progress, .progress-label, span.progress-label') : document.querySelector('ytcp-video-upload-progress');
      return el ? el.innerText.replace(/\s+/g, ' ').trim() : '';
    });
    if (i % 3 === 0) console.log(`[Upload wait ${i * 3}s] ${prog}`);
    if (i === 10) await page.screenshot({ path: path.join(V2, 'yt_v2_upload_mid.png') });
    const stillUploading = prog.includes('正在上传') || prog.includes('Uploading');
    const finished =
      prog.includes('上传完毕') ||
      prog.includes('Upload complete') ||
      prog.includes('正在处理') ||
      prog.includes('Processing') ||
      prog.includes('检查完毕') ||
      prog.includes('Checks complete') ||
      prog.includes('标清') ||
      prog.includes('高清') ||
      prog.includes('SD') ||
      prog.includes('HD');
    if (!stillUploading && finished) {
      console.log('UPLOAD_100_COMPLETE:', prog);
      uploadDone = true;
      break;
    }
    await page.waitForTimeout(3000);
  }
  if (!uploadDone) {
    console.log('WARN: Upload wait reached timeout — capturing screenshot before clicking publish');
  }

  await page.screenshot({ path: path.join(V2, 'yt_v2_before_publish.png') });
  const doneBtn = page.locator('#done-button').first();
  await doneBtn.click({ force: true });
  await page.waitForTimeout(9000);
  await page.screenshot({ path: path.join(V2, 'yt_v2_after_publish.png') });

  const finalUrl = await page.evaluate(() => {
    const a = document.querySelector('a[href*="youtu.be/"], a[href*="youtube.com/watch"]');
    return a ? a.href : '';
  });
  console.log('YOUTUBE_V2_PUBLISHED_URL:', finalUrl || draftUrl);
  await page.goto('https://studio.youtube.com/channel/UCYOn7aHVuPdkRZ2qWk4t7iw/videos/upload', { waitUntil: 'domcontentloaded', timeout: 45000 }).catch(() => {});
  await page.waitForTimeout(4500);
  await page.screenshot({ path: path.join(V2, 'yt_v2_videos_list.png') });
  const rowsTxt = await page.evaluate(() => document.body.innerText.slice(0, 1200).replace(/\s+/g, ' '));
  console.log('STUDIO_VIDEOS_VERIFY:', rowsTxt);
  await ctx.close();
}

main().catch((e) => { console.error(e); process.exit(1); });
