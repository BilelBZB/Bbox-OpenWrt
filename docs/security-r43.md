# R4.3 · Contrat de sécurité de mana.network

**PASS pour le corpus exercé sur les trois APK r3.** Le [rapport expurgé](security-r43.json) donne la révision des entrées par SHA-256, les heures UTC, les tailles des requêtes, les codes observés et l’empreinte du journal série local. L’instance x86/64 OpenWrt 25.12.6 n’a ni carte réseau, ni disque de données. Le test ne modifie aucun équipement. Aucune validation sur Bbox et aucune autorisation de flash.

## Reproduire

Depuis la racine du worktree Windows, avec le cache QEMU et les trois APK r3 de la recette, exécuter `python -B tools/security.py` sans optimisation. Le script contrôle les empreintes des paquets avant assemblage et refuse une autre livraison. Chaque exécution crée une variante instrumentée dans `build/security-*.cpio.gz` et un journal dans `reports/security-*.log`. L’exécution réussie écrit aussi le résultat JSON local. Conserver les journaux bruts hors Git. Une absence de marqueur, une assertion non satisfaite ou un dépassement du délai font échouer la commande.

## Contrôles observés

- Le compte root est verrouillé au démarrage. Aucun processus Dropbear, une seule écoute HTTP uhttpd sur la boucle locale invitée, politiques par défaut de rejet dans les chaînes d’entrée et de transfert inet de fw4. La commande `fw4 check` réussit. Les options UCI du LAN maintiennent DHCPv4, DHCPv6 et les annonces RA désactivés. WPS et adoption sont à zéro.
- Le fichier ACL source ne déclare que les six méthodes de mana.network. Deux utilisateurs temporaires sans shell interactif sont créés dans le système de fichiers en mémoire de la VM pour vérifier les droits effectivement chargés par rpcd. Les secrets éphémères et identifiants de session ne sont pas imprimés. Les contrôles `session access` interrogent la décision ACL. Le passage par un navigateur est couvert séparément par T27.
- Les cinq séries ont chacune commencé par une prévisualisation autorisée. Quatorze objets JSON invalides au regard du contrat métier ont été soumis localement à `ubus call mana.network apply`. Trois documents syntaxiquement incomplets ou incorrects ont alimenté directement l’entrée standard du greffon de notre paquet, afin de vérifier son propre traitement sans dépendre de l’analyse préalable du client ubus. Le plus grand champ compte 8 192 caractères. Ces 85 essais bornés constituent un corpus déterministe, sans prétention d’exhaustivité.
- **Les 85 refus ont renvoyé un code de processus 0 et un objet avec `ok` à faux.** Le transport a donc fourni une réponse exploitable. Un appelant doit vérifier la validité de l’objet et exiger `ok` à vrai avant d’annoncer un changement réussi. Aucun code d’erreur métier numérique distinct n’est défini dans cette version.
- Après chaque refus, les empreintes de mana, dhcp, network, firewall et de la phase de transaction sont identiques au témoin. Aucune confirmation en attente, aucun changement des PID observés de rpcd, dnsmasq, netifd ou du PID enregistré du service MANA. Le statut reste disponible à la fin de chaque série.

| Décisions vérifiées | Anonyme | Lecture | Gestion |
|---|---|---|---|
| status, preview | refus | autorisé | autorisé |
| apply, confirm, rollback, restore | refus | refus | autorisé |
| recover, watch, uci.set, file.exec | hors série | refus | refus |

Les 26 décisions portent sur les méthodes indiquées. Les appels métier locaux sous l’identité système testent séparément le contrôle des entrées. Le refus ACL ne doit pas être extrapolé à toute communication directe sur le bus local.

## Revue et limites

L’APK réseau déclare uci, rpcd, dnsmasq et firewall4. Cette recette suppose aussi le rootfs verrouillé, notamment le client ubus, netifd, jsonfilter, jshn et les outils de verrouillage. L’installation des APK locaux non signés reste limitée à une image de test hors ligne, avec contrôle d’empreintes. Elle n’authentifie pas une publication par signature. Pour la provenance et les licences, voir le [registre](provenance.md).

Une prochaine révision du greffon devrait limiter la taille de l’entrée avant décodage, exiger un objet conforme avec types et ensemble de clés explicites, et distinguer l’erreur de syntaxe du rejet métier. La présente recette ne prouve ni limite mémoire sous trafic concurrent, ni rejet général des clés supplémentaires. Les règles nft actives et les valeurs UCI ont été vérifiées ici sans échange de paquets. Les chemins VLAN et la garde DHCP sont documentés dans [la recette réseau](dhcp.md).
