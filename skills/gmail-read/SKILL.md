---
name: gmail-read
description: 'Use when reading or searching the Gmail mailbox — listing messages by Gmail query, reading a message, viewing a thread, or marking messages as read/unread. Triggers: "sprawdź maile na gmailu", "znajdź wiadomość od X na gmailu", "przeczytaj nieprzeczytane gmail", "pokaż wątek", "oznacz jako przeczytane", "oznacz jako nieprzeczytane".'
---

# gmail-read

Odczyt i wyszukiwanie skrzynki Gmail przez IMAP (`X-GM-RAW` — natywna składnia Gmaila).
Wynik to JSON.

## Użycie

```bash
# Wyszukiwanie skladnia Gmaila (from:, subject:, is:unread, after:, has:attachment ...)
gmail search "from:allegro is:unread" --limit 20

# Tylko nieprzeczytane z INBOX
gmail search --unread --limit 10

# Inny folder
gmail search "faktura" --folder "[Gmail]/All Mail"

# Pelna tresc wiadomosci po msgid (z wyniku search)
gmail get 17000000000000001

# Caly watek po thrid
gmail thread 17000000000000009
```

## Zasady
- `search` zwraca From/Subject/Date/msgid/thrid. Pełną treść pobieraj `get` na żądanie.
- Nie wypisuj pełnych treści wrażliwych wiadomości bez potrzeby.

- `--folder` przyjmuje nazwę folderu tak, jak go widzi konto (może być zlokalizowana, np. `[Gmail]/Wszystkie`); nazwy ze spacją są cytowane automatycznie, a polskie znaki kodowane do modified UTF-7 (np. `[Gmail]/Wysłane` → `[Gmail]/Wys&AUI-ane`; można też podać nazwę już zakodowaną). `get`/`thread` same znajdują folder „Wszystkie” po atrybucie `\All`.

## Oznaczanie jako przeczytane / nieprzeczytane

```bash
# Plan bez zmian (naglowki trafien), potem wykonanie
gmail mark-read --query "label:Digest is:unread" --limit 50 --dry-run
gmail mark-read --query "label:Digest is:unread" --limit 50

# Po msgid (z wyniku search), mozna podac kilka
gmail mark-read 17000000000000001 17000000000000002

# Cofniecie
gmail mark-unread 17000000000000001
```

- Szuka w folderze „Wszystkie” (atrybut `\All`), więc etykiety i inne foldery nie przeszkadzają.
- `--query` obejmuje najwyżej `--limit` najnowszych trafień (domyślnie 50). `matched` w wyniku
  to liczba wszystkich trafień, a `changed` to liczba faktycznie zmienionych. Gdy `matched`
  jest większe niż `changed`, uruchom ponownie albo zwiększ limit.
- `missing` to msgid, których nie znaleziono.
- Zmiana flag jest wyjściowa (widać ją w skrzynce). Przy zapytaniu najpierw zrób `--dry-run`
  i pokaż użytkownikowi, co zostanie oznaczone. Nie oznaczaj maili jako przeczytane z własnej
  inicjatywy, tylko na prośbę — wyjątek: skill, który robi to domyślnie dla maili przez siebie
  przetworzonych (np. `ingest-journals` w trybie Digest).
