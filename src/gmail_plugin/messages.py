from contextlib import nullcontext

from .config import ALL_MAIL_FOLDER, Credentials, load_credentials
from .imap_client import (
    fetch_full,
    fetch_headers,
    imap_connection,
    parse_full,
    resolve_special_folder,
    search_uids,
    set_seen,
    uid_for_gmail_id,
)
from .query import build_gmail_query, raw_criteria


def _conn(imap, creds: Credentials | None):
    if imap is not None:
        return nullcontext(imap)
    return imap_connection(creds or load_credentials())


def _all_mail(conn):
    return resolve_special_folder(conn, "\\All", ALL_MAIL_FOLDER)


def search(query=None, limit=20, folder="INBOX", unread=False, *, creds=None, imap=None):
    gmail_query = build_gmail_query(query, unread)
    criteria = raw_criteria(gmail_query)
    with _conn(imap, creds) as conn:
        uids = search_uids(conn, folder, criteria, limit=limit)
        return fetch_headers(conn, folder, uids)


def get(msgid, folder="INBOX", *, creds=None, imap=None):
    with _conn(imap, creds) as conn:
        uid = uid_for_gmail_id(conn, folder, "X-GM-MSGID", msgid)
        if uid is None:
            # sprobuj w calym koncie
            folder = _all_mail(conn)
            uid = uid_for_gmail_id(conn, folder, "X-GM-MSGID", msgid)
        if uid is None:
            return None
        msg = fetch_full(conn, folder, uid)
        return parse_full(msg) if msg is not None else None


def thread(thrid, *, creds=None, imap=None):
    criteria = ["X-GM-THRID", thrid]
    with _conn(imap, creds) as conn:
        folder = _all_mail(conn)
        uids = search_uids(conn, folder, criteria, limit=None)
        rows = fetch_headers(conn, folder, uids)
        return sorted(rows, key=lambda r: r["uid"])


def mark(msgids=None, query=None, seen=True, limit=50, dry_run=False, *, creds=None, imap=None):
    """Oznacz wiadomosci jako przeczytane (seen=True) lub nieprzeczytane (seen=False).

    Cel: lista msgid albo zapytanie Gmaila (X-GM-RAW), szukane w folderze "Wszystkie"
    (atrybut \\All). Zapytanie obejmuje najwyzej `limit` najnowszych trafien.
    `dry_run` zwraca plan (naglowki) bez zmiany flag.
    """
    msgids = list(msgids or [])
    if not msgids and not query:
        raise ValueError("Podaj msgid albo --query")
    with _conn(imap, creds) as conn:
        folder = _all_mail(conn)
        uids: list[int] = []
        missing: list[str] = []
        for mid in msgids:
            uid = uid_for_gmail_id(conn, folder, "X-GM-MSGID", mid)
            if uid is None:
                missing.append(mid)
            elif uid not in uids:
                uids.append(uid)
        matched = len(uids)
        if query:
            found = search_uids(conn, folder, raw_criteria(query), limit=None)
            matched += len([u for u in found if u not in uids])
            room = max(limit - len(uids), 0) if limit is not None else None
            extra = [u for u in found if u not in uids]
            uids.extend(extra if room is None else extra[:room])
        rows = fetch_headers(conn, folder, uids)
        if not dry_run:
            set_seen(conn, folder, uids, seen=seen)
        return {
            "action": "mark-read" if seen else "mark-unread",
            "dry_run": dry_run,
            "folder": folder,
            "matched": matched,
            "changed": 0 if dry_run else len(uids),
            "missing": missing,
            "messages": [{k: r.get(k) for k in ("msgid", "date", "from", "subject")} for r in rows],
        }
