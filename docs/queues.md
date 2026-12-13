# R5.1 — Comparer les files au même plafond

Le banc compare les files de sortie de l’émetteur virtuel. Aucun réglage de la Bbox, des radios ou du réseau en service. `hardware_tested=false`, `flash_allowed=false`.

## Reproduction

À la racine du worktree, utiliser le cache validé par `sources.lock`, le noyau et les trois APK de la recette r3. Exécuter avec Python 3.12 sans optimisation.

```powershell
python -B tools/queues.py
if ($LASTEXITCODE) {throw "Examiner les journaux queues-*"}
```

[Le pilote](../tools/queues.py) construit une racine d’essai, installe les paquets de file hors ligne et ferme les deux VM après le test. Les [commandes invitées](../tests/queues.sh) sont limitées à une liste fixe. La console série transporte les ordres et les mesures. Les interfaces virtio des deux VM OpenWrt 25.12.6 x86/64, TCG, 384 Mio et un vCPU chacune sont reliées uniquement entre elles par datagrammes QEMU sur boucle locale. Il n’y a ni route par défaut ni table d’accélération nft. Le pare-feu accepte les requêtes de mesure du pair sur eth0. Le petit serveur HTTP n’expose que le répertoire temporaire d’essai.

- **Référence native** — fq_codel par défaut, sans plafond. Point de comparaison avec [r3](cake.md), hors classement à débit limité.
- **Goulot commun** — TBF, 4 Mbit/s, rafale 8 192 octets. Trois files enfants comparées séparément sous ce même limiteur. FIFO et fq_codel ont une limite de 64 paquets. CAKE est utilisé sans second limiteur et conserve ses réglages de mémoire et de classification par défaut. Les files ne sont donc pas identiques en capacité.
- **Charge** — un transfert HTTP à la fois, objets de 1 Mio contrôlés en taille, connexions successives sur au moins deux secondes. Le débit TCP utile inclut les coûts de connexion, du client et du serveur. De gauche à droite pour le montant, inversement pour le descendant. Une série complète de préchauffage est exclue. Les cinq séries suivantes alternent les sens et font tourner l’ordre des régimes.
- **Sondes** — cinq pings au repos, puis pings successifs de 56 octets pendant le transfert, attente maximale d’une seconde par réponse. Le dernier peut finir après la fin du transfert. La cadence dépend du délai et de l’ordonnanceur. La gigue désigne la moyenne par essai des écarts absolus entre RTT successifs reçus.
- **Coût** — fraction active du vCPU émetteur selon les deltas de `/proc/stat`, hors idle et iowait. Cette mesure englobe le service HTTP et l’instrumentation. Elle commence juste avant l’ordre de transfert et s’achève avant l’export des sondes. Le coût normalisé divise les points de CPU actif par le débit utile en Mbit/s. Les drops portent sur la file enfant, les retransmissions sur le compteur TCP de l’émetteur. Le volume transmis par la file est contrôlé à chaque essai.
- **Statistiques** — quantiles empiriques au rang supérieur et variance de population. Les RTT sont regroupés par sens et mode, les autres distributions portent sur cinq essais. Une série courte et une cadence de sondage variable limitent la précision du p99. L’hôte partagé et les vCPU sans affinité fixe rendent les comparaisons de CPU sensibles à la charge.

Le [rapport expurgé](queues-r5.json) conserve les horodatages UTC, les séries, les agrégats, les versions par empreinte et les empreintes des preuves locales. Les journaux, le ramdisk et les captures tronquées à 96 octets par trame restent exclus du dépôt. Un premier préchauffage a perdu le retour à la ligne sur une commande série longue. Le pilote limite désormais la taille des ordres et la série complète repart du préchauffage.

## Mesures

Débits, gigue et CPU normalisé en médiane. RTT en millisecondes sous charge. Les trois derniers compteurs sont cumulés par groupe.

| File | Sens | Mbit/s | RTT p50 | p95 | p99 | Gigue ms | CPU % par Mbit/s | Pertes ICMP / envois | Drops | Retrans. |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| native | ↑ | 17,1898 | 6,377 | 14,251 | 43,997 | 5,521 | 0,8679 | 0/617 | 0 | 7 |
| native | ↓ | 18,3961 | 6,175 | 14,099 | 15,777 | 5,091 | 0,9292 | 0/661 | 0 | 6 |
| pfifo | ↑ | 3,438 | 29,02 | 59,873 | 65,605 | 6,743 | 1,0471 | 0/263 | 0 | 0 |
| pfifo | ↓ | 3,438 | 26,032 | 57,964 | 66,932 | 6,34 | 1,3906 | 0/301 | 0 | 0 |
| fq_codel | ↑ | 3,4239 | 5,828 | 14,896 | 20,813 | 3,385 | 0,9272 | 2/669 | 41 | 45 |
| fq_codel | ↓ | 3,41 | 5,935 | 15,12 | 20,376 | 3,636 | 1,3113 | 2/687 | 37 | 35 |
| cake | ↑ | 3,438 | 4,747 | 8,218 | 14,949 | 2,303 | 2,1197 | 0/764 | 35 | 35 |
| cake | ↓ | 3,3554 | 4,823 | 10,812 | 15,259 | 2,637 | 1,7739 | 0/751 | 35 | 35 |

Aucune perte sur les 200 sondes au repos. Sous charge, 4 des 4 713 sondes ont expiré, toutes avec fq_codel sous TBF. Les deux captures contiennent chacune 93 945 trames TCP et 11 920 trames ICMP en IPv4, préchauffage compris. Le DSCP observé vaut toujours zéro. Ces mesures n’évaluent donc aucune priorité explicite par marquage.

Avec le plafond commun, CAKE a le p95 le plus bas dans les deux sens et sur chacun des cinq passages. Le coût CPU médian par Mbit/s dépasse celui de fq_codel, surtout en montée. Le débit médian descendant est inférieur de 1,6 % à celui de fq_codel. FIFO ne rejette aucun paquet dans cette série mais son p95 dépasse 57 ms. **Conserver le profil natif par défaut.** Pour une liaison plafonnée où le délai prime et le CPU a de la marge, CAKE mérite un essai dédié plus long avec plusieurs flux concurrents. Si le CPU contraint le choix, tester fq_codel en vérifiant notamment les pertes des petits paquets.

## Ce que la comparaison permet de décider

Les mesures r3 donnaient 31,49 et 32,58 Mbit/s moyens sans plafond, 3,54 et 3,55 Mbit/s avec CAKE seul à 4 Mbit/s. Ici les sondes ICMP prennent la forme de petits processus successifs beaucoup plus fréquents, la fenêtre change, la charge de l’hôte varie et CAKE est placé sous TBF. Le débit natif plus faible justifie de ne pas utiliser cet écart comme mesure d’une régression logicielle. Cette expérience isole le choix de file sur la base r3. Elle ne qualifie pas les performances d’une image intégrant de nouveaux services.

**qosify et accélération** — l’exécutable qosify est absent des deux invités et du verrou. La présence d’une archive libbpf dans le cache ne suffit pas à démontrer l’exécution du classifieur eBPF. La série exclut l’accélération nft et garde le pare-feu actif dans tous les cas. Le trafic est local aux extrémités, sans transfert IP intermédiaire. Une comparaison d’offload nécessiterait un routeur entre les deux hôtes, des compteurs de passage sur chaque garde et une référence sans accélération. Aucun changement de profil recommandé sur ce point. Les essais qosify/eBPF et le coût de l’offload restent hors de cette série.

**Périmètre** — PASS signifie que les 40 transferts mesurés ont produit les observations demandées sous la discipline attendue, avec le volume vérifié sur l’interface et au récepteur. Les délais ne constituent pas une garantie de service. Les distributions courtes et l’absence de marge de non-infériorité prédéfinie ne permettent pas de certifier la non-régression. Aucun gain Wi-Fi ni choix de matériel ne se déduit de ces VM.
