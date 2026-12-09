# Configurer le stockage S3

Les images et documents ajoutés au site doivent être rangés dans un stockage
durable. Sur Scalingo ou avec Docker, le disque est effacé à chaque mise à jour.
La solution recommandée est un stockage objet compatible S3, chez OVH,
Clever Cloud, Scaleway… (pour une alternative sans S3, voir
{doc}`../donnees/stockage-medias`).

Cette page explique comment configurer ce stockage, puis comment rendre
publics les rendus d’images, éventuellement sous votre propre nom de domaine.
Le détail de chaque variable se trouve dans la
{doc}`référence des variables d’environnement <variables-environnement>`.

## Configuration de base

Le stockage S3 s’active dès que `S3_HOST` est renseigné. Votre prestataire vous
fournit les cinq informations nécessaires :

| Variable | Valeur |
| --- | --- |
| `S3_HOST` | L’adresse du service, **sans** `https://` |
| `S3_BUCKET_NAME` | Le nom de votre bucket (votre espace de stockage) |
| `S3_BUCKET_REGION` | La région du bucket |
| `S3_KEY_ID` | L’identifiant d’accès |
| `S3_KEY_SECRET` | La clé secrète d’accès |

`S3_LOCATION`, facultative, range les fichiers dans un sous-dossier du bucket.
Elle permet de partager un même bucket entre plusieurs sites : utilisez alors
une valeur différente par site, par exemple le nom de l’application.

### Exemple : OVH

Pour un bucket `mon-site` créé dans la région Paris (`eu-west-par`) d’OVH
Public Cloud :

```sh
S3_HOST=s3.eu-west-par.io.cloud.ovh.net
S3_BUCKET_NAME=mon-site
S3_BUCKET_REGION=eu-west-par
S3_KEY_ID=identifiant-fourni-par-ovh
S3_KEY_SECRET=cle-secrete-fournie-par-ovh
S3_LOCATION=mon-site
```

Pour une autre région, remplacez `eu-west-par` à la fois dans `S3_HOST` et dans
`S3_BUCKET_REGION`.

### Exemple : Outscale

Pour un bucket `mon-site` dans la région `eu-west-2` d’Outscale Object
Storage (OOS) :

```sh
S3_HOST=oos.eu-west-2.outscale.com
S3_BUCKET_NAME=mon-site
S3_BUCKET_REGION=eu-west-2
S3_KEY_ID=access-key-fournie-par-outscale
S3_KEY_SECRET=secret-key-fournie-par-outscale
S3_LOCATION=mon-site
```

- La clé d’accès (*Access Key*) et la clé secrète (*Secret Key*) se créent
  dans l’interface Cockpit d’Outscale.
- Pour une autre région, remplacez `eu-west-2` à la fois dans `S3_HOST` et dans
  `S3_BUCKET_REGION`.
- Outscale accepte les ACL `public-read` et les deux formats d’adresse.
  `S3_PUBLIC_RENDITIONS=True` y fonctionne donc sans `S3_ADDRESSING_STYLE`.

Sur Scalingo, ces variables s’ajoutent dans l’onglet **« Environnement »** de
l’application (voir {doc}`scalingo`).

(s3-rendus-publics)=

## Rendus d’images publics

### Pourquoi rendre les rendus publics ?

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

### Format des adresses

Certains fournisseurs refusent les requêtes non signées au format
`hôte/bucket/fichier`. C’est le cas d’OVH pour les adresses en
`*.io.cloud.ovh.net`, qui répond alors `400 Bad Request`. Chez eux, ajoutez
`S3_ADDRESSING_STYLE=virtual` pour que les URL prennent la forme
`bucket.hôte/fichier`. Chez OVH, la configuration devient donc :

```sh
S3_PUBLIC_RENDITIONS=True
S3_ADDRESSING_STYLE=virtual
```

(s3-verifier-rendus)=

### Vérifier avant d’activer

La commande suivante dépose un fichier de test dans le stockage des rendus,
le télécharge sans authentification, puis le supprime. En cas d’échec, elle
indique la piste à suivre :

```sh
just check-public-renditions
```

Sur Scalingo, vous pouvez tester une configuration **avant** de l’activer pour
le site, en passant les variables au seul conteneur ponctuel :

```sh
scalingo --app mon-site run -e S3_PUBLIC_RENDITIONS=True -e S3_ADDRESSING_STYLE=virtual \
  just check-public-renditions
```

### Activer

1. Ajoutez les variables à l’application (sur Scalingo, l’application redémarre
   automatiquement).
2. Les rendus déjà créés restent privés. Supprimez-les pour qu’ils soient
   recréés en public à la prochaine visite :

   ```sh
   python manage.py wagtail_update_image_renditions --purge-only
   ```

   Sur Scalingo :

   ```sh
   scalingo --app mon-site run python manage.py wagtail_update_image_renditions --purge-only
   ```

3. Affichez une page avec des images : leurs adresses ne doivent plus contenir
   `X-Amz-Signature`.

Pour revenir en arrière, repassez `S3_PUBLIC_RENDITIONS` à `False` et relancez
la purge.

(s3-domaine-rendus)=

## Servir les rendus depuis votre propre nom de domaine

### Pourquoi utiliser votre propre domaine ?

Par défaut, les rendus publics sont servis depuis l’adresse du fournisseur,
par exemple `https://mon-site.s3.eu-west-par.io.cloud.ovh.net/...`. En les
servant depuis un domaine que vous contrôlez, par exemple
`medias.mon-site.gouv.fr` :

- les adresses des images, conservées par les réseaux sociaux ou par des
  caches, restent valables si vous changez de fournisseur S3 ;
- vous pouvez ajouter un cache et maîtriser sa durée ;
- les images sont servies depuis un domaine de votre organisation.

Le fournisseur S3 ne sait pas, seul, répondre en HTTPS sous votre nom de
domaine : il faut placer devant le bucket un service qui le fait (un
*load balancer*, un CDN ou un proxy inverse). Seuls les rendus passent par ce
domaine. Les images originales et les documents continuent d’utiliser l’adresse
du fournisseur, avec des URL signées.

### Ce que le service doit faire

Quel que soit le service choisi, il doit :

1. **répondre en HTTPS** sur votre domaine, avec un certificat valide ;
2. **relier la racine du domaine à la racine du bucket** : le rendu rangé sous
   `<S3_LOCATION>/images/photo.jpg` doit répondre à
   `https://medias.mon-site.gouv.fr/<S3_LOCATION>/images/photo.jpg` ;
3. **s’adresser au bucket avec le bon en-tête `Host`**, celui de l’adresse du
   bucket et non votre domaine. Chez OVH, il doit utiliser le format
   `bucket.hôte` (par exemple `mon-site.s3.eu-west-par.io.cloud.ovh.net`),
   sans quoi OVH répond `400 Bad Request`.

Le nom d’un rendu dépend de l’image et du format demandé : quand une image est
remplacée ou recadrée, Wagtail crée de nouveaux rendus sous d’autres noms. Les
rendus se prêtent donc bien à un cache de longue durée.

Une fois le service en place, indiquez le domaine, **sans** `https://` :

```sh
S3_PUBLIC_RENDITIONS=True
S3_PUBLIC_RENDITIONS_DOMAIN=medias.mon-site.gouv.fr
```

Si la valeur commence par `http://` ou `https://`, le site refuse de démarrer
et affiche l’erreur `sites_conformes_core.E002`.

Puis vérifiez avec `just check-public-renditions` (voir
{ref}`s3-verifier-rendus`) et purgez les rendus existants. En
cas d’échec, la commande indique la piste à suivre : un code 403 signale en
général un en-tête `Host` incorrect, un code 404 un problème de
correspondance entre la racine du domaine et celle du bucket.

`S3_ADDRESSING_STYLE` n’a plus d’effet sur l’adresse des rendus, puisque c’est
votre domaine qui est utilisé. Elle ne concerne alors que l’adresse des images
originales et des documents.

### Quelle solution choisir ?

| Situation | Solution conseillée |
| --- | --- |
| Votre bucket est chez OVH et vous n’avez pas de CDN | {ref}`OVHcloud Load Balancer <s3-ovh-load-balancer>` |
| Votre site est déjà protégé par Imperva | {ref}`Imperva <s3-imperva>` |
| Vous disposez déjà d’un CDN ou d’un serveur nginx | Configurez-le selon les trois règles ci-dessus |

(s3-ovh-load-balancer)=

### Avec OVHcloud Load Balancer

C’est la méthode documentée par OVH pour servir un bucket en HTTPS sous votre
propre domaine. Elle s’appuie sur l’hébergement de site statique du bucket et
convient bien aux rendus publics. C’est un service payant, facturé en plus du
stockage.

1. **Activez l’hébergement de site statique** sur le bucket, dans l’espace
   client OVH. Cela n’expose pas les fichiers privés : seuls les fichiers en
   lecture publique, comme les rendus, sont servis. Le bucket reçoit alors une
   adresse de site web de la forme
   `<bucket>.s3-website.<région>.io.cloud.ovh.net`.
2. **Commandez un Load Balancer** dans la même région.
3. **Ajoutez un certificat** pour `medias.mon-site.gouv.fr` : le Load Balancer
   peut en générer un avec Let’s Encrypt, ou vous pouvez importer le vôtre.
4. **Créez une ferme de serveurs** en HTTP sur le port 80, pointant vers
   l’adresse de site web du bucket.
5. **Créez un frontend** HTTPS sur le port 443 avec ce certificat, relié à la
   ferme. Dans ses paramètres avancés, réécrivez l’en-tête `Host` avec l’adresse
   de site web du bucket.
6. **Faites pointer le domaine** vers l’adresse IP publique du Load Balancer
   (enregistrements DNS de type A).

Suivez le guide d’OVH,
[Activer HTTPS sur un site web statique en utilisant un domaine personnalisé](https://docs.ovhcloud.com/fr/guides/storage-and-backup/object-storage/s3-website-https),
qui détaille chaque écran.

:::{note}
Si le domaine renvoie vers le site commercial d’OVH au lieu de vos images,
l’en-tête `Host` envoyé au bucket est incorrect : vérifiez le paramètre de
l’étape 5.
:::

(s3-imperva)=

### Avec Imperva

Si votre site est déjà protégé par Imperva (Cloud WAF), vous pouvez y ajouter
le domaine des médias. Vous bénéficiez alors de son cache et de sa protection,
sans nouveau prestataire.

1. **Ajoutez un site** pour `medias.mon-site.gouv.fr` dans la console Imperva.
2. **Indiquez comme serveur d’origine** l’adresse du bucket, au format
   `bucket.hôte` (par exemple `mon-site.s3.eu-west-par.io.cloud.ovh.net`), en
   HTTPS sur le port 443.
3. **Réécrivez l’en-tête `Host`** des requêtes envoyées à l’origine avec cette
   même adresse, à l’aide d’une règle de réécriture d’en-tête. Sans cela,
   Imperva transmet `medias.mon-site.gouv.fr`, que le fournisseur S3 ne
   reconnaît pas.
4. **Faites pointer le domaine** vers Imperva, avec l’enregistrement DNS
   qu’indique la console. Imperva fournit le certificat HTTPS.
5. **Réglez le cache** : une longue durée convient aux rendus (voir
   ci-dessus).

L’emplacement exact de ces réglages dans la console Imperva peut varier selon
votre contrat : en cas de doute, rapprochez-vous de l’équipe qui administre
votre compte Imperva. Vérifiez ensuite le résultat avec
`just check-public-renditions`.
