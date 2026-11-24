# Sur Scalingo (ou PaaS) — 🟢 Débutant

Scalingo est le PaaS (Platform as a Service) utilisé par la DINUM pour déployer
Sites Conformes. **C’est la méthode la plus simple et la plus documentée**,
recommandée si vous n’avez pas d’équipe d’administration système :
la plateforme gère elle-même le serveur web, le système d’exploitation,
les mises à jour de sécurité de l’infrastructure, etc.

:::{tip}
**C’est quoi un PaaS ?** Le sigle veut dire « Platform as a Service »
(plateforme en tant que service). Concrètement, c’est un site web sur lequel
vous déposez votre application, et qui s’occupe de tout le reste (le serveur,
sa sécurité, sa maintenance) à votre place. Vous travaillez depuis votre
navigateur, sans jamais gérer de serveur vous-même.
:::

:::{warning}
**Une étape demande un petit outil à installer.** La quasi-totalité des
étapes se fait depuis le site de Scalingo, dans votre navigateur.
**Une seule étape** (l’initialisation du site, étape 4) nécessite un petit
logiciel gratuit appelé « CLI Scalingo ».
Pas d’inquiétude : la marche à suivre est détaillée le moment venu, et
si vous travaillez avec un collègue technique, c’est l’étape idéale à lui confier.
:::

## Prérequis

- Un compte Scalingo
- **Un compte GitHub** ayant accès au code de Sites Conformes (pour le récupérer).
Rapprochez-vous de l’équipe Sites Conformes pour cette étape qui vous indiquera
la marche à suivre (récupérer l’accès au répertoire GitHub ou créer un *fork*).
- **Un espace de stockage S3** (voir l’encart ci-dessous).
Ce n’est pas indispensable pour le tout premier essai,
mais le deviendra dès que vous ajouterez des images.

:::{tip}
**C’est quoi un stockage S3 ?** C’est un espace en ligne, chez un autre
prestataire (OVH ou CleverCloud par exemple), où sont rangées les images
et les documents que vous mettrez sur votre site.
Sur Scalingo, ces fichiers ne peuvent pas rester sur le serveur du site :
sans S3, les images ajoutées disparaîtraient à la prochaine mise à jour.
On le configure à l’étape 2c.
:::

:::{tip}
Vous pouvez déployer en un clic via le bouton ci-dessous :

[![Déployer sur Scalingo](../_static/scalingo-deploy-button.svg)](https://dashboard.scalingo.com/create/app?source=https://github.com/numerique-gouv/sites-conformes#production)
:::

## Étape 1 — Créer l’application et sa base de données

Tout se passe dans votre navigateur, sur le tableau de bord Scalingo.

1. Connectez-vous à votre espace/tableau de bord Scalingo.
2. Cliquez sur « créez une app » et donnez-lui un nom (par exemple `mon-site`).
Ce nom servira aussi d’adresse de test, du type `mon-site.osc-fr1.scalingo.io`.
3. Une fois l’application créée, ajoutez-lui une base de données :
dans le menu de l’app, allez dans **« Addons »** (modules complémentaires),
choisissez **PostgreSQL**, puis l’offre **Starter – 512 Mo** (suffisante pour démarrer).

:::{tip}
**C’est quoi une base de données ?** C’est l’endroit où votre site range
toutes ses informations (les pages que vous créez, les comptes, les réglages).
PostgreSQL est le type de base de données utilisé par Sites Conformes.
Sur Scalingo, l’ajouter est aussi simple que d’activer une option.
:::

:::{tip}
**C’est quoi un « addon » ?** Un service supplémentaire que l’on branche à son
application en quelques clics, ici la base de données.
:::

:::{tip}
**Quelle configuration pour mon app ?** Si le site a très peu de trafic
(notamment pendant la période de création/rédaction avant mise en production),
un petit serveur suffit : sur Scalingo, Sites Conformes peut être déployé sur
les configurations les plus petites, en l’occurrence un
[container taille S](https://doc.scalingo.com/platform/internals/container-sizes)
et une base de données PostgreSQL [Starter - 512 Mo](https://scalingo.com/fr/databases/postgresql).
:::

## Étape 2 — Renseigner les réglages (variables d’environnement)

:::{tip}
**C’est quoi une « variable d’environnement » ?** C’est un réglage que l’on
donne à l’application sous forme de **nom + valeur**.
Par exemple, le réglage nommé `HOST_URL` reçoit comme valeur l’adresse de votre
site. L’application lit ces réglages au démarrage pour savoir comment se comporter.
:::

Les variables d’environnement se configurent depuis le tableau de bord de votre
application Scalingo, dans l’onglet **« Environnement »**.
Vous y verrez deux colonnes, une pour le **nom** du réglage et une pour sa
**valeur**. Pour chaque ligne du tableau ci-dessous, vous créez une entrée,
vous tapez le nom à gauche et la valeur à droite, puis vous enregistrez.

:::{seealso}
Liste complète de référence : tous les réglages possibles sont listés dans
[le fichier `.env.example`](https://github.com/numerique-gouv/sites-conformes/blob/main/.env.example)
du dépôt de Sites Conformes, et décrits un par un dans la
{doc}`référence des variables d’environnement <variables-environnement>`.
Vous n’avez pas à le copier : il sert juste de référence si vous cherchez le
nom exact d’un réglage ou sa valeur par défaut.
:::

:::{hint}
**Tous les réglages ne sont pas obligatoires.** Pour un premier déploiement,
seule la partie **a** ci-dessous est nécessaire.
Les parties b, c et d s’ajoutent plus tard, selon vos besoins.

Pour s’y retrouver :

- 🔴 **INDISPENSABLE** : sans ce réglage, le site ne démarre pas.
- 🟠 **RECOMMANDÉ** : nécessaire pour un site complet (e-mails, images), mais
pas pour un premier essai.
- ⚪ **OPTIONNEL** : seulement si vous avez un besoin précis.
:::

### a. Réglages principaux — 🔴 INDISPENSABLE

Créez ces réglages.
Le tableau indique exactement quoi taper dans la colonne « valeur » :

| Nom du réglage (à gauche) | Valeur à taper (à droite) ou exemple | À quoi ça sert ? |
| --- | --- | --- |
| 🔴 `HOST_URL` | Exemple : `test-sites-conformes.osc-fr1.scalingo.io` | le nom de domaine de l’URL principale de votre site. Remplacez-le par le domaine définitif dès qu’il est branché (voir {ref}`scalingo-domaine-definitif`) |
| 🔴 `ALLOWED_HOSTS` | Exemple : `test-sites-conformes.osc-fr1.scalingo.io,test-sites-conformes.numerique.gouv.fr` | le ou les domaines autorisés à accéder au site, séparés par des virgules s’il y en a plusieurs. On peut déjà entrer le domaine définitif si on le connaît |
| 🔴 `SECRET_KEY` | *(voir encart ci-dessous)* | clé secrète, par exemple générée dans un terminal (rapprochez-vous d’un utilisateur technique pour cette étape) |
| 🔴 `DATABASE_URL` | *(rempli automatiquement)* | Ce paramètre a normalement été rempli automatiquement par Scalingo à l’étape 1, vérifiez que c’est bien le cas |

:::{hint}
**Comment obtenir la valeur de `SECRET_KEY` ?**
Cette clé protège les connexions et les mots de passe de votre site.
Elle doit rester secrète et être **vraiment** tirée au hasard.
**N’utilisez pas un générateur de mot de passe trouvé sur internet** :
vous ne savez pas si le site garde une copie de votre clé,
ce qui compromettrait la sécurité de votre site.

La façon sûre de l’obtenir est de la faire fabriquer par votre application
elle-même, à l’étape 4 (qui utilise le petit outil « CLI »).
En attendant, vous pouvez :

- soit demander à un collègue technique de vous fournir une clé générée sur
sa machine ;
- soit revenir remplir ce réglage juste après l’étape 4, en utilisant la commande
indiquée là-bas.

Tant que `SECRET_KEY` n’est pas renseignée, le site ne démarrera pas.
C’est normal, vous la remplirez à l’étape 4.
:::

### b. Réglages pour l’envoi d’e-mails — 🟠 RECOMMANDÉ

Ces réglages permettent au site d’envoyer des e-mails (réinitialisation de mot
de passe, notification quand un formulaire est rempli).

Vous pouvez les laisser de côté pour un premier essai et y revenir ensuite.

Vous aurez besoin des informations de connexion d’un service d’envoi d’e-mails
(fournies par votre service informatique ou un prestataire).

| Nom du réglage (à gauche) | Valeur à taper (à droite) ou exemple | À quoi ça sert ? |
| --- | --- | --- |
| `DEFAULT_FROM_EMAIL` | | L’adresse qui apparaîtra comme expéditeur des e-mails.<br>Si ce réglage est absent ou vide, le reste des réglages concernant les e-mails sera ignoré. |
| `EMAIL_HOST` | | L’adresse du serveur d’envoi (fournie par votre prestataire e-mail) |
| `EMAIL_PORT` | | le port à utiliser pour le serveur SMTP défini dans le paramètre précédent |
| `EMAIL_HOST_USER` | | le nom d’utilisateur à utiliser pour le serveur SMTP défini dans `EMAIL_HOST`. S’il est vide, Django ne tente pas de s’authentifier. |
| `EMAIL_HOST_PASSWORD` | | le mot de passe du compte défini dans le paramètre précédent |
| `EMAIL_USE_TLS` | `True` (recommandé) / `False` | indique si une connexion TLS (sécurisée) doit être utilisée pour le dialogue avec le serveur SMTP |
| `EMAIL_USE_SSL` | `True` / `False` | indique si une connexion TLS implicite (sécurisée) doit être utilisée pour le dialogue avec le serveur SMTP |
| `EMAIL_TIMEOUT` | `30` (ne doit pas être mis à 0 !) | définit un délai d’expiration en secondes pour des opérations bloquantes telles que la tentative de connexion |
| `EMAIL_SSL_KEYFILE` | | si `EMAIL_USE_SSL` ou `EMAIL_USE_TLS` valent `True`, vous pouvez définir de manière facultative le chemin vers un fichier de clé privée de type PEM à utiliser pour la connexion SSL |
| `WAGTAIL_PASSWORD_RESET_ENABLED` | `True` | active le lien « mot de passe oublié » |

:::{tip}
Ces réglages très techniques sont généralement fournis clés en main par votre
service informatique ou votre prestataire de messagerie.
Recopiez simplement les valeurs qu’ils vous donnent.
:::

Voir aussi les documentations de
[Django](https://docs.djangoproject.com/fr/5.0/topics/email/) et
[Wagtail](https://docs.wagtail.org/en/stable/reference/settings.html#wagtail-password-reset-enabled).

### c. Paramètres pour le stockage objet — 🟠 RECOMMANDÉ

À configurer dès que vous commencez à ajouter des images ou des documents au
site (sinon ils disparaîtraient à la mise à jour suivante).
Il vous faut d’abord un espace S3 chez un prestataire (OVH, CleverCloud…),
qui vous fournira les cinq informations ci-dessous.

- Configurez un object storage S3, chez CleverCloud ou OVH par exemple.
- Ajoutez les variables d’environnement suivantes à votre application Scalingo :

| Nom du réglage (à gauche) | Valeur à taper (à droite) ou exemple | À quoi ça sert ? |
| --- | --- | --- |
| `S3_BUCKET_NAME` | généralement le nom de l’app — fournie par votre prestataire | Le nom de votre espace de stockage |
| `S3_BUCKET_REGION` | `eu-west-3` — fournie par votre prestataire | La région indiquée par votre prestataire |
| `S3_HOST` | fournie par votre prestataire | L’adresse du service, **sans** `https://` |
| `S3_KEY_ID` | clé d’identifiant unique — fournie par votre prestataire | L’identifiant d’accès fourni par le prestataire |
| `S3_KEY_SECRET` | clé secrète — fournie par votre prestataire | La clé secrète d’accès fournie par le prestataire |
| ⚪ `S3_LOCATION` | | optionnel, permet de partager un même S3 pour plusieurs sites |

:::{tip}
**C’est quoi un « bucket » ?** C’est simplement le nom technique d’un espace de
rangement S3 (littéralement un « seau »). Votre prestataire vous fait en créer
un et vous donne son nom et deux clés d’accès, que vous recopiez ici.
:::

Le paramètre `S3_LOCATION` est optionnel mais permet de partager le bucket S3
avec plusieurs installations de Sites Conformes. Il est recommandé d’utiliser
le nom de l’app comme valeur (ici `test-sites-conformes`).

Une alternative au S3 est le stockage des médias directement en base PostgreSQL,
voir {doc}`../donnees/stockage-medias`.

### d. Paramètres supplémentaires — ⚪ OPTIONNEL

À ne toucher que si vous avez un besoin particulier ; sinon, ignorez cette partie.

| Nom du réglage (à gauche) | Valeur à taper (à droite) ou exemple | À quoi ça sert ? |
| --- | --- | --- |
| `WAGTAILADMIN_PATH` | par défaut : `cms-admin/` | permet de définir l’adresse d’accès au back-office |
| `SF_USE_WHITENOISE` | par défaut : `0` (False) / `1` (True) | active ou non l’usage de [WhiteNoise](https://whitenoise.readthedocs.io/en/latest/), laisser tel quel sauf cas spéciaux |
| `SF_DISABLE_TUTORIALS` | par défaut : `True` | permet de désactiver le panel des tutoriels sur la page d’accueil du back-office |
| `PROCONNECT_ACTIVATED` | par défaut : `False` | active ProConnect |

## Étape 3 — Récupérer le code du site

Toujours dans votre navigateur, sur le tableau de bord de votre app :

1. Ouvrez l’onglet **« Deploy »** (déploiement).
2. Dans la partie « connexion à un dépôt de code », reliez votre compte
**GitHub**, puis sélectionnez le dépôt de Sites Conformes.
3. Choisissez la branche à déployer : `production`
(c’est la version stable, prévue pour les sites en service).
4. Lancez le déploiement.

    :::{tip}
    **Si vous n’avez pas accès au dépôt** : créez-en une copie personnelle
    gratuite en cliquant sur « Fork » sur la [page GitHub du projet](https://github.com/numerique-gouv/sites-conformes),
    puis reliez cette copie à Scalingo. Un « fork » est simplement votre
    exemplaire personnel du code.
    **Attention** : pour bénéficier régulièrement des mises à jour,
    il est nécessaire de mettre à jour votre fork lorsqu’une nouvelle version de
    Sites Conformes est publiée.
    :::

    :::{tip}
    **C’est quoi un « dépôt » et une « branche » ?**
    Le *dépôt* est l’endroit où est rangé le code du logiciel Sites Conformes
    sur GitHub.
    Une *branche* est une version de ce code : la branche `production` est la
    version finie et testée, celle qu’on installe pour un vrai site.
    :::

## Étape 4 — Mettre le site en route (initialisation)

C’est la seule étape qui demande le petit outil « CLI Scalingo ».
Elle ne se fait qu’**une fois**, à la première installation.

:::{tip}
**C’est quoi la « CLI » ?** Le sigle signifie « Command Line Interface »
(interface en ligne de commande). C’est un petit outil gratuit que vous
installez sur votre ordinateur, et dans lequel vous tapez des commandes pour
piloter votre application Scalingo.

Pour cette étape, vous n’aurez qu’à **copier-coller** les commandes ci-dessous,
sans rien avoir à comprendre ni inventer.
:::

:::{note}
**Vous préférez ne pas toucher au terminal ?** Cette étape est la candidate
idéale à confier à un collègue technique, à votre service informatique,
ou à l’équipe de Sites Conformes.
Une fois faite, vous reprenez la main entièrement dans le navigateur.
:::

**a. Installer le CLI** en suivant la page officielle
(instructions pour Windows, Mac et Linux) :
<https://doc.scalingo.com/platform/cli/start>. Vous vous y connecterez ensuite
avec votre compte Scalingo.

**b. Générer la clé secrète** (celle de l’étape 2a) en copiant-collant cette
commande, après avoir remplacé `mon-site` par le nom de votre application :

```sh
scalingo -a mon-site run 'python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"'
```

Une longue suite de 50 caractères s’affiche : copiez-la, retournez dans l’onglet
« Environment » (étape 2) et collez-la comme valeur de `SECRET_KEY`.

**c. Créer votre compte administrateur** (celui qui vous permettra de vous
connecter pour gérer le site) :

```sh
APP_NAME=test-sites-conformes
scalingo -a ${APP_NAME} run python manage.py createsuperuser
```

L’outil vous demandera de choisir un identifiant et un mot de passe. Notez-les
soigneusement : ce sont vos accès à l’administration du site.

Initialiser le contenu du site en faisant passer ces commandes via la CLI Scalingo:

```sh
scalingo -a ${APP_NAME} run python manage.py migrate
scalingo -a ${APP_NAME} run 'python manage.py collectstatic --noinput --ignore="*.sass"'
scalingo -a ${APP_NAME} run python manage.py set_config
scalingo -a ${APP_NAME} run python manage.py import_dsfr_pictograms
scalingo -a ${APP_NAME} run python manage.py create_starter_pages
```

:::{tip}
**Et les autres commandes de mise en route ?** Le remplissage initial du site
(création des premières pages, préparation de la recherche, etc.) est lancé
**automatiquement** par Scalingo après chaque déploiement. Vous n’avez donc
normalement que les commandes ci-dessus à exécuter vous-même. Si jamais une
commande devait être relancée manuellement, elle se présenterait sous la même
forme : `scalingo -a mon-site run python manage.py <nom-de-la-commande>`.
Si la commande comporte des options (commençant par `-` ou `--`), mettez-la
entre guillemets pour que la CLI Scalingo ne les interprète pas :
`scalingo -a mon-site run "python manage.py <nom-de-la-commande> --option"`.
:::

Votre site est maintenant en ligne à l’adresse définie dans `HOST_URL`,
et son administration est accessible par défaut à l’adresse de votre site
suivie de `/cms-admin/`.

(scalingo-domaine-definitif)=

## Utiliser votre nom de domaine définitif

Au départ, le site est joignable à une adresse en `*.scalingo.io`. Quand votre
nom de domaine définitif (par exemple `mon-site.gouv.fr`) est prêt, suivez les
étapes ci-dessous (voir aussi {doc}`changer-nom-de-domaine` pour les explications
et les vérifications à faire ensuite) :

1. ajoutez-le dans le tableau de bord Scalingo, onglet **« Paramètres » →
   « Routage public »**, puis configurez le domaine en suivant la
   [documentation de Scalingo](https://doc.scalingo.com/platform/app/domain) ;
2. ajoutez-le à `ALLOWED_HOSTS` (vous pouvez garder l’adresse `*.scalingo.io`
   à côté, séparée par une virgule) ;
3. **remplacez la valeur de `HOST_URL`** par ce domaine (nom de domaine seul, sans
   `https://`) ;
4. répercutez le domaine en base de données :

```sh
scalingo -a ${APP_NAME} run python manage.py set_config
```

:::{warning}
Si `HOST_URL` contient toujours l’adresse `*.scalingo.io`, les liens générés par
le site l’utiliseront encore : e-mails de réinitialisation de mot de passe et de
notification, plan du site, adresses absolues des pages…
:::

(scalingo-plusieurs-sites)=

### Plusieurs sites sur la même application

Pour servir plusieurs sites depuis la même application (voir
{doc}`../fonctionnalites/multisite`), ajoutez le domaine de chaque site dans
**« Routage public »** et dans `ALLOWED_HOSTS`.

Ne définissez pas de **domaine canonique** (l’étoile à côté d’un domaine, dans
**« Routage public »**) : Scalingo redirigerait tous les autres domaines vers
lui, et un seul site resterait joignable. Pour en retirer un :

```sh
scalingo -a ${APP_NAME} unset-canonical-domain
```

Pour créer un site (voir {ref}`la commande create_site <multisite-creer-un-site>`),
puis redémarrer l’application pour qu’elle le prenne en compte :

```sh
scalingo -a ${APP_NAME} run 'just create-site --hostname site-c.example.org --name "Site C" --locales fr,en'
scalingo -a ${APP_NAME} restart
```

Les guillemets simples autour de la commande gardent « Site C » en un seul
argument.

## Indexation des contenus

Les contenus des pages sont indexés pour permettre la recherche sur le site, par
la commande `update_index` (cf. la [documentation de Wagtail](https://docs.wagtail.org/en/stable/topics/search/indexing.html)).

Sur Scalingo, cette commande est
**lancée automatiquement après chaque déploiement** :
vous n’avez rien à faire pour que la recherche fonctionne.

Il est toutefois recommandé de programmer une **réindexation hebdomadaire**,
pour corriger d’éventuels écarts entre l’index et les contenus.
Le dépôt fournit un fichier `cron.json.example` prêt à l’emploi :

```json
{
  "jobs": [
    {
      "command": "0 3 * * SUN python manage.py update_index"
    }
  ]
}
```

Renommez-le en `cron.json` à la racine du projet et redéployez :
Scalingo lancera la réindexation chaque dimanche à 3 h du matin.
Voir la [documentation du planificateur Scalingo](https://doc.scalingo.com/platform/app/task-scheduling/scalingo-scheduler).

## Mise à jour

La mise à jour est presque entièrement automatique et se fait dans le navigateur.

- **Si le déploiement automatique est activé**
(le plus courant : la branche `production` est reliée à votre app), il n’y a
**rien à faire** : à chaque nouvelle version du logiciel, Scalingo redéploie
tout seul et lance automatiquement les opérations techniques nécessaires.

:::{warning}
 **Si votre app est reliée à un fork**
 (une copie personnelle du dépôt officiel, voir l’étape 3),
 pensez à **mettre ce fork à jour régulièrement** depuis GitHub.
 Scalingo déploie le code de *votre* fork, pas celui du dépôt officiel :
 tant que le fork n’est pas synchronisé, vous ne recevez aucune nouvelle version,
 même avec le déploiement automatique activé. Sur la page GitHub de votre fork,
 le bouton **« Sync fork »** récupère les dernières modifications du dépôt
 d’origine ; le déploiement Scalingo se déclenche ensuite
 (automatiquement ou manuellement selon votre réglage).
:::

- **Si le déploiement est manuel** :
retournez dans l’onglet **« Deploy »** et cliquez pour relancer un déploiement
de la branche `production`.

:::{tip}
**Et mes données pendant la mise à jour ?** Vos contenus (pages, images, comptes)
sont conservés : ils sont rangés dans la base de données et le stockage S3,
qui ne sont pas touchés par une mise à jour du code.
:::

:::{important}
**Sauvegardes** : sur Scalingo, la base de données PostgreSQL est sauvegardée
automatiquement par la plateforme. Vous pouvez consulter et télécharger ces
sauvegardes depuis l’interface de l’addon PostgreSQL, dans votre navigateur.
Voir aussi {doc}`../donnees/sauvegarde-restauration`.
:::

## Revenir à une version précédente

:::{important}
Ce script est encore expérimental, si vous rencontrez des problèmes,
remontez-les nous.
:::

Si une mise à jour pose problème, la recette `just scalingo-rollback` remet
l’application dans l’état d’une sauvegarde de la base de données,
et redéploie le code d’une version donnée :

```sh
just scalingo-rollback <nom-de-l-app> [région] [version]
# par exemple :
just scalingo-rollback mon-site - v4.2.0
```

La version est un tag, une branche ou un commit du dépôt. Par défaut, c’est le code
du dernier déploiement réussi avant la sauvegarde choisie : un code plus ancien
peut ne pas savoir lire le contenu de la sauvegarde. La région est par défaut
celle de la variable `PROD_REGION` si elle est définie, `osc-fr1` sinon
(`osc-secnum-fr1` pour la région SecNumCloud) ;
`-` permet de garder cette valeur par défaut tout en précisant une version.

Le script, qui nécessite la CLI Scalingo, `psql`, `pg_restore`
et la variable `BACKUP_DIR` (voir {doc}`../donnees/sauvegarde-restauration`) :

1. liste les derniers déploiements et les sauvegardes disponibles,
et vous demande laquelle restaurer ;
2. télécharge cette sauvegarde et repère les tables créées depuis
(par des migrations plus récentes), qui seront supprimées ;
3. après confirmation, crée une sauvegarde de sécurité de l’état actuel,
arrête les conteneurs web, restaure la sauvegarde, redéploie la version
demandée puis relance les conteneurs.

:::{warning}
Les modifications de contenu faites depuis la sauvegarde choisie sont perdues.
Si le déploiement automatique depuis GitHub est activé,
le prochain push sur la branche liée redéploiera le code correspondant.
:::
