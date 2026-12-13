# Bbox-OpenWrt R12 · laboratoire x86/64

**qualified-qemu** · R11 `e9a39705ddcea7e61889f80f7e1c321f9fea1a45` → `dev/bbox-wifi7-r12-rust-stable` · [issue 10](https://github.com/BilelBZB/Bbox-OpenWrt/issues/10)

Rust traite les événements dès le premier démarrage de l’image standard. Cette décision concerne notre distribution de laboratoire. OpenWrt amont reste inchangé. **Ne jamais flasher cette archive.** `hardware_tested=false`, `flash_allowed=false`. FAST 5696b reste une hypothèse. La carte, le SoC, les partitions, la récupération, le BSP, les radios et les performances réelles restent à établir.

## Démarrage et retour au secours

S11mana-install vérifie les empreintes des APK locaux avant installation et lance le service réseau puis l’observateur. Un seul APK mana-events 0.1.0-r12 regroupe le sélecteur, les deux bytecodes et le module. Une instance procd, une boucle uloop, aucun serveur ajouté. L’interpréteur ucode apparaît dans ps dans les deux cas. Avec events.ucb, l’adaptateur conserve les abonnements ubus et le cache R9, le module Rust gère les files et les événements. fallback.ucb utilise le moteur ucode seul. Le contrat de statut et le code de gestion R11 sont conservés. netifd et les pilotes restent intacts.

Le sélecteur vérifie les deux lignes exactes de /etc/mana-events.policy (LF final compris), sans évaluer leur contenu. Aucun /etc/mana-observe requis. Une politique invalide, une bibliothèque absente, symbolique ou de mauvais SHA-256 déclenchent le secours. Le budget volatile /var/run/mana-events-attempt permet deux lancements Rust par démarrage ou réarmement, y compris les relances manuelles. Après deux morts, le secours reste sélectionné. Procd limite les relances rapides (120 s, délai 5 s, 4 tentatives). Si les deux moteurs sont cassés, réparer l’image hors ligne. Les événements en RAM peuvent être perdus pendant une panne. Aucun basculement ne doit réécrire la configuration réseau.

Dans la console de la VM jetable, vérifier l’état, sélectionner le secours puis restaurer Rust.

```sh
mana-engine-status
ubus call mana.events status
mana-snapshot
printf 'schema=1\nengine=ucode\n' > /etc/mana-events.policy
/etc/init.d/mana-events rearm
sleep 3
mana-engine-status
printf 'schema=1\nengine=rust\n' > /etc/mana-events.policy
/etc/init.d/mana-events rearm
sleep 3
mana-engine-status
```

Le diagnostic croise le PID procd, le mode observe, ps, cmdline et le module effectivement mappé. Le choix manuel disparaît à l’extinction. T14 ne persiste que les réglages réseau autorisés. Pour un démarrage directement en secours, choisir recovery/ucode.cpio.gz.

## Essai depuis l’archive extraite

PowerShell, Python 3 et QEMU x86/64 de confiance sur le PATH. Depuis la racine de l’archive, créer un disque neuf de 1 Mio. Aucune carte réseau ni aucun disque physique.

```powershell
Push-Location source
$state=python -c "import sys;sys.path.insert(0,'tools');from state_disk import new_disk;print(new_disk().as_posix())"
if ($LASTEXITCODE -or !$state) {throw 'state'}
qemu-system-x86_64 -accel tcg -m 384 -display none -monitor none -serial stdio -no-reboot -nic none -kernel ../lab/kernel.bin -initrd ../lab/NON-INSTALLABLE-SUR-BBOX.cpio.gz -append 'console=ttyS0 rdinit=/init panic=1' -drive "if=none,file=$state,format=raw,id=state,cache=writethrough" -device 'virtio-blk-pci,drive=state,serial=MANA-R3'
Pop-Location
```

## Frontière native et provenance

Revue des signatures contre types.h, vm.h, module.h et lib.h de libucode 85922056. Les valeurs de la pile sont empruntées pendant l’appel. Les chaînes courtes peuvent être encodées dans le pointeur local. Vérifier type, pointeur et longueur avant la tranche, copier immédiatement dans les tableaux bornés et ne conserver aucune adresse de la VM. Trois champs attendus, groupe de 1 à 8 octets, motif de 1 à 12, valeurs autorisées et entier de −32768 à 65535. Les sorties sont reconstruites pour la VM. Échec d’insertion ou panique native provoquent un arrêt contrôlé au niveau du processus. Le verrou atomique protège l’accès exclusif à UnsafeCell. Capacité prioritaire 16, ordinaire 32. Le cache reste local au processus et les différentiels testent mutations et relectures.

Ces contrôles supposent une VM valide et la bonne ABI. Aucune preuve formelle de sûreté mémoire, aucune garantie sur une autre architecture. Le module no_std de 10 896 octets exporte seulement uc_module_entry. Imports contrôlés dans elf12.json, RELRO, liaison immédiate, pile non exécutable et aucun segment W+X. Deux compilations Rust 1.91.1 verrouillées hors ligne, sans crate externe, et deux assemblages identiques du paquet (11 396 octets). Les deux images embarquent le même coût natif. L’écart d’un octet compressé ne mesure donc pas le coût d’ajout de Rust.

release.json identifie le commit, les 136 composants racine et quatre paquets locaux, licences et versions. Voir sources.lock, docs/rust-dist.json, openwrt/ et source/ pour les références et la reconstruction. Conserver les licences amont. Vérifications de provenance amont selon les manifestes de confiance, contrôle de 1 098 entrées CPIO, comptes verrouillés et contrôle des secrets. Les seules différences logiques des images propres portent sur la politique. Les APK maison et le ZIP ne sont pas signés. Les empreintes détectent une altération par rapport à une référence fiable. Elles ne protègent pas contre le remplacement simultané du sélecteur et de la bibliothèque, ni contre un administrateur compromis.

## R12.0 et R12.1 · origine des écarts

La R11 a échoué sur la médiane de démarrage de la première série (32,91 contre 22,10 s) et le RPC au repos de la seconde (p95 de 93,266 contre 55,111 ms). Les deux démarrages Rust lents atteignaient déjà procd vers 16 s, avant le démarrage du moteur. Les 35 RPC Rust au-dessus de 80 ms en série 2 se concentraient sur une VM, sans tick mesurable de l’observateur. Le p99 RPC chargé de cette série atteignait 499,145 contre 240,340 ms. Le banc R12 conserve toutes ces observations.

### Huit diagnostics séparés

diag12.json contient les huit essais sur les paquets R11 vérifiés, avec deux images de test reproductibles (sonde de segments présente ou absente). Charge hôte contrôlée avant chaque VM, aucune carte réseau. Sur cet hôte hybride, la sélection de deux cœurs physiques de la classe de performance supérieure pour le seul QEMU enfant (processeurs logiques 16 et 18) réduit l’écart type du premier statut utile de 4,93 à 1,20 s, moyenne de 24,10 à 22,78 s. Quatre essais par configuration, dont un démarrage naturel à 32,63 s. Le résultat motive la limitation des migrations entre classes. Il ne prouve ni une fréquence fixe, ni l’exclusivité des cœurs, ni la cause exacte des écarts R11.

Les temps host.serial sont les instants de réception en secondes monotones depuis la préparation de QEMU. Le démarrage du processus précède la première ligne Linux version. Le délai inclut la création du disque vierge et le lancement. Les temps phases proviennent de /proc/uptime dans la VM, les marques noyau du journal Linux. Ne pas soustraire directement ces horloges. L’appel procd de lancement est asynchrone. La sonde observer donne la première disponibilité vérifiée dans rc.local, une borne supérieure sur la publication de mana.events. La sonde useful attend un statut réseau réussi. Le critère de démarrage conserve READY_TIME à l’entrée de rc.local, comme en R10 et R11.

| Ordre | Cœurs fixes | Sonde | procd | S11 | Hash fini | APK fini | Réseau démarré | Lancement demandé | rc.local | Moteur vérifié | Statut | RPC repos p95 ms | Chargé p95 ms |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | non | non | 13.341 | — | — | — | — | — | 32.39 | 32.55 | 32.63 | 152.281 | 370.494 |
| 2 | oui | non | 11.296 | — | — | — | — | — | 24.58 | 24.75 | 24.82 | 48.284 | 100.621 |
| 3 | oui | oui | 11.027 | 12.84 | 12.86 | 13.1 | 13.43 | 13.69 | 22.23 | 22.33 | 22.38 | 48.466 | 128.461 |
| 4 | non | oui | 10.232 | 12.02 | 12.04 | 12.3 | 12.64 | 12.87 | 20.67 | 20.8 | 20.86 | 84.381 | 108.672 |
| 5 | non | oui | 10.346 | 12.73 | 12.74 | 13.01 | 13.37 | 13.57 | 21.18 | 21.3 | 21.36 | 79.226 | 102.093 |
| 6 | oui | oui | 9.809 | 11.37 | 11.39 | 11.95 | 12.77 | 13.03 | 21.94 | 22.11 | 22.19 | 63.74 | 138.342 |
| 7 | oui | non | 10.555 | — | — | — | — | — | 21.5 | 21.68 | 21.73 | 67.443 | 86.783 |
| 8 | non | non | 11.236 | — | — | — | — | — | 21.35 | 21.5 | 21.56 | 53.206 | 106.225 |

Les sondes shell utilisent des lectures intégrées et un fichier RAM, avec une résolution de 10 ms. Les quatre démarrages instrumentés ne servent pas à qualifier les performances. Sur les cœurs fixes, les p95 chargés mesurés avec sondes sont 128,46 et 138,34 ms contre 100,62 et 86,78 ms sans elles. L’effet des sondes ne peut pas être séparé complètement de l’évolution de la charge hôte. Les mesures de qualification utilisent les mêmes scripts invités de performances que R11, sans sonde des segments. Le diagnostic et les campagnes ne sont pas agrégés.

| Segment du statut | Repos moyen ms | Charge moyenne ms |
|---|---:|---:|
| Entrée du répartiteur → backend | 5,50 | 8,65 |
| Initialisation du backend → ouverture du verrou | 12,55 | 27,80 |
| Verrou non bloquant et contrôle | 4,90 | 6,95 |
| Phase et mémoire jusqu’à UCI | 2,35 | 2,85 |
| UCI et lecture du tuple | 7,95 | 16,30 |
| Validation avant printf | 1,05 | 0,55 |
| Écriture JSON et retour local | 1,30 | 4,45 |

Ces moyennes portent sur 200 statuts par condition. Le résidu du temps client comprend ubus, rpcd, l’ordonnancement, le lancement du répartiteur et le transport retour. Pas d’attribution séparée à chacun de ces éléments. Sched contient les ticks propres et enfants puis schedstat (ns exécutées, ns d’attente, nombre de passages) de ubusd, rpcd et de l’observateur. Les lignes par démarrage de boot12.json donnent aussi les temps processus QEMU, les attentes du processus invité et le temps mural. Le temps mural moins le CPU QEMU ne mesure pas l’attente prête du thread vCPU Windows. Cette dernière reste indisponible. Les compteurs PDH lisent la fréquence de référence, le pourcentage de performance et l’activité de chaque processeur sur la fenêtre QEMU. Ce sont des indicateurs de fréquence effective, sans garantie du nombre de cycles instantané du vCPU. Les mesures hôte par intervalle sont opportunistes lors des sorties série. Les écarts de veille utilisent QueryUnbiasedInterruptTime. Aucun changement de plan d’alimentation ni de protection Windows.

## R12.2 · deux modifications du chemin de lecture écartées

Dans chaque essai pilote, huit blocs ABBA BAAB de 30 appels mesurés après cinq chauffes, avec trois rafales concurrentes par bloc. Même VM Rust, variantes chargées uniquement dans la RAM du laboratoire. Quatre comparaisons de réponses structurées, phases valides et données non reconnues avec guillemet, hors mémoire disponible vérifiée à part.

| Essai | p95 témoin ms | p95 variante ms | Décision |
|---|---:|---:|---|
| Inclusion dans le même interpréteur (pilot12.json) | 189,475 | 213,350 | Écartée |
| Remplacement par exec et suppression d’une lecture redondante (exec12.json) | 398,112 | 411,558 | Écartée |

Les conditions de charge diffèrent entre les deux essais. Seuls les écarts internes à chaque essai sont interprétables. Le code livré conserve le répartiteur, le backend et le noyau Rust de la R11. Le vérificateur compare leurs octets au commit de départ. Le seul gain visé sur l’environnement est la réduction de la dispersion du banc. Les versions des APK et les empreintes des images changent. Les variantes des tests ne sont pas installées. La contre-épreuve cross12.json sur les paquets R12 est publiée séparément.

## Reproduction et reprise

Sous Windows x64, utiliser Python 3.12+, Git pour Windows, GPG, Chrome, Node et Playwright via NODE_PATH. Un dépôt Git avec historique R11 est nécessaire pour les variantes de référence. Depuis la racine du worktree, le mode public vérifie les empreintes et recalcule les seuils sans exécuter QEMU.

```powershell
$env:MANA_RELEASE='r7'
$env:MANA_CANDIDATE='default12'
python tools/qualify12.py --read
```

Dans un worktree de reproduction séparé, préparer le cache contrôlé par tools/prepare.ps1 ou réutiliser celui déjà vérifié. Pour reproduire les diagnostics, placer les quatre APK extraits du ZIP R11 vérifié dans artifacts/r11/packages. Garder les preuves publiées avant tout rejeu. Les étapes ci-dessous écrivent les nouvelles mesures dans docs et reports.

```powershell
$env:MANA_RELEASE='r7'
$env:MANA_CANDIDATE='default11'
python tools/diag12.py
python tools/cross12.py --source
python tools/cross12.py
$env:MANA_CANDIDATE='default12'
./tools/release12.ps1 -Python python
```

La commande de construction refuse un APK R12 préexistant. Lire reports/night12.jsonl et tools/replay12.py pour reprendre à la première étape incomplète (python tools/replay12.py N, numéro à partir de 1). Vérifier que les sources, les paquets et le cache n’ont pas changé. Les fichiers reports/checkpoint12-0.json et checkpoint12-1.json conservent les préfixes des séries. La reprise refuse un nouveau jeu de paquets sur des lignes existantes. Conserver les échecs et les tentatives. Chaque VM utilise un nouveau fichier local d’état. Les 60 secondes de repos avant les campagnes sont indépendantes des contrôles de charge. Le banc utilise une requête d’exécution temporaire pendant le travail et la libère à la sortie.

Recalculer avec python tools/qualify12.py puis --read et python tools/package12.py --check. Après audit et commit dans un arbre propre, lancer deux fois python tools/package12.py à commit constant. Lancer python tools/verify_zip12.py suivi du chemin de l’archive. La preuve .boots.json externe permet de vérifier le lien avec le ZIP sans changer son empreinte.

## R12.3 · recette et endurance

Les 20 suites directes couvrent les 29 objectifs R3 (correspondance dans r12.json). T14 sur 14 démarrages, deux contrôles d’intégrité, Chromium avec reconnexion et rollback UCI/netifd, 245 essais négatifs et 26 décisions ACL. DHCPv4 sur chemins natifs et VLAN 20/30 (27 autorisés, 27 bloqués), 60 sondes DHCPv6/RA/NDP et 3 432 observations vérifiées par capture sur le banc de chemins. Aucune connexion au LAN. Les journaux, captures brutes et disques restent locaux. qosify et accélération matérielle hors campagne.

Stress sous 48 Mio de pression mémoire, cadence cible de 1 000 messages ordinaires/s plus dix prioritaires par rafale, environ 742 messages/s pauses et démarrage inclus, 320 rafales de 1 010 messages sur 435.4 s de temps hôte. 3 200 prioritaires comptabilisés, files vidées. RSS par bloc [1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336] Kio et pic 1336 Kio. Essai borné, aucune extrapolation à plusieurs semaines.

### Comparaison des moteurs

Voir gates-r12.md pour les marges fixées avant mesure. Deux séries de huit boots alternés, un vCPU TCG et 384 Mio. Pour chaque ligne, 400 statuts, 240 appels en contention, 200 prioritaires isolés et 200 en charge mixte hors chauffe. Les latences sont en ms. CPU invité et hôte en %, RSS et pic en Kio, démarrage en secondes, débit en événements/s. CPU repos moyen, autres indicateurs sans quantile en médiane.

| Série | Moteur | Évén. p95 | p99 | RPC p95 | p99 | RPC chargé p95 | p99 | Relecture p95 | Évén. mixte p95 | CPU repos | charge | RSS | pic | boot | débit | hôte |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | ucode | 161.410 | 175.389 | 63.253 | 66.295 | 176.269 | 187.490 | 6.155 | 63.646 | 1.510 | 86.148 | 1292.000 | 1292.000 | 26.395 | 1008.618 | 13.426 |
| 1 | rust | 1.920 | 2.814 | 64.444 | 67.462 | 158.902 | 169.381 | 5.381 | 7.069 | 1.578 | 64.235 | 1338.000 | 1338.000 | 26.100 | 1009.442 | 12.729 |
| 2 | ucode | 111.403 | 141.095 | 63.415 | 66.866 | 172.883 | 189.134 | 5.897 | 49.957 | 1.385 | 82.779 | 1304.000 | 1304.000 | 26.335 | 1008.249 | 13.254 |
| 2 | rust | 1.840 | 2.335 | 62.225 | 64.824 | 157.414 | 174.794 | 5.339 | 6.165 | 1.702 | 66.034 | 1336.000 | 1336.000 | 25.950 | 1009.759 | 11.919 |

Série 1 · 4/4 paires gagnées sur les deux quantiles prioritaires. 11/11 critères satisfaits. Échecs éventuels — aucun.

Série 2 · 4/4 paires gagnées sur les deux quantiles prioritaires. 11/11 critères satisfaits. Échecs éventuels — aucun.

**Qualification QEMU x86/64 accordée sur le banc décrit.** Les deux campagnes satisfont chacune les onze critères. Le démarrage de Rust reste entre 25,51 et 26,61 s, le témoin entre 25,96 et 26,67 s. La charge Windows mesurée avant lancement est comprise entre 7,90 et 16,57 %. Aucun écart de veille mesuré au-delà de 14 ms. Les 16 disques virtuels sont distincts et les APK sont identiques à ceux de l’image standard. Aucune VM de qualification relancée ou écartée. Les traces de la série 1 et de la série 2 sont exportées dans series12-0.json et series12-1.json.

**Surveillance du p99 sous contention.** 480 appels par moteur. Le p99 Rust représente 90,3 % puis 92,4 % du témoin. Maximum Rust de 176,798 puis 184,898 ms contre 193,330 et 197,182 ms. Aucun appel au-delà de 250 ou 500 ms. Les p95, p99, écarts types, maxima et dépassements par démarrage sont dans tails12-0.json et tails12-1.json. Le phénomène de la R11 n’est pas reproduit dans ces conditions. Un hôte saturé ou un autre ordonnanceur pourraient donner des résultats différents.

La contre-épreuve exec de cross12.json donne 154,073 contre 158,786 ms au p95, à l’inverse du pilote. Le faible gain ponctuel ne justifie pas sa promotion. Les deux moteurs utilisent le même backend R11 inchangé. Le RSS de Rust est un peu supérieur et le CPU au repos augmente de 0,068 puis 0,317 point. Ces écarts restent dans les budgets. Le CPU sous charge inclut le générateur et tout l’invité. Le résultat ne mesure aucune optimisation radio.

Les deux différentiels sur le module et l’adaptateur couvrent chacun 20 464 entrées dont 131 rejets et 3 830 prioritaires. Le noyau natif, son ABI et le cache n’ont pas été modifiés. Les 11 étapes de panne et les six paires de réarmements simultanés sont passées. Le secours préserve la gestion aux points de contrôle testés. Un crash peut perdre les événements en mémoire. Les essais ponctuels ne prouvent pas la continuité absolue du service.

### Transit isolé

Trois répétitions par sens et mode, médianes par essai et pertes de sondes cumulées. Le transit mesure toute la topologie. La série distincte cake12.json donne les douze essais à deux machines, limites, connexions, retransmissions, files et échantillons. Aucun de ces résultats n’est un débit Wi-Fi.

| Mode | Sens | Mbit/s | RTT p95 sous charge (ms) | Sondes perdues / émises | Drops cumulés |
|---|---|---:|---:|---:|---:|
| pfifo | up | 3.562 | 191.343 | 0/128 | 179 |
| pfifo | down | 3.539 | 192.094 | 1/115 | 172 |
| fq_codel | up | 3.517 | 12.309 | 0/679 | 727 |
| fq_codel | down | 3.488 | 13.283 | 0/696 | 700 |
| cake | up | 3.503 | 9.199 | 0/720 | 1485 |
| cake | down | 3.503 | 8.870 | 0/733 | 1499 |
| flow | up | 3.488 | 11.492 | 0/727 | 703 |
| flow | down | 3.525 | 11.588 | 0/710 | 667 |
