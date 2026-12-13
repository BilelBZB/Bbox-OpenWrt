# R6 candidate 2 — laboratoire x86/64

[Rapport vérifiable](r6.json) · [Sources](provenance.md) · [Événements](events.md) · [Files](queues.md) · [Feuille de route](roadmap-r4-r6.md)

La branche dev/bbox-wifi7-r4-r6 part de la [r3 gelée](../reports/tests.json). Les 29 scénarios historiques et les 20 suites r6 ont des périmètres différents. Ne pas additionner ces résultats. Les quatre APK ont été compilés deux fois avec des empreintes identiques. Le réassemblage de l’initramfs avec les mêmes entrées donne le même SHA-256. Le noyau et la racine viennent de la distribution verrouillée. Le contrôle SHA-256 des APK locaux avant installation a refusé une copie altérée. Il ne garantit pas l’authenticité d’une image dont le manifeste aurait aussi été remplacé. Cette recette utilise des APK locaux non signés en VM.

## Résultats

| Variante instrumentée | CPU VM au repos | MemAvailable médiane en Kio | Démarrage médian | p95 statut |
|---|---:|---:|---:|---:|
| [r3 de référence](profile-r3.json) | 1,70 % | 293320 | 25,08 s | 134,898 ms |
| [r4](profile-r4.json) | 1,26 % | 293688 | 24,44 s | 128,391 ms |
| [r6](profile-r6.json) | 1,33 % | 293108 | 24,08 s | 150,075 ms |

Le p95 r6 augmente de 11,25 % par rapport à r3. Sur une même VM r6, [cinq blocs par mode](observer-ab.json) donnent 96,474 ms avec observation et 95,696 ms sans observation au p95, sur 50 appels chacun. La charge hôte varie. Aucune accélération du statut n’est démontrée. Les événements WAN et service injectés sur les sujets natifs sont visibles sans changement des trois configurations contrôlées.

- [Rafales](storm-r6.json) avec 16 Mio réservés. Les cinq séries totalisent 5050 observations, dont 50 prioritaires. Le délai prioritaire atteint 62,747 ms au p95 et 79,983 ms au p99. RSS de 1204 à 1308 Kio. L’instantané contrôlé occupe 7253 octets. L’essai initial arrêté après 200 ms laissait une entrée en attente. Le banc mesure désormais cette attente et contrôle la comptabilité après une vidange bornée. Aucun objectif de gain de 20 % validé.
- [Sécurité](security-r6.json) avec 110 entrées négatives et contrôles ACL. La première candidate refusait aussi le champ de session légitime du navigateur. La seconde valide son format et laisse la décision d’autorisation à rpcd. Chrome a parcouru LuCI sur deux largeurs avec vérifications UCI et netifd, expiration, redémarrage et reconnexion. Les cinq captures restent locales.
- T14 passe sur douze démarrages à froid dont deux après confirmation, interruption avant application et pendant validation, corruption, disque absent et écriture interrompue. Le [rejeu adaptatif](recovery.json) échoue au critère de promotion avec quatre retards et une vérification manquée. Seule la restauration transactionnelle modifie effectivement le profil. Le diagnostic reste consultatif.
- [Chemins Ethernet](pathbench-r6.json) avec 3408 trames vérifiées. Le champ collector décrit le témoin ubus. En r6 le script retire aussi mana-events et contrôle sa disparition avant de poursuivre le trafic. Les tests DHCPv4, DHCPv6, RA, NDP et VLAN utilisent les liens virtuels. Le hook bridge manque sur ce noyau. Le compteur inet nul exclut son usage comme preuve de filtrage du pont. La garde testée utilise netdev.
- Bilan de qualification séparant les décisions expérimentales des suites techniques, 20 PASS, 1 FAIL adaptatif, 2 BLOCKED pour le hook bridge et le matériel, 4 SKIPPED pour qosify, offload, réécriture native et apprentissage. Les comparaisons de files r5 portent sur la base gelée. Le profil de file reste inchangé. Le collecteur reste désactivé par défaut.

## Reproduire sur Windows x64

Utiliser Python 3.12 sans -O, Git, Node avec Playwright accessible par NODE_PATH, Chrome et OpenSSL. Réutiliser le cache vérifié par sources.lock. Exécuter depuis la racine de cette branche. Sur une installation déjà qualifiée, conserver les preuves précédentes et utiliser un autre emplacement de sortie avant de changer les sources. La qualification régénère des rapports horodatés. Les comparer et les versionner avant de créer une nouvelle archive. Ne jamais indexer les répertoires de sortie.

```powershell
$py = 'python'
$env:MANA_RELEASE = 'r6'
$env:MANA_CANDIDATE = '2'
New-Item -ItemType Directory -Force build,reports | Out-Null
& ./tools/prepare.ps1 -Python $py
& $py tools/run_case.py build
if ($LASTEXITCODE) {throw 'build'}
if (!(Test-Path build/repro-six-b)) {
    Copy-Item -Recurse artifacts/r6-final/packages build/repro-six-b
}
& $py tools/run_case.py build
if ($LASTEXITCODE) {throw 'second build'}
& $py tools/run_case.py hardware state ui fetch recipe smoke persistence wire segments dhcp6 extra storm security recovery browser profile pathbench integrity observer_ab confinement
if ($LASTEXITCODE) {throw 'Examiner reports/run-*'}
& $py tools/qualify.py
if ($LASTEXITCODE) {throw 'qualification'}
& $py tools/r6_bundle.py --check
```

Après revue et commit des résultats sur un arbre propre, lancer `python tools/r6_bundle.py`. Le ZIP local contient six fichiers de laboratoire, le code suivi et un inventaire de la racine et des quatre APK. Les preuves brutes, les disques, le cache et le profil Chrome sont exclus. Le nom inclut le commit et la création refuse tout écrasement. Pour démarrer la VM de contrôle, utiliser la suite smoke avec les deux variables ci-dessus. Ne jamais fournir un disque physique.

## Suite

Rejouer les mesures avec charge hôte maîtrisée, davantage de séries longues et un routeur virtuel intermédiaire avant de modifier les files ou de tester l’accélération. Préserver la garde sur chaque chemin. Examiner séparément la disponibilité des modules bridge et de qosify. La cible FAST 5696b reste candidate. Relever modèle, SoC, flash, chargeur, partitions, radios et calibrations, documenter la récupération et vérifier les licences BSP avant tout portage. hardware_tested=false et flash_allowed=false.
