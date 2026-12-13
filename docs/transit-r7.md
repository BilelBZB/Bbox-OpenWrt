# R7.3 — Files sous charge et chemin réel

[Toutes les passes](transit-r7.json) · [Pont et VLAN](pathbench-r7.json) · [Comparaison historique](cake-r7.json)

Trois invités OpenWrt sous QEMU TCG, un vCPU et 384 Mio chacun. Deux liens virtio sur datagrammes confinés à la boucle locale. Le routeur est le seul intermédiaire. Aucune route par défaut. Les adresses de transit sont distinctes du pont de gestion. Le banc ouvre uniquement les échanges des deux liens de laboratoire. Aucune règle du banc n’est activée dans la livraison standard.

L’émetteur sert quatre fichiers simultanés de 512 Kio par uhttpd. Le récepteur vérifie les quatre tailles et envoie de petites sondes ICMP de 56 octets pendant la charge. L’horloge de transfert utilise /proc/uptime au centième de seconde. La file de sortie du routeur est placée sous TBF à 4 Mbit/s, burst 8192 octets et limite 100000 octets. pfifo et fq_codel ont une limite de 64 paquets. CAKE est configuré en unlimited sous le plafond TBF. Le mode flow réutilise fq_codel avec une flowtable logicielle.

Six échauffements exclus. Trois répétitions par sens et par mode, rotation des files et alternance du sens initial. La série flow passe en dernier après activation vérifiée. Le tableau donne les médianes de débit utile et des percentiles de chaque passe, les médianes CPU et RSS, puis les sommes des compteurs. Le CPU provient des jiffies de la VM routeur hors idle et iowait. Le RSS additionne netifd, rpcd et uhttpd. Il ne couvre ni les tampons du noyau ni le coût hôte. Les rejets désignent la file enfant, les retransmissions proviennent de RetransSegs chez l’émetteur. Chaque sonde attend la précédente, ce qui réduit le nombre d’observations quand le RTT monte. Les distributions courtes limitent l’interprétation du p99.

| File | Sens | Mbit/s | RTT p50 / p95 / p99 ms | CPU routeur % | RSS Kio | Drops | Retrans. | ICMP perdus / envoyés |
|---|---|---:|---|---:|---:|---:|---:|---:|
| pfifo | up | 3.5545 | 110.339 / 193.677 / 209.597 | 8.485 | 4588 | 179 | 174 | 1 / 113 |
| pfifo | down | 3.5696 | 106.749 / 191.663 / 209.104 | 7.661 | 4588 | 163 | 155 | 2 / 118 |
| fq_codel | up | 3.532 | 6.053 / 11.278 / 45.571 | 10.22 | 4588 | 696 | 772 | 0 / 796 |
| fq_codel | down | 3.5246 | 5.939 / 11.2 / 44.534 | 10.496 | 4588 | 671 | 749 | 0 / 846 |
| cake | up | 3.5026 | 5.524 / 8.078 / 43.473 | 10.913 | 4588 | 1560 | 1560 | 0 / 833 |
| cake | down | 3.5246 | 5.417 / 8.212 / 36.707 | 12.475 | 4588 | 1551 | 1551 | 0 / 848 |
| flow | up | 3.5395 | 6.043 / 11.26 / 43.889 | 7.984 | 4588 | 701 | 774 | 0 / 817 |
| flow | down | 3.532 | 5.94 / 11.507 / 44.657 | 9.163 | 4588 | 721 | 795 | 0 / 804 |

Le trafic montant va de gauche à droite. CAKE minimise le p95, avec plus de retransmissions et de temps CPU. Les rejets du gestionnaire de file ne sont pas des pertes sur le transport entre VM. Les paquets de la file peuvent aussi représenter des segments regroupés. Ces essais ne justifient aucun changement de profil natif.

## Vérification du chemin

Les quatre captures montrent chacune 120 SYN-ACK. Les captures des deux extrémités de chaque lien concordent pour les réponses TCP, sans datagramme manquant sur la série finale. Les captures en entrée du routeur comptent 26354 et 26371 segments avant regroupement. Le contrôle utilise les longueurs IP et retranche les en-têtes de 52 octets supprimés par le regroupement des segments de données. Les totaux corrigés de 38589603 et 38639513 octets correspondent exactement aux compteurs netdev du routeur. Les différences des premières passes exploratoires sont conservées dans les journaux locaux. Aucun rejet de capture n’est converti implicitement en succès.

Hors accélération les compteurs d’entrée et de transfert concordent. Avec flow, 9228 paquets ont traversé les témoins d’entrée de la garde contre seulement 50 dans la règle TCP de transfert. La priorité de la garde netdev précède la flowtable. Les décisions ultérieures ne voient plus tous les paquets. L’effet CPU reste exploratoire et cette accélération reste désactivée. Le banc ne mesure ni qosify absent des invités ni accélération matérielle.

Deux requêtes ICMP portent une source secondaire traduite à la sortie et vérifiée dans les captures. Les autres flux restent routés sans traduction. Les requêtes et réponses IPv6 sont visibles sur les deux liens après autorisation des sollicitations et annonces de voisinage à hop limit 255. Les flux TCP chronométrés sont IPv4 et non tagués. La garde DHCP et les VLAN 20 et 30 sont testés séparément sur le pont, avec 312 sondes DHCP et 3432 trames contrôlées au total. Ces essais ne démontrent pas un débit TCP IPv6 ou VLAN.

La recette historique à deux VM utilise un seul flux, deux répétitions et un placement différent de la file. Débits moyens montant et descendant de 40,95 et 39,80 Mbit/s sans plafond, 3,57 et 3,55 à 4 Mbit/s et 1,82 et 1,82 à 2 Mbit/s. Ne pas les agréger aux résultats du routeur.

Rejouer avec MANA_RELEASE=r7 et MANA_CANDIDATE=1 puis python tools/run_case.py transit cake. Les paramètres détaillés sont dans tests/transit.sh et tools/transit.py. Régénérer le tableau avec python tools/table7.py.
