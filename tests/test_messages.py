from email.message import EmailMessage

from gmail_plugin import messages


def test_search_returns_header_records(fake_imap):
    fake_imap.search_result = ("OK", [b"10 11"])
    fake_imap.fetch_results["11"] = ("OK", [(b"11 (..)", b"From: A <a@x.pl>\r\nSubject: S11\r\nX-GM-MSGID: 111\r\n\r\n")])
    fake_imap.fetch_results["10"] = ("OK", [(b"10 (..)", b"From: B <b@x.pl>\r\nSubject: S10\r\nX-GM-MSGID: 110\r\n\r\n")])
    rows = messages.search("from:x", limit=10, imap=fake_imap)
    assert [r["subject"] for r in rows] == ["S11", "S10"]
    assert rows[0]["msgid"] == "111"


def test_get_returns_full_message(fake_imap):
    fake_imap.search_result = ("OK", [b"42"])
    m = EmailMessage()
    m["From"] = "a@x.pl"
    m["Subject"] = "Pelna"
    m.set_content("Tresc wiadomosci")
    fake_imap.fetch_results["42"] = ("OK", [(b"42 (..)", m.as_bytes())])
    out = messages.get("999", imap=fake_imap)
    assert out["subject"] == "Pelna"
    assert "Tresc wiadomosci" in out["body_text"]


def test_get_missing_returns_none_marker(fake_imap):
    fake_imap.search_result = ("OK", [b""])
    out = messages.get("doesnotexist", imap=fake_imap)
    assert out is None


def test_thread_returns_messages_oldest_first(fake_imap):
    # UID-y nie po kolei -> wynik posortowany rosnaco po uid (najstarsze pierwsze)
    fake_imap.search_result = ("OK", [b"21 20"])
    fake_imap.fetch_results["20"] = ("OK", [(b"20 (..)", b"Subject: pierwsza\r\nX-GM-THRID: 900\r\n\r\n")])
    fake_imap.fetch_results["21"] = ("OK", [(b"21 (..)", b"Subject: druga\r\nX-GM-THRID: 900\r\n\r\n")])
    rows = messages.thread("900", imap=fake_imap)
    assert [r["subject"] for r in rows] == ["pierwsza", "druga"]
    assert [r["uid"] for r in rows] == [20, 21]


def _hdr(uid, msgid, subject):
    return ("OK", [(f"{uid} (X-GM-MSGID {msgid} X-GM-THRID 1)".encode(), f"Subject: {subject}\r\n\r\n".encode())])


def test_mark_by_msgids_stores_seen_in_all_mail(fake_imap):
    fake_imap.search_result = ("OK", [b"42"])
    fake_imap.fetch_results["42"] = _hdr(42, 999, "Digest")
    out = messages.mark(msgids=["999"], imap=fake_imap)
    assert out["changed"] == 1
    assert out["messages"][0]["subject"] == "Digest"
    assert out["missing"] == []
    assert fake_imap.last_uid_call == ("STORE", ("42", "+FLAGS", "(\\Seen)"))


def test_mark_reports_missing_msgid(fake_imap):
    fake_imap.search_result = ("OK", [b""])
    out = messages.mark(msgids=["404"], imap=fake_imap)
    assert out["changed"] == 0
    assert out["missing"] == ["404"]


def test_mark_dry_run_does_not_store(fake_imap):
    fake_imap.search_result = ("OK", [b"10 11"])
    fake_imap.fetch_results["11"] = _hdr(11, 111, "A")
    fake_imap.fetch_results["10"] = _hdr(10, 110, "B")
    out = messages.mark(query="label:Digest is:unread", dry_run=True, imap=fake_imap)
    assert out["dry_run"] is True
    assert out["matched"] == 2
    assert out["changed"] == 0
    assert fake_imap.last_uid_call[0] != "STORE"


def test_mark_query_respects_limit_and_reports_total(fake_imap):
    fake_imap.search_result = ("OK", [b"1 2 3"])
    for uid in (1, 2, 3):
        fake_imap.fetch_results[str(uid)] = _hdr(uid, 100 + uid, f"S{uid}")
    out = messages.mark(query="label:Digest", limit=2, imap=fake_imap)
    assert out["matched"] == 3
    assert out["changed"] == 2
    assert fake_imap.last_uid_call == ("STORE", ("3,2", "+FLAGS", "(\\Seen)"))


def test_mark_unread_removes_flag(fake_imap):
    fake_imap.search_result = ("OK", [b"8"])
    fake_imap.fetch_results["8"] = _hdr(8, 88, "X")
    out = messages.mark(msgids=["88"], seen=False, imap=fake_imap)
    assert out["action"] == "mark-unread"
    assert fake_imap.last_uid_call == ("STORE", ("8", "-FLAGS", "(\\Seen)"))


def test_mark_requires_msgids_or_query(fake_imap):
    import pytest
    with pytest.raises(ValueError):
        messages.mark(imap=fake_imap)
