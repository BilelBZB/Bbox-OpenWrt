# R5.2 — Chemin des paquets dans le pont x86

Lancer `python -B tools/pathbench.py` après la construction des trois APK r3. Le script crée un ramdisk temporaire caractérisé par son SHA-256, deux captures et un journal locaux. Il n’attache aucun disque. Le résultat horodaté dans `reports/pathbench-*.json` contient les empreintes des dépendances, les résultats individuels, les intervalles, les refus et les compteurs. [Résultat expurgé](pathbench.json). Les traces et les captures restent hors Git.

## Carte et contrôles

1. Un client synthétique envoie une demande depuis la socket locale reliée à eth0 de la VM. eth1 relie les serveurs simulés. Les deux cartes virtio sont raccordées uniquement à deux sockets QEMU de boucle locale. Il n’y a pas de TAP ni de réseau hôte associé au pont.
2. La [garde r3](../packages/mana-diagnostics/files/usr/share/mana/guard.nft) s’exécute facultativement à l’entrée netdev de chaque carte avant la décision de transfert du pont Linux br-mana. Côté client, les réponses serveur sont interdites. Côté amont, seule la source choisie par famille est admise. La correspondance des règles ne vaut pas authentification.
3. Chaque matrice utilise IPv4 et IPv6 sur trois chemins, natif, tag simple 20 et tag simple 30. Elle contient une demande, une réponse légitime, une réponse d’un second serveur amont et une réponse côté client sur chacun des six couples. La dernière sonde utilise une destination Ethernet inconnue pour que la table d’apprentissage du pont ne masque pas un défaut de filtrage. Ce contrôle caractérise la décision de transit L2, sans conclure qu’un client accepterait un bail. Les échanges de bail sont couverts [séparément](dhcp.md).
4. Le banc vérifie les compteurs de la garde par famille, la réception à l’autre extrémité et les deux PCAP octet pour octet, tags inclus. Les trames ont des identifiants distincts. Le témoin sans filtre doit transmettre même les réponses interdites dans la variante protégée. La réécriture, la duplication, le rejet inattendu ou le passage d’une réponse interdite invalident l’essai sur les sondes contrôlées.
5. Le transit ne passe pas nécessairement par les règles de routage. Deux matrices protégées instrumentent le hook forward de la famille inet et tentent d’ajouter une sonde bridge. Le test vérifie les options UCI d’accélération logicielle et matérielle à zéro et l’absence de flowtable active. Ni une carte commutée autonome ni le chemin Wi-Fi ne sont simulés. Les [VLAN routés](dhcp.md) nécessitent une autre recette.

## Résilience

Une transaction nft référence une chaîne absente dans une table dédiée. Les deux tentatives, vérification à blanc puis application, doivent échouer avec un code non nul. Aucune table partielle ne doit rester et la garde active doit être inchangée. La première matrice s’exécute en présence d’un abonné ubus témoin à un événement synthétique. Le script arrête uniquement cet abonné et vérifie la disparition de son PID avant la deuxième matrice. Toutes les mesures suivantes sont réalisées sans lui. Cela teste la capacité à traiter le trafic sans consommateur de cet événement, sans démontrer la disponibilité d’un service de télémétrie complet ni l’absence de microcoupure au moment exact de l’arrêt.

## Protocole de mesure

Une seule VM OpenWrt 25.12.6 x86/64, TCG, 384 Mio. Les fenêtres sont appariées dans l’ordre sans/avec, avec/sans, répété jusqu’à cinq paires. Chaque fenêtre commence par une matrice DHCP. Le test de coût suit avec du trafic UDPv4 unicast sur VLAN 20, charge utile de 1 000 octets, douze datagrammes par lot, un lot de préchauffage puis douze lots chronométrés dans chaque sens. Le chronomètre monotone de l’hôte mesure le passage de la socket d’émission à la socket de réception. Il inclut la planification de l’hôte, les captures, le traitement Python, QEMU et l’attente dans le lot. Ce délai n’est ni un RTT ICMP ni le temps CPU isolé dans nft. Le débit est le débit utile du générateur par lots, sans recherche de saturation.

Les quantiles utilisent le rang supérieur et la médiane usuelle. La variance entre les cinq répétitions d’un sens et d’un mode est corrigée avec quatre degrés de liberté. Le p95 de cinq répétitions égale le maximum. Les médianes de p95 se rapportent aux délais des datagrammes. Aucune affinité CPU n’est imposée.

## Recette du 13 décembre 2026

**PASS dans le périmètre netdev.** Les captures confirment 3 408 trames injectées et le résultat attendu à la sortie pour chacune. Sur 288 sondes DHCP, les sept matrices protégées laissent passer 84 demandes ou réponses autorisées et refusent les 84 réponses interdites. Les cinq matrices de contrôle laissent passer les 120 sondes. Les 3 120 datagrammes de mesure et de préchauffage passent sans perte observée. Le contrôle à blanc et la transaction nft invalide renvoient chacun 1, résultat attendu. Le compteur forward inet reste à zéro pendant les deux premières matrices.

| Direction | Garde | Débit utile médian en Mbit/s | p50 médian en ms | p95 médian en ms | p99 médian en ms |
| --- | --- | ---: | ---: | ---: | ---: |
| eth0 → eth1 | sans | 41,40 | 1,767 | 2,315 | 2,673 |
| eth0 → eth1 | avec | 53,10 | 1,308 | 2,221 | 2,456 |
| eth1 → eth0 | sans | 45,26 | 1,395 | 2,547 | 2,752 |
| eth1 → eth0 | avec | 52,93 | 1,298 | 2,079 | 2,502 |

Les médianes favorisent la garde dans cet échantillon. Le débit baisse néanmoins dans une paire sur cinq dans chaque sens, et le p95 augmente dans une paire à l’aller et deux au retour. D’autres VM ont partagé le processeur pendant une partie de l’essai. La dispersion et les fenêtres courtes empêchent d’attribuer un gain à la garde ou de conclure à l’équivalence statistique. Conserver la garde sur les chemins concernés pour le filtrage démontré. Pour estimer son coût propre, répéter sur un hôte réservé avec des séries plus longues.

**BLOCKED pour la sonde nft bridge.** Le noyau et les paquets gelés ne permettent pas de créer la table bridge dans cet essai. nft renvoie « No such file or directory » à sa création. L’essai couvre bien le pont Linux et les règles netdev. **SKIPPED pour l’accélération** faute de chemin accéléré sélectionné, sans prétendre couvrir une activation ultérieure. Le banc n’éprouve ni les paquets fragmentés, ni les tags empilés, ni la confiance dans une source usurpée côté amont, ni un échange entre pairs qui ne traverse pas ces deux ports. Une telle topologie requiert sa propre qualification avant activation.

`hardware_tested=false` · `flash_allowed=false`
