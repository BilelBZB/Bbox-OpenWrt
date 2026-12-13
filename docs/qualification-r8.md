# Qualification R8 hybride sous QEMU

**Décision de la série principale — conserver ucode.** Les quatre paires favorisent Rust pour les deux quantiles prioritaires. Deux critères de promotion échouent, le p95 RPC et la moyenne CPU au repos. Les résultats restent attachés au candidat expérimental. Les anciennes branches et le chemin RPC demeurent inchangés.

| Mesure principale ABBA BAAB | R7 ucode | R8 hybride |
|---|---:|---:|
| Prioritaires reçus / attendus | 200 / 200 | 200 / 200 |
| Total reçu / attendu | 20 200 / 20 200 | 20 200 / 20 200 |
| Prioritaires médiane / p95 / p99 en ms | 3,385 / 36,477 / 80,455 | 0,861 / 2,894 / 3,836 |
| Statut RPC médiane / p95 / p99 en ms | 50,544 / 69,348 / 74,672 | 55,246 / 164,475 / 183,554 |
| CPU invité au repos moyen | 1,21 % | 3,51 % |
| CPU invité au repos médian | 1,23 % | 1,49 % |
| Ticks médians du service pendant la charge | 269,5 | 170,5 |
| RSS finale / pic médian en Kio | 1 308 / 1 308 | 1 272 / 1 272 |
| Débit médian en événements/s | 1 011,82 | 1 008,74 |
| Vidange médiane en ms | 208,598 | 209,068 |
| Démarrage médian en s | 22,125 | 21,905 |
| Charge hôte médiane | 9,49 % | 11,23 % |
| APK en octets | 4 508 | 7 076 |

L’APK grossit de 2 568 octets (+57 %). La cinquième VM, avec Rust, atteint 20,50 % de charge hôte et 8,50 % de CPU invité moyen au repos. Les médianes de ses cinq tranches successives de 20 RPC passent de 66 à 69, 146, 160 et 169 ms. La corrélation avec la charge hôte limite l’interprétation causale. Cet essai reste entièrement inclus dans le verdict.

### Réplication complète

La [seconde série](paired8-replica.json), décidée après le pic de charge et exécutée après la recette, reprend les huit démarrages, le même ordre, la même chauffe et les mêmes critères. Elle ne remplace aucun échantillon de la première. La charge hôte varie de 9,26 à 23,86 %. Le temps de service sous TCG dépend de l’ordonnancement de l’hôte. Aucun constat causal sur le matériel.

| Réplication | R7 ucode | R8 hybride |
|---|---:|---:|
| Prioritaires médiane / p95 / p99 en ms | 1,924 / 24,518 / 47,271 | 0,874 / 1,703 / 2,707 |
| Statut RPC médiane / p95 / p99 en ms | 50,285 / 62,211 / 68,452 | 59,357 / 90,368 / 99,975 |
| CPU invité au repos moyen | 1,22 % | 1,58 % |
| RSS finale / pic médian en Kio | 1 286 / 1 286 | 1 258 / 1 258 |
| Débit médian en événements/s | 1 010,79 | 1 011,19 |
| Démarrage médian en s | 23,775 | 22,100 |

Le p95 RPC de Rust dépasse le témoin dans trois des quatre paires de cette série. Le CPU au repos respecte cette fois la marge. Au total chaque variante a traité 40 400 événements mesurés dont les 400 prioritaires attendus. Les huit paires favorisent Rust pour les p95 et p99 prioritaires. Le rejet est maintenu. Pour réexaminer la décision, isoler la charge de l’hôte et mesurer séparément l’attente dans ubus et les réveils du service, avec de nouvelles données et les mêmes limites. Le diagnostic adaptatif et le flow offload restent désactivés.

## Architecture et provenance

La [référence R7](https://github.com/BilelBZB/Bbox-OpenWrt/tree/47ee84c012f7240a2d8487502965f64d290689a9) est extraite par git archive sous build/reference. Les sources opérationnelles sont comparées aux objets Git, les six binaires aux empreintes publiées. Le champ de révision calculé par l’ancien script dans une archive imbriquée désigne le dépôt englobant. La référence vérifiée ici vient de l’arbre Git archivé. Les quatre APK R7 sont contrôlés avant la substitution du seul paquet mana-events. Aucun changement de sources.lock.

Le [module Rust](../packages/mana-events-rust/src/lib.rs) sous GPL-2.0-only assure la validation, les compteurs, la priorité et les files bornées. L’[adaptateur](../tools/hybrid.py) garde dans le même processus le service procd, les abonnements ubus, la fenêtre uloop de 50 ms et l’export R7. Le paquet expérimental remplace le paquet homonyme et reste inactif sans le marqueur /etc/mana-observe. Le marqueur des tests vit dans l’initramfs de laboratoire. Aucun service supplémentaire, aucune action réseau de la politique. Les deux historiques conservent 16 entrées prioritaires et 32 entrées générales. Les évictions des historiques pleins sont distinctes des pertes pendant le traitement.

Construction no_std en release sous Windows x64, cible x86_64-unknown-linux-gnu avec rust-lld. Aucune crate externe. Le [manifeste](rust-dist.json) fixe les archives Rust 1.91.1, leurs empreintes et les licences. Vérification OpenPGP du canal puis SHA-256, Cargo hors ligne avec Cargo.lock. Les outils restent sous build. Le [contrôle ELF](elf8.json) vérifie le module de 10 352 octets, sans entrée DT_NEEDED, avec un seul export uc_module_entry. La résolution des symboles repose sur le chargeur, la libc et libucode de l’invité. Le chargement effectif sous OpenWrt fait partie des deux constructions. Les dépendances APK déclarées restent ucode, ucode-mod-ubus et ucode-mod-uloop. Les APK locaux sont non signés et réservés au laboratoire.

L’interopérabilité repose sur des appels unsafe vers l’[ABI ucode](https://github.com/jow-/ucode/tree/85922056/include/ucode). La politique utilise un état borné, les objets de sortie sont alloués par la VM ucode. Une erreur native peut arrêter tout l’observateur. Le redémarrage procd perd l’historique en RAM. Refaire la revue des signatures, des durées de vie, de la libc et des tests de chargement lors de tout changement de cible ou de version. Aucune source privée ManaGate importée. Voir aussi les [réserves de provenance de R7](security-r7.md).

## R8.0 et R8.1 · Protocole et interprétation

Les [critères enregistrés](gates-r8.md) précèdent les mesures. Le [rejeu R7](control8.json) contient 23 suites. Le profil de démarrage classique donne un CPU médian de 1,49 % sur 25 intervalles et un p95 de 7,88 %. La rafale classique donne un p95 prioritaire de 22,635 ms sur 50 événements. Les conditions de ces essais courts diffèrent du banc apparié.

Les archives R6/R7 indiquaient 1,33 % et 2,07 % de CPU au repos et 202,46 et 266,75 ms au p95 prioritaire. Le diff Git entre 8c6eeb8 et 47ee84c est vide pour packages/mana-events. Le profil au repos par défaut laisse ce service désactivé. Sous rafale, le générateur, ubus et l’observateur se partagent le vCPU. Les horodatages couvrent également la file et l’ordonnancement. La dispersion entre démarrages du même binaire interdit d’attribuer ces écarts historiques au seul moteur. Les mesures d’occupation globale Windows incluent QEMU et les autres tâches de l’hôte. Aucun isolement de cœur ni contrôle de fréquence. La cause exacte des écarts historiques reste ouverte.

La [série appariée](paired8.json) active les deux variantes. Chaque démarrage utilise un disque virtuel neuf, un vCPU TCG et 384 Mio. Aucune autre VM du banc pendant la séquence. La mesure de démarrage s’arrête à l’entrée dans rc.local. Après quatre secondes, cinq intervalles de deux secondes mesurent le CPU global invité. Chaque VM exécute dix appels de chauffe puis cent appels ubus chronométrés et une rafale de chauffe puis cinq mesurées sous 16 Mio de pression. Le débit est celui de l’émission cadencée à 1 000 observations ordinaires par seconde avec dix urgentes par rafale. La vidange inclut une attente initiale de 200 ms. Les ticks du processus incluent la chauffe des rafales. Les p99 prioritaires reposent sur 200 échantillons par variante avec dépendance possible au sein d’une rafale. Les variances, séries et heures UTC permettent de contrôler les effets de démarrage.

Le [différentiel](diff8.json) combine le corpus de récupération et un générateur déterministe borné dans une VM sans carte réseau. Sur 20 464 entrées, 20 333 sont acceptées et 131 rejetées. Les 556 comparaisons incluent les structures exportées, 3 830 événements prioritaires, 10 177 regroupements et 10 108 remplacements en historique. Aucune divergence observée. La pression synthétique ne couvre pas l’épuisement total de mémoire.

## R8.2 · RPC conservé

La [trace R7](trace-r7.json) porte sur 60 appels instrumentés, médiane 67,102 ms et p95 85,867 ms. Les repères ont une résolution de 10 ms. La lecture groupée UCI coûte en moyenne 11,33 ms entre les repères meminfo et uci, puis 7,50 ms jusqu’à json. Le résidu comprend plusieurs coûts de lancement et de communication. Aucun segment persistant de politique isolé ne justifie une implémentation RPC native. Expérience RPC Rust classée SKIPPED. Les mesures RPC comparent le même backend en présence des deux observateurs.

## R8.3 · Contrôles fonctionnels

Les [preuves de qualification](r8.json) relient les 29 objectifs historiques à 20 suites directes. Les contrôles profile, storm et recovery sont couverts ici par les mesures appariées et le corpus différentiel. Les objectifs se recouvrent, ils ne s’ajoutent donc pas au nombre de suites. Les arguments, codes de sortie, marqueurs et empreintes des journaux restent consultables. La référence et le candidat utilisent les mêmes APK de configuration, diagnostic et interface.

- Le démarrage par défaut garde l’observateur inactif. Deux altérations en RAM, sur mana-network puis mana-events, bloquent l’installation locale. Le mot de passe reste verrouillé, DHCP et RA restent désactivés.
- T14 passe 14 démarrages, dont deux après confirmation, abandon du changement en attente, proposition, corruption, schéma incompatible, interruption simulée, stockage absent, incohérence, répétition, transition interdite et propriétaire. Les états de transaction restent gérés par le backend R7.
- [Sécurité](security8.json) avec 245 cas négatifs sur cinq tours et 26 décisions d’ACL. WPS et adoption désactivés. Le parcours Chrome vérifie les permissions, les états UCI et netifd, deux observations de rollback et la reconnexion. Cinq captures restent locales.
- DHCPv4 sur les chemins natifs et VLAN 20 et 30, 27 trames admises et 27 bloquées. DHCPv6 avec SOLICIT, REQUEST, RENEW et REBIND, rejets et délais, avec RS/RA et NS/NA contrôlés séparément. 60 sondes vérifiées sur les deux captures.
- [Chemin de données](pathbench8.json) avec arrêt brutal, relance et retrait de l’observateur. Les deux captures vérifient 3 432 trames, dont 312 DHCP synthétiques. Le crochet bridge enregistre les 18 passages attendus. Ces compteurs ne garantissent pas la conservation de l’historique à travers un crash.
- [Bascule dans un même invité](observer-ab-r8.json) avec 50 appels de statut par mode. Le p95 RPC vaut 74,669 ms actif et 62,069 ms arrêté. Le test vérifie les événements natifs et les empreintes des fichiers réseau. Il ne compare pas les deux implémentations actives.

### Transit à trois invités

[Résultats complets](transit8.json) avec deux liens isolés et une limite de 4 Mbit/s. Six chauffes puis trois répétitions par sens et par mode. Chaque ligne donne les médianes de débit utile et des p95 de latence sous charge. Le mode flow utilise FQ-CoDel.

| File | Montée Mbit/s | Descente Mbit/s | Montée ms | Descente ms |
|---|---:|---:|---:|---:|
| PFIFO | 3,6873 | 3,6712 | 191,685 | 212,123 |
| FQ-CoDel | 3,6393 | 3,6158 | 9,732 | 10,768 |
| CAKE | 3,6314 | 3,6158 | 7,173 | 6,397 |
| Flow | 3,6314 | 3,6314 | 9,641 | 9,673 |

CAKE réduit la latence face à PFIFO dans ces conditions, avec un débit médian légèrement inférieur. Le mode flow contourne une partie des compteurs et reste désactivé. Les profils par défaut demeurent inchangés. Le banc [CAKE à deux invités](cake8.json) complète la mesure sur douze passes. Ces comparaisons portent sur les files du noyau, sans attribution à Rust.

## R8.4 · Livraison

[Implémentation et critères](https://github.com/BilelBZB/Bbox-OpenWrt/commit/ff1eedbd23b39e70aa45de8ed9aba31cebeb57d5) et [première série](https://github.com/BilelBZB/Bbox-OpenWrt/commit/4b2e8b5bca0b296d688a28dad5cfae2512c91e62). La [synthèse](r8.json) donne les SHA-256 et tailles des six composants. Le noyau et les trois autres APK sont identiques à R7. L’initramfs de 5 115 782 octets contient le candidat expérimental inactif. Les deux créations du paquet ont produit le SHA-256 `91af0d9af003e5f83c6b14d44b8bf8d3721d66984e63430f9d8d5d309a5b78dc`. Les binaires ne sont pas publiés. Le seul chemin de référence reste R7.

## Reproduction et reprise

Utiliser un worktree de laboratoire distinct avec l’historique complet, Windows x64, PowerShell, Git pour Windows avec GnuPG, Python 3.12 sans -O, tar, curl, Node, Chrome et [Playwright](../tests/browser.md). Réutiliser le cache vérifié ou suivre les [prérequis R7](qualification-r7.md). Les téléchargements publics sont effectués sur l’hôte. Les invités utilisent -nic none et seulement les liens virtuels explicites en boucle locale pour les suites multi-VM.

```powershell
# Nouvelle campagne uniquement, cache préparé
& ./tools/replay8.ps1 -Python python
```

Le script orchestre les étapes exécutées séparément lors de la campagne initiale. Il refuse une archive de référence existante. Pour reprendre, conserver les rapports et commencer à la première étape manquante. Les synthèses docs sont régénérées. Conserver une copie versionnée de toute campagne précédente. Après changement du module, refaire toute la qualification dans un espace distinct.

```powershell
$env:PATH+=';C:\Program Files\Git\usr\bin'
$env:MANA_RELEASE='r7'
$env:MANA_CANDIDATE='1'
$env:MANA_R8_OBSERVE='0'
# Après rejeu R7 et copie vérifiée des APK dans artifacts/r7/packages
& ./tools/build8.ps1 -Python python
python tools/elf8.py
python tools/diff8.py
python tools/paired8.py
python tools/hybrid.py
python tools/safety8.py
python tools/paired8.py --replica
python tools/qualify8.py
$env:MANA_CANDIDATE='rust'
python tools/package8.py --check
# Sur arbre propre après revue et commit
python tools/package8.py
```

Contrôler chaque code retour. En cas d’échec fonctionnel, consulter reports/run-*.txt et la console du même essai. Relancer avec MANA_CANDIDATE=rust et python tools/run_case.py NOM en respectant MANA_R8_OBSERVE du groupe dans [safety8.py](../tools/safety8.py). Refaire confinement avec l’option à zéro puis qualifier. Le ZIP local contient les sources suivies, l’inventaire, le noyau, l’initramfs expérimental inactif et les quatre APK. Journaux, disques, profils et captures brutes restent locaux.

La FAST 5696b demeure une hypothèse. SoC, BSP, démarrage, partitions, radios et récupération physique restent à identifier. Aucun résultat de débit ou de latence Wi-Fi. hardware_tested=false et flash_allowed=false.
