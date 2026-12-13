# Reprise sur dev/bbox-wifi7-r9-rust-perf

[Qualification et reconstruction](docs/qualification-r9.md) · [Résultats et empreintes](docs/r9.json) · [Série 1](docs/series9-0.json) · [Série 2](docs/series9-1.json) · [Issue #7](https://github.com/BilelBZB/Bbox-OpenWrt/issues/7)

La variante R9 réutilise la réponse de l’observateur Rust tant que son état ne change pas. Les douze critères de performance passent dans chacune des deux campagnes QEMU. Les vingt suites directes couvrent les 29 objectifs historiques. Candidature admissible à la revue de promotion en laboratoire. Ucode reste la référence par défaut. L’observateur reste inactif sans activation explicite. Aucun RPC réseau réécrit. hardware_tested=false et flash_allowed=false.

Depuis la racine, exécuter `python tools/qualify9.py --read`. Préserver les mesures publiées et consulter les limites du profilage avant de lancer une autre campagne. Pour la suite, isoler la charge hôte, obtenir les compteurs noyau de réveils sur un banc distinct et vérifier la stabilité sous une charge prolongée. La décision sur une activation par défaut reste séparée. Ne pas mélanger les APK R8 et R9 dans un même invité.

## Archive R8 et versions antérieures

# Reprise sur dev/bbox-wifi7-r8-rust

[Qualification R8](docs/qualification-r8.md) · [Rapport](docs/r8.json) · [Mesures](docs/paired8.json) · [Réplication](docs/paired8-replica.json) · [Issue #6](https://github.com/BilelBZB/Bbox-OpenWrt/issues/6)

Le moteur événementiel hybride réduit les latences prioritaires sous QEMU. Le p95 RPC dépasse le témoin dans les deux séries. **Rust reste expérimental et ucode reste la référence.** Le backend RPC R7 est conservé. La variante est séparée et inactive par défaut. Seule cible testée OpenWrt 25.12.6 x86/64 en laboratoire. Aucun flashage. hardware_tested=false et flash_allowed=false.

Commencer par `python tools/read8.py`. Préserver les deux séries et les rapports locaux. Avant toute nouvelle candidature, isoler la charge hôte et instrumenter l’attente ubus sans changer les seuils. Ne pas remplacer le RPC en l’absence de coût persistant isolé. Utiliser uniquement la procédure R8 pour une nouvelle campagne.

## Archive des versions précédentes

# Reprise sur dev/bbox-wifi7-r7

[Qualification et reconstruction](docs/qualification-r7.md) · [Preuves](docs/r7.json) · [RPC](docs/rpc-r7.md) · [Sécurité](docs/security-r7.md) · [Routeur](docs/transit-r7.md) · [Issue #5](https://github.com/BilelBZB/Bbox-OpenWrt/issues/5)

**Laboratoire OpenWrt 25.12.6 sous QEMU x86/64. Aucune image installable sur Bbox.** hardware_tested=false et flash_allowed=false.

Vérifier le HEAD distant, les trois worktrees et les travaux concurrents. Utiliser uniquement la procédure R7 ci-dessus et conserver le cache, les journaux et les disques virtuels. Consulter docs/r7.json pour les commandes, les codes retour et les empreintes. Le commit de sources embarquées est 0bcecee. Les APK et l’image sont sous artifacts/r7.

Poursuivre les mesures longues du coût au repos et des délais événementiels sur un hôte maîtrisé. Tester les garde-fous sur trafic accéléré avant toute activation. Établir une politique de signature et une ancre de confiance pour le démarrage avant toute diffusion binaire. Le prochain travail matériel exige l’identification de la carte et une méthode de récupération éprouvée.

## Historique de la branche r4–r6

Les commandes historiques qui suivent concernent uniquement les anciennes versions.

# Reprendre sur dev/bbox-wifi7-r4-r6

[Qualification et reconstruction r6](docs/qualification-r6.md) · [Résultats](docs/r6.json) · [Décisions réseau](docs/queues.md) · [Observateur](docs/events.md)

OpenWrt 25.12.6 sous QEMU x86/64. Les 20 suites techniques passent. Le délai adaptatif est rejeté et l’observation est désactivée par défaut. Poursuivre les mesures de latence avant toute promotion. hardware_tested=false et flash_allowed=false.

## Archive r3 sur dev/bbox-wifi7-custom

Les commandes ci-dessous concernent la référence gelée 9f2d6c9. Pour r6 suivre la procédure en tête de page.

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
