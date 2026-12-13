# Qualification R9 hybride · OpenWrt 25.12.6 sous QEMU

**Décision — admissible à la revue de promotion en laboratoire.** Tous les critères chiffrés fixés avant les essais passent deux fois. Les suites de sûreté ont réussi. L’observateur optimisé reste une option explicitement activée. La recette ordinaire conserve ucode et le marqueur d’activation reste absent de l’archive. Aucune promotion matérielle.

[Rapport JSON et empreintes](r9.json) · [Critères](gates-r9.md) · [Implémentation](https://github.com/BilelBZB/Bbox-OpenWrt/commit/30dede4cf395529834a85437cf2ec8d0e69ed4b8) · [Campagnes](https://github.com/BilelBZB/Bbox-OpenWrt/commit/be832cd0da360c62ebb781dcd5c60c252b826883)

Le principal bénéfice démontré concerne la relecture d’un état inchangé. Le p95 de mana.events.status baisse d’environ 33 % face à R8 dans chaque série. La latence prioritaire reste très inférieure au témoin R7 sous forte charge, avec une légère hausse du p95 par rapport à R8. Les résultats concernent les invités et les débits obtenus ici. La forte variabilité du temps de démarrage et du p95 RPC justifie un nouveau contrôle sur un hôte à charge maîtrisée avant tout changement du défaut.

## R9.0 · Localiser les coûts

Point de départ [R8 ccd0818](https://github.com/BilelBZB/Bbox-OpenWrt/tree/ccd08181059582c4ecd8b669e002a9dc260e1b9a). Le module Rust reconstruit deux fois est celui de R8. Les quatre APK témoins R7 sont comparés aux empreintes de 47ee84c. L’APK R8 est reconstruit à l’identique. Le rejet R8 reste consigné dans [sa qualification](qualification-r8.md).

[Traces R7](probe9-ucode.json) · [Traces R8](probe9-rust.json) · [Traces R9](probe9-cached.json). Un invité par moteur. Chaque invité lance successivement quatre processus neufs, sans traces, avec traces deux fois, puis sans traces. La sonde compile le même code de service, lancé directement pour isoler le coût des marques. Le procd normal est utilisé dans les campagnes de qualification. Chaque bloc injecte 48 événements par groupes de quatre et 55 relectures finales, dont cinq de chauffe. Les codes uniques permettent de relier les deux processus sans modifier le schéma.

Dans les blocs instrumentés, chaque ligne events_us contient six horaires monotones invités en µs dans cet ordre. Émission, entrée du callback de livraison, retour après traitement et mise en file, fin du drainage (immédiate pour une priorité), début puis fin du premier rendu suivant. Le champ ends indique la réception côté client pour chaque groupe. marks conserve les points bruts 0 et 1 pour le callback, 2 et 3 pour le timer, 4 et 5 pour le rendu. Le rendu commence après une attente volontaire du client. Ce délai ne représente pas un coût de traitement. La première marque intervient après le décodage ubus. Le délai de livraison inclut l’ordonnancement, le transport et la conversion initiale. Il ne permet pas de mesurer séparément l’intérieur du démon ubus.

| Médianes en µs | R7 | R8 | R9 |
|---|---:|---:|---:|
| Émission à entrée du callback | 2 334 | 1 238 | 2 905,5 |
| Traitement du callback instrumenté | 857 | 197 | 309,5 |
| Attente ordinaire avant fin de vidange | 49 425 | 50 250,5 | 49 168 |
| Rendu interne sur relecture | 327 | 1 226,5 | 189 |
| Appel complet sans instrumentation | 4 673,5 | 6 022 | 10 949,5 |
| Appel complet avec instrumentation | 5 149,5 | 6 957 | 11 021 |
| Écart observé avec traces | +476 | +935 | +71,5 |

Les marques, le stockage temporaire et la méthode de lecture des traces ont un coût. Les écarts incluent la variabilité de la machine. Les trois VM de profilage ont été lancées à des moments différents. La réduction du rendu interne coexiste ici avec un aller-retour R9 plus long. Les campagnes alternées sans sondes internes servent au verdict.

Les valeurs sched_ns_ns_slices sont les différences de /proc/PID/schedstat par bloc, dans l’ordre CPU consommé en ns, temps prêt en attente en ns et tranches d’exécution. Le premier bloc sans traces donne respectivement 182,7/141,3 ms pour R7, 228,0/190,9 ms pour R8 et 311,2/296,5 ms pour R9. Les changements de contexte volontaires/involontaires correspondants sont 97/102, 115/123 et 103/109. Le noyau ne fournit pas le compteur direct de réveils à cette sonde. Les commutations ne le remplacent pas. Les traces permettent de compter les callbacks et vidanges effectifs.

## R9.1 · Réduire les reconstructions de valeurs

Le [générateur d’adaptateur](../tools/hybrid.py) conserve le noyau Rust no_std et réutilise la dernière réponse de mana.events.status dans la boucle ucode. Une observation invalide systématiquement la réponse avant validation, y compris si elle est refusée. Le timer l’invalide avant de vider la file. Le prochain appel reconstruit un objet à jour. La réponse reste privée au fournisseur RPC en lecture seule. La sérialisation ubus demeure nécessaire à chaque appel. Aucun nouveau processus, polling, droit ou changement du chemin mana.network. Les files de 16 et 32 entrées et la fenêtre de 50 ms sont inchangées.

Le module de 10 352 octets garde le [même ELF](elf8.json), sans DT_NEEDED ajouté. Les dépendances déclarées restent ucode, ucode-mod-ubus et ucode-mod-uloop. Les tailles des APK sont de 4 508, 7 076 et 7 115 octets pour R7, R8 et R9 respectivement. Les APK locaux ne sont pas signés. La résolution des symboles repose sur l’ABI libucode de l’invité. Réexaminer ce point pour tout changement de libc ou de cible. Aucun code privé ManaGate utilisé.

### Coût du passage natif et activité du service

Le [microbanc ABI](abi9.json) charge uniquement dans un initramfs de diagnostic une copie instrumentée du module. Douze répétitions de 2 000 appels par fonction après une chauffe, ordre alterné. Temps médians par appel en µs, boucle ucode comprise.

| Étape cumulative | µs |
|---|---:|
| Appel natif minimal et retour entier | 9,012 |
| Même appel avec garde atomique instrumentée | 9,147 |
| Avec conversion et validation des arguments | 11,731 |
| Avec traitement d’une répétition ordinaire | 13,001 |

Ces mesures incluent le coût du compteur de garde dans les fonctions instrumentées. La différence de 0,135 µs n’isole pas le coût d’une primitive atomique. Le test ne mesure pas un verrou en contention entre threads. Sur un historique plein, 100 reconstructions complètes appellent les constructeurs de 5 000 objets, 200 tableaux et 14 500 chaînes avec 100 passages sous garde. La simulation de 100 lectures sans modification sur ce même état appelle les constructeurs de 50 objets, deux tableaux et 145 chaînes avec un passage sous garde. Ces appels ne correspondent pas nécessairement à des allocations physiques. Les octets de tas et les allocations internes du sérialiseur restent inconnus. Le module de mesure ne figure dans aucun APK.

La [sonde de réveils](wake9.json) retrouve chaque processus en sommeil aux quatre bornes. Aucun temps CPU ni changement de contexte supplémentaire sur cinq secondes sans activité. Pour chacune des trois variantes, dix événements ordinaires espacés d’une seconde donnent 20 commutations volontaires, puis dix lectures donnent 10 commutations volontaires. Les blocs tracés précédents comptent chacun 48 entrées dans le callback et 12 vidanges. Les résultats sont compatibles avec un réveil de livraison puis un réveil du timer pour un événement isolé. Le noyau invité n’expose ni tracefs ni le compteur de réveils demandé. Aucun décompte exact des réveils noyau n’est revendiqué.

## R9.2 · Qualification comparative

[Protocole avant mesure](gates-r9.md) · [Série 1](series9-0.json) · [Série 2](series9-1.json). Les ordres ABC CBA CBA ABC et CBA ABC ABC CBA donnent quatre démarrages indépendants par variante et par série. Chaque démarrage utilise un disque vierge et un seul invité QEMU TCG x86/64, un vCPU, 384 Mio et aucune interface externe. Les APK hors observateur, le noyau et la racine restent identiques. Les trois observateurs sont activés explicitement pour les mesures. Les horodatages UTC, empreintes, charges et échantillons par démarrage sont publiés. Aucun démarrage retiré.

Les temps qui suivent sont en ms. Les colonnes de dispersion donnent l’écart type de population des quatre p95 de démarrage. Il ne s’agit pas d’un intervalle de confiance. Les quantiles agrégés utilisent le rang supérieur. Les rafales d’un même démarrage ne sont pas indépendantes.

| Série | Moteur | Prioritaire p50 / p95 / p99 | σ p95 | RPC réseau p50 / p95 / p99 | σ p95 |
|---|---|---:|---:|---:|---:|
| 1 | R7 | 470,717 / 664,395 / 715,821 | 28,226 | 162,185 / 191,554 / 209,176 | 12,240 |
| 1 | R8 | 2,334 / 4,167 / 5,680 | 0,493 | 162,532 / 189,839 / 207,474 | 12,751 |
| 1 | R9 | 2,381 / 4,294 / 5,396 | 0,134 | 161,782 / 179,172 / 188,723 | 3,724 |
| 2 | R7 | 93,959 / 579,254 / 677,874 | 223,501 | 76,493 / 172,626 / 180,489 | 39,251 |
| 2 | R8 | 1,284 / 3,137 / 3,971 | 0,851 | 88,601 / 169,345 / 182,152 | 36,701 |
| 2 | R9 | 1,270 / 3,258 / 4,351 | 0,704 | 76,729 / 110,664 / 119,485 | 12,299 |

| Série | Moteur | p95 relecture observateur | p95 RPC concurrent | p95 prioritaire en charge mixte | Événements/s |
|---|---|---:|---:|---:|---:|
| 1 | R7 | 17,104 | 682,178 | 492,210 | 516,00 |
| 1 | R8 | 18,373 | 557,767 | 12,189 | 521,64 |
| 1 | R9 | 12,321 | 536,805 | 11,278 | 519,32 |
| 2 | R7 | 12,186 | 501,768 | 226,502 | 958,06 |
| 2 | R8 | 16,102 | 496,588 | 8,218 | 980,82 |
| 2 | R9 | 10,649 | 454,704 | 9,337 | 983,24 |

| Série | Moteur | CPU repos moyen | CPU rafales médian / maximum des moyennes par VM | RSS finale / pic médians Kio | Boot médian s |
|---|---|---:|---:|---:|---:|
| 1 | R7 | 3,10 % | 97,13 / 97,39 % | 1 284 / 1 284 | 51,83 |
| 1 | R8 | 3,27 % | 88,90 / 89,69 % | 1 254 / 1 254 | 49,42 |
| 1 | R9 | 3,24 % | 89,07 / 89,39 % | 1 332 / 1 332 | 50,83 |
| 2 | R7 | 2,19 % | 90,42 / 96,92 % | 1 320 / 1 320 | 27,60 |
| 2 | R8 | 2,14 % | 79,44 / 89,12 % | 1 270 / 1 270 | 27,31 |
| 2 | R9 | 2,14 % | 78,96 / 81,71 % | 1 312 / 1 314 | 28,66 |

Le boot s’arrête à l’entrée dans rc.local. Le CPU sous charge est intégré sur la phase de rafales et inclut sa chauffe. Le maximum publié ne capture pas les pics instantanés. La mémoire est celle du processus observateur. Les ticks et les relevés VmRSS et VmHWM restent dans les séries. La charge CPU Windows globale varie de 13 à 22 % environ. Aucune affinité ou fréquence hôte garantie.

Par variante et par série, 400 appels de statut réseau après chauffe, 400 relectures de l’observateur après chauffe, 240 appels réseau lancés durant la seconde charge et deux fois 20 200 événements mesurés dont deux fois 200 prioritaires. Chaque phase exclut sa première rafale. Les rafales mixtes et le client RPC démarrent en parallèle. Les derniers appels peuvent se terminer après la fin de l’autre flux. Le débit est le débit d’émission obtenu pour une consigne de 1 000 observations ordinaires/s avec dix priorités par rafale. Le générateur et le récepteur partagent le vCPU. La première campagne n’atteint pas cette consigne. Les délais prioritaires incluent l’attente de livraison. Les 200 ms d’attente après émission ne font pas partie de cette latence.

Les douze critères passent dans les deux séries. R9 bat R7 aux p95 et p99 prioritaires dans les huit triplets. Le p95 événementiel R9 augmente légèrement par rapport à R8 dans les deux séries. La hausse reste sous la limite fixée à 25 %. Le cache ajoute de la mémoire face à R8. Les seuils de RSS et de pic s’appliquent au témoin R7. L’amélioration des relectures de mana.events est cohérente avec le travail évité. Le RPC mana.network, mesuré séparément, ne consulte pas ce cache. Son avantage observé ne peut pas être imputé à cette modification. La seconde série, en particulier, montre une forte variabilité du témoin. La charge hôte et les files du vCPU ne sont pas contrôlées assez finement pour conclure à une accélération générale.

### Recette logicielle

Les 20 suites directes couvrent les 29 objectifs historiques. Aucune erreur de suite lors de cette campagne. Les essais suivants précisent la couverture et les limites.

- Le [différentiel natif](diff9.json) compare 20 464 entrées sur 556 états. Le [différentiel de l’adaptateur](adapter9.json) injecte les fonctions exactes de la variante dans le banc, remplace le minuteur par un témoin et ajoute des vérifications avant vidange et sur relecture. Même corpus, 965 états, 20 333 entrées acceptées et 131 rejetées. Les 10 108 remplacements en historique borné sont conformes au témoin. Aucune divergence. Le service réel vérifie aussi la fraîcheur après rejet.
- T14 passe 14 démarrages, dont deux après confirmation, abandon du changement en attente, corruption, interruption, stockage absent, répétition et états incohérents. Les deux tests de corruption d’APK bloquent l’installation. Le démarrage par défaut reste inactif. Les permissions, WPS et adoption sont vérifiés dans les [tests de sécurité](security9.json) avec 245 cas négatifs et 26 décisions d’ACL. Le parcours Chrome vérifie les états UCI et netifd, le rollback et la reconnexion.
- Les captures DHCPv4 confirment 27 trames admises et 27 bloquées. DHCPv6, RA et NDP passent les contrôles sur le chemin sans balise et les VLAN 20 et 30, avec 60 sondes vérifiées. Le [banc de transfert](pathbench9.json) vérifie 3 432 trames, dont 312 DHCP synthétiques, avec arrêt brutal, relance et retrait de l’observateur. Son historique volatil disparaît au redémarrage.
- La [bascule dans un même invité](observer-ab-r9.json) donne un p95 RPC de 105,918 ms actif et de 106,124 ms arrêté. Le test vérifie les événements natifs et les empreintes des configurations.
- Le [transit à trois invités](transit9.json) couvre six chauffes et 24 transferts mesurés. À 4 Mbit/s, les médianes de p95 montant/descendant en ms valent 188,756/183,166 pour PFIFO, 12,965/12,505 pour FQ-CoDel et 10,382/8,768 pour CAKE. Le débit médian CAKE atteint 3,474/3,525 Mbit/s. Aucune perte de datagramme de liaison observée aux points de capture. Le contournement de compteurs en mode flow reste observé et ce mode reste désactivé. Les [douze passes CAKE](cake9.json) à deux VM complètent ces mesures. Aucun changement de file par défaut.
- Le RPC Rust n’est pas entrepris. Les essais qosify et d’accélération matérielle restent SKIPPED. Validation physique BLOCKED. Les décisions antérieures, y compris les refus de promotion R8, sont conservées.

## R9.3 · Reproduction et conservation

Depuis la racine, Python 3.12 sans -O. Pour contrôler le rapport publié et recalculer les critères sans QEMU, utiliser `python tools/qualify9.py --read`. Ce mode vérifie les empreintes des fichiers publics. Les journaux, captures brutes, disques, profils et archives binaires ne sont pas publiés. Le contrôle intégral des preuves requiert les journaux locaux de la campagne.

Pour une nouvelle campagne, utiliser un worktree distinct sur cette branche avec Git pour Windows, PowerShell, GnuPG, curl, tar, Node et [Chrome avec Playwright](../tests/browser.md). Réutiliser le cache vérifié ou appliquer la [préparation R7](qualification-r7.md). Fournir les quatre APK R7 de 47ee84c dans artifacts/r7/packages. Si nécessaire, les reconstruire dans le laboratoire R7 séparé selon sa procédure. Le script contrôle leurs empreintes avant comparaison. Préserver toute campagne antérieure. Le script de reprise ci-dessous orchestre les commandes exécutées séparément pendant cette qualification.

```powershell
& ./tools/replay9.ps1 -Python python
```

Le script R8 de compilation vérifie la distribution Rust 1.91.1, configure rust-lld et effectue deux compilations Cargo release hors ligne avec le verrou existant. Les empreintes des archives Rust et les licences figurent dans [rust-dist.json](rust-dist.json). L’outillage est local au répertoire build. Le laboratoire de cette session a réutilisé les outils déjà extraits de R8, après contrôle des octets, et un cache partagé. Les sources et licences OpenWrt sont décrites dans [sources.lock](../sources.lock), [l’inventaire](rootfs-licenses.json) et les [contrôles de signature](trust-r7.json). Les réserves de [provenance R7](security-r7.md) restent applicables. Paquets locaux sous GPL-2.0-only.

Pour reprendre sur un banc existant, lire les journaux avant de relancer uniquement l’étape manquante. Les séries détaillées de docs sont régénérées par les commandes correspondantes. Garder une copie versionnée de toute série précédente. Ne jamais agréger des mesures de binaires distincts. Aucune autre VM du banc pendant les mesures comparatives.

```powershell
$env:MANA_RELEASE='r7'
$env:MANA_CANDIDATE='1'
$env:MANA_R8_OBSERVE='0'
& ./tools/build8.ps1 -Python python
python tools/elf8.py
python tools/probe9.py
python tools/hybrid.py --cached
python tools/probe9.py cached
python tools/diff8.py --cached
python tools/diff8.py --adapter
python tools/paired9.py
python tools/hybrid.py --cached
python tools/safety8.py --cached
python tools/abi9.py
python tools/wake9.py
python tools/qualify9.py
python tools/qualify9.py --read
$env:MANA_CANDIDATE='cached'
python tools/package8.py --check
# Sur arbre propre après revue et commit
python tools/package8.py
```

Vérifier le code retour à chaque commande. Pour une suite fonctionnelle isolée utiliser MANA_CANDIDATE=cached et MANA_R8_OBSERVE à 0 ou 1 selon [safety8.py](../tools/safety8.py), puis `python tools/run_case.py NOM`. Refaire confinement avec l’option à zéro avant qualification. Le ZIP local contient les sources suivies, les quatre APK, le noyau, l’initramfs inactif et l’inventaire. Les horodatages et journaux varient entre exécutions. Le noyau et les paquets de laboratoire ne constituent pas une image d’installation.

La FAST 5696b demeure une cible candidate. Identification physique, SoC, partitions, pilotes, radios, calibrations, démarrage et récupération restent à établir. Aucun changement de réseau en service. Les essais ne prédisent aucune performance Wi-Fi. hardware_tested=false et flash_allowed=false.
