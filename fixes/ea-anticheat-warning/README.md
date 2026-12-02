# ea-anticheat-warning-1: warning sign on EA games with EA's anti-cheat (for 0.2.186)

Credit: Boris (brogamery2-byte, Madeira-27 fork, branch feat/ea-anticheat-warning, commit 20ad582, idea 6). Licence: Madeira's own, nothing third-party.
Ours on top: title list is now a data table (EAGamesRules.antiCheatTable, prefix + note); off switch `env.MADEIRA_EA_ANTICHEAT_WARNING = 0` (default on); catalog line.

What: EAGames.swift puts a yellow triangle by Battlefield 2042, Battlefield 6, EA SPORTS FC and skate. in the EA grid/list and a note in the game sheet. skate. is backed by a real 0xE111000B run. Host check in tests/host/check-ea-store.py.
Apply: vs public 0.2.181 repo layout, `git apply --check` clean. Catalog hunk: regenerate with gen-config-catalog.py if it does not apply.
Online: not a wall, nothing searched. Not compiled, not device-tested. Note the check-ea-store.py regex reads `antiCheatTitles = [...]`, which no longer matches the table: update that check when applying.
