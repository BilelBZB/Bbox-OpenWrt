# Bbox-OpenWrt R10 · laboratoire x86/64

**candidate-only** · R9 `1c98573` → `dev/bbox-wifi7-r10-rust-default` · [issue 8](https://github.com/BilelBZB/Bbox-OpenWrt/issues/8)

Rust traite les événements dès le premier démarrage de l’image standard. Cette décision concerne notre distribution de laboratoire. OpenWrt amont reste inchangé. **Ne jamais flasher cette archive.** `hardware_tested=false`, `flash_allowed=false`. FAST 5696b reste une hypothèse. La carte, le SoC, les partitions, la récupération, le BSP, les radios et les performances réelles restent à établir.

## Démarrage et retour au secours

S11mana-install vérifie les empreintes des APK locaux avant installation et lance le service réseau puis l’observateur. Un seul APK mana-events 0.1.1-r10 regroupe le sélecteur, les deux bytecodes et le module. Une instance procd, une boucle uloop, aucun serveur ajouté. L’interpréteur ucode apparaît dans ps dans les deux cas. Avec events.ucb, l’adaptateur conserve les abonnements ubus et le cache R9, le module Rust gère les files et les événements. fallback.ucb utilise le moteur ucode seul. Le RPC de gestion, netifd et les pilotes ne changent pas.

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

Ces contrôles supposent une VM valide et la bonne ABI. Aucune preuve formelle de sûreté mémoire, aucune garantie sur une autre architecture. Le module no_std de 10 896 octets exporte seulement uc_module_entry. Imports contrôlés dans elf10.json, RELRO, liaison immédiate, pile non exécutable et aucun segment W+X. Deux compilations Rust 1.91.1 verrouillées hors ligne, sans crate externe, et deux assemblages identiques du paquet (11 398 octets). Les deux images embarquent le même coût natif. L’écart de quatre octets compressés ne mesure donc pas le coût d’ajout de Rust.

release.json identifie le commit, les 136 composants racine et quatre paquets locaux, licences et versions. Voir sources.lock, docs/rust-dist.json, openwrt/ et source/ pour les références et la reconstruction. Conserver les licences amont. Vérifications de provenance amont selon les manifestes de confiance, contrôle de 1 098 entrées CPIO, comptes verrouillés et contrôle des secrets. Les seules différences logiques des images propres portent sur la politique. Les APK maison et le ZIP ne sont pas signés. Les empreintes détectent une altération par rapport à une référence fiable. Elles ne protègent pas contre le remplacement simultané du sélecteur et de la bibliothèque, ni contre un administrateur compromis.

## Reproduction et reprise

Avec Windows x64, Python 3, Git pour Windows, Chromium et le cache vérifié du laboratoire, travailler à la racine d’un worktree dédié. Les tests de navigateur nécessitent Node.js, Playwright accessible via NODE_PATH et Chrome. Conserver les preuves d’origine avant tout rejeu. Les JSON de mesures changent avec les horodatages et l’hôte.

```powershell
$env:MANA_RELEASE='r7'
$env:MANA_CANDIDATE='default10'
python tools/qualify10.py --read
# Reproduction complète dans un worktree sans APK R10 préexistant
./tools/prepare.ps1 -Python python
./tools/release10.ps1 -Python python
```

Le mode --read recalcule les seuils publics sur les séries publiées et vérifie le manifeste. Il ne rejoue pas QEMU. release10.ps1 réutilise la base R7 vérifiée ou la construit, puis lance le build natif et tools/replay10.py. Après interruption conserver reports/, build/, persistent/ et artifacts/. Dans le même environnement reprendre au premier appel incomplet de replay10.py, par exemple `python tools/fault10.py`. Vérifier l’APK de chaque preuve avant reprise. Réserver l’hôte aux comparaisons après la minute de repos. Si la seconde campagne seule est interrompue, conserver le journal partiel et reprendre avec `python tools/paired10.py --second` après validation de la première sur le même paquet. Ne pas rejouer une série complète pour sélectionner un meilleur chiffre.

Recalculer avec `python tools/qualify10.py`, contrôler avec --read puis `python tools/package10.py --check`. Après revue, audit et commit des preuves dans un arbre propre, lancer deux fois `python tools/package10.py` pour contrôler l’identité du ZIP à commit constant. Le premier assemblage de développement, sans mana-snapshot, est exclu. La RC1 (docs/rc1/) a échoué au RPC p99 de la deuxième campagne, 84,137 contre 73,402 ms (+14,6 %). Les cinq appels au-dessus de 80 ms sont concentrés au début du premier boot après reprise. La charge hôte y était supérieure. Ce constat ne démontre pas une cause. Le RPC reste inchangé. La RC2 ajoute le contrôle de la bibliothèque avant lancement.

Les interruptions de l’hôte sont consignées dans interrupted10.json et resume10.json. Après la suspension pendant le démarrage propre RC2, les deux images ont été redémarrées. Un premier test de panne RC2 a échoué à l’étape default avant injection, sans assertion identifiable. Le rejeu tracé puis celui avec une référence initiale stable ont réussi. Les PID sont désormais vérifiés par service et les configurations par empreinte, y compris pendant l’indisponibilité de l’observateur. Ce contrôle ponctuel ne mesure pas toutes les microcoupures possibles.

## Résultats de la RC2

Deux différentiels sur le même corpus de 20 464 entrées, 131 rejets et 20 333 acceptations par parcours, respectivement 556 et 965 points de comparaison. 3 830 événements prioritaires. Les compteurs des mises à jour fusionnées et écrasements ordinaires ne sont pas des pertes prioritaires. Les 11 états de fault10.json couvrent démarrage, trois SIGKILL, réarmement, secours explicite, schéma et doublon invalides, absence puis corruption du module et récupération. Clean10 utilise les octets livrés, contrairement aux bancs instrumentés qui injectent leur scénario dans rc.local.

Le test complémentaire observer-ab-r10.json alterne arrêt et activation de Rust dans une VM. Sur 50 statuts par état, médiane 49,673 ms avec observateur contre 52,040 ms sans, mais p95 76,569 contre 67,765 ms (+13,0 %) et p99 78,194 contre 71,533 ms. Surveiller cette dispersion. Cette comparaison inclut les réarmements entre blocs et ne permet pas d’attribuer l’écart à Rust face à ucode.

Les 20 suites directes couvrent les 29 objectifs R3 (correspondance dans r10.json). T14 sur 14 démarrages, deux contrôles d’intégrité, Chromium avec reconnexion et rollback UCI/netifd, 245 essais négatifs et 26 décisions ACL. DHCPv4 sur chemins natifs et VLAN 20/30 (27 autorisés, 27 bloqués), 60 sondes DHCPv6/RA/NDP et 3 432 observations vérifiées par capture sur le banc de chemins. Aucune connexion au LAN. Les journaux, captures brutes et disques restent locaux. qosify et accélération matérielle hors campagne.

Stress sous pression mémoire, 64 rafales de 1 010 messages sur 100.7 s de temps hôte. 640 prioritaires comptabilisés, files vidées. RSS par bloc [1324, 1324, 1324, 1324] Kio et pic 1324 Kio. Essai borné, aucune extrapolation à plusieurs semaines.

### Comparaison des moteurs

Voir gates-r10.md pour les marges fixées avant mesure. Deux séries de huit boots alternés, un vCPU TCG et 384 Mio. Pour chaque ligne, 400 statuts, 240 appels en contention, 200 prioritaires isolés et 200 en charge mixte hors chauffe. Les latences sont en ms. CPU invité et hôte en %, RSS et pic en Kio, démarrage en secondes, débit en événements/s. CPU repos moyen, autres indicateurs sans quantile en médiane.

| Série | Moteur | Évén. p95 | p99 | RPC p95 | p99 | RPC chargé p95 | p99 | Relecture p95 | Évén. mixte p95 | CPU repos | charge | RSS | pic | boot | débit | hôte |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | ucode | 422.899 | 495.878 | 166.961 | 190.728 | 417.242 | 508.559 | 11.660 | 87.714 | 1.915 | 91.266 | 1308.000 | 1308.000 | 28.570 | 875.198 | 25.716 |
| 1 | rust | 3.643 | 5.351 | 114.923 | 127.918 | 496.230 | 547.272 | 11.467 | 11.587 | 1.756 | 68.791 | 1326.000 | 1326.000 | 24.420 | 1008.578 | 19.652 |
| 2 | ucode | 140.075 | 177.254 | 92.893 | 107.862 | 210.936 | 234.604 | 6.785 | 22.246 | 1.385 | 70.012 | 1312.000 | 1312.000 | 22.510 | 1011.248 | 19.752 |
| 2 | rust | 2.536 | 3.120 | 78.126 | 94.031 | 242.628 | 316.928 | 7.576 | 5.018 | 1.485 | 73.882 | 1322.000 | 1322.000 | 23.255 | 1002.736 | 23.584 |

Série 1 · 3/4 paires gagnées sur les deux quantiles prioritaires. 10/11 critères satisfaits. Échecs éventuels — busy.

Série 2 · 4/4 paires gagnées sur les deux quantiles prioritaires. 9/11 critères satisfaits. Échecs éventuels — busy, load.

**Promotion qualifiée refusée.** Rust gagne sept paires sur huit pour les événements prioritaires. Le RPC sous contention dépasse la marge dans les deux séries (+18,9 % et +15,0 %). La deuxième dépasse aussi le budget CPU de charge (+3,87 points pour +2 permis). Cette mesure inclut le générateur et l’invité entier. Le temps de démarrage varie entre 18,5 et 51,7 s et la charge hôte entre 11 et 42 %. Les deux p95 chargés les plus défavorables de Rust sont concentrés sur un démarrage par série. Les compteurs du processus observateur restent constants pendant les RPC au repos. La variabilité du banc ne suffit pas à invalider un échec.

**Correction évaluée puis écartée.** tools/nice10.py injecte uniquement dans la VM instrumentée une priorité nice +5 via procd pour Rust et vérifie le champ 19 de /proc/PID/stat. Huit nouveaux démarrages, même ordre que la première série. Le p95 chargé passe (139,475 contre 171,032 ms), mais au repos le p95 atteint 77,959 contre 66,236 ms et le p99 93,389 contre 73,402 ms. Voir nice10.json. Ce réglage ne fait pas partie de l’APK livré. Avant toute promotion, instrumenter séparément les temps d’attente dans la boucle et le traitement de mana.network pendant la contention et reproduire sur un hôte réservé à fréquence stable. Requalifier tout nouveau paquet avec le protocole intégral.

### Transit isolé

Trois répétitions par sens et mode, médianes par essai et pertes de sondes cumulées. Le transit mesure toute la topologie. La série distincte cake10.json donne les douze essais à deux machines, limites, connexions, retransmissions, files et échantillons. Aucun de ces résultats n’est un débit Wi-Fi.

| Mode | Sens | Mbit/s | RTT p95 sous charge (ms) | Sondes perdues / émises | Drops cumulés |
|---|---|---:|---:|---:|---:|
| pfifo | up | 3.608 | 214.054 | 0/111 | 178 |
| pfifo | down | 3.593 | 224.215 | 1/115 | 195 |
| fq_codel | up | 3.577 | 21.746 | 3/678 | 638 |
| fq_codel | down | 3.532 | 22.865 | 2/756 | 649 |
| cake | up | 3.585 | 19.300 | 0/876 | 1377 |
| cake | down | 3.585 | 19.868 | 0/878 | 1370 |
| flow | up | 3.593 | 22.516 | 5/597 | 591 |
| flow | down | 3.570 | 22.457 | 5/556 | 587 |
