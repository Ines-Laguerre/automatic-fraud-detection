FROM apache/airflow:3.4.0-python3.12

COPY --chown=airflow:root pyproject.toml README.md /opt/project/
COPY --chown=airflow:root src/ /opt/project/src/
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" /opt/project \
    --constraint "${HOME}/constraints.txt"

COPY --chown=airflow:root dags/ /opt/airflow/dags/
