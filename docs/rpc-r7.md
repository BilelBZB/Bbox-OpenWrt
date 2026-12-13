# R7.1 — Coût du statut

Mesures dans QEMU TCG, OpenWrt 25.12.6 x86/64, un vCPU et 384 Mio. Aucune carte réseau. Un disque d’état virtuel neuf à chaque démarrage. Quatre démarrages par version et par campagne, une seule VM à la fois, sans observateur. Dix appels de chauffe exclus puis 100 appels mesurés par démarrage. Les APK r3 et r6 correspondent aux empreintes publiées. R7 désigne ici la candidate RPC [b8bc5b8](https://github.com/BilelBZB/Bbox-OpenWrt/commit/b8bc5b8) avant durcissement du journal et des méthodes d’écriture.

| Série | Version | Médiane ms | p95 ms | p99 ms | Écart type ms | Ticks occupés | RSS rpcd Kio |
|---|---|---:|---:|---:|---:|---:|---:|
| [ABBA BAAB](rpc-36636336.json) | r3 | 111,311 | 271,901 | 295,539 | 66,610 | 1583,75 | 1908 |
| même série | r6 | 109,237 | 134,434 | 141,590 | 14,290 | 1235,50 | 1932 |
| [ABBA BAAB](rpc-67767667.json) | r6 | 105,924 | 133,845 | 141,167 | 14,201 | 1201 | 1916 |
| même série | r7 | 64,279 | 81,287 | 90,573 | 11,235 | 748,75 | 1926 |

Percentiles au rang supérieur sur 400 observations, variance de population publiée en µs². Ticks moyens par démarrage sur toute la VM hors idle, chauffe et client inclus. RSS médian final du seul rpcd. Les processus enfants éphémères échappent à ce relevé. La charge Windows reste libre. Le premier démarrage r3 atteint 291,765 ms au p95 contre 127,398 à 133,896 ms sur les trois autres. La régression historique de 11,25 % reste donc inconclusive. Le p95 r7 baisse de 39,3 % face à sa référence r6 avec un gain sur les quatre démarrages et environ 38 % de ticks en moins. La différence de RSS de 10 Kio ne démontre aucun gain mémoire.

[Trace r6](trace-r6.json) et [trace r7](trace-r7.json) sur 60 appels supplémentaires. Horloge monotone ucode côté client, lecture intégrée de /proc/uptime côté shell, résolution 10 ms. Seules les moyennes par segment sont interprétables. Le résidu externe regroupe IPC, rpcd, lancement et retour du processus. Les marqueurs désignent le début des opérations. Le chargement du journal précède maintenant le contrôle de cible. Le statut ne lit aucun secteur de configuration persistante. Le verrou est conservé. Les trois processus UCI sont remplacés par un seul batch sans évaluation de code. Le segment meminfo–uci, qui commence juste après la lecture mémoire, passe de 23,50 à 11,33 ms. Les lectures du marqueur de cible, de phase, de boot_id et de mémoire emploient les primitives du shell. Aucun cache de réponse.

Pour reproduire, utiliser le commit RPC, les trois APK r3 sous artifacts/r3/packages et les quatre APK r6 sous artifacts/r6-final/packages. Construire avec MANA_RELEASE=r7 puis lancer python tools/rpc_series.py 36636336 et python tools/rpc_series.py 67767667. Pour les traces, lancer python tools/rpc_trace.py séparément avec MANA_RELEASE=r6 et MANA_CANDIDATE=2 puis MANA_RELEASE=r7. Ne pas exécuter de banc concurrent. Les valeurs de configuration et les identifiants ne sont pas inclus dans les traces publiées.
