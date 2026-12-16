# Tester les espacements entre les blocs

La page « Espacements des blocs » affiche tous les blocs dans leurs différentes
versions : entre deux textes, avec et sans fond, à la suite les uns des autres
et dans les conteneurs. Un test Playwright y mesure les espaces, sur bureau et
sur mobile.

## La règle

Elle est définie une seule fois, dans `sites_conformes/static/css/style.css`, avec
les valeurs du DSFR :

- un bloc a la même marge au-dessus et en dessous : `3w` (24 px) en général, `5w`
  (40 px) pour les images, les vidéos et les listes d’articles ou d’évènements ;
- les fonds et les sections ont la marge choisie par l’éditeur, et `5w` à
  l’intérieur ;
- entre deux blocs, **la plus grande des deux marges s’applique**. Elles ne
  s’additionnent pas, ce qui permet aussi d’accoler deux fonds sans marge ;
- le contenu d’un bloc n’a pas d’influence sur l’espace qui l’entoure.

En pratique, un gabarit de bloc ne contient pas de marge extérieure (`fr-my-…`,
`fr-mb-…`). Deux classes suffisent :

- `cmsfr-block` sur un bloc, ajoutée par `blocks_stream.html` ;
- `cmsfr-stream` sur un conteneur de blocs (fond, colonne, onglet…), dont le
  contenu va alors jusqu’aux bords.

Les blocs sont aussi alignés horizontalement : seul le `fr-container` extérieur
a des marges sur les côtés, ceux qu’il contient n’en ajoutent pas.

## Créer la page

```sh
just django create_demo_pages --slug menu_page block_spacing
```

La page est ensuite disponible sur `/menu_page/block_spacing/`, avec une
sous-page pour chaque en-tête. Son contenu est défini dans
`sites_conformes/core/management/block_spacing.py` et remis à zéro à chaque
lancement de la commande.

## Les pages de sites existants

Pour vérifier un changement sur des contenus proches de la production, une
vingtaine de pages publiques ont été recopiées : les exemples et l’accueil de
[sites.beta.gouv.fr](https://sites.beta.gouv.fr/exemples/), ainsi que les accueils
du Campus du numérique, du Doctorat, de la Plateforme de l’inclusion, de
numerique.gouv.fr et de Tchap.

```sh
just django create_demo_pages --slug menu_page example_pages
```

Elles sont disponibles sous `/menu_page/example_pages/`. Les textes sont ceux des
sites. Les images sont remplacées par des aplats gris de mêmes proportions, les
auteurs de citations et les légendes des vidéos par des textes neutres. Les
blocs propres à un site (extensions) et les blocs HTML n’y sont pas.

Pour ajouter ou mettre à jour une page, indiquer son adresse, puis relire le diff
de `sites_conformes/core/page_templates/example_pages.json` :

```sh
python scripts/capture_example_pages.py https://sites.beta.gouv.fr/
```

Le script lit le HTML public d’une page de contenu. Les sites protégés contre les
robots, comme cyber.gouv.fr, ne peuvent pas être recopiés de cette façon.

## Lancer le test

```sh
npx playwright test block-spacing
```

Le test mesure l’espace **visible** entre les textes, les images et les
bordures ou fonds, quelle que soit la façon dont il est obtenu
(`e2e/measure.js`). Il le compare aux relevés versionnés dans
`e2e/block-spacing.spec.ts-snapshots/`, qui signalent aussi les anomalies
connues :

- **serré** : moins de 24 px, l’espace que le DSFR laisse sous un paragraphe ;
- **asymétrique** : espaces différents avant et après un même bloc entouré de
  deux textes ;
- **marge interne** : une marge du contenu d’un bloc dépasse de celui-ci et
  change l’espace avec son voisin.

Les seuls cas connus sont des fonds dont les marges sont réglées à 0 : c’est le
choix de l’éditeur.

Après un changement voulu, mettre à jour les relevés et les relire dans le
diff :

```sh
npx playwright test block-spacing --update-snapshots
```

## Utiliser un serveur sur une autre machine

Sur la machine qui héberge le site, ajouter son nom à `ALLOWED_HOSTS` dans le
fichier `.env`, puis lancer le serveur sur toutes les interfaces :

```sh
just runserver 0.0.0.0 8020
```

Depuis l’autre machine, indiquer l’adresse du serveur à Playwright, qui ne lance
alors pas le sien :

```sh
E2E_BASE_URL=http://<machine>:8020 npx playwright test block-spacing
```
