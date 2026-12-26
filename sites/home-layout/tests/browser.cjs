// Playwright intercepts all test requests, so the fixture has no network dependency.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const {readFile} = require('node:fs/promises');
const path = require('node:path');

const root = path.resolve(__dirname, '..');
const mime = {'.js':'text/javascript', '.mjs':'text/javascript', '.css':'text/css',
  '.html':'text/html', '.svg':'image/svg+xml', '.json':'application/json'};

async function fixture(route) {
  const url = new URL(route.request().url());
  const type = mime[path.extname(url.pathname)];
  if (url.origin !== 'https://layout.test' || !type) return route.abort();
  const body = await readFile(path.join(root,url.pathname)).catch(() => null);
  return route.fulfill({status:body ? 200 : 404, contentType:type, body:body || 'Missing'});
}

async function check(browser, touch) {
  const page = await browser.newPage({viewport:touch ? {width:375,height:812} : {width:1280,height:900},hasTouch:touch});
  page.setDefaultTimeout(5000);
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/*',fixture);
  await page.goto('https://layout.test/example/index.html');
  const plan = page.locator('home-layout');
  const drawing = plan.locator('.plan-art img');
  await drawing.waitFor({state:'visible'});
  await drawing.evaluate(img => img.decode());
  const box = await drawing.boundingBox();
  const table = [box.x+box.width*.33, box.y+box.height*.45];
  if (touch) await page.touchscreen.tap(...table);
  else {
    await page.mouse.move(...table);
    await plan.locator('.plan-info').waitFor({state:'visible'});
    await page.mouse.click(...table);
  }
  await plan.locator('.plan-info.is-pinned').waitFor({state:'visible'});
  assert.equal(await plan.locator('.plan-info h3').innerText(),'Worktable');
  assert.equal(await plan.locator('.plan-info strong').innerText(),'7′ × 3′');
  await page.keyboard.press('Escape');
  await plan.locator('.plan-canvas').focus();
  await page.keyboard.press('ArrowRight');
  await page.keyboard.press('Enter');
  await plan.locator('.plan-info.is-pinned').waitFor({state:'visible'});
  assert.equal(await plan.locator('.plan-info h3').innerText(),'Workroom');
  if (process.env.LAYOUT_CAPTURE) await page.screenshot({path:path.join(process.env.LAYOUT_CAPTURE,touch?'touch-room.png':'desktop-room.png')});
  const links = await plan.locator('.plan-actions a:visible').evaluateAll(nodes => nodes.map(a => a.hash));
  assert.ok(links.includes('#workroom') && links.includes('#walk'), JSON.stringify(links));
  await plan.locator('.plan-clear').click();
  await plan.locator('[data-fit]').click();
  await plan.locator('[data-zoom-in]').click();
  assert.notEqual(await plan.locator('output').innerText(),'100%');
  await plan.locator('[data-fit]').click();
  assert.equal(await plan.locator('output').innerText(),'100%');
  await plan.locator('.plan-picker select').selectOption({index:1});
  await drawing.evaluate(img => img.decode());
  assert.match(await drawing.getAttribute('src'),/garden\.svg$/);
  await plan.locator('.plan-expand').click();
  await plan.locator('dialog[open]').waitFor();
  await page.keyboard.press('Escape');
  await plan.locator('dialog[open]').waitFor({state:'hidden'});
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await plan.evaluate(element => element.setAttribute('src','bad.json'));
  await plan.getByRole('button',{name:'Try again'}).waitFor();
  await plan.evaluate(element => element.setAttribute('src','studio.json'));
  await drawing.waitFor();
  if (process.env.LAYOUT_CAPTURE) await page.screenshot({path:path.join(process.env.LAYOUT_CAPTURE,touch?'touch.png':'desktop.png')});
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    await check(browser,false);
    await check(browser,true);
    console.log('Desktop and touch layout checks passed.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode=1; });
