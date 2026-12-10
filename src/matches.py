from datetime import datetime, timezone
import sqlite3


class MatchNotFound(Exception):
    pass


class NotAllowed(Exception):
    pass


class InvalidResult(Exception):
    pass


class BotUnavailable(Exception):
    pass


TRANSITIONS = {
    ("Scheduled", "startMatch"): "In Progress",
    ("Scheduled", "cancelMatch"): "Cancelled",
    ("In Progress", "recordMatchResult"): "Completed",
}


def next_state(state, event):
    try:
        return TRANSITIONS[(state, event)]
    except KeyError:
        raise NotAllowed(f"Подія {event} недоступна для матчу в стані {state}.") from None


MATCH_FIELDS = """
    matches.id,
    matches.status,
    matches.first_player_id AS firstPlayerId,
    matches.second_player_id AS secondPlayerId,
    first_player.nickname AS firstPlayerNickname,
    second_player.nickname AS secondPlayerNickname,
    matches.scheduled_at AS scheduledAt,
    matches.first_score AS firstScore,
    matches.second_score AS secondScore,
    matches.winner_id AS winnerId
"""
PLAYER_JOINS = """
    JOIN players AS first_player ON first_player.id = matches.first_player_id
    JOIN players AS second_player ON second_player.id = matches.second_player_id
"""
SQLITE_MAX_INTEGER = 2**63 - 1


def load_match(db, match_id, organizer_id):
    match = db.execute(
        f"""
        SELECT {MATCH_FIELDS}
        FROM matches JOIN tournaments ON tournaments.id = matches.tournament_id
        {PLAYER_JOINS}
        WHERE matches.id = ? AND tournaments.organizer_id = ?
        """,
        (match_id, organizer_id),
    ).fetchone()
    if match is None:
        raise MatchNotFound("Матч не знайдено.")
    return dict(match)


def record_match_result(db, match_id, organizer_id, data, publish):
    """UC4 Record Match Result."""
    match = load_match(db, match_id, organizer_id)

    # 4a: allow the result only while the match is in progress.
    status = next_state(match["status"], "recordMatchResult")

    # 4b: both scores must be integers, and the winner must have the higher score.
    first_score = data.get("firstScore")
    second_score = data.get("secondScore")
    winner_id = data.get("winnerId")
    if any(
        type(score) is not int or not 0 <= score <= SQLITE_MAX_INTEGER
        for score in (first_score, second_score)
    ):
        raise InvalidResult("Рахунок має містити два невід’ємні цілі числа в межах типу INTEGER SQLite.")
    scores = {match["firstPlayerId"]: first_score, match["secondPlayerId"]: second_score}
    if type(winner_id) is not int or winner_id not in scores:
        raise InvalidResult("Переможцем має бути один з учасників матчу.")
    if first_score == second_score or scores[winner_id] != max(first_score, second_score):
        raise InvalidResult("Переможець повинен мати вищий рахунок.")

    # Step 5 and finding F1: update only if the state is unchanged.
    with db:
        updated = db.execute(
            """
            UPDATE matches
            SET first_score = ?, second_score = ?, winner_id = ?, status = ?
            WHERE id = ? AND status = ?
            """,
            (first_score, second_score, winner_id, status, match_id, match["status"]),
        )
        if updated.rowcount != 1:
            raise NotAllowed("Матч уже не триває.")

    match.update(firstScore=first_score, secondScore=second_score, winnerId=winner_id, status=status)

    # Step 6 and extension 6a: publish after saving, or queue a retry.
    try:
        publish(match)
    except BotUnavailable:
        with db:
            db.execute(
                "INSERT INTO discord_outbox (match_id, created_at) VALUES (?, ?)",
                (match_id, datetime.now(timezone.utc).isoformat()),
            )
    return match


def retry_publications(db, publish):
    pending = db.execute(
        f"""
        SELECT {MATCH_FIELDS}
        FROM discord_outbox JOIN matches ON matches.id = discord_outbox.match_id
        {PLAYER_JOINS}
        WHERE discord_outbox.sent_at IS NULL
        ORDER BY discord_outbox.id
        """
    ).fetchall()
    for match in pending:
        try:
            publish(dict(match))
        except BotUnavailable:
            break
        with db:
            db.execute(
                "UPDATE discord_outbox SET sent_at = ? WHERE match_id = ?",
                (datetime.now(timezone.utc).isoformat(), match["id"]),
            )
