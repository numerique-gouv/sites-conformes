# Référence des variables d’environnement

Ce tableau recense **toutes** les variables d’environnement lues par
l’application (fichier `config/settings.py`). Il complète le
[`.env.example`](https://github.com/numerique-gouv/sites-conformes/blob/main/.env.example)
du dépôt, qui reste la source de vérité en cas d’évolution.
La plupart ont une valeur par défaut : vous ne renseignez que celles dont vous
avez besoin.

:::{note}
Si vous intégrez Sites Conformes comme **paquet** dans un projet Django existant,
la façon de câbler ces réglages dans votre `settings.py` est décrite dans {doc}`../paquet/configuration`.
:::

Niveaux :

- 🔴 indispensable
- 🟠 recommandé selon l’usage
- ⚪ optionnel / avancé.

## Modèle minimal à copier

Les variables ci-dessous sont les **strictement indispensables** : sans elles, le
site ne démarre pas. Copiez ce bloc (bouton en haut à droite), collez-le dans
votre `.env` et remplacez les valeurs.

```sh
# --- Réglages indispensables ---
SECRET_KEY=            # à générer aléatoirement (voir la page Scalingo, étape 4)
DEBUG=False            # toujours False en production
ALLOWED_HOSTS=mon-domaine.gouv.fr
HOST_URL=mon-domaine.gouv.fr
DATABASE_URL=          # rempli automatiquement sur Scalingo
```

Pour un site complet (e-mails, images), ajoutez ensuite les réglages 🟠 des
sections ci-dessous. Le [`.env.example`](https://github.com/numerique-gouv/sites-conformes/blob/main/.env.example)
du dépôt fournit un modèle complet et commenté.

## Général et sécurité

| Variable | Rôle | Défaut | Niveau |
| --- | --- | --- | --- |
| `SECRET_KEY` | Clé secrète de signature (sessions, mots de passe). À générer aléatoirement. | *(aucun)* | 🔴 |
| `DEBUG` | Mode débogage. **Toujours `False` en production.** | `False` | 🔴 |
| `ALLOWED_HOSTS` | Domaines autorisés à servir le site, séparés par des virgules. | `127.0.0.1,.localhost` | 🔴 |
| `DATABASE_URL` | Adresse de connexion à la base PostgreSQL. Rempli automatiquement sur Scalingo. | *(aucun, obligatoire)* | 🔴 |
| `AUTH_PASSWORD_MINIMUM_LENGTH` | Longueur minimale des mots de passe des comptes. | `15` | ⚪ |
| `SF_CSP_MODE` | Politique de sécurité du contenu (CSP) du site public : `off`, `report-only` (observation) ou `enforce` (appliquée). Voir [CSP](csp) ci-dessous. | `off` | ⚪ |
| `SF_CSP_REPORT_URI` | Adresse à laquelle les navigateurs envoient les rapports de violation. | *(vide)* | ⚪ |
| `SF_CSP_SCRIPT_ORIGINS` | Origines des scripts externes autorisés, séparées par des virgules (ex. `https://stats.mon-domaine.gouv.fr`). | *(vide)* | ⚪ |
| `WAGTAIL_2FA_REQUIRED` | Force l’activation de l’authentification à deux facteurs. Voir {doc}`../fonctionnalites/2fa`. | `False` | ⚪ |

(csp)=

### Politique de sécurité du contenu (CSP)

Une CSP indique au navigateur quels scripts, styles, images et cadres une page a
le droit de charger. `SF_CSP_MODE` prend trois valeurs :

- `off` : aucune politique n’est envoyée ;
- `report-only` : la politique est envoyée en mode **observation**
  (`Content-Security-Policy-Report-Only`). Rien n’est bloqué, mais chaque écart
  est signalé dans la console du navigateur et, si `SF_CSP_REPORT_URI` est
  renseigné, envoyé à cette adresse. Sentry en fournit une dans les réglages du
  projet (*Security Headers*) ;
- `enforce` : la politique est **appliquée** (`Content-Security-Policy`) et le
  navigateur bloque ce qu’elle n’autorise pas. Les écarts sont signalés de la même
  façon.

L’administration n’est pas concernée : Wagtail utilise encore des scripts écrits
directement dans ses pages (voir [sa feuille de route sur les CSP](https://wagtail.org/blog/towards-strict-csp-support-via-gsoc-2025/)).

Des écarts sont attendus, car le site public utilise encore des scripts écrits
directement dans les pages : bandeau de cookies, boutons de partage, bandeau
d’information, filtres du catalogue et scripts personnalisés. Si un outil de
mesure d’audience est chargé depuis un autre domaine, ajoutez-le à
`SF_CSP_SCRIPT_ORIGINS`.

:::{warning}
En mode `enforce`, ces scripts sont bloqués : le bandeau de cookies, notamment,
ne fonctionne plus. Commencez par `report-only` et passez à `enforce` une fois
les rapports vides.
:::

:::{note}
Les rapports contiennent l’adresse de la page visitée : le service qui les reçoit
est à mentionner dans votre registre des traitements.
:::

## Domaine et URL

| Variable | Rôle | Défaut | Niveau |
| --- | --- | --- | --- |
| `HOST_URL` | Nom de domaine principal du site (sans `https://`). | `localhost` | 🔴 |
| `HOST_PROTO` | Protocole utilisé (`http` ou `https`). | `https` | 🟠 |
| `HOST_PORT` | Port, si différent du port standard. | *(vide)* | ⚪ |
| `WAGTAILADMIN_BASE_URL` | URL de base insérée dans les e-mails (liens de réinitialisation, notifications). Si vide, reconstruite à partir de `HOST_PROTO` + `HOST_URL`. | *(reconstruit)* | 🟠 |
| `CSRF_TRUSTED_ORIGINS` | Origines de confiance pour les formulaires, séparées par des virgules. Si vide, déduites de `ALLOWED_HOSTS`. | *(déduit)* | ⚪ |
| `USE_X_FORWARDED_HOST` | À activer si un proxy place le vrai domaine dans l’en-tête `X-Forwarded-Host`. | `False` | ⚪ |
| `USE_X_FORWARDED_PROTO` | À activer si un proxy (Nginx, CDN…) termine le HTTPS et transmet l’en-tête `X-Forwarded-Proto`. Sans cela, le site génère des adresses en `http`, par exemple le `redirect_uri` de ProConnect. Ne l’activez pas si le site est exposé sans proxy. Inutile sur Scalingo, où c’est déjà géré. | `False` | 🟠 |
| `FORCE_SCRIPT_NAME` | Préfixe d’URL si le site est servi sous un sous-chemin (ex. `/mon-site`). | *(vide)* | ⚪ |

## Stockage des fichiers (statiques et médias)

| Variable | Rôle | Défaut | Niveau |
| --- | --- | --- | --- |
| `MEDIA_ROOT` | Dossier local de stockage des médias (mode fichier). | *(racine du projet)* | 🟠 |
| `MEDIA_URL` | Préfixe d’URL des médias. | `medias/` (ou `db-storage/`) | ⚪ |
| `STATIC_URL` | Préfixe d’URL des fichiers statiques. | `static/` | ⚪ |
| `SF_USE_WHITENOISE` | Sert les fichiers statiques via WhiteNoise (pratique sans serveur web dédié). | `False` | 🟠 |
| `SF_USE_DB_STORAGE` | Stocke les médias dans la base PostgreSQL (utile sur PaaS sans disque ; déconseillé au-delà d’1 Go). Voir {doc}`../donnees/stockage-medias`. | `False` | 🟠 |
| `DATA_UPLOAD_MAX_MEMORY_SIZE` | Taille maximale des données de requête (formulaires, etc.), en octets. | `10485760` (10 Mo) | ⚪ |
| `FILE_UPLOAD_MAX_MEMORY_SIZE` | Taille au-delà de laquelle un fichier téléversé est écrit sur disque plutôt que gardé en mémoire, en octets. | `2621440` (2,5 Mo) | ⚪ |

## Stockage objet S3

:::{note}
Le stockage S3 s’active dès que `S3_HOST` est renseigné ;
il a alors la priorité sur les autres modes de stockage.
:::

| Variable | Rôle | Défaut | Niveau |
| --- | --- | --- | --- |
| `S3_HOST` | Adresse du service S3 (sans `https://`). Sa présence active le mode S3. | *(vide)* | 🟠 |
| `S3_BUCKET_NAME` | Nom du bucket (espace de stockage). | `set-bucket-name` | 🟠 |
| `S3_BUCKET_REGION` | Région du bucket. | `fr` | 🟠 |
| `S3_KEY_ID` | Identifiant d’accès. | `123` | 🟠 |
| `S3_KEY_SECRET` | Clé secrète d’accès. | `secret` | 🟠 |
| `S3_LOCATION` | Sous-dossier dans le bucket (permet de partager un bucket entre plusieurs sites). | *(vide)* | ⚪ |
| `S3_PROTOCOL` | Protocole de connexion au service S3. | `https` | ⚪ |
| `S3_PUBLIC_HOST` | Hôte public distinct de l’hôte interne (cas d’un MinIO derrière un proxy). | *(vide)* | ⚪ |
| `S3_PUBLIC_RENDITIONS` | Rend publics les rendus d’images (voir ci-dessous). | `False` | ⚪ |

### Rendus d’images publics

Par défaut, les fichiers du bucket sont privés et leurs URL sont signées :
elles expirent au bout d’une heure. C’est sans effet pour les visiteurs, car
chaque affichage de page génère de nouvelles URL, mais tout ce qui garde une
URL d’image plus longtemps tombe ensuite sur une erreur 403 : les aperçus de
partage sur les réseaux sociaux (`og:image`), qui récupèrent l’image plus tard,
ou un cache placé devant le site.

Avec `S3_PUBLIC_RENDITIONS=True`, les **rendus** d’images (les versions
redimensionnées, utilisées dans les pages et les aperçus de partage) sont
déposés en lecture publique (ACL `public-read`) et servis sans signature :
leurs URL n’expirent plus. Les images originales et les documents restent
privés et signés. Cette option ne nécessite pas de *bucket policy* : elle
fonctionne aussi chez les fournisseurs qui ne les gèrent pas, à condition
qu’ils acceptent les ACL par objet.

:::{warning}
Une fois l’option activée, toute personne qui connaît l’URL d’un rendu peut
l’afficher, y compris pour une image utilisée uniquement sur une page à accès
restreint.
:::

Les rendus déjà créés restent privés. Après avoir activé l’option, supprimez-les
pour qu’ils soient recréés en public à la prochaine visite :

```sh
python manage.py wagtail_update_image_renditions --purge-only
```

## Envoi d’e-mails

:::{note}
L’envoi d’e-mails ne s’active que si `DEFAULT_FROM_EMAIL` est renseigné.
:::

| Variable | Rôle | Défaut | Niveau |
| --- | --- | --- | --- |
| `DEFAULT_FROM_EMAIL` | Adresse d’expéditeur. Sa présence active la configuration e-mail. | *(vide)* | 🟠 |
| `EMAIL_BACKEND` | Moteur d’envoi d’e-mails. | `smtp.EmailBackend` | ⚪ |
| `EMAIL_HOST` | Serveur SMTP d’envoi. | *(aucun)* | 🟠 |
| `EMAIL_PORT` | Port du serveur SMTP. | *(aucun)* | 🟠 |
| `EMAIL_HOST_USER` | Identifiant SMTP. | *(aucun)* | 🟠 |
| `EMAIL_HOST_PASSWORD` | Mot de passe SMTP. | *(aucun)* | 🟠 |
| `EMAIL_USE_TLS` | Connexion sécurisée TLS. | *(aucun)* | 🟠 |
| `EMAIL_USE_SSL` | Connexion sécurisée SSL implicite. | *(aucun)* | ⚪ |
| `EMAIL_TIMEOUT` | Délai d’expiration en secondes. | `30` | ⚪ |
| `EMAIL_SSL_KEYFILE` | Fichier de clé PEM (si TLS/SSL). | *(aucun)* | ⚪ |
| `EMAIL_SSL_CERTFILE` | Fichier de certificat PEM (si TLS/SSL). | *(aucun)* | ⚪ |
| `WAGTAIL_PASSWORD_RESET_ENABLED` | Affiche le lien « mot de passe oublié ». | `False` | 🟠 |

## Connexion ProConnect (authentification de l’État)

:::{note}
Tout ce bloc n’est lu que si `PROCONNECT_ACTIVATED` vaut `True`.
`CLIENT_ID` et `CLIENT_SECRET` sont alors indispensables.
:::

| Variable | Rôle | Défaut | Niveau |
| --- | --- | --- | --- |
| `PROCONNECT_ACTIVATED` | Active la connexion via ProConnect. | `False` | 🟠 |
| `PROCONNECT_CLIENT_ID` | Identifiant client fourni par ProConnect. | *(vide)* | 🔴 (si activé) |
| `PROCONNECT_CLIENT_SECRET` | Secret client fourni par ProConnect. | *(vide)* | 🔴 (si activé) |
| `PROCONNECT_CREATE_USER` | Crée automatiquement le compte à la première connexion. | `True` | ⚪ |
| `PROCONNECT_SCOPES` | Périmètre des informations demandées. | `openid given_name usual_name email siret uid` | ⚪ |
| `PROCONNECT_SIGN_ALGO` | Algorithme de signature. | `RS256` | ⚪ |
| `PROCONNECT_DOMAIN` | Domaine du fournisseur ProConnect. | `fca.integ01.dev-agentconnect.fr` | 🟠 |
| `PROCONNECT_API_ROOT` | Racine de l’API ProConnect. | *(déduit du domaine)* | ⚪ |
| `PROCONNECT_USER_CREATION_FILTER` | Filtre restreignant les comptes créés (ex. par domaine e-mail). | *(vide)* | ⚪ |
| `SF_DISABLE_LOCAL_LOGIN` | Seul ProConnect permet de se connecter. Le formulaire identifiant/mot de passe, la réinitialisation et le changement de mot de passe sont désactivés. Les comptes créés dans l’admin n’ont pas de mot de passe : ils servent à autoriser à l’avance une connexion ProConnect par adresse e-mail. Avec la 2FA, l’envoi d’e-mails doit être configuré : voir {doc}`../fonctionnalites/2fa`. | `False` | ⚪ |
| `LASUITE_DOMAINE_API_KEY` | Clé API La Suite (intégration domaine). | *(vide)* | ⚪ |

## Affichage et divers

| Variable | Rôle | Défaut | Niveau |
| --- | --- | --- | --- |
| `SITE_NAME` | Nom du site affiché dans l’administration Wagtail. | `Sites Conformes` | 🟠 |
| `WAGTAIL_ALLOW_UNICODE_SLUGS` | Autorise les accents dans les slugs. `False` les retire à la génération. | `True` | ⚪ |
| `WAGTAILADMIN_PATH` | Adresse de la page d’administration. | `cms-admin/` | ⚪ |
| `SF_DISABLE_TUTORIALS` | Masque le panneau de tutoriels dans le back-office. | `False` | ⚪ |
| `SF_SCHEME_DEPENDENT_SVGS` | Adapte les SVG au thème clair/sombre. | `False` | ⚪ |
| `SF_NOINDEX` | Demande aux moteurs de recherche de ne pas indexer le site (en-tête `X-Robots-Tag: noindex, nofollow`). | `False` | ⚪ |
| `SF_PUBLIC_CACHE_MAX_AGE` | Durée (en secondes) pendant laquelle le navigateur et le CDN peuvent mettre en cache les pages vues par les visiteurs anonymes (en-tête `Cache-Control: public, max-age=…`, sans `Vary: Cookie`). Les réponses qui déposent un cookie (formulaires) et l’administration ne sont jamais mises en cache ; les visiteurs connectés reçoivent `Cache-Control: private`, mais peuvent voir la version anonyme servie par le CDN pendant cette durée. `0` désactive. | `0` | ⚪ |
| `WAGTAILDOCS_MAX_UPLOAD_SIZE` | Taille maximale des documents téléversés (en octets). | `10485760` (10 Mo) | ⚪ |
| `WAGTAILDOCS_EXTENSIONS` | Extensions de documents autorisées au téléversement, séparées par des virgules, sans point. La valeur remplace toute la liste. | `pdf,docx,odt,xlsx,ods,pptx,odp,csv,txt` | ⚪ |
| `DSFR_USE_INTEGRITY_CHECKSUMS` | Active les sommes de contrôle d’intégrité du DSFR (peut entrer en conflit avec WhiteNoise). | `False` | ⚪ |
| `DSFR_MARK_OPTIONAL_FIELDS` | Marque les champs optionnels (plutôt que les champs obligatoires) dans les formulaires DSFR. | `True` | ⚪ |
| `WAGTAIL_2FA_OTP_TOTP_NAME` | Nom affiché dans l’application d’authentification TOTP (Google Authenticator, etc.). | *(valeur de `SITE_NAME`)* | ⚪ |
| `SF_2FA_EMAIL_CODE_VALIDITY_DURATION` | Durée de validité (en secondes) du code envoyé par e-mail pour ajouter un appareil 2FA après une connexion ProConnect. Voir {doc}`../fonctionnalites/2fa`. | `900` | ⚪ |
| `SF_2FA_EMAIL_CODE_MAX_ATTEMPTS` | Nombre d’essais erronés au-delà duquel ce code est refusé. Voir {doc}`../fonctionnalites/2fa`. | `3` | ⚪ |
| `SEARCH_VIEW` | Chemin pointé vers une vue de résultats de recherche personnalisée (mode paquet). Voir {doc}`../paquet/recherche`. | `sites_conformes.core.views.SearchResultsView` | ⚪ |

## Notifications et mises à jour

Ces réglages pilotent le panneau de notifications et l’alerte "nouvelle
version disponible" du tableau de bord admin ; ils sont surtout utiles à
surcharger pour les forks du projet.

| Variable | Rôle | Défaut | Niveau |
| --- | --- | --- | --- |
| `NOTIFICATIONS_FILE_URL` | Adresse du fichier JSON listant les notifications affichées dans le tableau de bord admin. | `notifications.json` sur le dépôt `main` | ⚪ |
| `ADVERTISE_LATEST_VERSION` | Active la notification signalant qu’une nouvelle version est disponible. | `True` | ⚪ |
| `LATEST_RELEASE_URL` | Endpoint de l’API GitHub utilisé pour détecter la dernière version publiée. | API GitHub releases du dépôt | ⚪ |
| `RELEASES_URL` | Page de releases liée depuis la notification de nouvelle version. | Page releases GitHub du dépôt | ⚪ |

## Serveur applicatif (Gunicorn)

Ces réglages sont lus par `gunicorn.conf.py` à la racine du dépôt, chargé
automatiquement par Gunicorn quel que soit le mode de lancement (Procfile,
Docker, systemd, `just run_gunicorn`). Fonctionnement et effet sur la mémoire :
{doc}`gunicorn`.

| Variable | Rôle | Défaut | Niveau |
| --- | --- | --- | --- |
| `GUNICORN_WORKERS` | Nombre de processus. À défaut, `WEB_CONCURRENCY` (défini par Scalingo) est utilisé. | `2` | ⚪ |
| `GUNICORN_THREADS` | Nombre de threads par processus. | `1` | ⚪ |
| `GUNICORN_TIMEOUT` | Délai (en secondes) avant qu’un processus bloqué soit redémarré. | `120` | ⚪ |
| `GUNICORN_MAX_REQUESTS` | Nombre de requêtes traitées avant redémarrage d’un processus (limite les fuites mémoire). | `10000` | ⚪ |
| `GUNICORN_MAX_REQUESTS_JITTER` | Aléa ajouté à `GUNICORN_MAX_REQUESTS` pour étaler les redémarrages. | `2500` | ⚪ |

## Supervision des erreurs (Sentry)

Mode d’emploi complet : {doc}`sentry`.

| Variable | Rôle | Défaut | Niveau |
| --- | --- | --- | --- |
| `SENTRY_DSN` | Adresse du projet Sentry. Sa présence active la remontée d’erreurs. | *(vide)* | ⚪ |
| `SENTRY_ENVIRONMENT` | Nom de l’environnement signalé à Sentry. | `production` | ⚪ |
| `SENTRY_SEND_DEFAULT_PII` | Joint des données personnelles aux rapports (adresse IP, utilisateur connecté, cookies). Voir {doc}`sentry`. | `False` | ⚪ |
| `SENTRY_TRACES_SAMPLE_RATE` | Proportion des requêtes mesurées pour le suivi des performances (entre `0` et `1`, par exemple `0.1`). Non définie : suivi désactivé. Voir {doc}`sentry`. | *(vide)* | ⚪ |
| `SENTRY_USE_DEBUG_URL` | Active l’URL `/sentry-debug/`, qui déclenche volontairement une erreur pour tester Sentry. À désactiver après usage. | `False` | ⚪ |
