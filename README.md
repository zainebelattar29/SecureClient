# SecureClient

**Cloud Security · DevSecOps · Gestion des secrets · Continuité d'activité**

SecureClient est une application web de gestion des clients créée dans le cadre du Master IRISTI à la FST Settat. Le projet explore la défense en profondeur d'une application conteneurisée, de la gestion des secrets à la reprise après incident.

## Architecture

```mermaid
flowchart LR
    U["Navigateur"] -->|"HTTP · 8080"| A["Flask / Gunicorn"]
    A -->|"Lecture contrôlée"| V["HashiCorp Vault"]
    A -->|"Connexion SQL"| D["MySQL 8.4"]
    D --> B["Sauvegarde SQL"]
    B --> C["Archive chiffrée"]
    C --> O["Copie distante"]
    T["Trivy"] -. "Audit de l'image" .-> A
```

## Technologies

| Composant | Technologie |
| --- | --- |
| Interface | HTML, CSS, Jinja2 |
| Backend | Python, Flask, Gunicorn |
| Base de données | MySQL 8.4 |
| Conteneurisation | Docker, Docker Compose |
| Gestion des secrets | HashiCorp Vault, KV v2 et moteur Database |
| Audit des vulnérabilités | Trivy |
| Sauvegarde | PowerShell, mysqldump, 7-Zip, SHA-256, OneDrive |

## Défense en profondeur

- Application : protection CSRF avec Flask-WTF.
- Conteneurs : exécution non-root, suppression des capacités Linux et interdiction d'élévation des privilèges.
- Réseau : exposition MySQL limitée à l'interface locale, communication entre services via Docker.
- Secrets : accès Vault en lecture seule, token fourni par Docker Secret, renouvellement manuel démontré.
- Audit : analyse de l'image applicative avec Trivy.
- Données : sauvegardes SQL planifiées, archivage chiffré et contrôle d'intégrité.

## Résultats de la démonstration

| Indicateur | Résultat |
| --- | --- |
| RPO visé | 1 heure |
| RTO visé | 30 minutes |
| RTO mesuré | **2 min 02 s** |
| Validation de la reprise | MySQL healthy, Dashboard et Clients HTTP 200, 10 enregistrements restaurés |
| Audit Trivy | 195 vulnérabilités, dont 0 critique et 47 élevées |
| Identifiants dynamiques de démonstration | TTL 60 s|

## Prérequis

- Docker et Docker Compose
- Un service HashiCorp Vault configuré et accessible
- Un volume MySQL existant
- Des variables d'environnement configurées localement

Les mots de passe, tokens Vault, données clients et sauvegardes privées ne sont pas inclus dans ce dépôt pour des raisons de sécurité.

## Captures d'écran

### Dashboard
![Dashboard](screenshots/overview.png)

### Security Center
![Security Center](screenshots/security-center.png)

### Mesures de sécurité
![Security Hardening](screenshots/security-hardening.png)

### État des services
![Services](screenshots/service-status.png)

## Auteur

Projet académique réalisé par **Zaineb EL ATTAR**, Master IRISTI — FST Settat, Université Hassan Ier.

Encadrement : Pr. Abdelfattah Abassi.
