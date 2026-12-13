# R10 · Protocole avant mesure

Deux campagnes indépendantes ABBA BAAB et BAAB ABBA. A démarre avec la politique ucode. B utilise la politique Rust de la distribution. Les quatre APK, les octets du module et la configuration système sont identiques. Aucun marqueur d’activation. Les images du banc remplacent rc.local pour exécuter les mêmes mesures dans les deux cas. Un essai séparé doit vérifier le démarrage sans ce remplacement sur les octets exacts de l’archive. Chaque démarrage utilise un disque vierge, TCG x86/64, un vCPU et 384 Mio. Aucune autre VM du banc pendant la comparaison.

Par démarrage, quatre secondes de stabilisation, cinq intervalles CPU de deux secondes, dix appels de chauffe puis cent statuts réseau, une rafale de chauffe puis cinq mesurées sous 16 Mio de pression, dix relectures de chauffe puis cent mesurées. Enfin six rafales, dont une de chauffe, lancées en parallèle avec dix appels de chauffe et soixante appels réseau chronométrés. Une rafale contient mille messages ordinaires et dix prioritaires. Quantiles agrégés au rang supérieur et dispersion des p95 par démarrage. Aucun démarrage lent retiré. Le débit mesuré dépend du générateur et du vCPU partagé.

## Critères par campagne

- Les p95 et p99 prioritaires Rust doivent baisser de 20 % au moins face à ucode et être simultanément meilleurs dans trois paires sur quatre au minimum. Aucun événement prioritaire manquant, même en charge mixte. Comptabilité intégrale, files bornées et vides en fin de rafale.
- P95 et p99 du statut réseau au repos et p95 sous contention au plus 110 % du témoin. Marge de 10 % pour la variabilité de l’hôte et le faible effectif des queues de distribution. Publier aussi le p99 sous contention. Aucun nouveau processus résident.
- CPU moyen invité au repos au plus +0,5 point et CPU médian sous rafales au plus +2 points. RSS et pic médians au plus +10 %, durée médiane de démarrage au plus +10 %, débit médian au moins 95 % du témoin.
- Exiger les deux campagnes, le chargement effectif du moteur prévu, la recette fonctionnelle, la cohérence des deux différentiels, la résistance aux entrées invalides, la récupération après crash et le secours réversible. Toute défaillance critique interdit une publication qualifiée. Les seuils concernent exclusivement le laboratoire.
