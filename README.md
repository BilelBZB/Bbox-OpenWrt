# Bbox-OpenWrt R12 · qualifiée sous QEMU x86/64

**Aucun flash sur Bbox.** OpenWrt 25.12.6, Rust actif par défaut, secours ucode réversible. Les deux campagnes passent chacune les 11 critères historiques avec les mêmes seuils. 20 suites fonctionnelles réussies couvrant 29 objectifs, 323 200 événements sous pression mémoire et 3 200 prioritaires comptabilisés. Cette qualification vaut pour le banc documenté. `hardware_tested=false`, `flash_allowed=false`.

Le banc R12 mesure les phases du démarrage, contrôle la charge Windows et limite les migrations entre classes de cœurs du seul QEMU de comparaison. Deux variantes du répartiteur RPC restent confinées aux tests faute de bénéfice reproductible. Les chemins de gestion et d’observation du firmware restent ceux de la R11.

[Qualification et reconstruction](docs/qualification-r12.md) · [Rapport](docs/r12.json) · [Seuils](docs/gates-r12.md) · [Protocole](docs/protocol12.md) · [Issue 10](https://github.com/BilelBZB/Bbox-OpenWrt/issues/10)

## Archives R11 et antérieures

# Bbox-OpenWrt R11 · candidate QEMU non qualifiée

Rust est le moteur actif au démarrage. Ucode assure le secours réversible. L’optimisation de la réponse RPC de statut réduit le p95 en charge de 47,3 % dans la comparaison sur une même VM. Les deux campagnes respectent les budgets CPU et le p95 en contention. Le démarrage de la première et le RPC au repos de la seconde échouent aux seuils R10. Aucune promotion stable.

20 suites fonctionnelles réussies couvrant 29 objectifs, 193 920 événements sous pression mémoire. OpenWrt 25.12.6 x86/64 uniquement. Aucun flash. `hardware_tested=false`, `flash_allowed=false`.

[Qualification et reconstruction](docs/qualification-r11.md) · [Rapport](docs/r11.json) · [Seuils](docs/gates-r11.md) · [Issue 9](https://github.com/BilelBZB/Bbox-OpenWrt/issues/9)

## Archives R10 et antérieures

# Bbox-OpenWrt R10 · candidate QEMU non qualifiée

**Rust est actif dès le démarrage de l’image standard**, sans marqueur. Ucode est fourni dans le même paquet et prend le relais après deux arrêts imprévus ou si le module échoue au contrôle d’intégrité. L’image de secours démarre directement sur ucode.

20 suites fonctionnelles réussies couvrant 29 objectifs R3. La promotion qualifiée est refusée car le p95 RPC en contention dépasse la marge dans les deux campagnes et le CPU sous charge dépasse le budget dans la seconde. La variante de priorité réduite échoue au repos. Les versions antérieures sont conservées.

[Qualification, utilisation et reconstruction](docs/qualification-r10.md) · [Rapport](docs/r10.json) · [Seuils](docs/gates-r10.md) · [Issue 8](https://github.com/BilelBZB/Bbox-OpenWrt/issues/8)

OpenWrt 25.12.6 x86/64, laboratoire uniquement. **Aucun flash.** `hardware_tested=false`, `flash_allowed=false`.

## Archives R9 et antérieures

# Bbox-OpenWrt — R9 hybride en laboratoire

[Qualification et reconstruction](docs/qualification-r9.md) · [Résultats et empreintes](docs/r9.json) · [Série 1](docs/series9-0.json) · [Série 2](docs/series9-1.json) · [Issue #7](https://github.com/BilelBZB/Bbox-OpenWrt/issues/7)

La variante R9 réutilise la réponse de l’observateur Rust tant que son état ne change pas. Les douze critères de performance passent dans chacune des deux campagnes QEMU. Les vingt suites directes couvrent les 29 objectifs historiques. Candidature admissible à la revue de promotion en laboratoire. Ucode reste la référence par défaut. L’observateur reste inactif sans activation explicite. Aucun RPC réseau réécrit. hardware_tested=false et flash_allowed=false.

## Archive R8 et versions antérieures

# Bbox-OpenWrt — R8 hybride expérimentale

[Qualification R8](docs/qualification-r8.md) · [Rapport](docs/r8.json) · [Mesures](docs/paired8.json) · [Réplication](docs/paired8-replica.json) · [Issue #6](https://github.com/BilelBZB/Bbox-OpenWrt/issues/6)

Le moteur événementiel hybride réduit les latences prioritaires sous QEMU. Le p95 RPC dépasse le témoin dans les deux séries. **Rust reste expérimental et ucode reste la référence.** Le backend RPC R7 est conservé. La variante est séparée et inactive par défaut. Seule cible testée OpenWrt 25.12.6 x86/64 en laboratoire. Aucun flashage. hardware_tested=false et flash_allowed=false.

## Archive des versions précédentes

# Bbox-OpenWrt — R7 expérimentale

[Qualification et reconstruction](docs/qualification-r7.md) · [Preuves](docs/r7.json) · [RPC](docs/rpc-r7.md) · [Sécurité](docs/security-r7.md) · [Routeur](docs/transit-r7.md) · [Issue #5](https://github.com/BilelBZB/Bbox-OpenWrt/issues/5)

**Laboratoire OpenWrt 25.12.6 sous QEMU x86/64. Aucune image installable sur Bbox.** hardware_tested=false et flash_allowed=false.

Le projet étudie un lien Wi-Fi vers Ethernet. La R7 réduit le coût du statut en regroupant les lectures UCI sous verrou, vérifie les transitions du journal et mesure les files derrière un routeur virtuel. Aucun choix de file ou d’accélération n’est imposé. L’observateur reste facultatif. Le matériel FAST 5696b est une hypothèse à vérifier.

## Historique de la branche r4–r6

Les commandes historiques qui suivent concernent uniquement les anciennes versions.

# Bbox-OpenWrt — r6 de laboratoire

[Qualification et reconstruction r6](docs/qualification-r6.md) · [Résultats](docs/r6.json) · [Décisions réseau](docs/queues.md) · [Observateur](docs/events.md)

OpenWrt 25.12.6 sous QEMU x86/64. Les 20 suites techniques passent. Le délai adaptatif est rejeté et l’observation est désactivée par défaut. Poursuivre les mesures de latence avant toute promotion. hardware_tested=false et flash_allowed=false.

## Archive r3 sur dev/bbox-wifi7-custom

Les commandes ci-dessous concernent la référence gelée 9f2d6c9. Pour r6 suivre la procédure en tête de page.

# Bbox-OpenWrt

**Laboratoire x86/64 uniquement. Aucune image installable sur Bbox. Aucun flash.**

Ce projet étudie un lien Wi-Fi vers Ethernet pour plusieurs clients au bureau. La cible candidate est une seconde Bbox Wi-Fi 7 XT FAST 5696b. Le [dossier matériel](hardware/evidence.md) distingue les caractéristiques publiées des éléments encore inconnus sur l'exemplaire. Le mode station et le pont quatre adresses exigent des preuves côté pilote et point d'accès.

## Ce qui fonctionne

- OpenWrt 25.12.6 démarre dans QEMU en émulation logicielle avec une racine volatile et un [journal de profils confirmés](docs/persistence.md) sur disque virtuel dédié. Le laboratoire de base ne possède aucune carte réseau.
- Le paquet mana-network valide les profils lab, bridge et router, applique des réglages UCI, contrôle la santé locale et restaure la configuration sans dépendre du navigateur. Les profils radio restent verrouillés. Aucun NAT ajouté.
- luci-app-mana-network fournit la vue française et utilise rpcd avec ACL. Le serveur HTTP écoute sur la boucle locale de la VM.
- mana-diagnostics fournit des compteurs expurgés et des décisions ucode testables sur les erreurs DNS, les délais de reconnexion et les paramètres de file. Ces décisions ne pilotent pas encore une radio.
- Les outils de [contrôle hors ligne](hardware/board.py) vérifient les manifestes, les tailles et les empreintes. Le verrou de fabrication de carte reste fermé.

## Compilation et essais r3

Suivre [la procédure de construction](NEXT_SESSION.md). Les scripts assemblent le noyau et la racine officiels avec trois APK locaux et compilent la politique ucode. Les résultats portent sur le laboratoire. Voir [DHCP et VLAN](docs/dhcp.md), [les mesures CAKE](docs/cake.md), [le navigateur](tests/browser.md) et [la recette détaillée](reports/tests.json). Le réseau domestique et les radios restent hors du banc.

`hardware_tested=false` · `flash_allowed=false`

## Reprise

Branche de travail `dev/bbox-wifi7-custom`. Consulter [la suite du chantier](NEXT_SESSION.md), [les essais](STATUS.md), [la matrice matérielle](hardware/support-matrix.md) et [la procédure de réception](hardware/reception-materiel.md). Aucun accès au réseau domestique n'est nécessaire aux tests. Les images du banc, captures et observations privées restent hors Git.

## Provenance et licence

Les sources originales de ce dépôt sont sous **GPL-2.0-only**, texte dans [LICENSE](LICENSE). Ce dépôt d'intégration possède son propre historique. Il utilise les distributions [OpenWrt du projet amont](https://github.com/openwrt/openwrt/tree/v25.12.6) et [LuCI](https://github.com/openwrt/luci/tree/75a306df84a020c57a631ef5b4c02ace56d93387). Les droits des auteurs amont et les licences propres à chaque composant sont conservés. Voir [COPYING OpenWrt](https://github.com/openwrt/openwrt/blob/v25.12.6/COPYING). Aucun logiciel constructeur, binaire amont ou outil de compilation n'est redistribué ici.
