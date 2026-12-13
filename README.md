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
