# Challenge : Figer une image par digest et tirer d'un registre privé

## 📍 La situation

Le cluster kind **`lab`** tourne sur la machine, et votre kubectl le vise déjà.
Le namespace **`galerie`** fait tourner deux Deployments :

- **`affiche`** tourne sur l'image **`nginx:1.30`**, un tag dont le contenu
  peut changer d'un jour à l'autre ;
- **`vignettes`** tire **`localhost:30500/galerie/vignettes:1.0`**, d'un
  registre privé qui tourne dans le cluster, et ne démarre pas. Son
  ServiceAccount, **`vignettes`**, porte déjà un Secret docker-registry, posé
  par un collègue.

Les identifiants du registre : utilisateur **`galerie`**, mot de passe
**`Vignettes-2026`**. Le répertoire **`~/galerie/`** attend votre relevé.

## 🎯 Ce que vous devez obtenir

1. **`affiche`** est **figée par digest** sur l'image **qu'elle fait tourner
   aujourd'hui** : ni une autre version, ni une image voisine. Tous ses Pods
   tournent sur ce digest.
2. **Avant toute réparation**, **`~/galerie/releve.txt`** dit sur une ligne
   **`cause:`** pourquoi `vignettes` ne tire pas son image : la requête que le
   registre refuse, et ce qu'il répond, tels que l'événement du Pod les donne.
   Ensuite, n'y touchez plus.
3. **`vignettes`** est disponible. Ses identifiants viennent toujours d'un
   **Secret docker-registry porté par son ServiceAccount**, et ne sont pas
   écrits dans le Pod.

## 🧭 Les repères utiles

Un tag désigne une image aujourd'hui ; un digest la désigne pour toujours.
L'image qu'un Pod fait vraiment tourner se lit dans son statut, pas dans sa
spec.

Un Pod qui ne tire pas son image dit pourquoi dans ses événements. Lisez-les
avant de corriger quoi que ce soit. Le registre fait la même réponse à un client
qui n'envoie rien et à un client qui envoie un mauvais mot de passe, mais le
texte de l'événement change : lisez-le en entier. Un Secret docker-registry se
lit en décodant son champ `.dockerconfigjson`.

Les identifiants d'un registre privé se donnent à un Pod, ou à son
ServiceAccount. À sa création, le Pod reçoit le **nom** du Secret que porte son
ServiceAccount. Le **contenu** du Secret est relu à chaque essai : si le Pod
cite déjà le Secret, corriger ce Secret en place suffit.

## ✅ Comment vous saurez que c'est bon

Les tests comparent le digest d'`affiche` à celui que ses Pods faisaient
tourner au départ, lisent votre relevé et comparent sa date à la naissance du
Pod de `vignettes` qui tourne, puis vérifient d'où viennent les identifiants
de `vignettes`.

```bash
dsoxlab check k8s-gerer-les-images
```
