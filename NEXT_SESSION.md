# Reprendre le chantier sans repartir de zéro

Lire [STATUS](STATUS.md), [l’architecture](docs/architecture.md), [le journal de correction](reports/session.md) et [les limites par essai](reports/tests.json). Réutiliser le worktree dev/bbox-wifi7-custom et cache/. Contrôler les processus concurrents, git worktree list, git status, git remote -v et l’espace libre avant de construire. Aucun nettoyage automatique.

## Poste déjà préparé

Ouvrir PowerShell à la racine du dépôt. Le projet utilise Python 3.12 standard et Node 22. Si python pointe vers le Microsoft Store, utiliser le chemin indiqué dans hardware/evidence.md. Pour redémarrer exactement la livraison déjà produite localement, sans téléchargement ni compilation, utiliser ces commandes.

```powershell
$py="$HOME\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
& $py tools/manifest.py
if ($LASTEXITCODE) {throw "Empreinte différente, interrompre la recette"}
& $py tools/smoke.py
```

Le dernier script démarre le noyau et le ramdisk sans NIC, attend LAB_READY puis ferme cette seule VM. Les fichiers sont dans artifacts/lab/ et artifacts/packages/. Ne pas les utiliser sur une Bbox. Les captures PCAP, originaux, clés et sauvegardes ne sont jamais destinés au dépôt.

## Depuis les sources publiques

Sur Windows x64, vérifier sources.lock et tools/prepare.ps1. Ce dernier récupère les entrées absentes et extrait QEMU localement. Un index de paquets amont peut évoluer. En cas de somme différente, conserver les sources précédentes, obtenir la révision vérifiée ou ouvrir une mise à jour distincte du verrou. Ne pas remplacer les contrôles d'intégrité par une acceptation automatique.

```powershell
$py="python"
.\tools\prepare.ps1 -Python $py
& $py -m unittest discover -s hardware -v
node --test tests/ui.test.js
foreach ($step in 'build','recipe','smoke','wire','segments','extra','confinement') {
    & $py "tools/$step.py"
    if ($LASTEXITCODE) {throw "Échec de $step"}
}
```

Exécuter sans optimisation Python pour conserver les assertions. Les scripts sont conçus pour une exécution séquentielle. build produit les APK, recipe assemble l'image de référence et teste une variante instrumentée. smoke teste l'image exacte. wire et segments utilisent des clients Ethernet synthétiques sur sockets locales. extra contrôle les ACL et CAKE. confinement analyse les arguments QEMU et l'écoute HTTP. Les scripts de test peuvent régénérer les sorties de la même version. Conserver les preuves originales et changer le numéro de révision avant de modifier les paquets. Les empreintes de build peuvent varier. manifest.py refuse d’attribuer l'ancienne recette à un build différent.

## Prochaines étapes techniques

1. T14 doit conserver uniquement les fichiers UCI validés et l’état transactionnel sur un support virtuel dédié. Tester l’expiration sur changement de boot_id et le retour à un profil confirmé après deux démarrages. La livraison actuelle démarre de façon éphémère.
2. Ajouter un client DHCPv6 actif et des cas de garde DHCP tagués, une charge mesurée sur la file CAKE, puis le parcours LuCI complet avec session éphémère. Intégrer les profils optionnels uniquement avec les dépendances requises.
3. À réception, suivre [la procédure matérielle](hardware/reception-materiel.md). Aucun paramètre de carte ne doit être déduit du x86. Exiger une preuve de l’identité et une récupération avant toute nouvelle phase d’écriture.

Avant publication, contrôler les chemins et le diff, commiter localement et lancer `python tools/audit.py`. Vérifier à nouveau les workflows et la destination. Ne pousser que la branche de développement, sans forcer. Le rapport est un instantané de recette et doit être renouvelé après les essais d’une nouvelle version.
