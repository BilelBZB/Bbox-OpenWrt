# Reprendre la r3 sans reconstruire le banc

Lire [STATUS](STATUS.md), [l’architecture](docs/architecture.md), [le journal](reports/session.md) et [les limites par scénario](reports/tests.json). Vérifier les sessions Codex, les processus Git, QEMU et de compilation, l’espace libre, les worktrees et les changements locaux. Conserver les caches, les disques virtuels, les preuves et les sorties r2 et r3. Worktree unique sur `dev/bbox-wifi7-custom`, origin personnel et upstream OpenWrt. Le projet est un dépôt d’intégration.

## Relancer la livraison locale

Dans PowerShell à la racine du dépôt, contrôler d’abord les empreintes des trois APK, du noyau et de la racine. Le démarrage suivant utilise le ramdisk livré sans NIC et un nouveau fichier virtuel de 1 Mio.

```powershell
$py="$HOME\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
& $py tools/manifest.py
if ($LASTEXITCODE) {throw "Empreinte différente"}
& $py tools/smoke.py
```

[La recette T14](docs/persistence.md) réutilise automatiquement le même disque pour ses redémarrages. Pour une reprise manuelle du banc sans modifier la preuve d’origine, passer une copie via `new_disk(original.read_bytes())` puis `attach(copie)` dans une VM de test. Utiliser uniquement un fichier produit par le banc. Ne jamais associer de disque physique.

## Reconstruction et tests

Windows x64, Python 3.12 sans optimisation, Node 22 et [prérequis du navigateur](tests/browser.md). Réutiliser cache/. Sur un poste vierge, lire sources.lock et tools/prepare.ps1 avant la préparation. Un index distant peut évoluer. En cas d’écart, retrouver la copie validée ou réviser le verrou séparément avec vérification de provenance et nouvelle recette complète.

```powershell
$py="python"
.\tools\prepare.ps1 -Python $py
if ($LASTEXITCODE) {throw "Préparation"}
& $py tools/provenance.py
if ($LASTEXITCODE) {throw "Provenance"}
& $py tools/run_case.py hardware state ui fetch build
if ($LASTEXITCODE) {throw "Construction"}
& $py tools/run_case.py recipe smoke persistence wire dhcp6 segments extra cake browser confinement
if ($LASTEXITCODE) {throw "Examiner les journaux run-*"}
```

Exécuter en série. Les essais créent des journaux horodatés et des fichiers de retour JSON dans reports/. build produit les APK locaux, recipe assemble l’image et teste une variante instrumentée. Le contrôle final examine les commandes QEMU r3 enregistrées et l’écoute HTTP du backend. Le rapport de livraison est un instantané relu, aucune recette ne le remplace automatiquement. Les APK peuvent contenir des horodatages différents. Avant une nouvelle construction dans le même worktree, préserver artifacts/r3/ et choisir une nouvelle révision pour toute évolution des paquets. Ne jamais attribuer l’ancien rapport à de nouveaux binaires.

Sur le poste qui conserve les preuves originales, `python tools/check_evidence.py` compare les empreintes des journaux, captures, mesures et dépendances à la recette. Ces fichiers restent exclus de Git.

Pour reproduire le dernier correctif sans remplacer les APK réseau et diagnostic, exécuter `python tools/build.py luci-app-mana-network` puis rejouer recipe, smoke, browser et confinement. Le [registre des dépendances](docs/provenance.md) détaille les licences. Après revue des résultats et actualisation des empreintes, `python tools/delivery.py` crée une archive locale de laboratoire et vérifie chaque entrée. Les sources doivent être commitées et auditées. Ne jamais joindre cette archive à une publication GitHub.

## Suite

- Comparer les files à débit identique avec goulot indépendant et séries plus longues. Étendre les essais aux relais et à la délégation IPv6 si ces usages sont retenus.
- Sur la seconde Bbox uniquement après réception, suivre [la procédure matérielle](hardware/reception-materiel.md). Vérifier l’identité exacte, les documents de carte, la récupération et les pilotes avant toute proposition de portage. La présente mission n’autorise aucune écriture sur le matériel.
- Avant publication, revoir le diff et les fichiers suivis, exécuter `python tools/audit.py`, contrôler les workflows et comparer la tête distante à la référence attendue. Ne jamais publier les captures brutes, les disques ou les ramdisks.
