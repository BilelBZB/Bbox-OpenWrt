'use strict';
const { chromium } = require('playwright');
const readline = require('node:readline');
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');

const prefix = 'reports/browser-' + Date.now();
const host = 'http://198.19.90.1';
const url = host + '/cgi-bin/luci/admin/network/mana';
const lines = readline.createInterface({input: process.stdin});
const queue = [];
lines.on('line', line => queue.shift()(JSON.parse(line)));
function ask(data) {
    return new Promise(resolve => {
        queue.push(resolve);
        process.stdout.write(JSON.stringify(data) + '\n');
    });
}

async function start() {
    // Never open the user's profile. Keep the dedicated test directory outside Git.
    const profile = require('node:fs').mkdtempSync('build/chrome-lab-');
    const context = await chromium.launchPersistentContext(require('node:path').resolve(profile), {
        locale: 'fr-FR', serviceWorkers: 'block',
        channel: 'chrome', headless: true,
        args: ['--disable-background-networking', '--proxy-server=http://127.0.0.1:0', '--host-resolver-rules=MAP * ~NOTFOUND']
    });
    const browser = context.browser();
    browser.on('disconnected', () => console.error('Chrome disconnected'));
    try {
        console.error('Chrome', browser.version(), 'Playwright', require('playwright/package.json').version);
        await context.route('**/*', async route => {
            const req = route.request();
            if (new URL(req.url()).origin !== host)
                return route.abort();
            const r = await ask({method: req.method(), url: req.url(), headers: await req.allHeaders(),
                data: req.postDataBuffer()?.toString('base64') || ''});
            await route.fulfill({...r, body: Buffer.from(r.body, 'base64')});
        });
        const page = await context.newPage();
        page.setDefaultTimeout(50000);
        let authenticated = false;
        const errors = [];
        page.on('pageerror', err => {
            if (!authenticated && err.message.includes('uci/get') && err.message.includes('Access denied'))
                console.error('LuCI refused uci/get on login screen');
            else
                errors.push(err.name);
        });
        const button = name => page.getByRole('button', {name, exact: true});
        const selector = name => page.locator('#mana-' + name);
        const title = page.getByText('MANA · Réseau du laboratoire', {exact: true});
        const snap = async name => {
            const filename = prefix + '-' + name + '.png';
            const bytes = await page.screenshot({path:filename, fullPage:true, mask:[page.locator('input[type=password]')]});
            console.error(filename, createHash('sha256').update(bytes).digest('hex'));
        };
        async function login(cmd) {
            authenticated = false;
            const pin = await ask(cmd);
            await page.goto(url);
            assert.equal(await page.locator('[name=luci_username]').inputValue(), 'root');
            await page.locator('[name=luci_password]').fill(pin);
            await page.locator('[name=luci_password]').press('Enter');
            await title.waitFor();
            authenticated = true;
        }
        const expected = async (phase, dns) => {
            const state = await page.evaluate(async () => {
                const r = await fetch('/cgi-bin/check', {cache:'no-store'});
                return (await r.text()).trim();
            });
            assert.equal(state, phase + ' lab ' + dns + ' ' + dns + ' 1 true');
            assert.equal(await selector('dns').inputValue(), dns);
            console.error('PASS UCI and netifd', phase, dns);
        };
        const rpc = (session, method) => page.evaluate(async ([id, op]) => {
            const r = await fetch('/ubus', {method:'POST', headers:{'Content-Type':'application/json'},
                body: JSON.stringify({jsonrpc:'2.0', id:1, method:'call',
                    params:[id || L.env.sessionid, 'mana.network', op, {}]})});
            const data = await r.json();
            return data.result?.[0] ?? data.error?.code;
        }, [session, method]);
        const off = '198.18.0.2', chosen = '198.18.0.3';
        const preview = button('Prévisualiser');
        const apply = button('Appliquer pour 60 s');
        const confirm = button('Confirmer');
        async function change(dns) {
            await selector('dns').selectOption(dns);
            assert(await apply.isDisabled());
            await preview.click();
            await apply.click();
            await confirm.waitFor();
            await expected('PENDING', dns);
        }
        await login('login');
        assert.equal(await selector('profile').locator('option').count(), 3);
        assert.equal(await selector('dhcp').inputValue(), 'off');
        await expected('CONFIRMED', off);
        assert.equal(await rpc(null, 'status'), 0);
        for (const op of ['status', 'confirm', 'apply']) {
            const denied = await rpc('0'.repeat(32), op);
            assert([6, -32002].includes(denied), 'anonymous ACL failed ' + denied);
        }
        console.error('PASS RPC ACL');
        await snap('desktop');
        await selector('dhcp').selectOption('local');
        await preview.click();
        await page.getByText('Choisissez le pont', {exact:false}).waitFor();
        assert(await apply.isDisabled());
        await expected('CONFIRMED', off);
        await selector('dhcp').selectOption('off');
        await change(chosen);
        await snap('pending');
        await confirm.click();
        await page.getByText('Configuration confirmée.', {exact:true}).waitFor();
        await expected('CONFIRMED', chosen);
        await page.reload();
        await title.waitFor();
        await expected('CONFIRMED', chosen);
        await page.setViewportSize({width:390,height:844});
        assert(await page.evaluate(() => ['profile','dns','dhcp'].every(key => {
            const rect = document.getElementById('mana-' + key).getBoundingClientRect();
            return rect.width > 0 && rect.x >= 0 && rect.right <= innerWidth;
        })));
        await snap('mobile');
        await change(off);
        await confirm.waitFor({state:'hidden',timeout:170000});
        // The watchdog may be restarting dnsmasq while the poll sees a busy
        // transaction. Distinguish the disabled UI from a completed rollback.
        const deadline = Date.now() + 40000;
        while (true) {
            const done = await page.evaluate(async () => {
                const response = await fetch('/cgi-bin/check', {cache:'no-store'});
                return (await response.text()).startsWith('ROLLED_BACK ');
            });
            if (done) break;
            assert(Date.now() < deadline, 'Rollback did not finish');
            await new Promise(resolve => setTimeout(resolve, 1000));
        }
        await page.waitForFunction(() => !document.getElementById('mana-dns').disabled);
        await expected('ROLLED_BACK', chosen);
        await snap('rollback');
        await page.goto('about:blank');
        await login('reboot');
        await expected('ROLLED_BACK', chosen);
        await snap('reconnected');
        assert.deepEqual(errors, []);
        await page.goto('about:blank');
        await context.unrouteAll({behavior:'wait'});
        await context.clearCookies();
        await page.close();
        console.error('PASS browser end to end');
    } catch (error) {
        console.error('Browser error', error.name, error.stack.match(/browser\.js:\d+/g));
        throw error;
    } finally {
        const close = async () => {
            if (context) await context.close();
            console.error('Context closed');
            assert(!browser.isConnected());
        };
        await new Promise(resolve => process.stdout.write(JSON.stringify('done-http') + '\n', resolve));
        let timer;
        try {
            await Promise.race([close(), new Promise((_, reject) => {
                timer = setTimeout(() => reject(new Error('Chrome shutdown timeout')), 90000);
            })]);
            console.error('Chrome closed');
        } catch (error) {
            console.error('Chrome shutdown error', error.name);
            throw error;
        } finally {
            clearTimeout(timer);
        }
    }
}
function finish(code) {
    lines.close();
    process.exit(code);
}
start().then(() => finish(0), err => {
    console.error('Failed', err.name, err.stack.split('\n').filter(l=>l.includes('browser.js:')).map(l=>l.match(/browser\.js:\d+/)[0]));
    finish(1);
});
