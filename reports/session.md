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

## R3 · 13 décembre 2026

Le point de départ est 9924962, avec reprise des caches et du seul worktree. Les contrôles matériels, Node, le démarrage et les essais réseau r2 ont été rejoués avant la modification des paquets. Le rapport [r2](../docs/tests-r2.json) reste distinct. Aucun changement de distribution, de noyau ou de feed.

| Observation | Correction et preuve |
|---|---|
| Les valeurs confirmées disparaissaient avec la racine | Journal MANA3 en alternance, contrôle de schéma, empreintes et relecture. Deux redémarrages complets conservent le pont. Le routeur temporaire disparaît |
| Deux générations dupliquées avec condensat correct laissaient subsister une copie acceptable | Une incohérence sémantique vérifiée invalide le support. Les cas doublon et générations disjointes reviennent au profil isolé. Onze démarrages réussis, y compris sur les APK réseau définitifs |
| Vérification de santé trop tôt dans rc.local | Attente bornée de dnsmasq, du superviseur et du RPC. Contrôle du fichier livré via smoke |
| Distinguer une émission d’une réception dans la capture | Transactions IPv4 uniques par sens, contrôle des deux PCAP, des tags et des compteurs. Client IPv6 testé avec odhcpd puis réponses synthétiques |
| CAKE chargé sans preuve de performance | Deux invités TCG, douze essais TCP avec mesures ICMP et compteurs de file. Ajustement de la syntaxe des commandes BusyBox et de la longueur de capture QEMU. Résultats dans docs/cake.md |
| Attente sur le flux de contrôle Windows et fichier en cours d’utilisation | Ramdisk de test par disque unique, fermeture explicite du contexte et du navigateur, synchronisation des flux par message de fin |
| Une lecture LuCI peut échouer pendant le verrou du watchdog | Six relectures automatiques au maximum après perte du statut en attente, sans renvoyer les mutations. Sept tests Node. Reconstruction du seul APK LuCI, réassemblage, contrôle du backend et nouvelle recette navigateur |
| Vérification des arguments QEMU | L’ancienne sonde de faisabilité utilisait un fichier de 1 Mio dans build/ avec le noyau de la livraison précédente. Revue séparément. Le contrôle automatisé parcourt toutes les commandes du noyau sous artifacts/r3 et vérifie aussi la dernière instance de chaque catégorie |

Les preuves complètes restent locales. Les essais utilisent exclusivement les invités virtuels et le transport en boucle locale. Les versions et licences sont dans [le registre](../docs/provenance.md). Le [rapport r3](tests.json) référence les commandes, les limites et les empreintes des exécutions retenues. Les erreurs intermédiaires restent dans les journaux locaux.

## 2026-12-13 — r4 à r6

Référence r3 figée, second worktree et cache partagé. R4 ajoute le profilage, les diagnostics en RAM et les contrôles RPC. R5 mesure les files et les chemins du pont, puis écarte le seuil adaptatif après rejeu. R6 corrige le refus d’une requête LuCI légitime, rend la génération de données du banc robuste aux blocs répétés et mesure les entrées en attente pendant les rafales. Les échecs initiaux restent dans les journaux locaux. La [qualification](../docs/qualification-r6.md) et les [empreintes](../docs/r6.json) couvrent la seconde candidate. Aucun flash, aucune importation privée, aucune promotion des réglages expérimentaux.

## 2026-12-13 — R7

Départ sur 8c6eeb8 dans un worktree indépendant. Le premier démarrage r3 atypique est conservé dans la série ABBA. Après instrumentation, le regroupement UCI et les lectures intégrées réduisent les temps de statut. Aucun cache de réponse. Deux compilations identiques de la candidate durcie. Validation des contrôles du journal, du crash du collecteur et du navigateur.

Le premier rapport du pont cherchait les modules amont dans le répertoire des APK locaux. Le banc corrigé sépare les chemins et ajoute un échange pendant la panne du collecteur. Le routeur a d’abord partagé un préfixe IPv6 avec la gestion, puis les captures ont révélé un défaut de découverte des voisins. Le banc isole le préfixe et autorise les types NDP nécessaires. Les premières comparaisons de trames ont révélé des pertes de datagrammes et des regroupements TCP. La recette finale vérifie la provenance des trames et réconcilie les octets après regroupement. Le débit est plafonné à l’identique y compris avec flowtable.

[Résultats et anciennes tentatives](../docs/r7.json) et [instructions de reprise](../docs/qualification-r7.md). Les sources et les journaux locaux sont conservés sans nettoyage.

## R8 · 13 décembre 2026

Référence 47ee84c reproduite. Module Rust et paquet reconstruits deux fois. 20 464 entrées différentielles sans divergence. Deux séries ABBA BAAB de huit démarrages chacune, dont la seconde pour examiner la variabilité de la charge hôte. Aucun échantillon écarté. Les p95 RPC de 164,475 et 90,368 ms dépassent les témoins à 69,348 et 62,211 ms. Le critère de CPU au repos échoue sur la première série. Ucode est conservé. Expérience RPC native non engagée. Les 20 suites directes couvrent les 29 objectifs, dont T14, Chrome, sécurité et transit. Contrôles de corruption étendus au nouveau paquet. Aucun flash. Voir les [preuves](../docs/r8.json) et la [procédure](../docs/qualification-r8.md).

## R9 · 13 décembre 2026

R8 ccd0818 vérifiée dans un worktree distinct. Le profilage ubus a mis en évidence le coût des reconstructions de la réponse de statut de l’observateur. Mise en cache avec invalidation sur chaque observation et chaque vidange. Le même module Rust est conservé. R9 réussit les douze critères dans deux séries de douze démarrages, avec une forte variabilité de la charge hôte. Les 20 suites directes et les deux différentiels réussissent. Le compteur noyau exact de réveils et le volume des allocations internes restent indisponibles. L’observateur est facultatif. Aucun flash. [Rapport R9](../docs/qualification-r9.md) et [preuves](../docs/r9.json).

## 2026-12-13 · R10

**Promotion qualifiée refusée.** Rust gagne sept paires sur huit pour les événements prioritaires. Le RPC sous contention dépasse la marge dans les deux séries (+18,9 % et +15,0 %). La deuxième dépasse aussi le budget CPU de charge (+3,87 points pour +2 permis). Cette mesure inclut le générateur et l’invité entier. Le temps de démarrage varie entre 18,5 et 51,7 s et la charge hôte entre 11 et 42 %. Les deux p95 chargés les plus défavorables de Rust sont concentrés sur un démarrage par série. Les compteurs du processus observateur restent constants pendant les RPC au repos. La variabilité du banc ne suffit pas à invalider un échec.

**Correction évaluée puis écartée.** tools/nice10.py injecte uniquement dans la VM instrumentée une priorité nice +5 via procd pour Rust et vérifie le champ 19 de /proc/PID/stat. Huit nouveaux démarrages, même ordre que la première série. Le p95 chargé passe (139,475 contre 171,032 ms), mais au repos le p95 atteint 77,959 contre 66,236 ms et le p99 93,389 contre 73,402 ms. Voir nice10.json. Ce réglage ne fait pas partie de l’APK livré. Avant toute promotion, instrumenter séparément les temps d’attente dans la boucle et le traitement de mana.network pendant la contention et reproduire sur un hôte réservé à fréquence stable. Requalifier tout nouveau paquet avec le protocole intégral.

Voir docs/qualification-r10.md, docs/resume10.json et docs/rc1/. Aucun flash ni connexion domestique.

## R11 · 13 décembre 2026

**Candidate non qualifiée.** Les deux campagnes satisfont la marge de +10 % en contention p95 (−15,0 % puis +1,5 %) et les budgets CPU. Les huit paires sont gagnées sur les latences prioritaires. Le p99 RPC chargé de la seconde série monte à 499,145 ms contre 240,340 ms. Ce risque est signalé indépendamment du critère p95.

- Série 1, démarrage médian Rust +48,9 %. boot11.json montre deux démarrages Rust de 43,16 et 43,39 s. Ils atteignent procd init après 16,05 et 16,25 s, avant le lancement du sélecteur. Les deux autres atteignent procd en 10,74 et 10,10 s. Un démarrage ucode atteint 48,37 s. Le temps restant après procd comprend encore l’installation et l’initialisation système. La part imputable au sélecteur reste indéterminée.
- Série 2, p95 et p99 RPC au repos au-dessus des limites. Les 35 appels Rust au-dessus de 80 ms sont tous au septième démarrage de cette série. L’observateur ne consomme aucun tick mesurable pendant les appels au repos sur les 16 démarrages. La granularité des ticks ne permet pas de prouver un coût nul. Aucun échantillon retiré.

Prochaine expérience sur un hôte réservé, mesurer par thread le temps prêt du vCPU, la fréquence effective et les temps avant et après S11mana-install, sans changer l’ordre ni les seuils. Avant toute promotion, refaire deux campagnes complètes après correction démontrée. Les rapports de dispersion et données par démarrage sont dans series11-0.json et series11-1.json.

Voir docs/qualification-r11.md et docs/r11.json. Aucun flash ni connexion domestique.

## R12 · nuit du 13 au 14 décembre 2026

**Qualification QEMU x86/64 accordée sur le banc décrit.** Les deux campagnes satisfont chacune les onze critères. Le démarrage de Rust reste entre 25,51 et 26,61 s, le témoin entre 25,96 et 26,67 s. La charge Windows mesurée avant lancement est comprise entre 7,90 et 16,57 %. Aucun écart de veille mesuré au-delà de 14 ms. Les 16 disques virtuels sont distincts et les APK sont identiques à ceux de l’image standard. Aucune VM de qualification relancée ou écartée. Les traces de la série 1 et de la série 2 sont exportées dans series12-0.json et series12-1.json.

**Surveillance du p99 sous contention.** 480 appels par moteur. Le p99 Rust représente 90,3 % puis 92,4 % du témoin. Maximum Rust de 176,798 puis 184,898 ms contre 193,330 et 197,182 ms. Aucun appel au-delà de 250 ou 500 ms. Les p95, p99, écarts types, maxima et dépassements par démarrage sont dans tails12-0.json et tails12-1.json. Le phénomène de la R11 n’est pas reproduit dans ces conditions. Un hôte saturé ou un autre ordonnanceur pourraient donner des résultats différents.

La contre-épreuve exec de cross12.json donne 154,073 contre 158,786 ms au p95, à l’inverse du pilote. Le faible gain ponctuel ne justifie pas sa promotion. Les deux moteurs utilisent le même backend R11 inchangé. Le RSS de Rust est un peu supérieur et le CPU au repos augmente de 0,068 puis 0,317 point. Ces écarts restent dans les budgets. Le CPU sous charge inclut le générateur et tout l’invité. Le résultat ne mesure aucune optimisation radio.

Les deux différentiels sur le module et l’adaptateur couvrent chacun 20 464 entrées dont 131 rejets et 3 830 prioritaires. Le noyau natif, son ABI et le cache n’ont pas été modifiés. Les 11 étapes de panne et les six paires de réarmements simultanés sont passées. Le secours préserve la gestion aux points de contrôle testés. Un crash peut perdre les événements en mémoire. Les essais ponctuels ne prouvent pas la continuité absolue du service.

Voir docs/qualification-r12.md, docs/night12.md et docs/r12.json. Aucun flash ni connexion domestique.
