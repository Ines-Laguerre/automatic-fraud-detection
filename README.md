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

## Exploration

- `notebooks/01_explore_api.ipynb` : format réel de l'API (double encodage JSON, orientation « split », clé `trans_num`, horodatage `current_time`, quota).
- `notebooks/02_explore_dataset.ipynb` : taille, qualité, déséquilibre des classes, choix des features et comparaison avec l'API.

Chaque notebook se termine par ses conclusions et leurs conséquences pour le pipeline.
