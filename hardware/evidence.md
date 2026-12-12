# Portage de la seconde Bbox, état du 13 décembre 2026

**WAITING_HARDWARE et WAITING_SOURCE.** Aucun appareil interrogé, aucune photo de l'annonce dans le ZIP, aucun dump. Les champs documentaires de inventory.json décrivent la gamme. Les champs de l'exemplaire restent inconnus. La date de chaque entrée correspond à la revue. Les impacts renvoient à support-matrix.md.

- [R1 Bouygues, tarifs et conditions](https://www.bouyguestelecom.fr/tarifs-conditions) et [déclaration UE Ederson Ed3b](https://www.bouyguestelecom.fr/static/cms/tarifs/Declaration-CE-IAD-Ederson-Ed3b-signee.pdf) relient la dénomination Wi-Fi 7 XT au type FAST 5696b. Le GP360BE34 dispose d'une ligne distincte dans R9.
- [R2 WFA133758, 05/12/2024](https://api.cert.wi-fi.org/api/certificate/download/public?variantId=137155) confirme le modèle en page 1, le nombre de chaînes, les largeurs et le logiciel de certification en page 2 et les capacités AP en page 3. La version installée et le support en station restent inconnus.
- [R3 Présentation XT](https://www.bouyguestelecom.fr/offres-internet/bbox-wifi-7) documente la connectique commerciale. Les trois ports restent à identifier individuellement sur carte.
- [R4 Sagemcom F@st 5696](https://support.sagemcom.com/en/gateways/fst-5696) propose des documents de conformité de famille dont une variante Tele2. Pas de BSP spécifique FAST 5696b établi. Le portail https://opensource.sagemcom.com/ est resté inaccessible via web, puis curl -IsSL --max-time 12 (code 28 après 12 s). La tentative https://www.sagemcom.com/en/opensource est également restée sans contenu lisible. Recherche complémentaire par type exact, Ederson, SWAN, GPL et OpenWrt sans archive constructeur vérifiable. Les intégrations de supervision et les remplacements d'ONT ne démontrent aucun support de carte.
- [R5 Linux Wireless, 4-address](https://wireless.docs.kernel.org/en/latest/en/users/documentation/iw.html#using-4-address-for-ap-and-client-mode) exige des deux extrémités la prise en charge des trames à quatre adresses. L'association STA et le succès d'un pont virtuel Ethernet ne démontrent pas ce mode. Tester deux adresses MAC distinctes dans les deux sens.
- [R9 Bouygues, alimentations v22](https://www.bouyguestelecom.fr/static/cms/tarifs/PSU-2019-1782-Web-v22.pdf) renseigne une alimentation du produit. [Consignes de sécurité du FAST 5696b](https://www.bouyguestelecom.fr/static/cms/tarifs/Notice-securite-IAD-Ederson-28022025.pdf). Vérifier l'ensemble effectivement reçu, ne jamais sélectionner un bloc par ressemblance.

## Revue des sources OpenWrt

Les fichiers tree-*.json proviennent de l'API GitHub officielle, recherchée par nom de chemin, sans distinction de casse (5696, ederson, bbox, sagemcom). Les trois arbres non tronqués n'ont remonté aucun chemin correspondant. Cette recherche ne porte ni sur le contenu des fichiers ni sur les dépôts privés. Le premier curl sous bac à sable a échoué avec le code 35, puis la lecture autorisée a réussi.

| Référence | Entrées | SHA interrogé |
|---|---:|---|
| version.buildinfo du banc | 12388 | [981c978eff](https://github.com/openwrt/openwrt/commit/981c978eff636fc7d81f0ed17b00e2a6317c949a) |
| v25.12.6 | 12390 | [64900e756e](https://github.com/openwrt/openwrt/commit/64900e756efa667774214f9c6b17c113222e01f7) |
| main, à l'instant de l'inventaire | 13531 | [2e42fc0fd2](https://github.com/openwrt/openwrt/commit/2e42fc0fd297ffd7290d438edd038efcb2a629d6) |

Les métadonnées commit-*.json séparent la révision du banc de la référence de publication. La branche main a évolué entre les deux appels. La consultation via web du tag était inaccessible, les données proviennent de l'API. Aucune licence ou redistribution constructeur présumée.

## Vérification hors ligne

Python 3.12.14 depuis la racine du dépôt. Le verrou root.lock.json est propre au rootfs amont. L'URL, la révision, la taille et la somme correspondent à la copie locale de [la distribution x86/64](https://downloads.openwrt.org/releases/25.12.6/targets/x86/64/) et à ses [sommes publiées](https://downloads.openwrt.org/releases/25.12.6/targets/x86/64/sha256sums). Licences multiples selon les paquets du manifeste amont. root-inspect.json inventorie 753 fichiers réguliers, sans suivre les liens ni exécuter de contenu. Le contrôle porte sur l'intégrité et les métadonnées attendues, sans authentification cryptographique de l'éditeur par cet outil.

```powershell
$py="$HOME\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
& $py -m unittest discover -s hardware -v
& $py hardware/board.py collect hardware/fixtures
& $py hardware/board.py gate hardware/fixtures/request.json
& $py hardware/board.py inspect cache/root.tar.gz --tar
& $py hardware/board.py verify cache/root.tar.gz hardware/fixtures/root-manifest.json hardware/root.lock.json
```

T01, T02, T22 réussis, journal tests.log. T01 garde les inconnues, refuse la fabrication (gate code 2 même pour un dossier complet) et expurge les données synthétiques. T02 rejette individuellement cinq erreurs d'identité sur un inventaire synthétique. T22 rejette la falsification du manifeste, un contenu erroné et des en-têtes invalides. BusyBox de l'archive réelle est identifié ELF64 machine 62. Utiliser --tar seulement sur des archives connues, préalablement contrôlées. Les signatures magiques et les contrôles partiels FDT/uImage ne valident ni la charge entière ni un format propriétaire. Conserver un verrou indépendant du manifeste à vérifier. Ne jamais republier un inventaire brut de fichiers privés.

## Demande de sources, brouillon non envoyé

Bonjour, je recherche les sources correspondantes aux composants libres distribués sur Bbox FAST 5696b, révision et version logicielle à compléter après réception. Pourriez-vous indiquer les archives, licences, sommes de contrôle, configuration du noyau, correctifs de carte, scripts de construction et documentation publique du format de mise à jour et de la récupération correspondant à cette version ? Merci.
