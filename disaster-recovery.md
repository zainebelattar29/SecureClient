# Sauvegarde et plan de reprise d'activité

## Stratégie 3-2-1

L'objectif de la règle 3-2-1 est de conserver trois copies, réparties sur deux supports, avec au moins une copie hors site.

Le laboratoire met en œuvre les étapes suivantes :

1. Export SQL horodaté avec mysqldump, automatisé par le Planificateur de tâches Windows.
2. Contrôle que le fichier généré n'est pas vide et calcul de l'empreinte SHA-256.
3. Archivage à l'aide de 7-Zip avec chiffrement AES-256.
4. Copie de l'archive vers OneDrive et comparaison des empreintes locale et distante.

Cette architecture illustre une stratégie 3-2-1. Une validation stricte en production exige notamment de vérifier l'indépendance des supports, la rétention, la protection contre la suppression et la disponibilité des clés de récupération.

## Objectifs et résultats historiques

| Mesure | Valeur |
| --- | --- |
| RPO cible | 1 heure |
| RTO cible | 30 minutes |
| Restauration SQL dans une base de test | 44,7 s |
| Restauration SQL dans un environnement Docker isolé | 4,08 s |
| Test plus complet de reprise de service | 2 min 02 s |

Ces trois mesures correspondent à des périmètres de tests différents et ne sont pas des performances garanties.

## Critères de réussite du test complet

- MySQL en état healthy.
- Dashboard accessible avec un statut HTTP 200.
- Page Clients accessible avec un statut HTTP 200.
- Dix enregistrements clients présents après restauration.

Le test a été réalisé en environnement isolé. La restauration SQL et la disponibilité du service ont été démontrées ; une restauration de bout en bout depuis l'archive chiffrée distante n'est pas établie par ces résultats.

Aucune sauvegarde ni donnée client n'est distribuée dans ce dépôt.
