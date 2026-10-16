# Modèle de page de contenu personnalisé

Les projets utilisant Sites conformes sous forme de paquet peuvent remplacer le
modèle `ContentPage` par leur propre modèle, pour y ajouter des champs, des
panneaux d’administration ou un template spécifique.
C'est la seule solution qui évite de forker le projet.
Le mécanisme est celui des [modèles de page de base personnalisés de Wagtail 8](https://docs.wagtail.org/en/latest/advanced_topics/customization/custom_base_page_models.html)
(`WAGTAIL_PAGE_MODEL`), lui-même basé sur `AUTH_USER_MODEL` de Django et la
bibliothèque [`swapper`](https://github.com/openwisp/django-swappable-models) :

- le paquet fournit une classe abstraite `AbstractContentPage`
- le réglage `SF_CONTENTPAGE_MODEL` désigne le modèle à utiliser.

```{warning}
Le réglage doit être défini **avant la première migration** du projet.
S'il arrivait que des pages soient déjà créées avec le modèle fourni
par Sites Conformes, alors celles-ci ne seront pas converties et il
faudra effectuer une migration de données pas forcément évidente.
```

## Mise en place

1. Créez une app django ou utilisez une app existante de
   votre projet.

2. Déclarez votre modèle hérité de `AbstractContentPage`. Le champ `tags`
   et son modèle intermédiaire sont **obligatoires** : ils sont utilisés par
   les pages d’étiquettes de Sites Conformes, et une vérification système
   (`sites_conformes_core.E001`) échoue s’ils manquent. Le modèle
   intermédiaire du paquet (`TagContentPage`) et sa table ne sont pas créés
   lorsque le modèle est remplacé. Le champ `subtitle` est en revanche un
   exemple de personnalisation.

   Les nouveaux champs ne sont exposés dans l’API et l’index de recherche que
   s’ils sont ajoutés à `api_fields` et `search_fields`.

   ```python
   from django.db import models
   from modelcluster.fields import ParentalKey
   from modelcluster.tags import ClusterTaggableManager
   from taggit.models import TaggedItemBase
   from wagtail.admin.panels import FieldPanel
   from wagtail.api import APIField
   from wagtail.search import index

   from sites_conformes.core.models import AbstractContentPage


   class CustomContentPage(AbstractContentPage):
       tags = ClusterTaggableManager(through="TagCustomContentPage", blank=True)
       subtitle = models.CharField(max_length=255, blank=True, default="")

       content_panels = AbstractContentPage.content_panels + [
           FieldPanel("tags"),
           FieldPanel("subtitle"),
       ]

       api_fields = AbstractContentPage.api_fields + [APIField("tags"), APIField("subtitle")]
       search_fields = AbstractContentPage.search_fields + [index.SearchField("subtitle")]


   class TagCustomContentPage(TaggedItemBase):
       content_object = ParentalKey("CustomContentPage", related_name="tagged_items")
   ```

3. Ajoutez l’app à `INSTALLED_APPS` et définissez le réglage, au format
   `app_label.ModelName` :

   ```python
   SF_CONTENTPAGE_MODEL = "my_app.CustomContentPage"
   ```

4. Générez et appliquez les migrations :

   ```sh
   python manage.py makemigrations my_app
   python manage.py migrate
   ```

## Mettre à jour Sites Conformes

Les migrations de schéma du paquet ne s’appliquent pas à un modèle remplacé.
Après chaque mise à jour de Sites Conformes, générez et appliquez les
migrations de votre app pour que les nouveaux champs d’`AbstractContentPage`
soient ajoutés à votre table :

```sh
python manage.py makemigrations my_app
python manage.py migrate
```

## Template

Wagtail dérive le nom du template du modèle concret, ici
`my_app/custom_content_page.html`. S’il n’existe pas, le template du paquet
`sites_conformes_core/content_page.html` est utilisé. Pour le personnaliser,
créez le template de votre modèle en étendant celui du paquet :

```django
{% extends "sites_conformes_core/content_page.html" %}
```

À noter que vous pouvez, selon vos besoins, fournir un template sur mesure sans
hériter de celui proposé par Sites Conformes. Cependant cela donnera lieu
sur le long terme à davantage de maintenance.

## Accéder au modèle depuis votre code

N’importez pas `ContentPage` directement : une fois le modèle remplacé, il n’est
plus utilisable. Comme pour la `Page` de Wagtail 8, passez par `swapper` :

```python
import swapper

# La classe, une fois les apps chargées (dans une fonction ou une méthode)
ContentPage = swapper.load_model("sites_conformes_core", "ContentPage")

# "my_app.CustomContentPage", utilisable dans les définitions de modèles
# (clés étrangères, subpage_types) et les migrations
swapper.get_model_name("sites_conformes_core", "ContentPage")

# Le modèle choisi, ou False si c’est celui du paquet
swapper.is_swapped("sites_conformes_core", "ContentPage")
```

## Articles de blog

Les articles de blog se remplacent de la même façon, avec le réglage
`SF_BLOGENTRYPAGE_MODEL` et la classe `AbstractBlogEntryPage`. Le modèle
déclare lui-même ses étiquettes et ses catégories, avec leurs modèles
intermédiaires :

```python
from django.db import models
from modelcluster.contrib.taggit import ClusterTaggableManager
from modelcluster.fields import ParentalKey, ParentalManyToManyField
from sites_conformes.blog.models import AbstractBlogEntryPage
from sites_conformes.core.models import Category
from taggit.models import TaggedItemBase


class CustomBlogEntryPage(AbstractBlogEntryPage):
    tags = ClusterTaggableManager(through="TagCustomBlogEntryPage", blank=True)
    categories = ParentalManyToManyField(
        Category, through="CategoryCustomBlogEntryPage", blank=True
    )


class TagCustomBlogEntryPage(TaggedItemBase):
    content_object = ParentalKey(CustomBlogEntryPage, related_name="tagged_items")


class CategoryCustomBlogEntryPage(models.Model):
    category = models.ForeignKey(Category, related_name="+", on_delete=models.CASCADE)
    page = ParentalKey(CustomBlogEntryPage, related_name="entry_categories")
```

```python
SF_BLOGENTRYPAGE_MODEL = "my_app.CustomBlogEntryPage"
```

## Exemple

Le projet de démonstration du dépôt (`demo/`) remplace les modèles par
`home.CustomContentPage` et `home.CustomBlogEntryPage` : voir
`demo/home/models.py`, le réglage dans
`demo/demo/settings/base.py` et les tests dans `demo/home/tests.py`, exécutés
en CI.
Il peut être utilisé comme source d'inspiration pour voir une mise en œuvre
complète de cette fonctionnalité.
