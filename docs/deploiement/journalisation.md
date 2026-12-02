# Journalisation

L’application écrit ses journaux sur la sortie d’erreur standard. C’est
l’hébergement qui les collecte et les conserve : onglet **Logs** sur Scalingo,
`journalctl -u sites-conformes` sur un serveur Linux, `docker compose logs` avec
Docker.

## Événements de sécurité

Ils sont écrits par le journal `sites_conformes.security`, une ligne par
événement :

| Événement | Contenu |
| --- | --- |
| `event=login` | Connexion réussie, par mot de passe ou par ProConnect. |
| `event=logout` | Déconnexion. |
| `event=login_failed` | Échec de connexion. `user=unknown` si l’identifiant n’existe pas. |
| `event=admin_action` | Création, modification ou suppression dans l’administration, hors pages : utilisateurs, groupes, paramètres, extraits… |

Exemple :

```text
2026-12-02 11:42:10,512 WARNING sites_conformes.security event=login_failed user=12 ip=10.0.0.1 forwarded_for='192.0.2.10'
```

- `user` est l’identifiant numérique du compte, visible dans l’adresse de sa page
  de modification dans l’administration. Ni le nom, ni l’adresse e-mail, ni
  l’identifiant saisi ne sont journalisés.
- `ip` est l’adresse de la machine qui joint l’application : derrière un proxy,
  c’est celle du proxy.
- `forwarded_for` est l’en-tête `X-Forwarded-For` reçu. Son début peut être
  falsifié par le client : seules les adresses ajoutées par vos propres proxys,
  à la fin, sont fiables.

Les actions sur les pages ne sont pas reprises ici : elles figurent dans
l’historique de chaque page et dans **Rapports → Historique du site**.

## Autres événements

Les avertissements et erreurs de Django sont aussi journalisés, notamment les
accès refusés (403), les échecs de vérification CSRF et les requêtes suspectes.
Les erreurs 404 sont ignorées, car elles figurent déjà dans les journaux d’accès
du serveur web.

## Conservation et données personnelles

Ces journaux contiennent des adresses IP, qui sont des données personnelles. La
CNIL recommande de conserver les journaux entre six mois et un an. Vérifiez la
durée appliquée par votre hébergeur, limitez l’accès aux journaux aux personnes
habilitées et mentionnez-les dans votre registre des traitements.

Les événements de sécurité ne sont pas transmis à Sentry.

## Utilisation comme paquet

Les événements sont émis sans configuration. Pour les écrire, déclarez le journal
`sites_conformes.security` au niveau `INFO` dans le réglage `LOGGING` du projet
hôte : le `config/settings.py` du dépôt peut servir de modèle.
