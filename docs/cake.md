# Mesures CAKE r3

Exécuter `python tools/cake.py` après compilation. Deux invités x86/64, TCG, 384 Mio chacun, reliés entre eux par datagrammes QEMU sur boucle locale. Les commandes de mesure sont dans [le script invité](../tests/cake.sh). Aucun accès extérieur. Le sens montant va de gauche à droite. Le sens descendant inverse les rôles. La file s’applique en sortie chez l’émetteur.

Un transfert HTTP à la fois, objets de 1 Mio vérifiés en taille, connexions successives pendant au moins quatre secondes par essai, MTU 1500. Le débit utile comprend le coût des connexions et du récepteur. Ping de 56 octets chaque seconde, trois sondes à vide puis cinq en charge. La console fournit les compteurs TCP et les échantillons tc -s toutes les 350 ms environ. Les captures locales sont limitées à 96 octets par trame. Deux répétitions par sens en inversant l’ordre des trois régimes. Horodatages UTC, durées, mesures unitaires et SHA-256 figurent dans [les résultats](cake-r3.json).

| Régime | Mbit/s ↑ | Mbit/s ↓ | RTT repos / charge (ms) | Rejets file | Pic (paquets) | Retransmissions TCP |
|---|---:|---:|---:|---:|---:|---:|
| fq_codel natif sans plafond | 31,492 | 32,580 | 5,495 / 4,734 | 0 | 0 | 5 |
| CAKE 4 Mbit/s | 3,540 | 3,553 | 3,823 / 5,743 | 24 | 10 | 24 |
| CAKE 2 Mbit/s | 1,820 | 1,844 | 2,849 / 6,377 | 18 | 8 | 26 |

Débits moyens par sens, RTT moyen des quatre essais par régime, rejets et retransmissions cumulés. Les 96 sondes ICMP ont reçu une réponse. Une perte dans la file et une retransmission ne sont pas nécessairement liées.

**Aucun gain de latence démontré.** CAKE limite le débit et crée ici le goulot. La référence sans plafond varie entre 23,630 et 40,427 Mbit/s sur l’hôte partagé. Il manque un goulot fixe indépendant pour isoler l’effet de la discipline de file à débit égal. Les séries courtes et la charge TCG rendent les écarts de quelques millisecondes difficiles à interpréter. Aucune extrapolation à une radio ou à un équipement réel.
