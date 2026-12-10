"""SV1: NSE's surveillance-measure lists (ASM, ST-ASM, LT-ASM, ESM, GSM) and price-band changes are kept as files,
while `fno_relevant` stays what FnoRelevance says; a retried file keeps its row's `fno_relevant`. Offline: a local
folder stands in for Drive."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from fno.ingestion.circulars.capture import CircularCapture, file_path
from fno.ingestion.circulars.feeds import CircularFeed
from fno.ingestion.circulars.model import COLUMNS, FAILED, NO, NOT_KEPT, NSE, SAVED, SEBI, YES, Circular
from fno.ingestion.circulars.relevance import FnoRelevance, SurveillanceList
from fno.ingestion.storage.data_store import DataStore
from fno.ingestion.storage.part_table import read_parts
from fno.ingestion.storage.raw_store import LocalFolderStore
from fno.ingestion.storage.receipts import ReceiptFolder

TODAY = date(2026, 12, 4)
NOW = datetime(2026, 12, 4, 13, 48, tzinfo=UTC)
SURV, FNO = "Surveillance & Investigation", "Futures & Options"


def nse(number: int, department: str, subject: str, ext: str = "zip") -> Circular:
    link = f"https://nsearchives.nseindia.in/content/circulars/SURV{number}.{ext}"
    return Circular(NSE, f"NSE/SURV/{number}", TODAY, department, "Compliance", subject, link)


ASM = nse(77776, SURV, "Applicability of Additional Surveillance Measure (ASM)")
ST_ASM = nse(77777, SURV, "Applicability of Short-Term Additional Surveillance Measure (ST-ASM)")
ESM = nse(77778, SURV, "Applicability of Enhanced Surveillance Measure (ESM)")
GSM = nse(77784, SURV, "Graded Surveillance Measure (GSM) - Updated list of companies")
BANDS = nse(77783, SURV, "Changes in price bands from December 07, 2026")
FNO_LIMITS = nse(77779, SURV, "Changes in Intraday Position Limits Monitoring for Equity Index Derivatives", "pdf")
INVESTIGATION = nse(77790, SURV, "Order in the matter of trading in the shares of a company", "pdf")
LISTING = nse(77782, "Listing", "Listing of further issues of securities", "pdf")


class FakeFeed(CircularFeed):
    def __init__(self, listed: list[Circular], broken: tuple[str, ...] = ()):
        self.listed, self.broken, self.downloads = listed, set(broken), []

    def fetch(self, since: date, until: date) -> list[Circular]:
        return self.listed

    def download(self, circular: Circular) -> bytes:
        self.downloads.append(circular.link)
        if circular.link in self.broken:
            raise OSError("refused")
        return f"file {circular.number}".encode()


def capture(tmp_path: Path, feed: FakeFeed, now: datetime = NOW) -> tuple[CircularCapture, LocalFolderStore]:
    drive = LocalFolderStore(tmp_path / "drive")
    store = DataStore(drive, "data", ReceiptFolder(tmp_path / "receipts"), "circulars-test", "20261204T134800Z-aaaaaa")
    fresh = {NSE: lambda *_: None}
    run = CircularCapture({NSE: feed}, fresh, FnoRelevance(), store, lambda: now, lambda _: None, SurveillanceList())
    return run, drive


@pytest.mark.parametrize("circular", [ASM, ST_ASM, ESM, GSM, BANDS])
def test_a_surveillance_list_is_kept_but_not_marked_fno_relevant(circular: Circular):
    assert SurveillanceList()(circular) and not FnoRelevance()(circular)


@pytest.mark.parametrize("circular", [INVESTIGATION, LISTING])
def test_other_circulars_are_not_surveillance_lists(circular: Circular):
    assert not SurveillanceList()(circular)


def test_the_surveillance_words_count_only_in_nse_surveillance_department():
    other_department = nse(1, "Capital Market (Equities)", "Applicability of Additional Surveillance Measure (ASM)")
    sebi = Circular(SEBI, "1", TODAY, "", "", "Graded Surveillance Measure framework", "https://www.sebi.gov.in/x.html")
    assert not SurveillanceList()(other_department) and not SurveillanceList()(sebi)


def test_a_run_saves_surveillance_and_fno_files_and_lists_the_rest_not_kept(tmp_path: Path):
    listed = [ASM, GSM, BANDS, FNO_LIMITS, INVESTIGATION, LISTING]
    run, drive = capture(tmp_path, FakeFeed(listed))
    assert run.run(TODAY, []) == []
    rows = {r["link"]: r for r in _rows(drive)}
    for kept, relevant in ((ASM, NO), (GSM, NO), (BANDS, NO), (FNO_LIMITS, YES)):
        assert (rows[kept.link]["file"], rows[kept.link]["fno_relevant"]) == (SAVED, relevant)
        assert (drive.folder / "data" / file_path(kept)).read_bytes() == f"file {kept.number}".encode()
    for dropped in (INVESTIGATION, LISTING):
        assert (rows[dropped.link]["file"], rows[dropped.link]["fno_relevant"]) == (NOT_KEPT, NO)
        assert not (drive.folder / "data" / file_path(dropped)).exists()


def test_a_retried_surveillance_file_keeps_fno_relevant_no(tmp_path: Path):
    first, drive = capture(tmp_path / "a", FakeFeed([ESM], broken=(ESM.link,)))
    first.run(TODAY, [])
    failed = _rows(drive)
    assert [(r["file"], r["fno_relevant"]) for r in failed] == [(FAILED, NO)]
    later, drive = capture(tmp_path / "b", FakeFeed([]), NOW + timedelta(hours=1))
    later.run(TODAY, failed)
    assert [(r["file"], r["fno_relevant"]) for r in _rows(drive)] == [(SAVED, NO)]


def _rows(drive: LocalFolderStore) -> list[dict]:
    return read_parts(drive.folder / "data" / "circulars" / "list", COLUMNS)
