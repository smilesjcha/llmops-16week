/** Check student, print, and presenter views for the new deck. */
import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import http from 'node:http';
import { pathToFileURL } from 'node:url';

const root = path.resolve(import.meta.dirname, '..');
const deck = path.join(root, 'week13/lecture/index.html');
const out = path.join(root, 'output/validation/week13');
await fs.mkdir(out, { recursive: true });
const manifest = JSON.parse(await fs.readFile(path.join(root, 'week13/lecture/slide-manifest.json'), 'utf8'));
const count = manifest.length;
const errors = [];
const issues = [];
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const server = http.createServer(async (request, response) => {
  try {
    const pathname = new URL(request.url, 'http://localhost').pathname;
    const file = path.resolve(root, '.' + decodeURIComponent(pathname));
    assert.ok(file.startsWith(root + path.sep));
    const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css' };
    const body = await fs.readFile(file);
    response.setHeader('Content-Type', types[path.extname(file)] || 'application/octet-stream');
    response.end(body);
  } catch {
    response.writeHead(404).end();
  }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const localURL = pathToFileURL(deck).href;
const httpURL = `http://127.0.0.1:${server.address().port}/week13/lecture/index.html`;
const report = {};

try {
  const page = await browser.newPage({ viewport: { width: 1500, height: 940 } });
  page.setDefaultTimeout(10000);
  page.on('pageerror', error => errors.push(String(error)));
  await page.goto(localURL);
  await page.evaluate(() => document.fonts.ready);
  assert.equal(await page.locator('.slide').count(), count);
  assert.equal(await page.locator('img').evaluateAll(images => images.filter(image => !image.complete || !image.naturalWidth).length), 0);
  for (const width of [1500, 1024, 768, 390]) {
    await page.setViewportSize({ width, height: 940 });
    for (let i = 0; i < count; i++) {
      await page.evaluate(index => window.courseDeck.show(index), i);
      const problems = await page.locator('.slide.active').evaluate((slide, desktop) => {
        const frame = slide.getBoundingClientRect();
        const footer = slide.querySelector('footer').getBoundingClientRect();
        const failures = [];
        if (document.documentElement.scrollWidth > innerWidth + 1) failures.push('horizontal viewport overflow');
        for (const element of slide.querySelectorAll('h1,h2,h3,p,pre,table,figure,.row,.flow,.roadmap,img')) {
          const b = element.getBoundingClientRect();
          if (!b.width) continue;
          if (b.left < frame.left - 1 || b.right > frame.right + 1 || (desktop && b.bottom > footer.top - 4))
            failures.push(element.tagName + ': ' + element.textContent.slice(0, 70));
          if (element.scrollWidth > element.clientWidth + 2) failures.push('scroll: ' + element.textContent.slice(0, 60));
        }
        return failures;
      }, width === 1500);
      if (problems.length) issues.push({ width, page: i + 1, problems });
    }
  }
  await page.setViewportSize({ width: 1500, height: 940 });
  await page.evaluate(() => window.courseDeck.show(16));
  await page.locator('.slide.active .walk-next').click();
  assert.ok((await page.locator('.slide.active .walk-caption').textContent()).includes('1/6 권한 확인'));
  await page.locator('.slide.active .walk-reset').click();
  await page.evaluate(() => window.courseDeck.show(32));
  await page.locator('.slide.active .enlarge').click();
  assert.ok(await page.locator('#image-viewer').isVisible());
  await page.locator('#image-zoom').click();
  assert.equal(await page.locator('#image-zoom').getAttribute('aria-pressed'), 'true');
  await page.keyboard.press('Escape');
  await page.locator('#overview-button').click();
  await page.locator('#overview-search').fill('429');
  assert.ok(await page.locator('#overview .chapter-items button:visible').count() >= 1);
  await page.keyboard.press('Escape');
  const pdfFile = path.join(root, 'output/pdf/13_week13_safety_and_governance.pdf');
  await page.emulateMedia({ media: 'print' });
  await page.pdf({ path: pdfFile, preferCSSPageSize: true, printBackground: true });
  await page.close();

  const noJS = await browser.newPage({ javaScriptEnabled: false });
  await noJS.goto(localURL);
  assert.equal(await noJS.locator('.slide:visible').count(), count);
  await noJS.close();

  for (const url of [httpURL, localURL]) {
    const context = await browser.newContext({ viewport: { width: 1450, height: 950 } });
    context.setDefaultTimeout(12000);
    context.on('page', p => p.on('pageerror', error => errors.push(String(error))));
    const audience = await context.newPage();
    await audience.goto(url + '#slide-33');
    const popup = audience.waitForEvent('popup');
    await audience.locator('#presenter-button').click();
    const teacher = await popup;
    await teacher.waitForSelector('body[data-connected=true]');
    const frame = teacher.frameLocator('#current-preview');
    await frame.locator('#preview-root[data-page="33"]').waitFor();
    await teacher.frameLocator('#next-preview').locator('#preview-root[data-page="34"]').waitFor();
    assert.equal(await teacher.frameLocator('#next-preview').locator('#preview-root').getAttribute('data-page'), '34');
    assert.equal(await frame.locator('img').evaluate(image => image.naturalWidth > 0), true);
    assert.equal(await teacher.locator('#notes section').count(), 5);
    assert.equal(await audience.locator('#notes-button').isVisible(), false);
    await teacher.locator('#next').click();
    await audience.waitForFunction(() => location.hash === '#slide-34');
    await frame.locator('#preview-root[data-page="34"]').waitFor();
    const font = await teacher.locator('#font-value').textContent();
    await teacher.locator('#font-larger').click();
    const resized = await teacher.locator('#font-value').textContent();
    assert.notEqual(resized, font);
    await teacher.setViewportSize({ width: 1440, height: 950 });
    const divider = teacher.locator('#pane-divider');
    const b = await divider.boundingBox();
    assert.ok(b);
    const before = await divider.getAttribute('aria-valuenow');
    await teacher.mouse.move(b.x + b.width / 2, b.y + 65);
    await teacher.mouse.down();
    await teacher.mouse.move(b.x + b.width / 2 - 115, b.y + 65, { steps: 10 });
    await teacher.mouse.up();
    const after = await divider.getAttribute('aria-valuenow');
    assert.notEqual(after, before);
    await teacher.reload();
    await teacher.waitForSelector('body[data-connected=true]');
    assert.equal(await teacher.locator('#font-value').textContent(), resized);
    assert.equal(await divider.getAttribute('aria-valuenow'), after);
    await audience.bringToFront();
    await audience.locator('#fullscreen').click();
    await audience.waitForFunction(() => document.fullscreenElement !== null &&
      document.documentElement.classList.contains('presentation-mode'));
    await audience.evaluate(total => window.courseDeck.show(total - 1), count);
    await teacher.waitForFunction(total => document.querySelector('#position').textContent === total + ' / ' + total, count);
    assert.equal(await teacher.locator('#preview-end').isVisible(), true);
    if (url === httpURL) {
      await audience.evaluate(() => window.courseDeck.show(47));
      await frame.locator('#preview-root[data-page="48"]').waitFor();
      await teacher.screenshot({ path: path.join(out, 'presenter.png') });
    }
    await context.close();
  }
  Object.assign(report, { slides: count, sizes: [1500, 1024, 768, 390], issues, errors, presenter: 'HTTP and file passed' });
  await fs.writeFile(path.join(out, 'browser.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report, null, 2));
  assert.deepEqual(issues, []);
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
  server.close();
}
