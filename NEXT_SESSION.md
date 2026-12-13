# Bbox-OpenWrt R12 · qualifiée sous QEMU x86/64

**Aucun flash sur Bbox.** OpenWrt 25.12.6, Rust actif par défaut, secours ucode réversible. Les deux campagnes passent chacune les 11 critères historiques avec les mêmes seuils. 20 suites fonctionnelles réussies couvrant 29 objectifs, 323 200 événements sous pression mémoire et 3 200 prioritaires comptabilisés. Cette qualification vaut pour le banc documenté. `hardware_tested=false`, `flash_allowed=false`.

Le banc R12 mesure les phases du démarrage, contrôle la charge Windows et limite les migrations entre classes de cœurs du seul QEMU de comparaison. Deux variantes du répartiteur RPC restent confinées aux tests faute de bénéfice reproductible. Les chemins de gestion et d’observation du firmware restent ceux de la R11.

[Qualification et reconstruction](docs/qualification-r12.md) · [Rapport](docs/r12.json) · [Seuils](docs/gates-r12.md) · [Protocole](docs/protocol12.md) · [Issue 10](https://github.com/BilelBZB/Bbox-OpenWrt/issues/10)

**Qualification QEMU x86/64 accordée sur le banc décrit.** Les deux campagnes satisfont chacune les onze critères. Le démarrage de Rust reste entre 25,51 et 26,61 s, le témoin entre 25,96 et 26,67 s. La charge Windows mesurée avant lancement est comprise entre 7,90 et 16,57 %. Aucun écart de veille mesuré au-delà de 14 ms. Les 16 disques virtuels sont distincts et les APK sont identiques à ceux de l’image standard. Aucune VM de qualification relancée ou écartée. Les traces de la série 1 et de la série 2 sont exportées dans series12-0.json et series12-1.json.

**Surveillance du p99 sous contention.** 480 appels par moteur. Le p99 Rust représente 90,3 % puis 92,4 % du témoin. Maximum Rust de 176,798 puis 184,898 ms contre 193,330 et 197,182 ms. Aucun appel au-delà de 250 ou 500 ms. Les p95, p99, écarts types, maxima et dépassements par démarrage sont dans tails12-0.json et tails12-1.json. Le phénomène de la R11 n’est pas reproduit dans ces conditions. Un hôte saturé ou un autre ordonnanceur pourraient donner des résultats différents.

La contre-épreuve exec de cross12.json donne 154,073 contre 158,786 ms au p95, à l’inverse du pilote. Le faible gain ponctuel ne justifie pas sa promotion. Les deux moteurs utilisent le même backend R11 inchangé. Le RSS de Rust est un peu supérieur et le CPU au repos augmente de 0,068 puis 0,317 point. Ces écarts restent dans les budgets. Le CPU sous charge inclut le générateur et tout l’invité. Le résultat ne mesure aucune optimisation radio.

Les deux différentiels sur le module et l’adaptateur couvrent chacun 20 464 entrées dont 131 rejets et 3 830 prioritaires. Le noyau natif, son ABI et le cache n’ont pas été modifiés. Les 11 étapes de panne et les six paires de réarmements simultanés sont passées. Le secours préserve la gestion aux points de contrôle testés. Un crash peut perdre les événements en mémoire. Les essais ponctuels ne prouvent pas la continuité absolue du service.

Reprendre sur dev/bbox-wifi7-r12-rust-stable. Vérifier python tools/qualify12.py --read et conserver les preuves, caches et disques existants. Avant extrapolation, reproduire sur un second hôte. Aucun portage matériel avant identification de la carte.

## Archives R11 et antérieures

# Bbox-OpenWrt R11 · candidate QEMU non qualifiée

Rust est le moteur actif au démarrage. Ucode assure le secours réversible. L’optimisation de la réponse RPC de statut réduit le p95 en charge de 47,3 % dans la comparaison sur une même VM. Les deux campagnes respectent les budgets CPU et le p95 en contention. Le démarrage de la première et le RPC au repos de la seconde échouent aux seuils R10. Aucune promotion stable.

20 suites fonctionnelles réussies couvrant 29 objectifs, 193 920 événements sous pression mémoire. OpenWrt 25.12.6 x86/64 uniquement. Aucun flash. `hardware_tested=false`, `flash_allowed=false`.

[Qualification et reconstruction](docs/qualification-r11.md) · [Rapport](docs/r11.json) · [Seuils](docs/gates-r11.md) · [Issue 9](https://github.com/BilelBZB/Bbox-OpenWrt/issues/9)

**Candidate non qualifiée.** Les deux campagnes satisfont la marge de +10 % en contention p95 (−15,0 % puis +1,5 %) et les budgets CPU. Les huit paires sont gagnées sur les latences prioritaires. Le p99 RPC chargé de la seconde série monte à 499,145 ms contre 240,340 ms. Ce risque est signalé indépendamment du critère p95.

- Série 1, démarrage médian Rust +48,9 %. boot11.json montre deux démarrages Rust de 43,16 et 43,39 s. Ils atteignent procd init après 16,05 et 16,25 s, avant le lancement du sélecteur. Les deux autres atteignent procd en 10,74 et 10,10 s. Un démarrage ucode atteint 48,37 s. Le temps restant après procd comprend encore l’installation et l’initialisation système. La part imputable au sélecteur reste indéterminée.
- Série 2, p95 et p99 RPC au repos au-dessus des limites. Les 35 appels Rust au-dessus de 80 ms sont tous au septième démarrage de cette série. L’observateur ne consomme aucun tick mesurable pendant les appels au repos sur les 16 démarrages. La granularité des ticks ne permet pas de prouver un coût nul. Aucun échantillon retiré.

Prochaine expérience sur un hôte réservé, mesurer par thread le temps prêt du vCPU, la fréquence effective et les temps avant et après S11mana-install, sans changer l’ordre ni les seuils. Avant toute promotion, refaire deux campagnes complètes après correction démontrée. Les rapports de dispersion et données par démarrage sont dans series11-0.json et series11-1.json.

Reprendre sur dev/bbox-wifi7-r11-rust-stable. Vérifier python tools/qualify11.py --read et conserver les preuves, caches et disques existants.

## Archives R10 et antérieures

# Bbox-OpenWrt R10 · candidate QEMU non qualifiée

**Rust est actif dès le démarrage de l’image standard**, sans marqueur. Ucode est fourni dans le même paquet et prend le relais après deux arrêts imprévus ou si le module échoue au contrôle d’intégrité. L’image de secours démarre directement sur ucode.

20 suites fonctionnelles réussies couvrant 29 objectifs R3. La promotion qualifiée est refusée car le p95 RPC en contention dépasse la marge dans les deux campagnes et le CPU sous charge dépasse le budget dans la seconde. La variante de priorité réduite échoue au repos. Les versions antérieures sont conservées.

[Qualification, utilisation et reconstruction](docs/qualification-r10.md) · [Rapport](docs/r10.json) · [Seuils](docs/gates-r10.md) · [Issue 8](https://github.com/BilelBZB/Bbox-OpenWrt/issues/8)

OpenWrt 25.12.6 x86/64, laboratoire uniquement. **Aucun flash.** `hardware_tested=false`, `flash_allowed=false`.

**Promotion qualifiée refusée.** Rust gagne sept paires sur huit pour les événements prioritaires. Le RPC sous contention dépasse la marge dans les deux séries (+18,9 % et +15,0 %). La deuxième dépasse aussi le budget CPU de charge (+3,87 points pour +2 permis). Cette mesure inclut le générateur et l’invité entier. Le temps de démarrage varie entre 18,5 et 51,7 s et la charge hôte entre 11 et 42 %. Les deux p95 chargés les plus défavorables de Rust sont concentrés sur un démarrage par série. Les compteurs du processus observateur restent constants pendant les RPC au repos. La variabilité du banc ne suffit pas à invalider un échec.

**Correction évaluée puis écartée.** tools/nice10.py injecte uniquement dans la VM instrumentée une priorité nice +5 via procd pour Rust et vérifie le champ 19 de /proc/PID/stat. Huit nouveaux démarrages, même ordre que la première série. Le p95 chargé passe (139,475 contre 171,032 ms), mais au repos le p95 atteint 77,959 contre 66,236 ms et le p99 93,389 contre 73,402 ms. Voir nice10.json. Ce réglage ne fait pas partie de l’APK livré. Avant toute promotion, instrumenter séparément les temps d’attente dans la boucle et le traitement de mana.network pendant la contention et reproduire sur un hôte réservé à fréquence stable. Requalifier tout nouveau paquet avec le protocole intégral.

Reprendre sur dev/bbox-wifi7-r10-rust-default. Conserver les preuves RC1 et RC2, les caches et les disques de test. Vérifier le manifeste public avec python tools/qualify10.py --read avant modification.

## Archives R9 et antérieures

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
