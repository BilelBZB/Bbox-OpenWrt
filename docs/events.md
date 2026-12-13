# Observateur embarqué et reprise

Le paquet mana-events contient le code ucode compilé et une unité procd. Le service reste désactivé dans l’image standard. La variante instrumentée ajoute le marqueur /etc/mana-observe avant démarrage. Aucun serveur externe, aucune écoute IP, aucune ACL HTTP supplémentaire. Les tâches Python et Node restent sur le poste de mesure.

## Événements

Les sources consultées sont [netifd](https://github.com/openwrt/netifd/blob/cbb83a18/ubus.c), [procd](https://github.com/openwrt/procd/blob/58eb263d/service/instance.c), [ubus](https://github.com/jow-/ucode/blob/85922056/lib/ubus.c) et [uloop](https://github.com/jow-/ucode/blob/85922056/lib/uloop.c). Le service observe les transitions ifup et ifdown du WAN et les événements de démarrage, d’arrêt et de défaillance de dnsmasq, odhcpd et netifd. Le canal local mana.observation reçoit des symptômes structurés. Les erreurs DNS, le DHCP et les pertes Wi-Fi y sont injectés pour les tests. La r6 ne déduit pas le contenu d’une réponse DNS du seul état du processus.

Les événements sont horodatés sur horloge monotone. Le service n’enregistre ni les messages libres ni les adresses. Le contrat impose trois champs, une famille et une raison dans des listes fermées et un code entier entre -32768 et 65535. Le code est conservé. Un succès avec un code non nul est rejeté. Les événements natifs sans code portent zéro et une raison explicite. Les messages ne constituent jamais une autorisation d’action.

Les conflits DHCP, les pertes WAN et les échecs de service sont enregistrés immédiatement. Les autres observations compatibles partagent une entrée pendant une fenêtre nominale de 50 ms, ouverte à la demande. Les clés sont limitées par les couples famille/raison autorisés. Les deux anneaux conservent 16 faits prioritaires et 32 ordinaires. Les compteurs et les numéros de séquence montrent les regroupements et écrasements. L’historique est borné, les anciennes données sortent de l’anneau. Les familles de service sont agrégées. Aucun événement n’est écrit en flash.

Un appel local `ubus call mana.events status` donne les faits courants. La commande `mana-snapshot` produit sur stdout un document de schéma 1, avec SHA-256 du JSON compact de facts et une limite de 16 Kio pour ce champ. Cette empreinte contrôle les altérations accidentelles. Aucune restauration réseau ne dépend de cet export. Le journal MANA3 reste le seul stockage des profils approuvés.

## Diagnostic et réversibilité

Les causes inconnues, les refus, SERVFAIL, NXDOMAIN et les délais dépassés restent distincts. Aucune substitution DNS. Une observation transitoire ouvre un incident. Après trois secondes, une nouvelle observation peut produire une recommandation de vérification. Trois recommandations au plus, intervalles croissants, puis circuit ouvert jusqu’au retour à un état sain. Les délais ne créent pas un travail périodique. Une panne isolée ne lance aucune commande. procd limite les relances du seul observateur.

Le [rejeu](recovery.json) exerce les fonctions de décision extraites de la source embarquée sous ucode. L’expérience adaptative distincte modifie le seuil entre 3 et 5 secondes. Sur les 12 cas réservés, elle retarde quatre décisions et manque une vérification d’incident de quatre secondes. **Critère adaptatif non atteint.** L’algorithme reste dans le banc uniquement. Il n’existe donc aucune politique adaptative à désactiver dans le chemin paquet. La récupération effective des modifications UCI repose sur le [rollback transactionnel](persistence.md). Aucun redémarrage automatique de service réseau n’est ajouté.

## Lecture des mesures

Cinq démarrages indépendants par variante, un appel de chauffe puis dix RPC par démarrage, cinq intervalles CPU de deux secondes. L’instant READY_TIME correspond à l’entrée dans rc.local. Le CPU mesure les jiffies hors idle, au niveau de toute la VM. MemAvailable comprend le cache récupérable et ne remplace pas le RSS du service. Les vCPU TCG ne sont pas épinglés, d’autres essais ont pu partager la machine. Les percentiles utilisent le rang supérieur et la variance de population.

La référence r3 donne 25,08 s de médiane au démarrage, 134,898 ms au p95 RPC et 1,70 % de CPU moyen. La r4 avec observateur donne 24,44 s, 128,391 ms et 1,26 %. La dispersion empêche d’attribuer un gain à cette différence. R3 ne possède aucune file d’événements comparable. Il est donc impossible de revendiquer une baisse de 20 % du p95 des événements par rapport à cette référence.

La charge synthétique vise 1 000 observations DHCP par seconde et ajoute dix conflits prioritaires. Le banc mesure la durée effective par rafale, l’intervalle entre l’émission et l’admission par le collecteur pour chaque conflit, les pertes et les compteurs. Il ignore une passe de chauffe. Les mesures de RSS initial et final constituent un contrôle court, sans preuve d’endurance. La version r6 ajoute une réservation temporaire de 16 Mio et vérifie aussi le contenu de l’instantané. Les chiffres r4 et r6 sont donc à interpréter séparément.
