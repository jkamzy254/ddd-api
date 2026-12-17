"""
The bot's side of the unified material ("Mat") tables -- sql/06_bot.sql.

    spMatBotUser          who a Telegram account is (UID, IT admin?)
    spMatSyncLividFolder  record a Livid folder and where its videos belong
    spMatSaveTarget       for a folder and a person: collection, category,
                          may they manage it, does a category need choosing
    fnMatCategoriesFor    the categories that can be used in a collection
    spMatSaveItem         save one video (into the old app's table too, where
                          there is one -- the hybrid period)
    spMatLinkTelegram     link / unlink a Telegram account (IT admins only)

Until those procedures are installed, installed() is False and main.py keeps
the bot's earlier behaviour (anyone can use it; Database saves go to HSP).

Every call is blocking Django/pyodbc work, run off the event loop with
asyncio.to_thread. Folder records, people and permissions are cached briefly so
browsing doesn't hit SQL Server on every tap.
"""

from __future__ import annotations

import time
import asyncio
import logging
from dataclasses import dataclass
from datetime import date
from typing import Optional

from django.db import connection, close_old_connections

log = logging.getLogger("livid_bot")

INSTALLED_TTL = 300   # re-check that the Mat procedures exist every 5 minutes
USER_TTL = 120        # who someone is
TARGET_TTL = 60       # what they may do in a folder


# ---------- plumbing ----------

def _rows(cursor) -> list[dict]:
    cols = [c[0] for c in cursor.description]
    return [dict(zip(cols, r)) for r in cursor.fetchall()]


def _last_rowset(cursor, must_have: str) -> list[dict]:
    """The last result set that has a `must_have` column. A procedure that
    calls an older one (spHSPVideoUpload, ...) can pass that one's result sets
    through ahead of its own answer."""
    found: list[dict] = []
    while True:
        if cursor.description and must_have in [c[0] for c in cursor.description]:
            found = _rows(cursor)
        if not cursor.nextset():
            return found


def _run(sql: str, params: list, must_have: str) -> list[dict]:
    # The bot is a long-lived process outside Django's request cycle, so nothing
    # else closes a connection the server has dropped while idle.
    close_old_connections()
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return _last_rowset(cursor, must_have)


async def _arun(sql: str, params: list, must_have: str) -> list[dict]:
    return await asyncio.to_thread(_run, sql, params, must_have)


# ---------- installed? ----------

_installed: tuple[float, bool] = (0.0, False)


def _check_installed() -> bool:
    rows = _run(
        "SELECT CAST(CASE WHEN OBJECT_ID(N'dbo.spMatSaveItem', N'P') IS NOT NULL "
        "AND OBJECT_ID(N'dbo.spMatBotUser', N'P') IS NOT NULL THEN 1 ELSE 0 END AS BIT) AS Installed",
        [], "Installed")
    return bool(rows and rows[0]["Installed"])


async def installed() -> bool:
    """True once sql/01-06 are on this database. A failed check counts as not
    installed (logged), so the bot falls back to its earlier behaviour."""
    global _installed
    at, value = _installed
    if time.monotonic() - at < INSTALLED_TTL:
        return value
    try:
        value = await asyncio.to_thread(_check_installed)
    except Exception as exc:
        log.warning("Mat check failed: %s", exc)
        value = False
    _installed = (time.monotonic(), value)
    return value


# ---------- people ----------

@dataclass
class BotUser:
    telegram_id: int
    uid: Optional[str]
    source: Optional[str]    # Linked / Codey / Blocked / None
    name: Optional[str]
    is_it_admin: bool


_users: dict[int, tuple[float, BotUser]] = {}


async def bot_user(telegram_id: int, fresh: bool = False) -> BotUser:
    hit = _users.get(telegram_id)
    if hit and not fresh and time.monotonic() - hit[0] < USER_TTL:
        return hit[1]
    rows = await _arun("EXEC dbo.spMatBotUser @TelegramID=%s", [telegram_id], "UID")
    r = rows[0] if rows else {}
    user = BotUser(telegram_id, r.get("UID"), r.get("Source"), r.get("Name"), bool(r.get("IsITAdmin")))
    _users[telegram_id] = (time.monotonic(), user)
    return user


async def link_telegram(actor_uid: str, telegram_id: int, uid: Optional[str], active: bool = True,
                        note: Optional[str] = None) -> tuple[bool, str]:
    rows = await _arun(
        "EXEC dbo.spMatLinkTelegram @ActorUID=%s, @TelegramID=%s, @UID=%s, @Note=%s, @Active=%s",
        [actor_uid, telegram_id, uid or "(none)", note, 1 if active else 0], "Ok")
    _users.pop(telegram_id, None)
    _targets.clear()
    r = rows[0] if rows else {"Ok": False, "Res": "No answer from spMatLinkTelegram."}
    return bool(r["Ok"]), r["Res"]


# ---------- folders ----------

# folder id -> (name, parent id) last recorded, so unchanged folders are skipped.
_synced: dict[str, tuple[str, Optional[str]]] = {}


async def sync_folder(folder_id: str, parent_id: Optional[str], name: str, path: Optional[str]) -> dict:
    rows = await _arun(
        "EXEC dbo.spMatSyncLividFolder @LividFolderID=%s, @ParentLividFolderID=%s, @Name=%s, @Path=%s",
        [folder_id, parent_id, name, path], "CollectionID")
    _synced[folder_id] = (name, parent_id)
    return rows[0] if rows else {}


async def ensure_chain(stack: list[str], names: list[str]) -> None:
    """Record every folder from the top down to stack[-1] (a parent must be
    recorded before its children). Folders already recorded under the same
    name and parent are skipped. If the database no longer matches this
    process's memory of it (e.g. the Mat tables were reinstalled), it starts
    again from the top, recording every folder."""
    for attempt in (1, 2):
        try:
            for i, folder_id in enumerate(stack):
                parent = stack[i - 1] if i else None
                name = names[i] if i < len(names) else folder_id
                if _synced.get(folder_id) == (name, parent):
                    continue
                await sync_folder(folder_id, parent, name, "/".join(names[:i + 1]))
            return
        except Exception:
            if attempt == 2:
                raise
            _synced.clear()


def forget_folder_cache() -> None:
    _synced.clear()
    _targets.clear()


# ---------- saving ----------

@dataclass
class SaveTarget:
    collection_id: int
    collection_path: str
    category_id: Optional[int]
    category_name: Optional[str]
    can_manage: bool
    area: Optional[str]           # BBT / BTM / HSP / MLT: the old app that also gets the row
    needs_category: bool

    @property
    def place(self) -> str:
        return self.collection_path + (f" › {self.category_name}" if self.category_name else "")


_targets: dict[tuple[str, str], tuple[float, Optional[SaveTarget]]] = {}


async def save_target(folder_id: str, uid: str, fresh: bool = False) -> Optional[SaveTarget]:
    """None if the folder has not been recorded (call ensure_chain first)."""
    key = (folder_id, uid)
    hit = _targets.get(key)
    if hit and not fresh and time.monotonic() - hit[0] < TARGET_TTL:
        return hit[1]
    rows = await _arun("EXEC dbo.spMatSaveTarget @LividFolderID=%s, @UID=%s", [folder_id, uid], "CollectionID")
    t = None
    if rows:
        r = rows[0]
        t = SaveTarget(r["CollectionID"], r["CollectionPath"] or "", r["CategoryID"], r["CategoryName"],
                       bool(r["CanManage"]), r["Area"], bool(r["NeedsCategory"]))
    if t is not None:  # an unrecorded folder is not cached: it is recorded next
        _targets[key] = (time.monotonic(), t)
    return t


async def categories_for(collection_id: int, type_: str = "Video") -> list[tuple[int, str]]:
    rows = await _arun(
        "SELECT ID, Name FROM dbo.fnMatCategoriesFor(%s) WHERE Type = %s ORDER BY SortOrder, Name",
        [collection_id, type_], "ID")
    return [(r["ID"], r["Name"]) for r in rows]


@dataclass
class SaveResult:
    ok: bool
    message: str
    item_id: Optional[int] = None
    legacy_table: Optional[str] = None
    legacy_id: Optional[int] = None


async def save_item(actor_uid: str, collection_id: int, category_id: Optional[int], name: str,
                    link_id: str, livid_video_id: Optional[str], material_date: Optional[date],
                    type_: str = "Video") -> SaveResult:
    rows = await _arun(
        "EXEC dbo.spMatSaveItem @ActorUID=%s, @CollectionID=%s, @CategoryID=%s, @Type=%s, @Name=%s, "
        "@LinkID=%s, @LividVideoID=%s, @MaterialDate=%s, @Via=%s",
        [actor_uid, collection_id, category_id, type_, name, link_id, livid_video_id, material_date, "Bot"],
        "Ok")
    if not rows:
        return SaveResult(False, "No answer from spMatSaveItem.")
    r = rows[0]
    return SaveResult(bool(r["Ok"]), r["Res"], r.get("ItemID"), r.get("LegacyTable"), r.get("LegacyID"))
