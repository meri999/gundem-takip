"""Kayıt okuma: köşe önerileri hazırlanırken bakılan haberler ve TÜİK takvimi."""
from datetime import date, timedelta

import pandas as pd

from .config import haber_kaynagi_uygun
from .db import connect


def load_items(days: int = 14) -> pd.DataFrame:
    """Son `days` günün uygun kaynaklı haberleri. Panelde gösterilmez; Yazı masası önerileri bunlardan hazırlanır."""
    cutoff = date.today() - timedelta(days=days)
    with connect() as con:
        df = pd.read_sql_query("SELECT * FROM items WHERE published >= ?", con,
                               params=((cutoff - timedelta(days=1)).isoformat(),))
    if df.empty:
        return df
    df["published"] = pd.to_datetime(df["published"], utc=True, errors="coerce")
    df["day"] = df["published"].dt.tz_convert("Europe/Istanbul").dt.date
    df = df[df["day"] >= cutoff]
    return df[df["source"].apply(haber_kaynagi_uygun)]


def load_events() -> pd.DataFrame:
    """TÜİK yayın takvimi."""
    with connect() as con:
        df = pd.read_sql_query("SELECT * FROM events WHERE kind='tuik' AND source='TÜİK'", con)
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"]).dt.date
    return df
