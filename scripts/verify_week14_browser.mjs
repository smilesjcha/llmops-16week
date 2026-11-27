import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { chromium } from 'playwright';

const root = path.resolve(import.meta.dirname, '..');
const target = process.env.WEEK14_URL || pathToFileURL(path.join(root, 'week14/lecture/index.html')).href;
const out = path.join(root, 'output/validation/week14');
await fs.mkdir(out, { recursive: true });
const b = await chromium.launch({ channel:'chrome', headless:true });
const errors = [], issues = [];
const pages = 48;
const visualOnly = process.argv.includes('--visual-only');

try {
  const p = await b.newPage({ viewport:{ width:1560, height:1024 } });
  p.setDefaultTimeout(12000);
  p.on('pageerror', e => errors.push(e.message));
  await p.goto(target);
  await p.evaluate(() => document.fonts.ready);
  assert.equal(await p.locator('.slide').count(), pages);
  for (const width of [1560, 1024, 768, 390]) {
    await p.setViewportSize({width,height:1024});
    for (let i=0; i<pages; i++) {
      await p.evaluate(i=>window.courseDeck.show(i),i);
      const trouble = await p.locator('.slide.active').evaluate((s, desktop) => {
        const slide = s.getBoundingClientRect(), footer = s.querySelector('footer').getBoundingClientRect();
        const found = [];
        if (document.documentElement.scrollWidth > innerWidth+1) found.push('viewport overflow');
        for (const item of s.querySelectorAll('h1,h2,h3,p,table,.row,.flow,.bar-line,.roadmap,pre')) {
          const a=item.getBoundingClientRect();
          if (a.width && (a.right>slide.right+1 || a.left<slide.left-1 || (desktop && a.bottom > footer.top-3)))
            found.push(item.textContent.slice(0,40));
          if (item.scrollWidth > item.clientWidth+2) found.push('clipped text '+item.textContent.slice(0,36));
        }
        return found;
      },width===1560);
      if (trouble.length) issues.push({width,page:i+1,trouble});
    }
  }
  await p.setViewportSize({width:1560,height:1024});
  if (!process.env.WEEK14_URL) {
    await p.emulateMedia({media:'print'});
    await p.pdf({path:path.join(root,'output/pdf/14_week14_cost_latency_capacity.pdf'),printBackground:true,preferCSSPageSize:true});
    await p.emulateMedia({media:'screen'});
  }
  if (!visualOnly) {
    await p.evaluate(()=>window.courseDeck.show(28));
    const position = n => p.waitForFunction(n=>document.querySelector('.slide.active').id==='slide-'+n,n);
    const media = async () => p.waitForFunction(() => {
      const a=document.querySelector('audio');
      return Number.isFinite(a.duration) && a.duration>0 && !a.paused;
    });
    const end = async () => {
      await media();
      await p.locator('#narrator').evaluate(a=>{a.currentTime=a.duration-.08;});
    };
    await p.locator('#watch-auto').click();
    await media();
    await p.waitForFunction(()=>document.querySelector('#narration-caption').textContent.length>0);
    await p.locator('#narration-subs').click();
    assert.equal(await p.locator('#narration-caption').textContent(),'');
    await p.locator('#narration-subs').click();
    await end();
    await position(30);
    await end();
    await p.waitForFunction(()=>document.querySelector('#narration-status').textContent.includes('준비되면'));
    await position(30);
    assert.equal(await p.locator('#watch-auto').getAttribute('aria-pressed'),'false');
    await p.locator('#next').click();
    await position(31);
    assert.ok(await p.locator('audio').evaluate(a=>a.paused));
    await p.locator('#watch-slide').click();
    await end();
    await p.waitForFunction(()=>document.querySelector('#narration-status').textContent.includes('음성 완료'));
    await position(31);
    await p.locator('#resume-lesson').click();
    await position(43);
    await media();
    await p.selectOption('#narration-speed','1.5');
    await end();
    await position(44);
    await media();
    assert.equal(await p.locator('audio').evaluate(a=>a.playbackRate),1.5);
    await p.locator('audio').evaluate(a=>a.pause());
    await p.evaluate(()=>window.courseDeck.show(46));
    // Opening presenter mode verifies that audio and slide state coexist.
    const popup=p.waitForEvent('popup');
    await p.locator('#presenter-button').click();
    const presenter=await popup;
    await presenter.locator('body[data-connected=true]').waitFor();
    assert.equal(await presenter.locator('#position').textContent(),'47 / 48');
    await presenter.frameLocator('#next-preview').locator('#preview-root[data-page="48"]').waitFor();
    await presenter.close();
  }
  const result={pages,issues,errors,media:!visualOnly};
  await fs.writeFile(path.join(out,'browser-receipt.json'),JSON.stringify(result,null,2));
  console.log(result);
  assert.deepEqual(issues,[]);
  assert.deepEqual(errors,[]);
}finally{await b.close();}
