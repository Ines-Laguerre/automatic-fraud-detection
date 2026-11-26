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
    st.dataframe(pd.DataFrame(frauds), use_container_width=True, hide_index=True)


def show_latest_report(report: dict) -> None:
    """Show the key figures of a daily report and the payments of that day."""
    st.subheader(f"Rapport du {report['report_date']:%d/%m/%Y}")
    columns = st.columns(6)
    columns[0].metric("Paiements", report["payments"])
    columns[1].metric("Montant total", f"{report['total_amount']:,.2f} $")
    columns[2].metric("Fraudes prédites", report["predicted_frauds"])
    columns[3].metric("Fraudes réelles", report["actual_frauds"])
    columns[4].metric("Rejets (quarantaine)", report["rejected"])
    columns[5].metric("Runs", report["runs"])
    precision = report["precision"]
    recall = report["recall"]
    st.caption(
        f"Performance du modèle sur {report['evaluated']} transactions jamais vues "
        f"à l'entraînement : précision "
        f"{'n/a' if precision is None else f'{precision:.0%}'}, rappel "
        f"{'n/a' if recall is None else f'{recall:.0%}'}."
    )
    payments = payments_of_day(DATABASE_URL, report["report_date"])
    st.dataframe(pd.DataFrame(payments), use_container_width=True, hide_index=True)


def show_history(reports: list[dict]) -> None:
    """Show the most recent daily reports."""
    st.subheader("Derniers rapports")
    st.dataframe(pd.DataFrame(reports), use_container_width=True, hide_index=True)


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
