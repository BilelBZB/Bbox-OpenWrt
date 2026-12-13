# Bbox-OpenWrt R11 · laboratoire x86/64

**candidate-only** · R10 `fa90fb239d24e74254561b5c5ad2be83aa0a2647` → `dev/bbox-wifi7-r11-rust-stable` · [issue 9](https://github.com/BilelBZB/Bbox-OpenWrt/issues/9)

Rust traite les événements dès le premier démarrage de l’image standard. Cette décision concerne notre distribution de laboratoire. OpenWrt amont reste inchangé. **Ne jamais flasher cette archive.** `hardware_tested=false`, `flash_allowed=false`. FAST 5696b reste une hypothèse. La carte, le SoC, les partitions, la récupération, le BSP, les radios et les performances réelles restent à établir.

## Démarrage et retour au secours

S11mana-install vérifie les empreintes des APK locaux avant installation et lance le service réseau puis l’observateur. Un seul APK mana-events 0.1.0-r11 regroupe le sélecteur, les deux bytecodes et le module. Une instance procd, une boucle uloop, aucun serveur ajouté. L’interpréteur ucode apparaît dans ps dans les deux cas. Avec events.ucb, l’adaptateur conserve les abonnements ubus et le cache R9, le module Rust gère les files et les événements. fallback.ucb utilise le moteur ucode seul. Seule la sérialisation des lectures stables change côté gestion. netifd et les pilotes restent intacts.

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

Ces contrôles supposent une VM valide et la bonne ABI. Aucune preuve formelle de sûreté mémoire, aucune garantie sur une autre architecture. Le module no_std de 10 896 octets exporte seulement uc_module_entry. Imports contrôlés dans elf11.json, RELRO, liaison immédiate, pile non exécutable et aucun segment W+X. Deux compilations Rust 1.91.1 verrouillées hors ligne, sans crate externe, et deux assemblages identiques du paquet (11 397 octets). Les deux images embarquent le même coût natif. L’écart de un octet compressé ne mesure donc pas le coût d’ajout de Rust.

release.json identifie le commit, les 136 composants racine et quatre paquets locaux, licences et versions. Voir sources.lock, docs/rust-dist.json, openwrt/ et source/ pour les références et la reconstruction. Conserver les licences amont. Vérifications de provenance amont selon les manifestes de confiance, contrôle de 1 098 entrées CPIO, comptes verrouillés et contrôle des secrets. Les seules différences logiques des images propres portent sur la politique. Les APK maison et le ZIP ne sont pas signés. Les empreintes détectent une altération par rapport à une référence fiable. Elles ne protègent pas contre le remplacement simultané du sélecteur et de la bibliothèque, ni contre un administrateur compromis.

## Diagnostic de la R10 et choix du correctif

baseline11.json conserve quatre démarrages ABBA avec les paquets vérifiés du commit fa90fb2. Sur les quatre démarrages, le p95 RPC chargé vaut 166,423 ms (ucode), 107,705 et 140,338 ms (Rust), puis 148,811 ms (ucode). Le p95 au repos varie de 52,261 à 99,499 ms pour Rust. La référence fraîche n’isole donc pas un défaut systématique du moteur. La R10 reste refusée sur ses deux campagnes complètes. R7 avait réduit le coût UCI de trois processus à un seul, sans observateur dans son banc RPC (rpc-r7.md). R9 mesurait trois variantes dont une avec cache, en activation explicite (qualification-r9.md). Ni ces séries ni les quatre démarrages de diagnostic ne sont agrégés aux chiffres R11.

probe11.json contient quatre VM complémentaires avec ou sans sondes. Trois rafales pendant 41 requêtes par VM, première requête exclue. Les temps de traitement sont mesurés avec clock(true). L’observation Rust, adaptateur et FFI compris, prend 598 721 µs pour 3 040 appels, contre 2 563 121 µs dans la VM ucode. Les 172 vidages Rust programmés à 50 ms prennent 32 206 µs cumulées. Dix lectures prennent 14 329 µs. Les 88 vidages ucode prennent 26 575 µs. Il s’agit du coût de traitement, sans le délai du timer. Le cache R9 est invalidé à chaque entrée et vidage, sans invalidation à la simple relecture.

Les lignes processes donnent, avant puis après, ticks propres et enfants, changements de contexte volontaires et involontaires puis schedstat (exécution et attente en ns, passages CPU). Sur Rust instrumenté, 231 ticks propres pour l’observateur, 179 pour ubusd, 34 pour rpcd et 505 pour ses enfants. L’attente cumulée de l’observateur dans la file CPU invitée atteint 5,79 s. Les changements de contexte ne comptent pas exactement les réveils uloop. La latence prioritaire inclut la soumission ubus, l’acheminement et l’attente jusqu’à l’entrée de l’observateur. Il n’y a pas de mesure séparée du coût pur de la traversée FFI ou du temps prêt mais non planifié du thread vCPU Windows. Les campagnes R11 publient les temps CPU utilisateur/noyau de QEMU et l’intervalle monotone hôte. Leur différence inclut les attentes d’E/S et le sommeil.

Avec la sonde, la moyenne RPC passe de 108,42 à 291,38 ms pour Rust, de 168,66 à 134,49 ms pour ucode. Un seul démarrage par condition, hôte ni réservé ni à fréquence verrouillée. Cette dispersion interdit une correction numérique du biais de sonde. Les six segments shell (résolution 10 ms, interpréter les moyennes) délimitent entrée du répartiteur, entrée backend, début verrou, préparation JSON, UCI, json_dump et fin. Moyennes Rust en ms de 22,50 / 68,25 / 24 / 50,25 / 46,75 / 38,25. Moyennes ucode de 12 / 35,50 / 9,50 / 21 / 19,75 / 19,25. Le résidu du temps client comprend IPC, rpcd, lancement et retour. La section de verrou inclut flock non bloquant. Aucun mécanisme de mise en attente volontaire n’a été ajouté.

### Changement limité au statut

Le coût de json_dump est visible avec les deux moteurs. Le backend évite jshn et son processus externe pour un statut réussi hors transaction, en phase CONFIRMED ou ROLLED_BACK. Format printf constant, tuple sur liste fermée, mémoire numérique lue dans /proc. Les autres cas, les erreurs, les changements et les transactions en attente conservent jshn. Aucune valeur libre de l’appelant n’entre dans le format. Contrôle de cible, lecture UCI sous flock et contrôle ACL inchangés. Aucun cache de configuration ni priorité nice. La même optimisation est appliquée au témoin ucode et au moteur Rust.

tools/cross11.py compare R10 (A) et R11 (B) avec le même Rust sur la même VM jetable. Huit blocs ABBA BAAB de 30 requêtes mesurées après cinq chauffes, chacun en concurrence avec trois rafales. Les médianes de chaque paire favorisent B. Le p95 agrégé descend de 296,851 à 156,530 ms (−47,3 %), le p99 de 343,357 à 168,092 ms. Les quatre comparaisons du contrat JSON couvrent CONFIRMED, ROLLED_BACK, une phase inconnue avec guillemet et une valeur DNS invalide avec guillemet, hors mémoire disponible contrôlée séparément. Les triplets generator et client de cross11.json donnent temps CPU, attente (ns) et passages CPU. Le générateur consomme entre 0,77 et 1,48 s par bloc et attend entre 1,27 et 3,49 s. Les blocs ne sont pas indépendants. Ce résultat justifie de conserver le correctif sans conclure que la variabilité de la machine a disparu.

La revue du module inchangé n’ajoute aucun appel unsafe. Les deux différentiels (diff11 et adapter11) vérifient chacun 20 464 entrées, 131 rejets et 3 830 événements prioritaires. Le corps natif conserve le même SHA-256 et la même ABI. La garde atomique refuse une réentrée sans attente active. Les 11 étapes de fault11 couvrent trois arrêts forcés, secours persistant après la seconde panne, politique invalide, module absent puis corrompu et retour à Rust. Six paires de réarmements simultanés (race11) ont abouti avec une seule instance et les PID de gestion et empreintes UCI conservés. Le premier essai complémentaire a échoué avant injection à settle, SHA-256 du journal local 54b93f1ec24cec626e789268face76617edf9a0b5b72efa09b079b62b3ad7aa8. Le second a attendu la présence des services avant de figer les PID. Ces vérifications ponctuelles n’excluent pas toute interruption brève.

## Reproduction et reprise

Dans un worktree Windows x64, utiliser Git pour Windows, Python 3.12+, Node, Playwright et Chrome, GPG et le cache QEMU vérifié. Préserver les données de campagnes antérieures. Le code du banc hérité paired10.py est commun aux deux versions. Les critères de gates-r11.md restent identiques octet pour octet à gates-r10.md.

```powershell
$env:MANA_RELEASE='r7'
$env:MANA_CANDIDATE='default11'
python tools/qualify11.py --read
# Reproduction sur un worktree sans paquets R11 préexistants
./tools/prepare.ps1 -Python python
./tools/release11.ps1 -Python python
python tools/qualify11.py
python tools/qualify11.py --read
python tools/package11.py --check
```

Le mode --read recalcule les seuils et vérifie les empreintes des fichiers publiés. Le mode local exige les journaux. Pour reproduire la référence, déposer les quatre APK R10 vérifiés sous artifacts/r10/packages, choisir MANA_CANDIDATE=default10 puis exécuter tools/baseline11.py et tools/probe11.py dans le dépôt Git avec son historique. Revenir à default11. Les sorties horodatées sont propres à chaque exécution. Pour reprendre après interruption, conserver reports, persistent, build et artifacts et reprendre au premier appel incomplet de tools/replay11.py. Une seconde campagne interrompue peut reprendre avec tools/paired10.py --second si la première est complète sur le même paquet. Une campagne terminée reste dans les preuves même en cas d’échec.

Après audit et commit des preuves dans un arbre propre, lancer deux fois python tools/package11.py à commit constant, puis python tools/verify_zip11.py suivi du chemin du ZIP. Le fichier boots.json externe lie les démarrages au ZIP sans modifier son empreinte.

## Résultats R11

Les 20 suites directes couvrent les 29 objectifs R3 (correspondance dans r11.json). T14 sur 14 démarrages, deux contrôles d’intégrité, Chromium avec reconnexion et rollback UCI/netifd, 245 essais négatifs et 26 décisions ACL. DHCPv4 sur chemins natifs et VLAN 20/30 (27 autorisés, 27 bloqués), 60 sondes DHCPv6/RA/NDP et 3 432 observations vérifiées par capture sur le banc de chemins. Aucune connexion au LAN. Les journaux, captures brutes et disques restent locaux. qosify et accélération matérielle hors campagne.

Stress sous 48 Mio de pression mémoire, cadence cible de 1 000 messages ordinaires/s plus dix prioritaires par rafale, environ 585 messages/s pauses et démarrage inclus, 192 rafales de 1 010 messages sur 331.7 s de temps hôte. 1 920 prioritaires comptabilisés, files vidées. RSS par bloc [1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336, 1336] Kio et pic 1336 Kio. Essai borné, aucune extrapolation à plusieurs semaines.

### Comparaison des moteurs

Voir gates-r11.md pour les marges fixées avant mesure. Deux séries de huit boots alternés, un vCPU TCG et 384 Mio. Pour chaque ligne, 400 statuts, 240 appels en contention, 200 prioritaires isolés et 200 en charge mixte hors chauffe. Les latences sont en ms. CPU invité et hôte en %, RSS et pic en Kio, démarrage en secondes, débit en événements/s. CPU repos moyen, autres indicateurs sans quantile en médiane.

| Série | Moteur | Évén. p95 | p99 | RPC p95 | p99 | RPC chargé p95 | p99 | Relecture p95 | Évén. mixte p95 | CPU repos | charge | RSS | pic | boot | débit | hôte |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | ucode | 633.996 | 771.415 | 143.847 | 155.339 | 394.522 | 445.975 | 12.701 | 148.611 | 1.573 | 80.456 | 1298.000 | 1298.000 | 22.100 | 1003.733 | 13.030 |
| 1 | rust | 3.392 | 4.195 | 136.380 | 153.944 | 335.427 | 372.525 | 10.607 | 6.834 | 1.811 | 54.030 | 1326.000 | 1326.000 | 32.910 | 1003.644 | 14.347 |
| 2 | ucode | 229.791 | 273.125 | 55.111 | 65.733 | 178.151 | 240.340 | 9.965 | 122.450 | 1.570 | 68.097 | 1294.000 | 1294.000 | 27.515 | 1006.390 | 18.082 |
| 2 | rust | 2.070 | 3.017 | 93.266 | 114.578 | 180.902 | 499.145 | 5.466 | 7.188 | 1.198 | 64.336 | 1336.000 | 1336.000 | 25.050 | 1007.349 | 14.188 |

Série 1 · 4/4 paires gagnées sur les deux quantiles prioritaires. 10/11 critères satisfaits. Échecs éventuels — boot.

Série 2 · 4/4 paires gagnées sur les deux quantiles prioritaires. 10/11 critères satisfaits. Échecs éventuels — rpc.

**Candidate non qualifiée.** Les deux campagnes satisfont la marge de +10 % en contention p95 (−15,0 % puis +1,5 %) et les budgets CPU. Les huit paires sont gagnées sur les latences prioritaires. Le p99 RPC chargé de la seconde série monte à 499,145 ms contre 240,340 ms. Ce risque est signalé indépendamment du critère p95.

- Série 1, démarrage médian Rust +48,9 %. boot11.json montre deux démarrages Rust de 43,16 et 43,39 s. Ils atteignent procd init après 16,05 et 16,25 s, avant le lancement du sélecteur. Les deux autres atteignent procd en 10,74 et 10,10 s. Un démarrage ucode atteint 48,37 s. Le temps restant après procd comprend encore l’installation et l’initialisation système. La part imputable au sélecteur reste indéterminée.
- Série 2, p95 et p99 RPC au repos au-dessus des limites. Les 35 appels Rust au-dessus de 80 ms sont tous au septième démarrage de cette série. L’observateur ne consomme aucun tick mesurable pendant les appels au repos sur les 16 démarrages. La granularité des ticks ne permet pas de prouver un coût nul. Aucun échantillon retiré.

Prochaine expérience sur un hôte réservé, mesurer par thread le temps prêt du vCPU, la fréquence effective et les temps avant et après S11mana-install, sans changer l’ordre ni les seuils. Avant toute promotion, refaire deux campagnes complètes après correction démontrée. Les rapports de dispersion et données par démarrage sont dans series11-0.json et series11-1.json.

### Transit isolé

Trois répétitions par sens et mode, médianes par essai et pertes de sondes cumulées. Le transit mesure toute la topologie. La série distincte cake11.json donne les douze essais à deux machines, limites, connexions, retransmissions, files et échantillons. Aucun de ces résultats n’est un débit Wi-Fi.

| Mode | Sens | Mbit/s | RTT p95 sous charge (ms) | Sondes perdues / émises | Drops cumulés |
|---|---|---:|---:|---:|---:|
| pfifo | up | 3.631 | 191.260 | 1/116 | 216 |
| pfifo | down | 3.570 | 192.102 | 1/115 | 197 |
| fq_codel | up | 3.570 | 10.501 | 0/696 | 765 |
| fq_codel | down | 3.577 | 11.141 | 0/822 | 708 |
| cake | up | 3.510 | 11.287 | 0/678 | 1409 |
| cake | down | 3.417 | 21.421 | 0/509 | 1196 |
| flow | up | 3.631 | 10.805 | 0/1021 | 735 |
| flow | down | 3.631 | 10.639 | 0/994 | 691 |
