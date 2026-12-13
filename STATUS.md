# État de la livraison du 13 décembre 2026

**Banc x86/64 testé. Aucun démarrage sur Bbox. Aucun flash autorisé.**  
La base reste OpenWrt 25.12.6. Les trois APK locaux 0.1.0-r2 sont construits avec les sources de ea62b94. Le commit 313267f complète les contrôles hors ligne. Le noyau amont et le ramdisk local démarrent ensemble sous QEMU TCG.

Le [rapport de tests](reports/tests.json) donne la commande, la portée, le résultat, le journal et les limites de chaque contrôle. Les assertions exécutées pour 23 identifiants passent dans le périmètre décrit. T14 est bloqué pour la persistance du profil après extinction. Le démarrage par défaut sûr est vérifié. Les essais DHCPv6 actif, charge soutenue et navigateur complet restent distincts et non exécutés. Aucun résultat de performance radio.

| Fonction | Réalisation et vérification logicielle | Limite |
|---|---|---|
| F01 | Profils lab, pont, routeur dans mana-network, T03–05, T16 | AP et clients désactivés |
| F02 | Deux clients MAC, bail et pont virtuel, T07 et T15 | Ni station réelle ni WDS. Voie IPv4 relayée indisponible |
| F03 | Serveur DHCPv4 LAN coupé après transition et redémarrage du service, T06 | Persistance complète T14 en attente |
| F04 | DNS externes de laboratoire, transfert TXT et erreurs injectées, T09–10 | Aucun AdGuard réel sollicité |
| F05 | Validation, aperçu, sauvegarde, confirmation, watchdog procd et annulation, T13 et T21 | Échéance accélérée pour la recette |
| F06 | Inventaire, contrôle de cible et blocage de fabrication, T01–02 et T22 | Pas de profil carte |
| F07–08 | Contrats Python de bande, SSID, horaire, canal, PMF, MLO, paire et 320 MHz, T17 | Aucun réglage radio appliqué |
| F09 | WPS et adoption à zéro dans les profils et le test de démarrage | Sans démonstration du pilote |
| F10 | Variante VLAN 20/30 et nftables exercée dans segments.py, T12 | Variante distincte des transitions LuCI |
| F11 | Garde netdev facultative, deux NAK synthétiques rejetés et ACK transmis, T08 | Non tagué, pas de protection hors chemin |
| F12 | IPv6 ULA, NDP, absence de RA après sollicitations, T11 | DHCPv6 actif, relais et délégation non validés |
| F13 | Décision compilée ucode et CAKE 20 Mbit/s via tc-tiny dans le banc étendu, T19 | Pas de débit mesuré, pas de réglage persistant |
| F14 | Vue LuCI française, menu, ACL, RPC réel, JS servi et six essais Node, T20 et T23 | Pas de session navigateur intégrale |
| F15–16 | Empreintes, sauvegarde UCI, export sélectif, compteurs, décisions DNS et délais de reconnexion, T10 et T18–22 | Pas d'historique durable ni de boucle de pilotage radio |
| F17 | Administration locale verrouillée | WireGuard non intégré |
| F18 | Validation séparée 802.11s, Multi-AP, contrôleur et k/v/r | Aucune session Mesh active |
| F19 | Référence à un résolveur externe explicite | AdGuard embarqué non intégré |
| F20 | [Inventaire et contrats](hardware/support-matrix.md) | Périphériques et thermique en attente de preuves |

Les produits locaux portent hardware_tested=false et flash_allowed=false. Les APK r1 conservés servent uniquement à l'historique de développement. Les fichiers de référence r2 et leurs SHA-256 figurent dans verified_outputs du rapport.
