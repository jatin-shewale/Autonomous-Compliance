import sqlite3
from datetime import datetime


class CircularTracker:
    """SQLite-backed tracker for compliance circulars.

    Keeps a record of every circular that has been scraped, whether it has
    been processed by the analysis pipeline, and where the generated report
    lives on disk.
    """

    def __init__(self, db_path: str = "./compliance.db") -> None:
        self.db_path = db_path
        self._init_db()

    # ------------------------------------------------------------------
    # Schema initialisation
    # ------------------------------------------------------------------

    def _init_db(self) -> None:
        """Create the seen_circulars table if it does not already exist."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS seen_circulars (
                    id             TEXT PRIMARY KEY,
                    source         TEXT,
                    subject        TEXT,
                    date_scraped   TEXT,
                    date_published TEXT,
                    processed      INTEGER DEFAULT 0,
                    report_path    TEXT
                )
                """
            )
            conn.commit()

    # ------------------------------------------------------------------
    # Query helpers
    # ------------------------------------------------------------------

    def is_new(self, circular_id: str) -> bool:
        """Return True if *circular_id* has never been seen before."""
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT 1 FROM seen_circulars WHERE id = ?",
                (circular_id,),
            ).fetchone()
        return row is None

    # ------------------------------------------------------------------
    # Write helpers
    # ------------------------------------------------------------------

    def mark_seen(
        self,
        circular_id: str,
        source: str,
        subject: str,
        date_published: str = "",
    ) -> None:
        """Insert a new circular record (silently ignored if already present)."""
        date_scraped = datetime.now().isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO seen_circulars
                    (id, source, subject, date_scraped, date_published, processed, report_path)
                VALUES
                    (?, ?, ?, ?, ?, 0, NULL)
                """,
                (circular_id, source, subject, date_scraped, date_published),
            )
            conn.commit()

    def mark_processed(self, circular_id: str, report_path: str) -> None:
        """Set processed=1 and store the path to the generated report."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                UPDATE seen_circulars
                SET processed = 1,
                    report_path = ?
                WHERE id = ?
                """,
                (report_path, circular_id),
            )
            conn.commit()

    # ------------------------------------------------------------------
    # Read helpers
    # ------------------------------------------------------------------

    def get_unprocessed(self) -> list[dict]:
        """Return all circulars that have not yet been processed."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM seen_circulars WHERE processed = 0"
            ).fetchall()
        return [dict(row) for row in rows]

    def get_all(self) -> list[dict]:
        """Return every circular ordered by scrape time (most recent first)."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM seen_circulars ORDER BY date_scraped DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def get_stats(self) -> dict:
        """Return aggregate statistics about the tracked circulars.

        Returns
        -------
        dict with keys:
            total      – total number of circulars in the table
            processed  – number of circulars where processed = 1
            by_source  – dict mapping source name -> count of circulars
        """
        with sqlite3.connect(self.db_path) as conn:
            total = conn.execute(
                "SELECT COUNT(*) FROM seen_circulars"
            ).fetchone()[0]

            processed = conn.execute(
                "SELECT COUNT(*) FROM seen_circulars WHERE processed = 1"
            ).fetchone()[0]

            source_rows = conn.execute(
                "SELECT source, COUNT(*) AS cnt FROM seen_circulars GROUP BY source"
            ).fetchall()

        by_source = {row[0]: row[1] for row in source_rows}

        return {
            "total": total,
            "processed": processed,
            "by_source": by_source,
        }
