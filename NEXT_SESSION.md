# Reprendre le chantier

Réutiliser le worktree et cache/ existants. Vérifier git worktree list, git status, la place libre et les processus concurrents avant tout build. Ne jamais nettoyer les données locales sans autorisation ciblée.

Depuis la racine avec Python 3.12 et Node 22, lancer `python -m unittest discover -s hardware -v` et `node --test tests/ui.test.js`. Sur le banc Windows déjà préparé, utiliser le chemin Python de hardware/evidence.md. Exécuter successivement tools/build.py puis tools/recipe.py puis tools/wire.py avec cet interpréteur. La compilation ucode et la fabrication APK se font dans l'invité. Le banc Ethernet emploie exclusivement des sockets 127.0.0.1. Les changements de configuration sont volatils.

Ne pas publier les captures, journaux série, racines Linux, identifiants, fichiers privés ou archives fournisseur. Relire le diff et exécuter `python tools/audit.py` avant chaque publication. Aucun workflow automatisé requis.
