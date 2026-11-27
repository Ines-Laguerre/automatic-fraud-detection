"""Fraud dashboard: today's alerts (B1), latest daily report (B2), history."""

from datetime import datetime, time

import pandas as pd
import streamlit as st

from automatic_fraud_detection.config import database_url
from automatic_fraud_detection.report import (
    REPORT_TIMEZONE,
    latest_reports,
    payments_of_day,
    recent_frauds,
)

DATABASE_URL = database_url()
LABELS = {
    "event_time": "Heure",
    "trans_num": "Transaction",
    "amt": "Montant ($)",
    "category": "Catégorie",
    "merchant": "Marchand",
    "state": "État",
    "fraud_score": "Score",
    "predicted_fraud": "Fraude prédite",
    "is_fraud": "Fraude réelle",
    "report_date": "Jour",
    "payments": "Paiements",
    "total_amount": "Montant total ($)",
    "predicted_frauds": "Fraudes prédites",
    "actual_frauds": "Fraudes réelles",
    "rejected": "Rejets",
    "runs": "Runs",
    "evaluated": "Évaluées",
    "true_positives": "Vrais positifs",
    "false_positives": "Faux positifs",
    "false_negatives": "Faux négatifs",
    "precision": "Précision",
    "recall": "Rappel",
    "computed_at": "Calculé le",
}


def as_table(rows: list[dict]) -> pd.DataFrame:
    """Turn rows into a table with Paris times and French column names."""
    table = pd.DataFrame(rows)
    for column in ("event_time", "computed_at"):
        if column in table:
            local_times = pd.to_datetime(table[column]).dt.tz_convert(REPORT_TIMEZONE)
            table[column] = local_times.dt.strftime("%d/%m/%Y %H:%M:%S")
    return table.rename(columns=LABELS)


def format_amount(amount: float) -> str:
    """Format an amount without decimals, with a space as thousands separator."""
    return f"{amount:,.0f} $".replace(",", " ")


@st.fragment(run_every="30s")
def show_today_frauds() -> None:
    """Show today's predicted frauds and notify the ones that just appeared."""
    now = datetime.now(REPORT_TIMEZONE)
    midnight = datetime.combine(now.date(), time.min, tzinfo=REPORT_TIMEZONE)
    frauds = recent_frauds(DATABASE_URL, midnight)
    current = {fraud["trans_num"] for fraud in frauds}
    seen = st.session_state.get("seen_frauds")
    # No notification on first display: only frauds detected while the page is open.
    if seen is not None:
        for fraud in frauds:
            if fraud["trans_num"] not in seen:
                st.toast(f"Fraude détectée : {fraud['amt']} $ ({fraud['category']})")
    st.session_state["seen_frauds"] = current
    st.subheader(f"Fraudes détectées aujourd'hui : {len(frauds)}")
    st.caption(f"Mis à jour à {now:%H:%M:%S} (toutes les 30 secondes)")
    st.dataframe(as_table(frauds), use_container_width=True, hide_index=True)


def show_latest_report(report: dict) -> None:
    """Show the key figures of a daily report and the payments of that day."""
    st.subheader(f"Rapport du {report['report_date']:%d/%m/%Y}")
    first_row = st.columns(3)
    first_row[0].metric("Paiements", report["payments"])
    first_row[1].metric("Montant total", format_amount(report["total_amount"]))
    first_row[2].metric("Runs", report["runs"])
    second_row = st.columns(3)
    second_row[0].metric("Fraudes prédites", report["predicted_frauds"])
    second_row[1].metric("Fraudes réelles", report["actual_frauds"])
    second_row[2].metric("Rejets (quarantaine)", report["rejected"])
    precision = report["precision"]
    recall = report["recall"]
    st.caption(
        f"Performance du modèle sur {report['evaluated']} transactions jamais vues "
        f"à l'entraînement : précision "
        f"{'n/a' if precision is None else f'{precision:.0%}'}, rappel "
        f"{'n/a' if recall is None else f'{recall:.0%}'}."
    )
    payments = payments_of_day(DATABASE_URL, report["report_date"])
    st.dataframe(as_table(payments), use_container_width=True, hide_index=True)


def show_history(reports: list[dict]) -> None:
    """Show the most recent daily reports."""
    st.subheader("Derniers rapports")
    st.dataframe(as_table(reports), use_container_width=True, hide_index=True)


def main() -> None:
    """Build the dashboard page."""
    st.set_page_config(page_title="Détection de fraude", layout="wide")
    st.title("Détection de fraude")
    show_today_frauds()
    reports = latest_reports(DATABASE_URL)
    if reports:
        show_latest_report(reports[0])
        show_history(reports)
    else:
        st.info("Aucun rapport quotidien pour l'instant.")


main()
