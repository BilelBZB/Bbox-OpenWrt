# Persistance r3 en laboratoire

Le système OpenWrt et les APK sont chargés en mémoire à chaque démarrage. La livraison de référence exige un fichier d'état pour accepter une mutation. Les variantes jetables de recette sans marqueur persistent uniquement en RAM. La commande `python tools/persistence.py` crée ses propres fichiers dans persistent/, tous exclus de Git. Chaque démarrage utilise un processus QEMU indépendant.

## Format et vérifications

Le lanceur crée par ouverture exclusive un fichier ordinaire de 1 Mio. Il vérifie le répertoire, le nom, les liens, la taille et la signature de format avant de l'associer à virtio-blk en mode raw writethrough. L'invité contrôle le marqueur de laboratoire, l’architecture, le numéro de série virtuel, le nombre de secteurs et la signature de format. Aucune partition hôte n'est présentée.

Le schéma MANA3 utilise les secteurs logiques 8 et 16 de 512 octets. Chaque écriture prépare une représentation canonique en RAM, ajoute son SHA-256, complète le secteur, écrit la génération suivante dans l'autre emplacement, demande fsync puis relit le résultat. Le point de validation est la nouvelle génération CONFIRMED durable et vérifiable. L'ancienne reste intacte pendant l'écriture. La garantie est une sélection logique après interruption, sans hypothèse d’écriture physique indivisible. Le SHA-256 détecte les altérations accidentelles. Il ne garantit pas l'origine d'un disque fourni par un tiers.

Le contenu autorisé se limite à la version, la génération, la phase, l'identifiant de démarrage, l’horodatage de confirmation en secondes Unix et deux triplets profil/DNS/DHCP (dernier confirmé et précédent). La configuration en attente reste en RAM. Les fichiers UCI sont reconstruits depuis les modèles embarqués avec les seuls choix du laboratoire. Aucun fichier UCI arbitraire, secret, journal ou identifiant matériel n'est importé.

## Transitions

| Phase | Déclencheur et récupération |
|---|---|
| PROPOSED | Validation, préparation UCI et empreintes avant modification |
| PENDING | Délai de 60 secondes sur horloge monotone et boot_id. La nouvelle configuration peut être appliquée |
| CONFIRMED | Santé locale, empreintes et configuration recalculée conformes, même démarrage et confirmation unique sous verrou |
| EXPIRED | Absence de confirmation ou démarrage avec transaction inachevée |
| ROLLED_BACK | Retour au triplet confirmé, ou retour en mémoire par restauration du snapshot pendant la même session |

En cas de lecture endommagée, seule l'autre copie vérifiable peut être considérée. Une copie isolée ne peut pas autoriser le profil routeur. Un schéma incompatible, des générations valides mais incohérentes, une absence de disque ou une impossibilité de lecture maintiennent la configuration initiale lab avec DHCP et radio désactivés. La garde de publication reste indépendante des données du disque.

La recette tue la VM de test après chaque étape validée. Elle compare les empreintes des disques et les identifiants de démarrage, vérifie les valeurs UCI, les refus et le verrou. Les pannes de secteur sont injectées sur des copies virtuelles dédiées. Cela ne reproduit ni un contrôleur flash réel ni une coupure d’alimentation du poste.
