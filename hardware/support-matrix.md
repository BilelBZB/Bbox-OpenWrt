# Dépendances du portage

Au 13 décembre 2026 toutes les lignes ont un support OpenWrt spécifique **non établi**, un support fournisseur documenté uniquement au niveau produit lorsque indiqué, une licence de BSP inconnue et un noyau/ABI cible inconnus. Le Linux de certification ne fournit pas une ABI. La colonne « travail actuel » indique les outils et contrats disponibles à ce stade. La validation demeure différée pour chaque ligne. Ne jamais charger un module de version différente.

| Impact | Preuve fournisseur et dépendances à obtenir | Travail actuel | Validation future |
|---|---|---|---|
| identity | R1, étiquette, modèle interne, révision, version usine | Comparateur strict de modèle, carte, révision, architecture et ABI | Croiser deux sources indépendantes |
| platform | SoC, révision, horloges, contrôleur mémoire, topologie, ABI et configuration noyau | Extraction machine, version et mémoire utilisable, lecture ELF | Démarrage RAM autorisé, carte mémoire et stabilité |
| storage | Technologie, ECC, blocs réservés, UBI, partitions usine | Lecture des tailles MTD exportées, reconnaissance UBI et SquashFS | Vérifier géométrie, cohérence des copies hors appareil et données uniques |
| boot | Chaîne de confiance, signatures, compteur de version, conteneur et récupération | Lecture FDT/uImage partielle, blocage inconditionnel | Vérification éditeur et récupération documentée avant écriture |
| ethernet | R3, références MAC/PHY/switch, bus, câblage, moteur d'accélération | Contrat des ports, aucun mapping supposé | Négociation sur chaque port, VLAN, compteurs, chemin accéléré et filtrage |
| radio | R2, identité des cartes et bus, firmware, licence, calibrations, domaine, STA et pair | Capacités inconnues distinctes des capacités certifiées AP | Chaque bande, DFS, WPA3, PMF, STA puis quatre adresses, MLO séparément |
| peripherals | R3/R9, écran, alimentation, boutons, LED, USB, GPIO et thermique | Contrats ci-dessous, aucune commande active | Lecture de chaque périphérique identifié sous supervision |
| excluded | Optique et téléphonie hors périmètre | Ne pas recueillir les identités | Aucun essai demandé |

## Contrats F20

- Écran et LED restent sous gestion usine. Exposer uniquement un statut local expurgé après identification du bus et de la méthode de contrôle. Tester la mise en veille et la reprise.
- Boutons en observation après identification du contrôleur et des événements. Aucune action automatique WPS, reset ou écriture. Vérifier la distinction appui court/long uniquement si sans effet destructif.
- USB inconnu. Laisser le montage automatique désactivé. Examiner les capacités de l'hôte et le budget d'alimentation avant tout essai.
- Température en unités explicites si capteur reconnu, sinon inconnue. Préserver les protections et la régulation constructeur. Ne proposer aucun seuil ni politique d'économie avant données thermiques, mesures au repos et en charge prolongée.
- Aucune adaptation hybride envisagée sans sources, droits de redistribution, configuration du noyau et ABI concordantes. Conserver les données de calibration et adresses d'usine hors de Git.
