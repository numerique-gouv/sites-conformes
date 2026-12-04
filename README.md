# numerique.gouv.fr – CMS

Ce dépôt contient le site **[numerique.gouv.fr](https://www.numerique.gouv.fr/)**.

Il est basé sur **[Wagtail](https://wagtail.org/)** et sur le paquet **[Sites Conformes](https://pypi.org/project/sites-conformes/)** (anciennement Sites Faciles). Les pages sont construites avec des composants issus du **[Système de design de l’État (DSFR)](https://www.systeme-de-design.gouv.fr/)**.

## Prérequis

- Python 3.12 ou plus récent (la CI tourne en Python 3.14)
- PostgreSQL 15 à 18 (versions testées par la CI)
- [uv](https://docs.astral.sh/uv/) 0.9.17 ou plus récent
- [just](https://just.systems/)

## Installation et contribution

- Pour installer le projet en local pour le développement, voir la [documentation d’embarquement](./ONBOARDING.md)
- Avant de soumettre une contribution, consulter la [documentation de contribution](./CONTRIBUTING.md)

Les commandes courantes (installation, tests, gestion de la base…) sont regroupées dans le `justfile`. La commande `just` affiche la liste.

## Architecture

[![Made with Django](https://img.shields.io/badge/Made%20with-Django-0C4B33.svg)](https://www.djangoproject.com/)
[![Made with Wagtail](https://img.shields.io/badge/Made%20with-Wagtail-0F7676.svg)](https://wagtail.io/)

### Apps fournies par Sites Conformes

Les apps de base viennent du paquet `sites-conformes`, installé comme dépendance. Elles ne sont plus copiées dans le dépôt. Elles sont déclarées dans `INSTALLED_APPS` (`config/settings.py`) :

- **sites_conformes.core** : contenus communs, pages de contenu, pages d’index de catalogue et configuration du site
- **sites_conformes.blog** : articles, index de blog et flux RSS
- **sites_conformes.events** : événements, pages de calendrier et exports iCal
- **sites_conformes.forms** : formulaires Wagtail (par exemple pour la page de contact)
- **sites_conformes.menus** : menus du site
- **sites_conformes.dashboard** : personnalisation de l’administration de Wagtail
- **sites_conformes.customimages** : modèle d’image personnalisé
- **sites_conformes.proconnect** : connexion via [ProConnect](https://www.proconnect.gouv.fr/), chargée seulement si `PROCONNECT_ACTIVATED` est activé
- **[django-dsfr](https://github.com/numerique-gouv/django-dsfr)** : intégration du DSFR dans les templates Django

### App propre au site : `numerique_gouv`

L’app **numerique_gouv** contient ce qui est propre à numerique.gouv.fr :

- les types de page du site : `NumeriquePage`, `HubPages`, offres (`OffersIndexPage`, `OffersEntryPage`), produits (`ProductsIndexPage`, `ProductsEntryPage`), et les variantes des pages de blog, d’événements et de catalogue de Sites Conformes ;
- les blocs, templates et templatetags associés ;
- les fichiers statiques propres au site (CSS, JS, images), dans `numerique_gouv/static/numerique_gouv/`. Les fichiers statiques de base, dont la librairie TarteaucitronJS (gestion des cookies tiers), sont fournis par Sites Conformes ;
- des commandes de gestion : `import_numerique_pages`, `import_numerique_files`, `create_e2e_pages`, `set_s3_cache_control`.

### Surcharges

Le répertoire `templates/` passe avant les templates du paquet (voir `TEMPLATES["DIRS"]` dans `config/settings.py`). Pour surcharger un template de Sites Conformes, on le recrée au même chemin dans `templates/`, par exemple `templates/sites_conformes_core/blocks/header.html`.

L’ordre des apps dans `INSTALLED_APPS` compte aussi : `numerique_gouv` est placée avant `sites_conformes.dashboard`, donc ses templates sont prioritaires. Modifiez cet ordre avec précaution.

### Structure du dépôt

- **config** : le projet Django (settings, URLs, WSGI)
- **numerique_gouv** : l’app propre au site (voir plus haut)
- **templates** : les pages d’erreur (`404.html`, `500.html`) et les surcharges de templates de Sites Conformes
- **locale** : traductions des templates de base et du JS global
- **scripts** : scripts shell utilisés par certaines commandes `just`, et fichiers de configuration associés
- **e2e** : tests end-to-end Playwright (voir [CONTRIBUTING.md](./CONTRIBUTING.md))

## Mise à jour de Sites Conformes

Le paquet `sites-conformes` est exempté du délai de publication `exclude-newer` (section `[tool.uv]` de `pyproject.toml`). Une nouvelle version est donc disponible dès sa publication.

Pour mettre à jour :

```sh
uv lock --upgrade-package sites-conformes
just update
```

Sur Scalingo, `just scalingo-postdeploy` (lancé par le `Procfile`) exécute `migrate_to_packaged_version` avant `migrate`. Cette commande adapte une base qui utilisait encore les copies locales des apps.

## Indexation des contenus

Les contenus des pages sont indexés pour la recherche par la commande `python manage.py update_index` (ou `just index`) (cf. [documentation de Wagtail](https://docs.wagtail.org/en/stable/topics/search/indexing.html)).

### Scalingo

L’indexation est lancée automatiquement après chaque déploiement, par `just scalingo-postdeploy`.

Il est recommandé de refaire l’indexation une fois par semaine. Pour cela, renommer le fichier `cron.json.example` en `cron.json` (cf. [documentation de Scalingo](https://doc.scalingo.com/platform/app/task-scheduling/scalingo-scheduler)).

### Autres déploiements

Il est recommandé de faire de même sur les autres plateformes, en ajoutant une ligne à la crontab de l’utilisateur qui fait tourner le site :

```crontab
0 3 * * SUN python manage.py update_index
```

## Droit d’utilisation du DSFR

Ce projet utilise le DSFR et est donc tenu par les conditions d’utilisations suivantes :

### ⚠️ Utilisation interdite en dehors des sites Internet de l’État

>Il est formellement interdit à tout autre acteur d’utiliser le Système de Design de l’État (les administrations territoriales ou tout autre acteur privé) pour des sites web ou des applications. Le Système de Design de l’État représente l’identité numérique de l’État. En cas d’usage à des fins trompeuses ou frauduleuses, l’État se réserve le droit d’entreprendre les actions nécessaires pour y mettre un terme.

Voir les [conditions générales d'utilisation](https://github.com/GouvernementFR/dsfr/blob/main/doc/legal/cgu.md).

### ⚠️ Prohibited Use Outside Government Websites

>This Design System is only meant to be used by official French public services' websites and apps. Its main purpose is to make it easy to identify governmental websites for citizens. See terms.
