# Protocole R9 fixé avant comparaison

A représente R7 ucode (47ee84c), B R8 hybride (ccd0818) et C le candidat R9. Seul l’APK de l’observateur change. Chaque série comprend douze démarrages à froid dans un seul banc QEMU TCG en série, 384 Mio, un vCPU et un disque virtuel neuf par démarrage. Ordres ABC CBA CBA ABC puis CBA ABC ABC CBA. Chaque projection sur deux variantes donne ABBA BAAB ou son inverse. Une tentative interrompue reste archivée et explicitée.

Le banc reprend les cinq intervalles de deux secondes au repos après quatre secondes de stabilisation, 10 appels de chauffe puis 100 statuts mana.network, une rafale de chauffe puis cinq mesurées sous 16 Mio de pression, 1 010 événements par rafale dont dix urgents. Une seconde charge concurrente examine mana.network pendant des rafales et les lectures répétées de mana.events sur un historique rempli. Les valeurs de chauffe sont exclues par construction. Aucun retrait a posteriori d’un démarrage lent. Statistiques au rang supérieur, médianes usuelles, dispersion entre démarrages et occupation Windows.

## Décision pour chaque série

- C doit battre A aux p95 et p99 prioritaires agrégés et simultanément dans au moins trois triplets sur quatre. Les deux quantiles doivent rester au plus à 125 % de B. Exiger tous les messages et toutes les priorités, y compris sous contention.
- Le p95 de mana.network doit être au plus égal à A, y compris en contention. Le p95 des relectures de mana.events doit baisser face à B.
- CPU moyen invité au repos au plus 0,5 point au-dessus de A. CPU médian sous rafales au plus 2 points au-dessus de A. RSS et pic médians au plus 110 % de A. Débit médian au moins 95 % de A.
- Deux campagnes réussies, aucune divergence différentielle, aucune régression de sécurité, redémarrage, intégrité ou stabilité. Un échec critique ou une preuve incomplète interdit la promotion. Conserver tous les résultats et le défaut ucode. Les seuils de performances concernent uniquement ce laboratoire.
