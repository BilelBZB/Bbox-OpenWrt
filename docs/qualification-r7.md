# Qualification R7 du laboratoire x86/64

La branche dev/bbox-wifi7-r7 part de [8c6eeb8](https://github.com/BilelBZB/Bbox-OpenWrt/commit/8c6eeb8). La [r3](../reports/tests.json) et la [r6](r6.json) conservent leurs rapports d’origine. La version utilisée est OpenWrt 25.12.6, noyau 6.12.112, invité TCG de 384 Mio et un vCPU. Les [sources verrouillées](../sources.lock), le [registre des licences](provenance.md) et l’[inventaire amont](rootfs-licenses.json) restent inchangés.

## Bilan mesuré

Les [23 suites](r7.json) passent sur la candidate durcie. Les 29 objectifs r3 se retrouvent dans ces exécutions, dont 20 reprennent les suites r6. Les trois contrôles complémentaires sont la recette CAKE historique, la vérification des sources et le routeur intermédiaire. Les deux échecs initiaux de collecte des preuves restent dans previous_failures. Les 14 démarrages T14 incluent la conservation sur deux redémarrages et deux couples de secteurs incohérents. La recette Chrome comprend cinq captures locales. Le [rapport de sécurité](security-r7.json) contient 245 refus attendus et 26 décisions ACL.

Les décisions expérimentales restent séparées. FAIL pour le délai adaptatif antérieur sur le [corpus réservé](recovery-r7.json). BLOCKED pour le matériel. SKIPPED pour qosify et l’accélération matérielle. L’accélération logicielle est bien mesurée sur le [routeur intermédiaire](transit-r7.md). Les réserves de signature hôte et de performance interdisent toute conclusion de qualification de production.

| Image | Appels de statut p95 | CPU moyen au repos | MemAvailable médiane | Démarrage médian |
|---|---:|---:|---:|---:|
| [r3](profile-r3.json) | 134,898 ms | 1,70 % | 293320 Kio | 25,08 s |
| [r6](profile-r6.json) | 150,075 ms | 1,33 % | 293108 Kio | 24,08 s |
| [r7](profile-r7.json) | 79,535 ms | 2,07 % | 294420 Kio | 25,02 s |

Cinq démarrages et 50 appels par image. Cette comparaison historique est distincte des [1600 appels alternés](rpc-r7.md). Le CPU au repos augmente de 0,74 point face à r6, avec 3,94 % sur le dernier démarrage. La série RPC avec et sans collecteur partageait le poste avec d’autres suites fonctionnelles. Elle ne sert pas à attribuer un gain.

La [rafale initiale](storm-r7.json) donne un p95 de 180,635 ms sur 50 incidents prioritaires. Le [rejeu ABBA](paired-storm.json) contient deux démarrages par version et 100 incidents prioritaires par version. Les 20200 événements sont comptabilisés. Avec 16 Mio de pression mémoire et un objectif de 1000 observations ordinaires par seconde, le p95 prioritaire atteint 202,459 ms sur r6 et 266,748 ms sur r7. Les p99 respectifs atteignent 254,562 et 293,215 ms. L’écart défavorable mérite une campagne longue sur un hôte stable. Les sources du collecteur sont identiques et l’essai ne permet pas de désigner une cause. Aucune activation automatique et aucune promotion d’un réglage expérimental.

## Reproduire

Sur Windows x64, utiliser Python 3.12 sans optimisation, Git avec GnuPG, curl.exe, OpenSSL, Node 22, Playwright et Chrome. Voir [la procédure navigateur](../tests/browser.md). L’hôte récupère les sources publiques épinglées et les signatures manquantes. Les invités reçoivent uniquement des fichiers du laboratoire. Leurs liens virtuels utilisent des paires de datagrammes sur boucle locale. Aucun TAP, accès Internet ou disque physique.

Depuis la racine du worktree, réutiliser le cache existant. Les mesures remplacent les rapports homonymes dans docs. Les journaux horodatés restent dans reports. Vérifier la propreté Git avant la reproduction et préserver les sorties de toute candidate antérieure. La copie build/repro-seven sert de témoin immuable. Si les sources changent, conserver ce témoin séparément dans une nouvelle campagne.

```powershell
$env:MANA_RELEASE='r7'
$env:MANA_CANDIDATE='1'
$env:PATH+=';C:\Program Files\Git\usr\bin'
New-Item -ItemType Directory -Force build,reports | Out-Null
& ./tools/prepare.ps1 -Python python
python tools/replay7.py
if ($LASTEXITCODE) {throw 'Inspecter les résultats run-*'}
python tools/qualify7.py
if ($LASTEXITCODE) {throw 'Qualification incomplète'}
python tools/table7.py
python tools/r6_bundle.py --check
```

Le nom historique r6_bundle.py désigne le paquetage commun aux deux versions. Après revue, audit et commit des résultats sur un arbre propre, lancer `python tools/r6_bundle.py`. Le script refuse tout écrasement du ZIP. Il vérifie le nouveau réassemblage, l’inventaire et les six binaires. Le ZIP local contient le noyau amont, l’initramfs de laboratoire, les quatre APK personnalisés, le code suivi et un inventaire de la racine et des APK locaux. Les modules de test, profils Chrome, journaux, captures brutes et disques persistants restent hors archive. Le rapport de qualification référence les journaux locaux par empreinte. Les horodatages et journaux varient entre exécutions.

Pour reprendre après une erreur, relancer uniquement les suites concernées avec `python tools/run_case.py NOM`, puis confinement et qualify7.py. Une nouvelle compilation exige le rejeu de toutes les suites. Les essais fonctionnels indépendants peuvent partager l’hôte. Les séries RPC comparatives, le profilage, les rafales et les transferts TCP de référence doivent rester séquentiels. Pour rejouer le contrôle supplémentaire des rafales, placer les quatre APK r6 vérifiés sous artifacts/r6-final/packages et exécuter `python tools/storm_pair.py` après la recette. Les quatre démarrages alternent r6, r7, r7, r6. Les [mesures RPC par paires](rpc-r7.md) ont leur propre procédure pour la candidate de performance.

## Limites

Le diagnostic adaptatif reste désactivé après son échec sur les incidents réservés. Le collecteur est optionnel. Le profil de file natif est maintenu. Les essais de classification qosify et d’accélération matérielle restent hors périmètre du verrou utilisé. Voir [le contrôle des sources et les réserves de signature](security-r7.md). Les mesures TCG ne prédisent aucune performance Wi-Fi.

La FAST 5696b est une cible candidate. Confirmer l’exemplaire, son SoC, sa flash, les partitions, le démarrage, les radios, les calibrations, les pilotes et la récupération avant tout portage. hardware_tested=false et flash_allowed=false.
