# Ajouter un bloc

Un bloc ne gère ni sa largeur, ni l’espace qui l’entoure : la page s’en charge.
Son gabarit contient seulement un composant du DSFR.

## Les étapes

1. **Déclarer le bloc** dans `sites_conformes/core/blocks/`, puis l’ajouter à
   `STREAMFIELD_COMMON_BLOCKS` (`core.py`). Pour le proposer aussi dans les
   colonnes, les fonds ou les onglets, l’ajouter aux blocs de `layout.py`.
2. **Écrire son gabarit** dans
   `sites_conformes/core/templates/sites_conformes_core/blocks/`, avec les classes
   du DSFR.
3. **Ajouter ses variantes** à la page de test, dans
   `sites_conformes/core/management/block_spacing.py`, puis lancer le
   {doc}`test des espacements <tests-espacements>`.

Il n’y a rien à ajouter dans `blocks_stream.html`. Ce gabarit entoure chaque bloc
de cet élément :

```html
<div class="fr-container cmsfr-block cmsfr-block-<type du bloc>">…</div>
```

## Le gabarit

```html
{# À faire : le composant seul #}
<div class="fr-highlight">{{ value.text|richtext }}</div>

{# À éviter : un conteneur et des marges extérieures #}
<div class="fr-container fr-my-4w">
  <div class="fr-highlight">{{ value.text|richtext }}</div>
</div>
```

Les marges **entre les éléments du bloc** restent dans son gabarit, avec les
classes du DSFR (`fr-mt-2w`, `fr-pb-3w`…).

## Les classes communes

| Classe | Où la mettre | Effet |
| --- | --- | --- |
| `cmsfr-block` | Ajoutée automatiquement | Même marge au-dessus et en dessous du bloc |
| `cmsfr-stream` | Élément qui contient des blocs ou du texte riche : fond, colonne, onglet… | Le contenu va jusqu’aux bords, sans marge en trop |
| `cmsfr-columns` | `fr-grid-row--gutters` dont les colonnes contiennent des blocs | Même espace entre les colonnes empilées sur mobile qu’entre deux blocs |

## La règle d’espacement

- Un bloc a une marge de `3w` (24 px) au-dessus et en dessous, ou de `5w` (40 px)
  pour les images, les vidéos et les listes d’articles ou d’évènements.
- Entre deux blocs, **la plus grande des deux marges s’applique** : elles ne
  s’additionnent pas.
- Les fonds et les sections ont la marge choisie par l’éditeur, et `5w` à
  l’intérieur.

Pour donner `5w` à un nouveau bloc, ajouter sa classe à la liste qui définit
`--cmsfr-block-margin` dans `sites_conformes/static/css/style.css`. C’est le seul
réglage d’espacement à faire en CSS.

## Les blocs en pleine largeur

Les en-têtes, les sections, les fonds et les colonnes ne sont pas entourés par
`blocks_stream.html`, car leur couleur va d’un bord à l’autre de l’écran. Ils
sont reconnus à leur type : `multicolumns`, ou un type qui contient `hero`,
`section` ou `fullwidth`. Leur gabarit fournit donc le fond, la marge et le
conteneur :

```html
<div class="fr-py-5w {{ value.layout.vertical_margin }} cmsfr-block-{{ block.block_type }}">
  <div class="fr-container cmsfr-stream">…</div>
</div>
```

Une nouvelle section étend `blocks/sections/base_section.html`, qui contient déjà
cette structure.
