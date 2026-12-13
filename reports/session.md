# Journal de la recette logicielle

Le dépôt a été initialisé indépendamment sur lab/openwrt-v3. La branche de développement conserve l’historique complet. Les artefacts sont locaux. Les seules pièces publiées sont les sources, les fixtures artificielles, les métadonnées publiques et les comptes rendus expurgés. Les fichiers de séance bruts et les captures PCAP restent dans reports/ sur le poste.

| Observation | Diagnostic et suite |
|---|---|
| Prévol restreint, WSL sans distribution et Python système indisponible | Utilisation d'un Python existant et de QEMU extrait localement, sans activation Windows |
| Console série tronquée au premier démarrage | Exécution des commandes par script embarqué, résultats série |
| APK refusé avec code 99 sur racine volatile | Contrôle d'empreinte avant réinstallation locale automatique des APK du projet |
| Échec de santé au passage au pont | pivot_root de ujail impossible sur la racine initiale. Passage à tmpfs et switch_root avant procd. Le service confiné démarre ensuite |
| Lecture du bytecode cherchant un chemin source de compilation | Recompilation avec ucode -c -s et contrôle de la sortie |
| Absence de réponse au renouvellement DHCP | Le client de test annonce sa présence ARP et utilise une transaction de renouvellement distincte. Deux baux renouvelés |
| Script invité réécrit en CRLF | Fins de ligne LF imposées pour les scripts et profils |
| Tentative d'ajout du module netdev rejetée par apk | Hook ingress déjà disponible. Retrait de l'installation superflue. Vérification des deux compteurs de rejet sur le noyau fourni |
| Nom réservé .test traité localement, réponse A de documentation sans donnée utile | Confirmation de la règle RFC6761 puis test TXT complet via résolveur synthétique, sans modifier la protection contre le rebinding |
| Confirmation en concurrence avec le watchdog | En r2 le superviseur ne prend le verrou qu'à échéance, avec nouvelle vérification sous verrou. Confirmation, expiration et restauration rejouées |
| Image temporaire verrouillée par une instance précédente | Sorties distinctes par scénario et révision, arrêt limité à la VM ouverte par le lanceur |
| Lecture HTTP vide avec wget ou fermeture immédiate | Requête interne sur boucle locale avec attente, statut 403 et formulaire LuCI confirmés. Vérification ACL séparée |

Les limites restantes et les résultats de la dernière passe se trouvent dans [tests.json](tests.json). La présence du banc logiciel ne permet aucune conclusion sur le mode station ni les performances du matériel.
