# Configuration

Ce guide couvre uniquement les réglages spécifiques à `sites_conformes`. Pour
la configuration générale Wagtail/Django, référez-vous à leurs documentations
officielles.

La plupart des réglages se lisent depuis l’environnement, ce qui permet de
les modifier sans toucher au code. Les valeurs par défaut indiquées ci-dessous
sont celles utilisées dans le `config/settings.py` fourni en exemple par le
package.

:::{seealso}
Pour la **liste exhaustive** de toutes les variables d’environnement lues
par l’application (au-delà de celles spécifiques à l’intégration), voir la
{doc}`référence des variables d’environnement <../deploiement/variables-environnement>`.
:::

## HOST_URL

Hôte de votre site (sans protocole). Sert à construire les URL absolues.

```python
HOST_URL = os.getenv("HOST_URL", "localhost")
```

## HOST_PROTO

Protocole utilisé (`http` ou `https`). Par défaut **`https`**.

```python
HOST_PROTO = os.getenv("HOST_PROTO", "https")
```

## HOST_PORT

Port HTTP utilisé pour les URL générées (laissez vide en production).

```python
HOST_PORT = os.getenv("HOST_PORT", "")
```

## FORCE_SCRIPT_NAME

Préfixe d’URL si le site est servi depuis un sous-chemin (`/site-conformes/`,
par exemple). Voir [la doc Django](https://docs.djangoproject.com/en/stable/ref/settings/#force-script-name).

```python
FORCE_SCRIPT_NAME = os.getenv("FORCE_SCRIPT_NAME", "").rstrip("/")
```

## WAGTAILADMIN_PATH

Chemin d’accès à l’administration Wagtail. Par défaut **`cms-admin/`**, pour
éviter la collision avec `/admin/` (souvent réservé à Django admin).

```python
WAGTAILADMIN_PATH = os.getenv("WAGTAILADMIN_PATH", "cms-admin/")
```

## WAGTAIL_I18N_ENABLED

Active l’internationalisation de Wagtail :

```python
WAGTAIL_I18N_ENABLED = True
```

## PROCONNECT_ACTIVATED

Active l’authentification ProConnect (réservée aux agents de l’État). Lue
depuis l’environnement, désactivée par défaut.

```python
PROCONNECT_ACTIVATED = os.getenv("PROCONNECT_ACTIVATED", "") in ("1", "True")
```

Quand `True`, le package ajoute automatiquement `sites_conformes.proconnect`
à `INSTALLED_APPS` et configure le backend OIDC (voir
{doc}`installation`).

## SF_USE_DB_STORAGE

Stocke les fichiers médias en base de données plutôt que sur le filesystem.
Utile pour les PaaS avec filesystem éphémère (Scalingo, Heroku). Non
recommandé au-delà de ~1 Go de médias : privilégiez S3.

```python
SF_USE_DB_STORAGE = getenv_bool("SF_USE_DB_STORAGE", False)
```

Quand `True`, `sites_conformes.db_storage` doit être ajouté à
`INSTALLED_APPS` (voir {doc}`installation`).

## SF_USE_WHITENOISE

Active WhiteNoise pour servir les fichiers statiques sans serveur de fichiers
dédié. Désactivé par défaut.

Les fichiers sont alors servis compressés (gzip et brotli) et, pour ceux dont le
nom est hashé par `collectstatic`, avec un cache navigateur illimité. Le
middleware `whitenoise.middleware.WhiteNoiseMiddleware` doit être placé juste
après `django.middleware.security.SecurityMiddleware`, et l’application WSGI ne
doit pas être enveloppée par un autre service de statiques (comme `dj_static.Cling`).

```python
SF_USE_WHITENOISE = getenv_bool("SF_USE_WHITENOISE", False)
```

## SF_CONTENTPAGE_MODEL

Modèle Django utilisé pour les pages de contenu, au format `app_label.ModelName`.
Permet de remplacer le modèle initial `ContentPage` par un modèle de votre choix.
Celui-ci doit hériter de
`AbstractContentPage`, sur le principe des modèles de Page personnalisé de Wagtail
ou User de Django.

Voir {doc}`modele-de-page-personnalise`.

Ce réglage doit être défini avant la première migration du projet : les sites
existants ne peuvent pas changer de modèle sans une migration de contenu.

Valeur par défaut :

```python
SF_CONTENTPAGE_MODEL = "sites_conformes_core.ContentPage"
```

## SF_BLOGENTRYPAGE_MODEL

Modèle Django utilisé pour les articles de blog, au format `app_label.ModelName`.
Il doit hériter de `AbstractBlogEntryPage` et déclarer lui-même ses champs `tags`
et `blog_categories` ainsi que leurs modèles intermédiaires.

Voir {doc}`modele-de-page-personnalise`. Comme `SF_CONTENTPAGE_MODEL`, ce réglage
doit être défini avant la première migration du projet.

Valeur par défaut :

```python
SF_BLOGENTRYPAGE_MODEL = "sites_conformes_blog.BlogEntryPage"
```

## Limitation des tentatives de connexion

Le paquet ne bloque pas lui-même les comptes après des échecs de connexion. Dans
le projet hôte, configurez [django-axes](https://django-axes.readthedocs.io/)
en prenant modèle sur le `config/settings.py` du dépôt, avec
`AXES_CLIENT_IP_CALLABLE = "sites_conformes.core.utils.get_client_ip"`. Le
gabarit `sites_conformes_admin/login_locked.html` est fourni.

## SF_DISABLE_LOCAL_LOGIN

Désactive la connexion par identifiant et mot de passe : seul ProConnect permet
alors de se connecter. Désactivé par défaut.

```python
SF_DISABLE_LOCAL_LOGIN = getenv_bool("SF_DISABLE_LOCAL_LOGIN", False)
```

Le réglage n’a d’effet que si `PROCONNECT_ACTIVATED` vaut aussi `True` : la
connexion par mot de passe ne peut pas être désactivée sans autre moyen de se
connecter. Sans ProConnect, le formulaire de connexion reste affiché.

:::{warning}
Côté package, ce réglage ne fait que **masquer** le formulaire de connexion.
La vue de connexion accepte toujours un identifiant et un mot de passe tant
que `django.contrib.auth.backends.ModelBackend` figure dans
`AUTHENTICATION_BACKENDS`. Il faut donc le retirer dans les réglages du projet
hôte :

```python
if PROCONNECT_ACTIVATED:
    if SF_DISABLE_LOCAL_LOGIN:
        AUTHENTICATION_BACKENDS = []
        WAGTAIL_PASSWORD_RESET_ENABLED = False
        WAGTAIL_PASSWORD_MANAGEMENT_ENABLED = False
        WAGTAILUSERS_PASSWORD_ENABLED = False
    else:
        AUTHENTICATION_BACKENDS = [
            "django.contrib.auth.backends.ModelBackend",
        ]

    AUTHENTICATION_BACKENDS.append("sites_conformes.proconnect.backends.OIDCAuthenticationBackend")
```

Le backend ProConnect hérite de `ModelBackend` : les droits des utilisateurs
continuent de fonctionner. La réinitialisation et le changement de mot de
passe sont désactivés, et les formulaires de création et de modification
d’utilisateur n’ont plus de champ mot de passe : un compte créé dans l’admin
ne sert qu’à autoriser à l’avance une connexion via ProConnect (le compte est
retrouvé par son adresse e-mail). Les sessions déjà ouvertes par mot de passe
sont fermées au prochain chargement de page.
:::

Pour ajouter un appareil de double authentification (2FA), un code envoyé par
e-mail remplace alors la saisie du mot de passe : l’envoi d’e-mails doit être
configuré (`DEFAULT_FROM_EMAIL`), sinon l’ajout d’un appareil est bloqué. Voir
{doc}`../fonctionnalites/2fa`.

(acces-de-secours)=

### Accès de secours

Si ProConnect est indisponible, ou si plus aucun compte n’a les droits
nécessaires, une personne ayant accès au serveur peut rétablir
temporairement la connexion par mot de passe :

1. Passer `SF_DISABLE_LOCAL_LOGIN` à `False` et redémarrer l’application : le
   formulaire de connexion réapparaît à côté du bouton ProConnect.
2. Définir un mot de passe pour un compte superadmin avec
   `python manage.py changepassword <identifiant>`, ou créer un compte avec
   `python manage.py createsuperuser`. Les comptes créés dans l’admin ont un
   mot de passe vide, et ceux créés via ProConnect un mot de passe inconnu.
   Pour lancer ces commandes selon l’hébergement, voir
   {doc}`../deploiement/scalingo`, {doc}`../deploiement/docker` ou
   {doc}`../deploiement/serveur-linux`.
3. Se connecter et faire l’opération nécessaire, par exemple donner des droits
   à un compte ProConnect.
4. Remettre `SF_DISABLE_LOCAL_LOGIN` à `True` et redémarrer : les sessions
   ouvertes par mot de passe sont fermées.

Si la 2FA est activée, le code de l’appareil est demandé après la connexion. Si
le compte n’a pas encore d’appareil, l’ajout est à confirmer avec le mot de passe
défini ci-dessus.

:::{warning}
Pendant cette opération, la connexion par mot de passe est rétablie pour **tous**
les comptes qui en ont un.
:::

(proconnect-delegate-2fa)=

## PROCONNECT_DELEGATE_2FA

Délègue la double authentification (2FA) à ProConnect : ProConnect est tenu
d’exiger une double authentification, et le code 2FA local n’est plus demandé
après une connexion ProConnect qui la confirme. Désactivé par défaut. Voir
{doc}`../fonctionnalites/2fa`.

Le package lit ce réglage, mais c’est au projet hôte de demander la double
authentification à ProConnect, via le paramètre `claims` de la requête
d’autorisation :

```python
import json

PROCONNECT_DELEGATE_2FA = getenv_bool("PROCONNECT_DELEGATE_2FA", False)
# Facultatif, valeurs par défaut :
PROCONNECT_MFA_ACR_VALUES = ["eidas0-mfa", "eidas1-mfa", "eidas2", "eidas3"]

if PROCONNECT_DELEGATE_2FA:
    OIDC_AUTH_REQUEST_EXTRA_PARAMS = {
        "claims": json.dumps({"id_token": {"acr": {"essential": True, "values": PROCONNECT_MFA_ACR_VALUES}}})
    }
else:
    OIDC_AUTH_REQUEST_EXTRA_PARAMS = {"acr_values": "eidas1"}
```

`PROCONNECT_MFA_ACR_VALUES` liste les niveaux (claim `acr` de l’ID token)
considérés comme une double authentification. Ce claim est toujours vérifié :
si `OIDC_AUTH_REQUEST_EXTRA_PARAMS` ne demande pas la double authentification,
ProConnect ne l’impose pas et le code 2FA local reste demandé.

:::{seealso}
Pour les réglages Django et Wagtail, référez-vous à leurs documentations
officielles : <https://docs.djangoproject.com/> et <https://docs.wagtail.org/>.
:::
