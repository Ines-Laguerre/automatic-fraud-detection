# Automatic Fraud Detection

Pipeline de données qui collecte des paiements en temps réel, les valide, les fait évaluer par un modèle de détection de fraude et les stocke, avec deux usages métier :

- être averti dès qu'une fraude est détectée ;
- consulter chaque matin les paiements et les fraudes de la veille.

Projet en cours de construction. L'architecture retenue repose sur Airflow (orchestration), PostgreSQL (stockage) et Streamlit (consultation).

## Sources de données

- **API temps réel** : `GET https://sdacelo-real-time-fraud-detection.hf.space/current-transactions`, une transaction par appel, limitée à 5 appels par minute.
- **Dataset d'entraînement** : `fraudTest.csv` (555 719 transactions labellisées), fourni avec l'énoncé. Il contient des données personnelles et n'est pas versionné.

## Installation

Prérequis : [uv](https://docs.astral.sh/uv/) et Python 3.12.

```bash
uv sync
uv run nbstripout --install
```

La seconde commande installe un filtre git local qui retire les sorties des notebooks à chaque commit, pour ne jamais publier de données issues du dataset.

Placer ensuite le dataset dans `data/raw/fraudTest.csv` (le dossier `data/` est ignoré par git).

## Démarrer l'infrastructure

Prérequis : Colima, la CLI Docker et le plugin `docker compose` (sans Docker Desktop).

```bash
brew install colima docker docker-compose
colima start --cpu 2 --memory 4 --disk 20
```

Si `docker compose` n'est pas reconnu, ajouter le dossier du plugin dans `~/.docker/config.json` :
`"cliPluginsExtraDirs": ["/opt/homebrew/lib/docker/cli-plugins"]`.

Configuration : copier `.env.example` en `.env` et choisir un mot de passe PostgreSQL (lettres et chiffres). Le mot de passe est enregistré au premier démarrage : le changer ensuite impose de recréer le volume.

Le modèle doit avoir été produit au préalable (voir « Entraîner le modèle ») : `models/` est monté en lecture seule dans le conteneur Airflow.

```bash
docker compose build
docker compose up -d
```

Services :

- `postgres` (PostgreSQL 18) : base `airflow` pour les métadonnées d'Airflow, base `fraud` pour les données du pipeline, créée au premier démarrage ;
- `airflow` (Airflow 3.4, mode standalone, LocalExecutor) : interface sur http://localhost:8080 ;
- `streamlit` : tableau de bord sur http://localhost:8501.

Le compte `admin` est créé par Airflow, avec un mot de passe généré :

```bash
docker compose exec airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated
```

Le DAG `smoke_test`, déclenché à la main, vérifie la connexion à la base `fraud` et le chargement du modèle.

Le code (`src/`) et les DAGs (`dags/`) sont copiés dans l'image : après une modification, reconstruire puis redémarrer avec `docker compose build && docker compose up -d`. Le conteneur étant recréé, un nouveau mot de passe `admin` est généré.

Arrêt : `docker compose stop` (tout est conservé), `docker compose down` (supprime les conteneurs, garde les données), `docker compose down -v` (supprime aussi les données). `colima stop` libère la mémoire réservée.

## Pipeline temps réel

Le DAG `realtime_fraud` traite une transaction par minute : `create_tables` → `ingest` → `predict` → `load`. Il est créé en pause : l'activer ou le désactiver se fait avec l'interrupteur de l'interface Airflow. Un seul run à la fois (`max_active_runs=1`), pas de rattrapage des minutes manquées (`catchup=False`).

- **Ingestion** : appel à l'API avec un timeout de 30 s, puis contrôle de chaque transaction par le contrat de données (voir [docs/data_contract.md](docs/data_contract.md)). Une erreur HTTP (quota dépassé, service indisponible) fait échouer la tâche, relancée jusqu'à 3 fois, toutes les 15 s, pour respecter le quota de 5 appels par minute. Une transaction non conforme est écrite dans `quarantine` avec la raison du rejet ; le run continue. Les données brutes, qui contiennent des données personnelles, ne sortent pas de cette tâche : seuls les champs non personnels sont transmis aux tâches suivantes (XCom).
- **Prédiction** : le modèle de la version `MODEL_VERSION` note les transactions valides ; la décision applique le seuil enregistré avec le modèle.
- **Chargement** : les transactions sont écrites dans `transactions` (clé `trans_num`, une transaction déjà présente est ignorée), puis les compteurs du run dans `run_metrics`.

Rejouer un run (« Clear » dans l'interface) ne crée pas de doublon.

Tables de la base `fraud` :

| Table | Contenu |
|---|---|
| `transactions` | Transactions notées, sans donnée personnelle : identifiant, montant, catégorie, marchand, État, label, score, décision, version du modèle, horodatages |
| `quarantine` | Transactions rejetées : raison, colonnes reçues, champs non personnels |
| `run_metrics` | Un enregistrement par run : reçues, rejetées, insérées, fraudes prédites, durée |

Consulter la base :

```bash
docker compose exec postgres sh -c 'psql -U "$POSTGRES_USER" -d fraud'
```

## Rapport quotidien et tableau de bord

Le DAG `daily_report` s'exécute chaque jour à 10 h, heure de Paris, et calcule le rapport de la veille (journée calendaire en heure de Paris) dans la table `daily_report` :

- paiements, montant total, fraudes prédites, fraudes réelles, rejets en quarantaine et nombre de runs ;
- performance du modèle (vrais et faux positifs, faux négatifs, précision, rappel), mesurée uniquement sur les transactions du jeu de test du modèle, avec le nombre de transactions évaluées. Précision et rappel restent vides un jour sans fraude ni alerte.

Pour calculer un autre jour, déclencher le DAG à la main en renseignant `report_date` (AAAA-MM-JJ). Recalculer un jour remplace son rapport, sans doublon.

Le tableau de bord Streamlit (http://localhost:8501) lit la base `fraud` :

- fraudes prédites du jour, rafraîchies toutes les 30 s, avec une notification pour chaque nouvelle fraude détectée pendant que la page est ouverte ;
- dernier rapport quotidien et liste des paiements de ce jour ;
- sept derniers rapports.

Les heures sont affichées en heure de Paris ; aucune donnée personnelle n'est affichée. Le tableau de bord n'a pas d'authentification : il est prévu pour un accès local.

## Exploration

- `notebooks/01_explore_api.ipynb` : format réel de l'API (double encodage JSON, orientation « split », clé `trans_num`, horodatage `current_time`, quota).
- `notebooks/02_explore_dataset.ipynb` : taille, qualité, déséquilibre des classes, choix des features et comparaison avec l'API.

Chaque notebook se termine par ses conclusions et leurs conséquences pour le pipeline.

## Entraîner le modèle

Le modèle n'est pas versionné : il se reproduit à partir du dataset.

1. Placer `fraudTest.csv` dans `data/raw/` (voir Installation).
2. Exécuter `notebooks/03_train_model.ipynb` en entier.

Le notebook produit trois fichiers dans `models/` (ignoré par git) :

- `fraud_model_v1.joblib` : pipeline complet (encodage de `category`, montant, `HistGradientBoostingClassifier`) ;
- `fraud_model_v1.json` : version, features, seuil de décision, version de scikit-learn et métriques de test ;
- `fraud_model_v1_test_index.json` : index des transactions du jeu de test.

Le modèle n'utilise que le montant (`amt`) et la catégorie (`category`). Les index du jeu de test servent à mesurer la performance en production uniquement sur des transactions que le modèle n'a pas vues à l'entraînement, l'API rejouant ce même dataset.

Découpage stratifié 60/20/20 : le seuil de décision est choisi sur le jeu de validation (F1 maximal), le jeu de test ne sert qu'à l'évaluation finale. Résultats sur le test : PR-AUC 0,683, précision 67,1 %, rappel 67,4 %.

### Versionner un nouveau modèle

Les fichiers du modèle portent leur version dans leur nom (`fraud_model_v1.*`). Relancer le notebook sans changer de version réécrit les fichiers `v1` ; avec les mêmes données et le même code, le résultat est identique.

Pour produire un nouveau modèle sans toucher à celui en service :

1. passer `MODEL_VERSION` à `"v2"` dans le notebook, puis l'exécuter : les fichiers `fraud_model_v2.*` s'ajoutent à côté des fichiers `v1` ;
2. indiquer la version à utiliser dans la configuration du pipeline (`MODEL_VERSION` dans `.env`).

Revenir à l'ancien modèle consiste à remettre `MODEL_VERSION=v1` : aucun fichier n'est supprimé.
