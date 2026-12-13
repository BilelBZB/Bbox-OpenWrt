# R8 — Protocole avant mesure

Référence 47ee84c. Le service reste désactivé sans /etc/mana-observe. A désigne les APK r7 contrôlés. B remplace exclusivement mana-events par la variante native sans modifier le nom du service, le schéma, les droits ou la boucle ubus. Aucun nouveau processus résident. La cible se limite au laboratoire x86/64.

## Conditions fixées avant comparaison

Huit démarrages à froid en ordre ABBA BAAB avec disque neuf, un vCPU TCG et 384 Mio. Aucune autre VM pendant la mesure. Quatre paires adjacentes, sens alterné. Après stabilisation, cinq intervalles CPU au repos de deux secondes. Dix appels de chauffe puis cent appels chronométrés de statut par démarrage. Sous 16 Mio de pression, une rafale de chauffe puis cinq rafales de 1000 observations ordinaires et dix prioritaires chacune. Les compteurs couvrent 20200 messages mesurés par variante dont 200 prioritaires. Le banc relève l’occupation de l’hôte, les ticks du service, VmRSS et VmHWM, l’instant d’entrée dans rc.local, la durée d’émission et l’attente de vidange.

Exiger une baisse des p95 et p99 prioritaires sur l’ensemble et simultanément dans au moins trois paires sur quatre. Le p95 RPC doit être au plus égal à celui du témoin. Tolérance de 0,5 point de CPU moyen au repos et 10 % sur les médianes de RSS et de pic. Exiger zéro perte prioritaire, aucune divergence du corpus, aucune régression critique des contrôles de sûreté. Ces marges sont des critères de laboratoire, sans portée matérielle. Une mesure insuffisante ne vaut jamais promotion. Publication de la taille des deux paquets et du module. Le candidat RPC exige en plus un coût persistant démontré dans le chemin r7 et un bénéfice qui justifie son empreinte.

Le rejeu historique montre que le p95 varie entre démarrages, y compris avec les mêmes sources de collecte. Le client et le récepteur partagent un seul vCPU. Le temps de mise en file, les réveils et le travail de la boucle d’événements font partie de la latence. La comparaison intercale les démarrages et distingue l’inactivité de la charge. Elle ne démontre pas à elle seule une causalité entre les valeurs historiques r6 et r7.

Les contrôles synthétiques restent hors réseau domestique. hardware_tested=false et flash_allowed=false.
