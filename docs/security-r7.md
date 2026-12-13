# R7.2 — Frontières de confiance

## Chaîne de construction

Le [trousseau OpenWrt](https://git.openwrt.org/?p=keyring.git;a=log) publie l’empreinte primaire 8A8B C12F 46B8 36C0 F9CD B36F 1D53 D187 7742 E911 dans le changement de clé APK du 10 décembre 2025. Le vérificateur tools/trust.py utilise un trousseau GnuPG dédié sous build/keys, charge le certificat public par HTTPS et exige à la fois cette empreinte et celle de la sous-clé de signature. Le serveur de clés n’est pas l’autorité de confiance.

La [signature détachée](https://downloads.openwrt.org/releases/25.12.6/targets/x86/64/sha256sums.asc) du [manifeste](https://downloads.openwrt.org/releases/25.12.6/targets/x86/64/sha256sums) a été vérifiée. Le contrôle négatif sur une copie modifiée a échoué comme prévu. Le [rapport de couverture](trust-r7.json) relie dix entrées du verrou, dont noyau, racine et index kmods, au document signé. Les sept autres entrées sont vérifiées par empreinte, sans attribution OpenPGP à cette clé. L’installation des paquets de distribution par APK dans les invités conserve le contrôle natif des dépôts. Le module de pont additionnel du noyau Linux (GPL v2) provient du même manifeste signé et de la même ABI. Son utilisation est limitée au banc de pont. Le verrou d’origine est inchangé.

Les quatre APK locaux GPL-2.0-only ne sont pas signés. Les deux compilations, la vérification des empreintes avant installation et le refus d’un APK altéré ne couvrent pas le remplacement simultané de l’image et de son manifeste. Ne pas utiliser ce mécanisme pour distribuer des mises à jour matérielles.

## Entrées et persistance

LuCI conserve la validation locale. Le serveur contrôle les méthodes et les droits en lecture et écriture. Le champ de session ajouté par le transport est validé puis écarté. La couche rpcd peut filtrer des paramètres avant transmission. Le corpus distingue donc les appels ubus des entrées brutes du plugin. Les mutations sans paramètres appliquent maintenant les mêmes bornes de taille et de structure et refusent les champs de profil. Le statut reste en lecture seule. La campagne couvre 26 décisions ACL et 49 entrées invalides répétées cinq fois, avec empreintes des configurations et vérification des processus. Elle ne constitue pas un fuzzing exhaustif. L’accès local privilégié au bus doit rester protégé.

Le journal valide la transition entre secteurs consécutifs, la continuité du dernier profil sûr et le propriétaire sur les transitions de proposition vers attente puis confirmation. Les fixtures illegal et owner recalculent des empreintes valides avec une transition impossible ou un propriétaire incompatible. Les deux secteurs ne protègent pas contre le rejeu intégral d’un disque par un administrateur. Une protection matérielle contre le retour de version exige un ancrage indépendant.

## Collecteur

Le module reste en observation, sans écriture de profil. Dans une VM jetable, le banc relève l’identité du processus procd, vérifie sa ligne de commande et interrompt uniquement cette instance. Les sondes DHCP sont répétées avant, pendant la disparition du service et après sa suppression volontaire. Les paramètres UCI, les processus réseau et les règles de garde restent contrôlés. Le hook bridge de la VM instrumentée voit 18 paquets de réponse, le hook inet en voit zéro. Le contrôle du trafic repose sur netdev et les captures des deux interfaces.
