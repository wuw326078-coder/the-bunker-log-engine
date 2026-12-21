import path from 'path';
import fs from 'fs';
import { createRequire } from 'module';

const require = createRequire('/Users/wu/.gemini/antigravity/scratch/douyin-crossborder-autopilot/package.json');
const { chromium } = require('playwright-core');

const PROFILE_DIR = '/Users/wu/.gemini/antigravity/scratch/yt-paint-explainer/.youtube_chrome_profile';
const V2 = '/Users/wu/.gemini/antigravity/scratch/the-bunker-log/v2_shelter_log';

const SHORTS = [
  {
    tag: 'short01',
    file: path.join(V2, 'ep01_v2_vertical_9x16_80s.mp4'),
    title: 'How You Survive 30 Days Without Power at -40°C #shorts',
    desc: [
      'Watch the full 14-minute survival story here: https://youtu.be/vfzFYUW-FYo',
      '',
      "It's November 14th on the Dakota prairie. At 4:42 PM, the transformer blows—and the grid stays dead for 30 days.",
      '',
      'Follow The Bunker Log:',
      '• YouTube: https://www.youtube.com/@SketchyLedgerTV',
      '• TikTok: https://www.tiktok.com/@ajjd697',
      '• Custom Animation / Business: https://wa.me/8615059692521',
      '• AACE Studio: https://wuw326078-coder.github.io/aace-studio/',
      '',
      '#shorts #survival #winter #blackout #animatedstory #thebunkerlog',
    ].join('\n'),
  },
  {
    tag: 'short02',
    file: path.join(V2, 'ep01_v2_short02_silent_killer.mp4'),
    title: 'The Silent Killer at -40°C (Never Make These 3 Mistakes) #shorts',
    desc: [
      'Watch the full 14-minute survival story here: https://youtu.be/vfzFYUW-FYo',
      '',
      'Sweating in arctic wind, burning charcoal indoors, and eating snow—the 3 hidden traps that kill people during a winter blackout.',
      '',
      '• YouTube: https://www.youtube.com/@SketchyLedgerTV',
      '• TikTok: https://www.tiktok.com/@ajjd697',
      '• Business / WhatsApp: https://wa.me/8615059692521',
      '',
      '#shorts #survival #winter #carbonmonoxide #animatedstory #thebunkerlog',
    ].join('\n'),
  },
  {
    tag: 'short03',
    file: path.join(V2, 'ep01_v2_short03_midnight_knock.mp4'),
    title: 'Someone Knocked 3 Times at 1:17 AM in -40°C… Would You Open It? #shorts',
    desc: [
      'Watch the full 14-minute survival story here: https://youtu.be/vfzFYUW-FYo',
      '',
      'Day 20 of a total grid collapse. Boot prints lead straight up your porch steps at 1:17 AM. Would you open the door? Comment YES or NO.',
      '',
      '• YouTube: https://www.youtube.com/@SketchyLedgerTV',
      '• TikTok: https://www.tiktok.com/@ajjd697',
      '• Business / WhatsApp: https://wa.me/8615059692521',
      '',
      '#shorts #survival #thriller #blackout #animatedstory #thebunkerlog',
    ].join('\n'),
  },
];

async function main() {
  const onlyTags = process.argv.slice(2);
  const list = onlyTags.length ? SHORTS.filter((s) => onlyTags.includes(s.tag)) : SHORTS;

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

  for (const item of list) {
    if (!fs.existsSync(item.file)) {
      console.log(`SKIP_MISSING: ${item.file}`);
      continue;
    }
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
    await fileIn.setInputFiles(item.file);
    console.log(`[${item.tag}] Uploading ${(fs.statSync(item.file).size / 1e6).toFixed(1)} MB...`);
    await page.waitForTimeout(6000);

    const textboxes = page.locator('#textbox[contenteditable="true"]');
    await textboxes.first().waitFor({ state: 'visible', timeout: 45000 });
    await textboxes.first().click();
    await page.keyboard.press('Meta+A');
    await page.keyboard.press('Backspace');
    await page.keyboard.insertText(item.title);
    await page.waitForTimeout(600);

    if (await textboxes.count() >= 2) {
      await textboxes.nth(1).click();
      await page.keyboard.press('Meta+A');
      await page.keyboard.press('Backspace');
      await page.keyboard.insertText(item.desc);
    }
    await page.waitForTimeout(800);

    const draftUrl = await page.evaluate(() => {
      const dlg = document.querySelector('ytcp-uploads-dialog') || document;
      const a = dlg.querySelector('a[href*="youtu.be/"], a[href*="youtube.com/shorts/"]');
      return a ? a.href : '';
    });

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

    // Read progress STRICTLY inside ytcp-uploads-dialog!
    for (let i = 0; i < 60; i++) {
      const prog = await page.evaluate(() => {
        const dlg = document.querySelector('ytcp-uploads-dialog');
        if (!dlg) return '';
        const el = dlg.querySelector('.progress-label, span.progress-label, ytcp-video-upload-progress');
        return el ? el.innerText.replace(/\s+/g, ' ').trim() : '';
      });
      if (i % 4 === 0) console.log(`  [${item.tag} ${i * 2}s] ${prog}`);
      const uploading = prog.includes('正在上传') || prog.includes('Uploading');
      const done =
        prog.includes('上传完毕') || prog.includes('Upload complete') ||
        prog.includes('检查完毕') || prog.includes('Checks complete') ||
        prog.includes('标清') || prog.includes('高清') || prog.includes('处理') || prog.includes('Processing');
      if (!uploading && done) {
        console.log(`  [${item.tag}] UPLOAD_COMPLETE: ${prog}`);
        break;
      }
      await page.waitForTimeout(2000);
    }

    await page.locator('#done-button').first().click({ force: true });
    await page.waitForTimeout(6500);
    const liveUrl = await page.evaluate(() => {
      const a = document.querySelector('ytcp-video-share-dialog a[href*="youtu"], a[href*="youtube.com/shorts/"], a[href*="youtu.be/"]');
      return a ? a.href : '';
    });
    console.log(`SHORT_PUBLISHED [${item.tag}]: ${liveUrl || draftUrl}`);
    await page.screenshot({ path: path.join(V2, `yt_published_${item.tag}.png`) });
  }

  await ctx.close();
}

main().catch((e) => { console.error(e); process.exit(1); });
