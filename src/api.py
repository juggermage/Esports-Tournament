import argparse
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
from time import monotonic
from urllib.parse import urlsplit

from db import DEMO_ORGANIZER_ID, connect, initialize
from matches import (
    BotUnavailable,
    InvalidResult,
    MatchNotFound,
    NotAllowed,
    SQLITE_MAX_INTEGER,
    load_match,
    record_match_result,
    retry_publications,
)


MATCH_ROUTE = re.compile(r"/matches/([0-9]{1,19})")
RESULT_ROUTE = re.compile(r"/matches/([0-9]{1,19})/result")
DEFAULT_DATABASE = Path.home() / ".esports-tournament" / "lab5.sqlite3"
RETRY_INTERVAL_SECONDS = 5


class TournamentServer(HTTPServer):
    def __init__(self, address, database_path, discord_offline):
        self.database_path = database_path
        self.discord_offline = discord_offline
        self.next_retry_at = 0
        super().__init__(address, MatchHandler)

    def publish(self, match):
        if self.discord_offline:
            raise BotUnavailable("Discord Bot недоступний у цьому запуску.")
        print(
            f"[Discord Bot demo] Матч {match['id']}: "
            f"{match['firstScore']}:{match['secondScore']}, переможець {match['winnerId']}",
            flush=True,
        )

    def service_actions(self):
        now = monotonic()
        if now >= self.next_retry_at:
            self.next_retry_at = now + RETRY_INTERVAL_SECONDS
            with closing(connect(self.database_path)) as db:
                retry_publications(db, self.publish)


class MatchHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def find_match_id(self, route):
        path = urlsplit(self.path).path
        match = route.fullmatch(path)
        if match and 0 < int(match[1]) <= SQLITE_MAX_INTEGER:
            return int(match[1])
        self.send_json(404, {"error": "Адресу не знайдено."})
        return None

    def do_GET(self):
        match_id = self.find_match_id(MATCH_ROUTE)
        if match_id is None:
            return
        with closing(connect(self.server.database_path)) as db:
            try:
                result = load_match(db, match_id, DEMO_ORGANIZER_ID)
            except MatchNotFound as error:
                self.send_json(404, {"error": str(error)})
                return
        self.send_json(200, result)

    def do_POST(self):
        match_id = self.find_match_id(RESULT_ROUTE)
        if match_id is None:
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 8192:
                raise ValueError
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError
        except ValueError:
            self.send_json(400, {"error": "Очікується тіло запиту у вигляді JSON-об’єкта."})
            return

        with closing(connect(self.server.database_path)) as db:
            try:
                result = record_match_result(db, match_id, DEMO_ORGANIZER_ID, data, self.server.publish)
            except MatchNotFound as error:
                self.send_json(404, {"error": str(error)})
                return
            except NotAllowed:
                self.send_json(409, {"error": "Результат можна внести лише для матчу, що триває."})
                return
            except InvalidResult as error:
                self.send_json(422, {"error": str(error)})
                return
        self.send_json(200, result)


def main():
    parser = argparse.ArgumentParser(description="Lab 5 — Esports Tournament demo")
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--discord-offline", action="store_true")
    args = parser.parse_args()

    args.database.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(args.database)) as db:
        initialize(db)

    with TournamentServer(("127.0.0.1", args.port), args.database, args.discord_offline) as server:
        print(f"API: http://127.0.0.1:{server.server_port}", flush=True)
        print(f"SQLite: {args.database}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
