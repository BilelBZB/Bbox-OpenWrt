'use strict';
'require view';
'require rpc';
'require poll';

// LuCI 75a306df (OpenWrt 25.12.6). No shell or generic UCI access.
const api = {};
for (const method of ['status', 'preview', 'apply', 'confirm', 'rollback', 'restore']) {
	api[method] = rpc.declare({
		object: 'mana.network', method, reject: true,
		params: ['preview', 'apply'].includes(method) ? ['profile', 'dns', 'dhcp'] : []
	});
}
const modes = {
	lab: 'Laboratoire · pont sans port',
	bridge: 'Pont Ethernet · eth0 et eth1',
	router: 'Routeur sans NAT · eth0 vers eth1'
};
const dnsHosts = ['198.18.0.2', '198.18.0.3'];
const dhcpRoles = {
	off: 'Désactivé',
	external: 'Autorité externe · pont uniquement',
	local: 'Serveur local · routeur uniquement'
};
const owns = (object, key) => Object.prototype.hasOwnProperty.call(object, key);
const section = (title, ...content) =>
	E('section', { class: 'cbi-section' }, [E('h3', {}, [title]), ...content]);
const paragraph = text => E('p', {}, [text]);
const row = (...nodes) => E('div', {
	style: 'display:flex;flex-wrap:wrap;gap:.8rem;align-items:center;margin:.75rem 0'
}, nodes);
const button = (text, click, style = '') =>
	E('button', { type: 'button', class: 'cbi-button ' + style, click }, [text]);
const select = (name, choices) => E('select', {
	id: 'mana-' + name, class: 'cbi-input-select', style: 'width:100%;max-width:100%'
}, Object.entries(choices).map(([value, name]) => E('option', { value }, [name])));
const field = (text, control) => E('label', { style: 'flex:1 1 14rem;min-width:0' }, [text, control]);

function validStatus(s) {
	return s && s.ok === true && owns(modes, s.profile) && dnsHosts.includes(s.dns)
		&& owns(dhcpRoles, s.dhcp) && typeof s.pending === 'boolean'
		&& (!s.pending || (Number.isInteger(s.remaining) && s.remaining >= 0));
}

function exportReport(s) {
	// Allowlist only. Never copy backend messages or raw configuration.
	const report = {
		schema: 1, target: 'OpenWrt x86/64 lab', hardware_tested: false, flash_allowed: false,
		profile: s.profile, dns: s.dns, dhcp: s.dhcp, pending: s.pending,
		free_kb: Number.isSafeInteger(s.free_kb) ? s.free_kb : null
	};
	const url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' }));
	E('a', { href: url, download: 'mana-lab-diagnostic.json' }).click();
	setTimeout(() => URL.revokeObjectURL(url), 1000);
}

return view.extend({
	handleSaveApply: null,
	handleSave: null,
	handleReset: null,

	load() {
		return api.status().catch(() => null);
	},

	render(initial) {
		const writable = L.hasViewPermission() === true;
		let current = null, busy = false, approved = null, recoveryReads = 0;
		const profile = select('profile', modes);
		const dns = select('dns', Object.fromEntries(dnsHosts.map(ip => [ip, ip])));
		const dhcp = select('dhcp', dhcpRoles);
		const controls = [profile, dns, dhcp];
		const proposal = () => controls.map(input => input.value);
		const summary = E('strong');
		const address = paragraph('');
		const resources = paragraph('');
		const transport = paragraph('');
		const notice = E('p', { role: 'status', 'aria-live': 'polite' });
		const error = E('p', { role: 'alert', style: 'font-weight:bold' });
		const preview = button('Prévisualiser', () => request('preview'));
		const apply = button('Appliquer pour 60 s', () => request('apply'), 'cbi-button-apply');
		const confirm = button('Confirmer', () => request('confirm'), 'cbi-button-positive');
		const rollback = button('Revenir en arrière', () => request('rollback'), 'cbi-button-reset');
		const restore = button('Restaurer la sauvegarde', () => {
			if (restore.disabled || !window.confirm('Réappliquer la configuration précédente pour 60 secondes ?'))
				return;
			return request('restore');
		});
		const refresh = button('Actualiser', () => request('status'));
		const download = button('Exporter le diagnostic', () => {
			if (current) exportReport(current);
		});
		const countdown = paragraph('');
		const pending = section('Confirmation en attente', countdown,
			paragraph('Vérifiez votre accès avant de confirmer. Sans confirmation, le service restaure la configuration précédente, même si vous fermez cette page.'),
			row(confirm, rollback));

		function lock() {
			const locked = busy || !current || !writable;
			const editing = !locked && !current.pending;
			for (const c of [...controls, preview, restore]) c.disabled = !editing;
			apply.disabled = !editing || approved !== JSON.stringify(proposal());
			confirm.disabled = rollback.disabled = locked || !current.pending || !current.remaining;
			pending.hidden = !current || !current.pending;
			refresh.disabled = busy;
			download.disabled = busy || !current;
		}

		function display(state) {
			// The watchdog may hold the transaction lock while restoring services.
			// Retry only reads after a pending state. Never replay a mutation.
			if (current?.pending) recoveryReads = 6;
			current = validStatus(state) ? state : null;
			if (current) recoveryReads = 0;
			approved = null;
			if (!current) {
				error.textContent = 'État indisponible. Vérifiez le service MANA et vos droits, puis actualisez.';
				summary.textContent = 'Configuration inconnue';
				address.textContent = resources.textContent = transport.textContent = '';
			} else {
				profile.value = current.profile;
				dns.value = current.dns;
				dhcp.value = current.dhcp;
				summary.textContent = modes[current.profile] + ' · DNS ' + current.dns + ' · DHCPv4 ' + dhcpRoles[current.dhcp];
				address.textContent = 'br-mana · 198.18.0.1/24' + (current.profile === 'router' ? ' · eth1 198.19.0.1/24' : '');
				transport.textContent = 'DNS et DHCP · configuration lue. Disponibilité des serveurs non mesurée.';
				resources.textContent = 'Mémoire disponible · ' + (Number.isSafeInteger(current.free_kb) ? current.free_kb + ' Kio' : 'inconnue');
				countdown.textContent = current.pending ? 'Délai restant · ' + current.remaining + ' s' : '';
			}
			lock();
		}

		async function request(method) {
			if (busy || (method !== 'status' && (!current || !writable))) return;
			const withArgs = method === 'apply' || method === 'preview';
			const args = withArgs ? proposal() : [];
			if (method === 'preview' && ((args[2] === 'external' && args[0] !== 'bridge') ||
				(args[2] === 'local' && args[0] !== 'router'))) {
				approved = null;
				notice.textContent = '';
				error.textContent = 'Choisissez le pont pour une autorité externe ou le routeur pour le serveur local. Vous pouvez aussi désactiver DHCPv4.';
				lock();
				return;
			}
			if (method === 'apply' && apply.disabled) return;
			if (method !== 'status' && current.pending !== ['confirm', 'rollback'].includes(method)) return;
			busy = true;
			approved = null;
			error.textContent = notice.textContent = '';
			lock();
			try {
				const result = await api[method](...args);
				if (method === 'status') {
					display(result);
				} else if (result && result.ok === true) {
					if (method === 'preview') {
						if (typeof result.message !== 'string' || !result.message.trim()) throw new Error();
						approved = JSON.stringify(args);
					} else {
						display(await api.status());
					}
					if (current) notice.textContent = result.message || 'Opération effectuée.';
				} else {
					if (method !== 'preview') display(await api.status());
					if (current) error.textContent = result?.message || 'Requête refusée.';
				}
			} catch {
				display(null);
			} finally {
				busy = false;
				lock();
			}
		}

		for (const input of controls) input.addEventListener('change', () => {
			approved = null;
			notice.textContent = error.textContent = '';
			lock();
		});
		display(initial);
		poll.add(() => {
			if (busy) return;
			if (current?.pending) return request('status');
			if (!current && recoveryReads > 0) {
				recoveryReads--;
				return request('status');
			}
		}, 3);

		return E('div', { style: 'overflow-wrap:anywhere' }, [
			E('h2', {}, ['MANA · Réseau du laboratoire']),
			section('État', summary, address, transport, resources, row(refresh, download),
				paragraph(writable ? 'Banc virtuel x86/64 · aucune validation sur Bbox.' : 'Lecture seule · aucune modification autorisée.')),
			pending,
			section('Profils et services',
				row(field('Profil réseau', profile), field('DNS externe de test', dns), field('DHCPv4', dhcp)),
				paragraph('Le serveur DHCPv4 local reste arrêté avec une autorité externe. Les profils ne lancent ni serveur DHCPv6 ni annonces de routeur IPv6. Aucun NAT automatique.'),
				row(preview, apply), notice, error),
			section('Radios et sécurité',
				paragraph('2,4 GHz · 5 GHz · 6 GHz — matériel et pilotes inconnus. MLO et largeur de 320 MHz indisponibles. WPS et adoption automatique désactivés.'),
				paragraph('Point d’accès et station Wi-Fi indisponibles. Un pont WDS exige quatre adresses aux deux extrémités. Le pseudo-pont IPv4 ne garantit ni IPv6 ni la transparence Ethernet.'),
				paragraph('EasyMesh requiert un contrôleur identifié. Le réseau maillé 802.11s nécessite des pairs compatibles. Ces modes restent bloqués.')),
			section('Sauvegarde et mises à jour',
				paragraph('La sauvegarde locale couvre la configuration réseau du banc. La restauration exige une nouvelle confirmation.'),
				row(restore), paragraph('Diagnostic expurgé disponible dans État. Les mises à jour matérielles sont verrouillées. Ne flashez aucune image du laboratoire.'))
		]);
	}
});
