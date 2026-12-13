# Protocole avant qualification R12

Les onze critères, l’échauffement, le nombre de mesures, le calcul et les ordres sont ceux de gates-r11.md. Aucun échantillon lent exclu. Évaluer aussi le p99 RPC chargé et le nombre d’appels au-delà de 250 et 500 ms par démarrage. Le p99 sous charge à deux fois le témoin ou davantage déclenche une réserve de stabilité qui interdit une promotion sans examen causal. Les onze seuils ne changent pas.

Huit diagnostics R11 séparés de la qualification comparent les deux classes de cœurs accessibles au planificateur Windows par défaut à un masque fixe de deux cœurs physiques de la classe supérieure, appliqué au seul processus QEMU démarré par le banc. Ordre naturel, fixe, fixe, naturel puis répétition en inversant les sondes. Même initramfs dans chaque condition de sonde. Les sondes de segment ne doivent jamais être présentes dans les campagnes finales.

Avant chaque VM comparative, contrôler pendant cinq secondes la charge globale (au plus 30 %), la présence d’une autre VM QEMU, l’espace et le temps de veille. Un contrôle échoué retarde le lancement et reste journalisé. Toute série commencée reste au dossier. Un écart de veille supérieur à une seconde sur un démarrage rend la série suspecte et bloque la promotion. Un échec technique incomplet ne compte pas comme un démarrage mesuré et doit être documenté avant reprise. Ne jamais rejouer un démarrage complet pour améliorer les résultats.

Le banc ne modifie aucun plan d’alimentation, protection ou processus tiers. Il ne garantit pas la disponibilité exclusive des cœurs ni la fréquence. Les durées hôte et invité ont des origines distinctes. Les horodatages de réception série sont des bornes supérieures, sans synchronisation supposée.
