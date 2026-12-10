from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.db import DEMO_ORGANIZER_ID, connect, initialize
from src.matches import (
    BotUnavailable,
    InvalidResult,
    NotAllowed,
    load_match,
    next_state,
    record_match_result,
    retry_publications,
)


class MatchStateTests(unittest.TestCase):
    def test_state_event_table(self):
        allowed = {
            ("Scheduled", "startMatch"): "In Progress",
            ("Scheduled", "cancelMatch"): "Cancelled",
            ("In Progress", "recordMatchResult"): "Completed",
        }
        states = ("Scheduled", "In Progress", "Completed", "Cancelled")
        events = ("startMatch", "cancelMatch", "recordMatchResult")
        for state in states:
            for event in events:
                with self.subTest(state=state, event=event):
                    if (state, event) in allowed:
                        self.assertEqual(next_state(state, event), allowed[(state, event)])
                    else:
                        with self.assertRaises(NotAllowed):
                            next_state(state, event)


class RecordMatchResultTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.path = Path(directory) / "lab5.sqlite3"
        self.db = self.enterContext(closing(connect(self.path)))
        initialize(self.db)
        self.data = {"firstScore": 3, "secondScore": 1, "winnerId": 1}
        self.publications = []

    def record(self, match_id=1, data=None, publish=None):
        return record_match_result(
            self.db,
            match_id,
            DEMO_ORGANIZER_ID,
            self.data if data is None else data,
            self.publications.append if publish is None else publish,
        )

    def test_record_result_is_persistent_after_reopening(self):
        result = self.record()
        self.assertEqual(result["status"], "Completed")
        self.assertEqual(self.publications, [result])
        with closing(connect(self.path)) as reopened:
            initialize(reopened)
            match = load_match(reopened, 1, DEMO_ORGANIZER_ID)
        self.assertEqual(match, result)
        self.assertEqual(match["firstPlayerNickname"], "Nova")
        self.assertEqual(match["secondPlayerNickname"], "Pixel")
        self.assertEqual(match["scheduledAt"], "2026-12-10T18:00:00+00:00")

    def test_reject_duplicate_result(self):
        original = self.record()
        with self.assertRaises(NotAllowed):
            self.record(data={"firstScore": 1, "secondScore": 3, "winnerId": 2})
        self.assertEqual(load_match(self.db, 1, DEMO_ORGANIZER_ID), original)
        self.assertEqual(self.publications, [original])

    def test_reject_invalid_result_without_changing_match(self):
        original = load_match(self.db, 1, DEMO_ORGANIZER_ID)
        for data in (
            {"firstScore": True, "secondScore": 0, "winnerId": 1},
            {"firstScore": -1, "secondScore": 0, "winnerId": 1},
            {"firstScore": 2**63, "secondScore": 0, "winnerId": 1},
            {"firstScore": 1, "secondScore": 1, "winnerId": 1},
            {"firstScore": 3, "secondScore": 1, "winnerId": 2},
            {"firstScore": 3, "secondScore": 1, "winnerId": 3},
        ):
            with self.subTest(data=data):
                with self.assertRaises(InvalidResult):
                    self.record(data=data)
                self.assertEqual(load_match(self.db, 1, DEMO_ORGANIZER_ID), original)
        self.assertEqual(self.publications, [])

    def test_discord_failure_is_queued_and_retried(self):
        def unavailable(_match):
            raise BotUnavailable

        result = self.record(publish=unavailable)
        self.assertEqual(result["status"], "Completed")
        queued = self.db.execute(
            "SELECT * FROM discord_outbox WHERE match_id = 1"
        ).fetchone()
        self.assertIsNone(queued["sent_at"])

        with closing(connect(self.path)) as reopened:
            retry_publications(reopened, self.publications.append)
            retry_publications(reopened, self.publications.append)
            sent = reopened.execute(
                "SELECT sent_at FROM discord_outbox WHERE match_id = 1"
            ).fetchone()
        self.assertIsNotNone(sent["sent_at"])
        self.assertEqual(self.publications, [result])


if __name__ == "__main__":
    unittest.main()
