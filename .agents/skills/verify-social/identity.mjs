#!/usr/bin/env node
import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { resolve, join } from 'node:path';

const run = resolve(process.argv[2]);
const evidence = join(run, 'evidence');
const read = (file) => readFileSync(join(run, file), 'utf8').trim();
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_ENTRY);
const { Client } = createRequire(join(run, 'app/package.json'))('pg');
const startup = JSON.parse(read('evidence/server.log'));
assert.match(startup.url, /^http:\/\/127\.0\.0\.1:\d+$/);
const username = `verify-${randomBytes(6).toString('hex')}`;
const password = randomBytes(20).toString('hex');
const nickname = 'social verification';

const db = new Client({
  host: '127.0.0.1', port: Number(read('live/pg-port')), user: 'social_verify',
  database: 'postgres', password: read('live/pg-password'), connectionTimeoutMillis: 3000,
});
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_BIN, headless: true,
});
const steps = [];
const save = (outcome) => writeFileSync(join(evidence, 'identity.json'), JSON.stringify({
  outcome, candidateHead: read('evidence/head'), url: startup.url, journey: 'identity', steps,
}, null, 2) + '\n');
try {
  await db.connect();
  assert.equal((await db.query('SELECT count(*)::int AS n FROM social.records')).rows[0].n, 0);
  const context = await browser.newContext({ viewport: { width: 1060, height: 820 }, serviceWorkers: 'block' });
  const offOrigin = new Set();
  await context.route('**/*', (route) => {
    const origin = new URL(route.request().url()).origin;
    if (origin === startup.url) return route.continue();
    offOrigin.add(origin);
    return route.abort();
  });
  const page = await context.newPage();
  page.setDefaultTimeout(12000);
  const button = (name) => page.getByRole('button', { name, exact: true });
  const textbox = (name) => page.getByRole('textbox', { name, exact: true });
  const type = async (name, value) => {
    await textbox(name).click();
    const input = page.locator(name === '密码' ? 'input[type=password]:focus' : 'input:not([type=password]):focus');
    await input.waitFor();
    await page.keyboard.press('Control+a');
    await page.keyboard.type(value, { delay: 25 });
    assert.ok((await input.inputValue()) === value, `Flutter input did not retain the full ${name} value`);
  };
  const photo = (name) => page.screenshot({ path: join(evidence, name + '.png') });
  const clickedResponse = async (label, path, status) => {
    const [response] = await Promise.all([
      page.waitForResponse((r) => new URL(r.url()).pathname === path && r.request().method() === 'POST'),
      button(label).click(),
    ]);
    assert.equal(response.status(), status);
    steps.push({ action: label, method: 'POST', path, status });
    return response;
  };
  const sessions = async (id) => {
    const result = await db.query(
      "SELECT count(*)::int AS n FROM social.records WHERE collection = 'identity.sessions' AND value::jsonb->>'userId' = $1",
      [id],
    );
    return result.rows[0].n;
  };
  const loginEntry = button('登录 / 注册').first();
  const openAuth = () => loginEntry.click();
  const showProfile = async () => {
    const logout = button('退出登录');
    if (!(await logout.isVisible())) {
      const profileTab = page.getByRole('tab', { name: /^我的/ }).or(
        page.getByRole('button', { name: /^我的(?:$|[,，\s])/ }),
      );
      await profileTab.click();
    }
    await logout.waitFor();
    await button('编辑资料与隐私').waitFor();
  };
  await page.goto(startup.url, { waitUntil: 'domcontentloaded' });
  const semantics = page.locator('flt-semantics-placeholder');
  await semantics.waitFor({ state: 'attached' });
  await semantics.evaluate((element) => element.click());
  await openAuth();
  await button('没有账号，注册').click();
  await page.getByText('创建账号', { exact: true }).waitFor();
  await photo('01-register');
  await type('账号名', username);
  await type('密码', password);
  await type('昵称（可选）', nickname);
  const registration = await clickedResponse('注册并登录', '/api/auth/register', 201);
  const id = (await registration.json()).user.id;
  assert.match(id, /^[0-9a-f-]{36}$/);
  await page.getByText('创建账号', { exact: true }).waitFor({ state: 'hidden' });
  const { rows } = await db.query(
    "SELECT value::jsonb->>'username' AS username, value::jsonb#>>'{profile,nickname}' AS nickname FROM social.records WHERE collection = 'identity.accounts' AND key = $1",
    [id],
  );
  assert.deepEqual(rows, [{ username, nickname }]);
  assert.equal(await sessions(id), 1);
  await showProfile();
  steps.push({ assert: 'account persisted, own profile visible, and one session exists' });
  await photo('02-profile-registered');
  await clickedResponse('退出登录', '/api/auth/logout', 200);
  assert.equal(await sessions(id), 0);
  await openAuth();
  await type('账号名', username);
  await type('密码', password);
  const login = await clickedResponse('登录', '/api/auth/login', 200);
  const loggedIn = (await login.json()).user;
  assert.equal(loggedIn.id, id);
  assert.equal(loggedIn.profile.nickname, nickname);
  await page.getByText('欢迎回来', { exact: true }).waitFor({ state: 'hidden' });
  await showProfile();
  assert.equal(await sessions(id), 1);
  await photo('03-profile-reopened');
  await clickedResponse('退出登录', '/api/auth/logout', 200);
  assert.equal(await sessions(id), 0);
  await loginEntry.waitFor();
  await photo('04-signed-out');
  assert.deepEqual([...offOrigin], []);
  steps.push({ assert: 'same account can sign in again, final session removed, guest restored, no off-origin browser requests' });
  save('PASS');
} catch (error) {
  save('FAIL');
  throw error;
} finally {
  await browser.close();
  await db.end();
}
