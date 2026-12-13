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

# R9 — qualification logicielle réussie

[Qualification et reconstruction](docs/qualification-r9.md) · [Résultats et empreintes](docs/r9.json) · [Série 1](docs/series9-0.json) · [Série 2](docs/series9-1.json) · [Issue #7](https://github.com/BilelBZB/Bbox-OpenWrt/issues/7)

La variante R9 réutilise la réponse de l’observateur Rust tant que son état ne change pas. Les douze critères de performance passent dans chacune des deux campagnes QEMU. Les vingt suites directes couvrent les 29 objectifs historiques. Candidature admissible à la revue de promotion en laboratoire. Ucode reste la référence par défaut. L’observateur reste inactif sans activation explicite. Aucun RPC réseau réécrit. hardware_tested=false et flash_allowed=false.

## Archive R8 et versions antérieures

# R8 — expérience terminée, promotion refusée

[Qualification R8](docs/qualification-r8.md) · [Rapport](docs/r8.json) · [Mesures](docs/paired8.json) · [Réplication](docs/paired8-replica.json) · [Issue #6](https://github.com/BilelBZB/Bbox-OpenWrt/issues/6)

Le moteur événementiel hybride réduit les latences prioritaires sous QEMU. Le p95 RPC dépasse le témoin dans les deux séries. **Rust reste expérimental et ucode reste la référence.** Le backend RPC R7 est conservé. La variante est séparée et inactive par défaut. Seule cible testée OpenWrt 25.12.6 x86/64 en laboratoire. Aucun flashage. hardware_tested=false et flash_allowed=false.

## Archive des versions précédentes

# R7 — qualification logicielle

[Qualification et reconstruction](docs/qualification-r7.md) · [Preuves](docs/r7.json) · [RPC](docs/rpc-r7.md) · [Sécurité](docs/security-r7.md) · [Routeur](docs/transit-r7.md) · [Issue #5](https://github.com/BilelBZB/Bbox-OpenWrt/issues/5)

**Laboratoire OpenWrt 25.12.6 sous QEMU x86/64. Aucune image installable sur Bbox.** hardware_tested=false et flash_allowed=false.

23 contrôles exécutables réussis, avec couverture des 20 suites r6 et des 29 scénarios r3. Les périmètres se recouvrent. Deux essais du banc ont échoué avant correction et rejeu. La règle adaptative ne franchit toujours pas le seuil expérimental. Les limites de confiance de QEMU et 7-Zip, les APK locaux non signés et le coût sous rafales restent documentés. Aucune validation physique.

## Historique de la branche r4–r6

Les commandes historiques qui suivent concernent uniquement les anciennes versions.

# État de la candidate r6

[Qualification et reconstruction r6](docs/qualification-r6.md) · [Résultats](docs/r6.json) · [Décisions réseau](docs/queues.md) · [Observateur](docs/events.md)

OpenWrt 25.12.6 sous QEMU x86/64. Les 20 suites techniques passent. Le délai adaptatif est rejeté et l’observation est désactivée par défaut. Poursuivre les mesures de latence avant toute promotion. hardware_tested=false et flash_allowed=false.

## Archive r3 sur dev/bbox-wifi7-custom

Les commandes ci-dessous concernent la référence gelée 9f2d6c9. Pour r6 suivre la procédure en tête de page.

# R3 du 13 décembre 2026

**OpenWrt 25.12.6 x86/64, trois paquets 0.1.0-r3. Aucune image installable sur Bbox.**

Le [rapport de recette](reports/tests.json) compte **29 PASS, 0 FAIL, 0 BLOCKED et 0 SKIPPED** dans le laboratoire. Les 24 scénarios de [r2](docs/tests-r2.json) sont complétés par T25 DHCPv6 actif, T26 performance, T27 navigateur, T28 image livrée et T29 stockage côté hôte. La validation Bbox reste **BLOCKED** hors de cette série. La FAST 5696b est une cible candidate. Voir [les éléments matériels](hardware/evidence.md).

## Résultats déterminants

- **T14** a conservé le pont confirmé et le DNS après deux redémarrages complets. Le disque est resté identique. Un routeur temporaire avec serveur DHCP a été abandonné au démarrage suivant. Les onze exécutions couvrent aussi les refus, confirmations concurrentes, corruption, interruption de secteur, disque absent et générations incohérentes. Voir [la persistance](docs/persistence.md).
- **Réseau** — 27 trames transmises et 27 bloquées sur le pont IPv4, 60 sondes de pont IPv6, quatre échanges avec odhcpd. Aucune fuite observée entre segments 20 et 30 dans [les cas testés](docs/dhcp.md).
- **CAKE** — les [douze mesures](docs/cake.md) montrent la limitation de débit. Aucun gain de délai démontré. Zéro perte ICMP sur 96 sondes, malgré les rejets de file et retransmissions TCP.
- **LuCI** — [Chrome et Playwright](tests/browser.md) vérifient le formulaire français, les accès RPC, l’application temporaire, la confirmation, l’expiration naturelle, le retour automatique à la valeur confirmée et la reconnexion après arrêt. Le contrôle indépendant lit UCI et netifd. Les cinq captures sont locales.
- **Livraison** — le dernier changement de paquet, 019dc79, concerne la reprise de lecture dans LuCI. Les APK réseau et diagnostic des essais T14 et DHCP sont identiques aux exemplaires livrés. La mesure CAKE a utilisé la construction précédente de la même révision avant intégration du filtre IPv6 facultatif, sans chargement de ce filtre ni utilisation de la vue. La recette du backend, le navigateur et le démarrage du ramdisk livré ont été rejoués après mise à jour de la vue.

`hardware_tested=false` · `flash_allowed=false`

## Couverture fonctionnelle

| Fonction | Réalisation et vérification logicielle | Limite |
|---|---|---|
| F01 | Profils lab, pont, routeur dans mana-network, T03–05, T16 | AP et clients désactivés |
| F02 | Deux clients MAC, bail et pont virtuel, T07 et T15 | Ni station réelle ni WDS. Voie IPv4 relayée indisponible |
| F03 | Serveur DHCPv4 LAN coupé après transition et redémarrage du service, T06 | Profil confirmé conservé, T14 |
| F04 | DNS externes de laboratoire, transfert TXT et erreurs injectées, T09–10 | Aucun AdGuard réel sollicité |
| F05 | Validation, aperçu, sauvegarde, confirmation, watchdog procd et annulation, T13 et T21 | Échéance accélérée dans T13, réelle dans T27 |
| F06 | Inventaire, contrôle de cible et blocage de fabrication, T01–02 et T22 | Pas de profil carte |
| F07–08 | Contrats Python de bande, SSID, horaire, canal, PMF, MLO, paire et 320 MHz, T17 | Aucun réglage radio appliqué |
| F09 | WPS et adoption à zéro dans les profils et le test de démarrage | Sans démonstration du pilote |
| F10 | Variante VLAN 20/30 et nftables exercée dans segments.py, T12 | Variante distincte des transitions LuCI |
| F11 | Garde DHCPv4 et DHCPv6 sur le pont, T08 et T25 | Natif et simple tag 20/30, sans garantie contre usurpation côté amont |
| F12 | IPv6 ULA, NDP, RS/RA et client actif IA_NA, T11 et T25 | Relais et délégation non validés |
| F13 | CAKE à 20 Mbit/s et mesures comparatives à 2 et 4 Mbit/s, T19 et T26 | Aucun gain de latence démontré |
| F14 | Vue française, menu, ACL et RPC, sept tests Node et parcours Chrome, T20, T23 et T27 | Menus généraux LuCI en anglais |
| F15–16 | Empreintes, sauvegarde UCI, export sélectif, compteurs, décisions DNS et délais de reconnexion, T10 et T18–22 | Pas d'historique durable ni de boucle de pilotage radio |
| F17 | Administration locale verrouillée | WireGuard non intégré |
| F18 | Validation séparée 802.11s, Multi-AP, contrôleur et k/v/r | Aucune session Mesh active |
| F19 | Référence à un résolveur externe explicite | AdGuard embarqué non intégré |
| F20 | [Inventaire et contrats](hardware/support-matrix.md) | Périphériques et thermique en attente de preuves |
