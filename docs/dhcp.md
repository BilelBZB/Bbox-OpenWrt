# Contrôles DHCP et séparation des segments

Les trois essais se lancent avec `python tools/run_case.py wire dhcp6 segments`. Ils nécessitent les APK r3. Les adresses de gestion et d’autorité sont synthétiques. Le pont transparent et les VLAN terminés dans le routeur sont deux configurations distinctes.

## Pont Ethernet

Le client se trouve côté eth0, l’autorité côté eth1. Le fichier optionnel [guard.nft](../packages/mana-diagnostics/files/usr/share/mana/guard.nft) est chargé explicitement par les essais. Sur les ports virtio testés, le noyau expose le protocole IP à la chaîne netdev pour les trames natives et celles à tag simple 802.1Q. Les copies PCAP contrôlent aussi les tags. La politique refuse les réponses serveur côté client et ne retient côté amont que la source de laboratoire choisie pour chaque famille.

- DHCPv4 utilise deux clients face à dnsmasq pour DORA, renouvellement unicast et rebinding diffusé. Le passage au pont suivi d’un redémarrage du service doit laisser le DHCP local silencieux. Pour chaque chemin (natif, 20, 30), les stimuli portent des identifiants distincts. Trois réponses légitimes OFFER/ACK/NAK et six demandes traversent le pont. Six réponses côté client et trois réponses de mauvaise source côté amont sont rejetées. Les compteurs de rejet sont respectivement 18 et 9 au total. Les NAK sont injectés par le banc.
- DHCPv6 utilise d’abord odhcpd sur une variante temporaire autorisant IA_NA. Le client vérifie les identifiants, les durées, l’adresse et les réponses aux quatre types de demande, avec RENEW et REBIND anticipés. Le mode pont coupe ensuite le service. Un serveur synthétique exerce les trois chemins. Sur 60 sondes, six réponses sont filtrées, 24 réponses passent dont 12 invalides rejetées par le client (statut, transaction, type, serveur). Chaque SOLICIT laissé sans réponse est surveillé pendant 800 ms. RS/RA et NS/NA sont contrôlés séparément. Aucune délégation de préfixe ni relais.
- Ce filtre ne fournit aucune authentification cryptographique. Une usurpation sur le port de confiance, l’empilement de tags et les chemins accélérés matériels ne sont pas couverts.

## VLAN terminés

Dans la variante segments, eth0.20 et eth1.30 ont des sous-réseaux distincts. Deux datagrammes routés par famille, dans des sens opposés, doivent incrémenter les compteurs de rejet sans réapparaître sur le lien opposé. Une découverte v4, un ACK v4 et un SOLICIT v6 sur chaque segment complètent la vérification des deux captures. Une réponse NA par interface confirme le chemin local. Aucune RA locale n’est attendue après RS.

Les captures brutes restent locales. Seuls leurs condensats, les nombres de sondes et les résultats des assertions sont destinés à la publication.
