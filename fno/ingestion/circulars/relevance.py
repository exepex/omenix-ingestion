"""Which circulars' files are kept (story A20b; SV1): strategies deciding which files are saved. They only decide the
file; every circular is listed whatever it says."""

from __future__ import annotations

from fno.ingestion.circulars.model import NSE, SEBI, Circular

NSE_FNO_DEPARTMENTS = ("Futures & Options",)  # NSE Clearing's F&O margin circulars carry it too (NCL/CMPT/76975)
# NSE: keywords only for other departments (its Commodity and Currency Derivatives departments also say "derivative")
NSE_KEYWORDS = ("f&o", "lot size", "position limit", "mwpl", "ban period", "equity derivative", "index derivative")
SEBI_KEYWORDS = ("derivative", "f&o", "lot size", "position limit", "mwpl", "margin", "expiry", "index option")
KEYWORDS = {NSE: NSE_KEYWORDS, SEBI: SEBI_KEYWORDS}

# SV1: NSE's lists of stocks under surveillance (ASM, ST-ASM, LT-ASM, ESM, GSM) and its price-band changes, e.g.
# NSE/SURV/77776 "Applicability of Additional Surveillance Measure (ASM)", NSE/SURV/77784 "Graded Surveillance Measure
# (GSM) - Updated list of companies", NSE/SURV/77783 "Changes in price bands from December 07, 2026" (4 Dec 2026).
NSE_SURVEILLANCE_DEPARTMENT = "Surveillance & Investigation"
SURVEILLANCE_SUBJECTS = ("surveillance measure", "price band")


class FnoRelevance:
    """F&O-relevant: the `fno_relevant` column, and a kept file."""

    def __call__(self, circular: Circular) -> bool:
        if circular.source == NSE and any(d in NSE_FNO_DEPARTMENTS for d in circular.departments):
            return True
        subject = circular.subject.lower()
        return any(word in subject for word in KEYWORDS[circular.source])


class SurveillanceList:
    """NSE's surveillance-measure lists and price-band changes: a kept file, not F&O-relevant (SV1)."""

    def __call__(self, circular: Circular) -> bool:
        if circular.source != NSE or NSE_SURVEILLANCE_DEPARTMENT not in circular.departments:
            return False
        subject = circular.subject.lower()
        return any(words in subject for words in SURVEILLANCE_SUBJECTS)
