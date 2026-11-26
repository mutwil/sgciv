"""HDB Resale Flat Prices (2017–2026) from Housing & Development Board via data.gov.sg.

Downloads the official HDB resale CSV (d_8b84c4ee58e3cfc0ece0d773c8ca6abc) via poll-download
and computes per-town median resale price (S$), price per m², transaction volume, and
million-dollar HDB flat counts over the most recent 12-month window (2025–2026) plus yearly trend.
"""

from __future__ import annotations

import csv
import json
import statistics
import time
from collections import defaultdict

from ..core.sg_meta import normalize_pa_code
from ..core.source import Source, SourceInfo

DATASET_ID = "d_8b84c4ee58e3cfc0ece0d773c8ca6abc"
POLL_URL = f"https://api-open.data.gov.sg/v1/public/api/datasets/{DATASET_ID}/poll-download"
CSV_FILE = "hdb_resale_prices.csv"


class HdbResale(Source):
    info = SourceInfo(
        id="hdb_resale",
        title="HDB Resale Flat Prices (2017–2026)",
        publisher="Housing & Development Board (HDB) via data.gov.sg",
        homepage="https://data.gov.sg/datasets/d_8b84c4ee58e3cfc0ece0d773c8ca6abc/view",
        license="Singapore Open Data Licence v1.0",
        description="Complete public register of HDB resale flat transactions across all 26 HDB towns "
        "(flat type, floor area, remaining lease, and transacted price in S$).",
        used_for=[
            "HDB resale price & price/m² lenses",
            "Million-dollar HDB flats tracker & Fascinating Facts",
            "City View & Prosperity Advisor home values",
        ],
    )

    def fetch(self, force: bool = False) -> None:
        dest = self.raw_dir / CSV_FILE
        if dest.exists() and dest.stat().st_size > 0 and not force:
            return
        time.sleep(2.5)
        p_poll = self.download(POLL_URL, "_poll_hdb.json", force=True, timeout=60)
        poll_doc = json.loads(p_poll.read_text(encoding="utf-8"))
        url = (poll_doc.get("data") or {}).get("url")
        if not url:
            raise RuntimeError(f"HDB poll-download failed: {poll_doc}")
        self.download(url, CSV_FILE, force=force, timeout=180)

    def process(self) -> dict:
        # Read all rows; find latest year/month and compute latest-full-year / recent 12m stats
        rows_by_year: dict[int, list[tuple[str, float, float]]] = defaultdict(list)
        all_months: set[str] = set()
        recent_rows: list[tuple[str, str, float, float, str]] = []

        with open(self.raw_dir / CSV_FILE, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                m = (row.get("month") or "").strip()
                if len(m) < 7:
                    continue
                all_months.add(m)
                try:
                    yr = int(m[:4])
                    price = float(row["resale_price"])
                    sqm = float(row["floor_area_sqm"])
                except (ValueError, KeyError):
                    continue
                town = (row.get("town") or "").strip()
                ftype = (row.get("flat_type") or "").strip()
                rows_by_year[yr].append((town, price, sqm))
                if yr >= 2025:
                    recent_rows.append((m, town, price, sqm, ftype))

        sorted_months = sorted(all_months)
        latest_month = sorted_months[-1] if sorted_months else "2026-01"
        window_months = set(sorted_months[-12:])  # trailing 12 months!

        # Yearly national summary (2017..latest)
        yearly = []
        for yr in sorted(rows_by_year):
            rlist = rows_by_year[yr]
            prices = [p for _, p, _ in rlist]
            million = sum(1 for p in prices if p >= 1_000_000)
            yearly.append({
                "year": yr,
                "txns": len(rlist),
                "median_price": round(statistics.median(prices)),
                "million_dollar": million,
                "max_price": round(max(prices)),
            })

        # Trailing 12-month stats by Planning Area
        pa_prices: dict[str, list[float]] = defaultdict(list)
        pa_psm: dict[str, list[float]] = defaultdict(list)
        pa_million: dict[str, int] = defaultdict(int)
        pa_max: dict[str, float] = defaultdict(float)
        all_12m_prices: list[float] = []
        all_12m_psm: list[float] = []
        top_sale = {"price": 0, "town": "", "flat_type": "", "month": "", "sqm": 0}

        for m, town, price, sqm, ftype in recent_rows:
            if m not in window_months:
                continue
            all_12m_prices.append(price)
            if sqm > 0:
                all_12m_psm.append(price / sqm)
            if price > top_sale["price"]:
                top_sale = {"price": round(price), "town": town.title(), "flat_type": ftype, "month": m, "sqm": round(sqm)}
            code = normalize_pa_code(town)
            if not code:
                continue
            pa_prices[code].append(price)
            if sqm > 0:
                pa_psm[code].append(price / sqm)
            if price >= 1_000_000:
                pa_million[code] += 1
            if price > pa_max[code]:
                pa_max[code] = price

        by_area = {}
        for code, plist in pa_prices.items():
            by_area[code] = {
                "txns": len(plist),
                "median_price": round(statistics.median(plist)),
                "median_psm": round(statistics.median(pa_psm[code])) if pa_psm[code] else None,
                "million_dollar": pa_million[code],
                "max_price": round(pa_max[code]),
            }

        nat_12m_million = sum(1 for p in all_12m_prices if p >= 1_000_000)
        nat_median = round(statistics.median(all_12m_prices)) if all_12m_prices else 600000
        nat_psm = round(statistics.median(all_12m_psm)) if all_12m_psm else 6200
        print(
            f"    HDB Resale ({min(window_months)}..{latest_month}): {len(all_12m_prices):,} txns · "
            f"median S${nat_median:,} · {nat_12m_million:,} million-dollar flats · max S${top_sale['price']:,} ({top_sale['town']})"
        )
        return {
            "vintage": f"HDB Resale Register ({min(window_months)} to {latest_month})",
            "_files": [CSV_FILE],
            "latest_month": latest_month,
            "window": [min(window_months), latest_month],
            "national": {
                "txns_12m": len(all_12m_prices),
                "median_price": nat_median,
                "median_psm": nat_psm,
                "million_dollar_12m": nat_12m_million,
                "top_sale": top_sale,
            },
            "yearly": yearly,
            "by_area": by_area,
        }
