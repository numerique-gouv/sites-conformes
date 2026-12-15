# Flux réseau et pare-feu

Cette page liste les communications dont une instance de Sites Conformes a besoin.
Elle sert de base pour écrire vos règles de pare-feu : **autorisez ces flux et
bloquez le reste**. Les flux marqués « si activé » ne concernent que les instances
qui utilisent la fonctionnalité.

## Flux entrants

| Source | Destination | Port | Usage |
| --- | --- | --- | --- |
| Internet | Serveur web ou routeur | 443/TCP (HTTPS) | Site public, administration et API de contenu (`/api/v2/`) |
| Internet | Serveur web ou routeur | 80/TCP (HTTP) | Redirection vers le HTTPS, validation des certificats Let’s Encrypt |
| Postes d’administration | Serveur | 22/TCP (SSH) | Administration du serveur (hors PaaS) |

Les autres ports doivent rester fermés depuis Internet, en particulier ceux de
Gunicorn (8000 par défaut) et de PostgreSQL (5432).

:::{tip}
Si seuls vos agents accèdent à l’administration, vous pouvez restreindre son
adresse (`/cms-admin/` par défaut, voir `WAGTAILADMIN_PATH`) aux adresses IP de
votre réseau dans la configuration du serveur web.
:::

## Flux internes

| Source | Destination | Port | Usage |
| --- | --- | --- | --- |
| Serveur web | Gunicorn | socket Unix, ou 8000/TCP | Transmission des requêtes à l’application |
| Application | PostgreSQL | 5432/TCP | Base de données |

Si la base de données est sur une autre machine, placez-la dans un réseau privé,
n’autorisez que l’adresse de l’application et imposez le chiffrement en ajoutant
`?sslmode=require` à `DATABASE_URL`.

## Flux sortants de l’application

| Destination | Port | Usage | Quand |
| --- | --- | --- | --- |
| Service S3 (`S3_HOST`) | 443/TCP | Stockage des médias | si activé |
| Serveur SMTP (`EMAIL_HOST`) | 587/TCP (STARTTLS) ou 465/TCP (TLS) | Envoi des e-mails | si activé |
| ProConnect (`PROCONNECT_DOMAIN`) | 443/TCP | Authentification des agents | si activé |
| `domaines-lasuite.numerique.gouv.fr` | 443/TCP | Import des domaines autorisés (`import_domain_whitelist`) | si activé |
| Sentry (hôte de `SENTRY_DSN`) | 443/TCP | Remontée des erreurs | si activé |
| `raw.githubusercontent.com` | 443/TCP | Notifications du tableau de bord (`NOTIFICATIONS_FILE_URL`) | administration |
| `api.github.com` | 443/TCP | Détection des nouvelles versions (`LATEST_RELEASE_URL`) | administration, sauf si `ADVERTISE_LATEST_VERSION=False` |
| `sites.beta.gouv.fr` | 443/TCP | Tutoriels du tableau de bord | administration, sauf si `SF_DISABLE_TUTORIALS=True` |
| Plateformes vidéo et autres fournisseurs [oEmbed](https://docs.wagtail.org/en/stable/advanced_topics/embeds.html) | 443/TCP | Récupération du code d’intégration lors de l’ajout d’un contenu externe dans un texte | édition |
| Serveur DNS | 53/UDP et TCP | Résolution des noms | toujours |

Si les flux « administration » et « édition » sont bloqués, le site public
fonctionne normalement : seuls le panneau ou l’ajout concernés sont indisponibles.

## Flux sortants du serveur pour l’installation et les mises à jour

| Destination | Port | Usage |
| --- | --- | --- |
| `github.com` | 443/TCP | Récupération du code |
| `pypi.org`, `files.pythonhosted.org` | 443/TCP | Dépendances Python |
| Dépôts du système d’exploitation | 80/TCP ou 443/TCP | Mises à jour du système |
| Let’s Encrypt (`acme-v02.api.letsencrypt.org`) | 443/TCP | Renouvellement des certificats |

Ces flux ne sont nécessaires que pendant ces opérations. Si votre réseau interdit
ces accès, passez par un miroir interne ou un proxy.

## Flux du navigateur des visiteurs

Ces requêtes partent du poste des visiteurs, et non du serveur : un pare-feu placé
devant l’application ne les voit pas.

| Destination | Usage | Quand |
| --- | --- | --- |
| Service S3 (`S3_HOST` ou `S3_PUBLIC_HOST`) | Affichage des médias | si activé |
| Outil de mesure d’audience | Statistiques de visite | si ajouté dans les scripts personnalisés |
| Sites intégrés dans les pages (vidéos, cartes, formulaires…) | Contenu externe | selon les pages |

## Selon l’hébergement

- **Scalingo** : la plateforme n’expose que les ports 80 et 443, et gère le
  pare-feu. Consultez sa documentation pour savoir si les flux sortants peuvent
  y être filtrés.
- **Serveur Linux** : exemple avec `ufw`, en adaptant `192.0.2.0/24` à votre
  réseau d’administration.

  ```sh
  sudo ufw default deny incoming
  sudo ufw allow from 192.0.2.0/24 to any port 22 proto tcp
  sudo ufw allow 80/tcp
  sudo ufw allow 443/tcp
  sudo ufw enable
  ```

  :::{warning}
  Vérifiez que la règle SSH correspond à votre adresse avant `ufw enable`, sous
  peine de perdre l’accès au serveur.
  :::

  Pour filtrer aussi les flux sortants, la plupart des destinations ci-dessus
  n’ont pas d’adresse IP fixe : un proxy sortant qui filtre par nom de domaine est
  plus adapté que des règles par adresse.
- **Docker** : les ports publiés par Docker contournent les règles `ufw`. Le
  `docker-compose.yml` fourni publie celui de l’application et celui de
  PostgreSQL : en production, retirez ce dernier ou liez-le à `127.0.0.1`.
