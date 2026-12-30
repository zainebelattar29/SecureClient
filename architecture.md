# Architecture et sécurité

## Flux principal

1. Le navigateur envoie une requête au service web Flask, exécuté avec Gunicorn.
2. L'application récupère les paramètres de connexion dans Vault selon une politique de lecture seule.
3. L'application communique avec MySQL pour traiter les données.
4. Les contrôles CSRF protègent les formulaires et requêtes concernés.

Docker Compose permet d'orchestrer les composants du laboratoire.

## Durcissement

| Contrôle démontré | Objectif |
| --- | --- |
| Utilisateur applicatif non-root | Limiter les privilèges du processus |
| no-new-privileges | Empêcher l'acquisition de nouveaux privilèges |
| cap_drop: ALL | Réduire les capacités Linux disponibles |
| Montage applicatif en lecture seule | Limiter les modifications du contenu monté |
| MySQL publié sur l'interface locale | Réduire l'exposition directe depuis le réseau |
| Politique Vault KV v2 en lecture seule | Appliquer le moindre privilège |
| Docker Secret pour le token d'accès | Éviter d'inscrire le token dans le code |
| Flask-WTF / CSRFProtect | Réduire le risque CSRF |

Les contrôles présentés réduisent le risque ; ils ne constituent pas à eux seuls une certification ou une garantie de sécurité.

## Validation des secrets

La démonstration a vérifié la connexion SQL avec les paramètres récupérés depuis Vault après mise à jour du secret versionné. Un second scénario, sur une base de test distincte, a validé les identifiants dynamiques et leur expiration.

## Audit de l'image

| Sévérité | Nombre lors du scan présenté |
| --- | ---: |
| Critical | 0 |
| High | 47 |
| Medium | 64 |
| Low | 72 |
| Unknown | 12 |
| Total | 195 |

Les résultats sont un instantané historique. Les vulnérabilités élevées restent à analyser et corriger ; un nouveau scan est requis après mise à jour des dépendances.

## Limites

Le projet a été démontré en laboratoire local. Le test Kubernetes indépendant ne constitue pas un déploiement Kubernetes de SecureClient. Les paramètres de production, les secrets, les fichiers de données et le code complet sont volontairement omis de cette présentation publique.
