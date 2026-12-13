# Registre des dépendances du laboratoire r3

Le [verrou conservé de r2](../sources.lock) contient les URL, tailles, versions, révisions et SHA-256 des 17 entrées. Son SHA-256 est `f7bed5177ab652764f83ccd62355dd26d298bd3cdd7d8431f0fe0a873328b226`. Les fichiers buildinfo, manifest et index sont des métadonnées des distributions associées. [L’inventaire de la racine](rootfs-licenses.json) donne la licence, la version et la somme APK déclarées pour les 136 composants. Exécuter `python tools/provenance.py` pour contrôler les 17 fichiers, les feeds, la révision et la correspondance avec le manifeste avant de régénérer l’inventaire.

| Composant | Origine et version | Licence indiquée |
|---|---|---|
| OpenWrt x86/64 | [25.12.6, r33311](https://github.com/openwrt/openwrt/tree/981c978eff636fc7d81f0ed17b00e2a6317c949a) | [COPYING](https://github.com/openwrt/openwrt/blob/981c978eff636fc7d81f0ed17b00e2a6317c949a/COPYING), licences par paquet |
| Noyau et modules sched-core, sched-cake et nft-netdev | 6.12.112, modules r1 | GPL-2.0-only |
| LuCI base | [26.288.56989~75a306d](https://github.com/openwrt/luci/tree/75a306df84a020c57a631ef5b4c02ace56d93387) | Apache-2.0 |
| tc-tiny | 6.18.0-r2 | GPL-2.0 |
| libbpf1 | 1.6.2-r1 | LGPL-2.1 OR BSD-2-Clause |
| libelf1 | 0.192-r1 | GPL-2.0-or-later OR LGPL-3.0-or-later |
| apk-tools-static de construction | Alpine 3.23, 3.0.12-r0 | GPL-2.0-only |
| QEMU Windows | 11.1.93, 20261211 | [GPL v2, exceptions par composant](https://www.qemu.org/docs/master/about/license.html) |
| Extraction 7-Zip | 26.06 | [LGPL et composants spécifiques dont restriction unRAR](https://www.7-zip.org/license.txt) |
| APK du projet | 0.1.0-r3 | GPL-2.0-only |

Les licences des six APK optionnels proviennent des entrées P, V et L de la base APK après installation hors ligne dans des VM jetables. Le filtre et les outils CAKE ont des dépendances distinctes. Les bibliothèques conservées en cache ne sont pas toutes nécessaires pour configurer CAKE. Les outils hôtes déjà présents (Python, Node, OpenSSL, Chrome et Playwright) ne sont pas inclus dans les livrables. Voir [le banc navigateur](../tests/browser.md).

Chaque mise à jour amont doit faire l’objet d’une modification distincte. Comparer les publications officielles et leurs contrôles d’intégrité, conserver les copies antérieures, mettre à jour le verrou et les contrôles codés dans lab.py et build.py, régénérer l’inventaire et exécuter toute la recette. Ne pas remplacer un index dont l’empreinte a changé à l’insu du développeur. Aucune redistribution du système amont ou de ces outils dans Git.
