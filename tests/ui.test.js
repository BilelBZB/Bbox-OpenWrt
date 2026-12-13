'use strict';
// node --test tests/ui.test.js
// T23 · DOM et transport synthétiques. Le module réellement livré est évalué.
// Le routage HTTP, l’authentification, les styles et rpcd nécessitent LuCI.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const overlay = 'packages/luci-app-mana-network/files';
const read = file => fs.readFileSync(file, 'utf8');
const menu = JSON.parse(read(overlay + '/usr/share/luci/menu.d/luci-app-mana-network.json'))['admin/network/mana'];
const acl = JSON.parse(read('packages/mana-network/files/usr/share/rpcd/acl.d/mana-network.json'))[menu.depends.acl[0]];
const src = read(overlay + '/www/luci-static/resources/view/' + menu.action.path + '.js');
const init = new Function('view', 'rpc', 'poll', 'L', 'E', 'window', 'URL', 'setTimeout', src);
const data = { ok: true, profile: 'lab', dns: '198.18.0.2', dhcp: 'off', pending: false, free_kb: null };

async function harness({ writable = true, state = data, okRestore = true } = {}) {
	const calls = [], nodes = [];
	const ctx = { state, calls };
	function E(tag, attributes = {}, children = []) {
		const el = {
			tag, ...attributes, children,
			querySelector(tag) { return children.find(child => child.tag === tag); },
			addEventListener(event, handler) { this[event] = handler; }
		};
		if (tag === 'a') el.click = () => { ctx.file = el.download; };
		nodes.push(el);
		return el;
	}
	const rpc = { declare({ object, method, params, reject }) {
		assert.equal(object, 'mana.network');
		assert.equal(reject, true);
		assert.deepEqual(params, ['preview','apply'].includes(method) ? ['profile','dns','dhcp'] : []);
		assert.ok(acl[['status','preview'].includes(method) ? 'read' : 'write'].ubus[object].includes(method));
		return async (...args) => {
			calls.push([method, ...args]);
			if (ctx.fail) throw new Error('RPC denied');
			if (method === 'status') return ctx.state;
			if (ctx.reply) return ctx.reply;
			if (method === 'apply') {
				const [profile, dns, dhcp] = args;
				ctx.state = { ...ctx.state, profile, dns, dhcp, pending: true, remaining: 60 };
			}
			if (method === 'restore') ctx.state = { ...data, pending: true, remaining: 60 };
			if (method === 'confirm') ctx.state = { ...ctx.state, pending: false };
			if (method === 'rollback') ctx.state = data;
			return { ok: true, message: 'Aperçu de test' };
		};
	} };
	const module = init({ extend: v => v }, rpc, { add: fn => { ctx.poll = fn; } },
		{ hasViewPermission: () => writable }, E, { confirm: () => okRestore },
		{ createObjectURL(blob) { ctx.blob = blob; return 'blob:lab'; }, revokeObjectURL() {} }, fn => fn());
	module.render(await module.load());
	ctx.by = label => nodes.find(n => n.children[0] === label || n.id === 'mana-' + label || n.role === label);
	ctx.click = name => {
		const btn = ctx.by(name);
		assert.equal(btn.disabled, false, name);
		return btn.click();
	};
	ctx.set = (field, value) => {
		const el = ctx.by(field);
		el.value = value;
		el.change();
	};
	ctx.text = nodes.flatMap(n => n.children.filter(c => typeof c === 'string')).join(' ');
	return ctx;
}

const preview = 'Prévisualiser', apply = 'Appliquer pour 60 s', restore = 'Restaurer la sauvegarde';

test('T23 · aperçu invalidé à chaque modification, anti double-clic, confirmation explicite', async () => {
	const h = await harness();
	assert.ok(h.by(apply).disabled);
	h.set('profile', 'router');
	h.set('dhcp', 'local');
	await h.click(preview);
	assert.equal(h.by(apply).disabled, false);
	h.set('dns', '198.18.0.3');
	assert.ok(h.by(apply).disabled);
	await h.click(preview);
	const first = h.click(apply);
	assert.ok(h.by(apply).disabled);
	await h.by(apply).click();
	await first;
	assert.deepEqual(h.calls.filter(c => c[0] === 'apply'), [['apply','router','198.18.0.3','local']]);
	assert.ok(h.by('profile').disabled);
	await h.click('Confirmer');
	assert.ok(h.by('Confirmer').disabled);
	assert.equal(h.by('profile').value, 'router');
});

test('T23 · rejet métier, réponse vide, perte RPC et reprise', async () => {
	const h = await harness();
	h.reply = { ok: false, message: 'DHCP interdit <img>' };
	await h.click(preview);
	assert.equal(h.by('alert').textContent, h.reply.message);
	assert.ok(h.by(apply).disabled);
	h.reply = { ok: true, message: '' };
	await h.click(preview);
	assert.ok(h.by(apply).disabled);
	h.fail = true;
	await h.click('Actualiser');
	assert.match(h.by('alert').textContent, /indisponible/);
	assert.ok(h.by(preview).disabled);
	h.fail = false;
	await h.click('Actualiser');
	assert.equal(h.by(preview).disabled, false);
});

test('T23 · reprise après déconnexion, retour manuel puis expiration gérée côté service', async () => {
	const h = await harness({ state: { ...data, pending: true, remaining: 9, profile: 'bridge' } });
	await h.click('Revenir en arrière');
	assert.equal(h.by('profile').value, 'lab');
	await h.click(restore);
	assert.ok(h.by(restore).disabled);
	h.state = { ...data, pending: true, remaining: 0 };
	await h.poll();
	assert.ok(h.by('Confirmer').disabled);
	h.state = data;
	await h.poll();
	assert.equal(h.by(restore).disabled, false);
	assert.deepEqual(h.calls.map(c => c[0]), ['status','rollback','status','restore','status','status','status']);
});

test('T23 · annulation de restauration et lecture seule', async () => {
	const h = await harness({ okRestore: false });
	await h.click(restore);
	assert.deepEqual(h.calls, [['status']]);
	const ro = await harness({ writable: false });
	for (const key of [preview, apply, restore, 'Confirmer', 'Revenir en arrière']) {
		assert.ok(ro.by(key).disabled);
		await ro.by(key).click();
	}
	assert.deepEqual(ro.calls, [['status']]);
});

test('T23 · capacités inconnues, état incohérent et export par liste positive', async () => {
	const h = await harness({ state: { ...data, secret: 'private-test', message: 'private-test' } });
	assert.match(h.text, /pilotes inconnus/);
	assert.match(h.text, /quatre adresses/);
	assert.deepEqual(h.by('profile').children.map(n => n.value), ['lab','bridge','router']);
	h.click('Exporter le diagnostic');
	assert.equal(h.file, 'mana-lab-diagnostic.json');
	const report = await h.blob.text();
	assert.doesNotMatch(report, /private-test/);
	assert.equal(JSON.parse(report).flash_allowed, false);
	assert.equal(JSON.parse(report).free_kb, null);
	for (const state of [null, { ...data, profile: 'constructor' }, { ...data, pending: true }]) {
		h.state = state;
		await h.click('Actualiser');
		assert.ok(h.by(preview).disabled);
		assert.ok(h.by('Exporter le diagnostic').disabled);
	}
});

test('T23 · combinaison DHCP incohérente refusée sans modification implicite', async () => {
	const h = await harness();
	h.set('dhcp', 'external');
	await h.click(preview);
	assert.match(h.by('alert').textContent, /autorité externe/);
	assert.equal(h.by('profile').value, 'lab');
	assert.ok(h.by(apply).disabled);
	assert.deepEqual(h.calls, [['status']]);
	h.set('profile', 'bridge');
	await h.click(preview);
	assert.deepEqual(h.calls.at(-1), ['preview','bridge','198.18.0.2','external']);
});

test('T23 · lecture automatique bornée après verrou de restauration', async () => {
	for (const recover of [true, false]) {
		const h = await harness({ state: { ...data, pending: true, remaining: 1 } });
		h.fail = true;
		await h.poll();
		assert.ok(h.by(preview).disabled);
		h.state = data;
		h.fail = !recover;
		for (let i = 0; i < 10; i++) await h.poll();
		assert.equal(h.by(preview).disabled, !recover);
		assert.deepEqual(h.calls.map(c => c[0]), Array(recover ? 3 : 8).fill('status'));
	}
});
