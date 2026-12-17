"""
Async Livid API client (httpx) used by the Telegram bot.

Reverse-engineered from HAR captures of the real web app (Livid_Log_1..4).
See livid_client.py for the full endpoint notes; this is the async twin the
bot drives. Auth is the `__Secure-livid.session_token` cookie -- pass its value
to the constructor (session_store.load_token() is the usual source).
"""

from __future__ import annotations

import re
import html
import time
import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

import httpx

log = logging.getLogger("livid_bot")

API_BASE = "https://api.livid.com"
EMBED_BASE = "https://livid.com/embed"


class SessionExpiredError(RuntimeError):
    """Livid returned 401/403 -- the session token has expired or been revoked.
    Re-run auth.py to get a fresh one."""


def raise_for_status(resp: httpx.Response) -> None:
    """Like resp.raise_for_status(), but turns 401/403 into a clear
    SessionExpiredError so callers can prompt for re-login."""
    if resp.status_code in (401, 403):
        raise SessionExpiredError(f"Livid returned {resp.status_code} (session expired)")
    resp.raise_for_status()

# The appearance the account applied by hand in Livid_Log_2 and _3 -- reused as
# the automatic default for every upload.
DEFAULT_APPEARANCE = {
    "controlsAirplayEnabled": False,
    "controlsChromeCastEnabled": False,
    "controlsDefaultLogoEnabled": False,
    "controlsPIPEnabled": False,
    "controlsShareEnabled": False,
}


# Livid's list endpoints hand back at most 25 items per request unless you ask
# for more, plus a `nextCursor` (the id of the first item on the next page)
# whenever more remain. Without this the bot only ever saw a folder's first 25
# videos, so anything from the 26th on was unreachable -- e.g. in the "which
# video should this replace?" menu. We ask for a big page *and* follow the
# cursor, so folders of any size come back whole.
PAGE_LIMIT = 100

# Livid's web app cuts folder names to 128 characters.
FOLDER_NAME_MAX = 128


def _videos_page(body: dict) -> tuple[list, Optional[str]]:
    """(items, next_cursor) for GET /v1/videos/previews."""
    return body.get("videoPreviews") or [], body.get("nextCursor")


def _folders_page(body: dict) -> tuple[list, Optional[str]]:
    """(items, next_cursor) for GET /v2/folders[/{id}] -- the pagination keys
    live inside the "childFolders" block rather than at the top level."""
    child = body.get("childFolders") or {}
    return child.get("folders") or [], child.get("nextCursor")


def _by_name(folders: list[dict]) -> list[dict]:
    """Case-insensitive A-Z sort. We also ask the API for ascending order, but
    its sort is case-sensitive (all uppercase names come before lowercase ones),
    so re-sort locally to get a listing that reads alphabetically."""
    return sorted(folders, key=lambda f: (f.get("name") or "").lower())


_EPOCH = datetime.min.replace(tzinfo=timezone.utc)
_LEADING_DIGITS = re.compile(r"\s*(\d+)")


def title_date(title: str) -> Optional[datetime]:
    """The date a title starts with, if any: '430609 BBT Gathering' ->
    2026-06-09. The two-digit year counts from 1984 (43 -> 2026).

    Also accepts the 7-digit typo with an extra 0 after the year, as in
    '4301005 Monday Morning Education' (-> 431005). Anything that isn't a real
    date gives None."""
    m = _LEADING_DIGITS.match(title or "")
    if not m:
        return None
    digits = m.group(1)
    if len(digits) == 7 and digits[2] == "0":
        digits = digits[:2] + digits[3:]
    if len(digits) != 6:
        return None
    try:
        return datetime(1983 + int(digits[:2]), int(digits[2:4]), int(digits[4:]), tzinfo=timezone.utc)
    except ValueError:
        return None


def _parse_iso(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


@dataclass
class VideoPreview:
    id: str
    title: str
    slug: str
    folder_id: Optional[str]
    is_encoded: bool
    uploaded_at: Optional[datetime] = None

    @property
    def sort_date(self) -> datetime:
        """The date lists are ordered by: the date in the title when there is
        one (bulk-uploaded videos' upload dates don't follow when they were
        recorded), else when the video was uploaded to Livid."""
        return title_date(self.title) or self.uploaded_at or _EPOCH

    @classmethod
    def from_json(cls, d: dict) -> "VideoPreview":
        asset = d.get("currentVideoAsset") or {}
        return cls(
            id=d["id"],
            title=d.get("title") or "(untitled)",
            slug=d["slug"],
            folder_id=d.get("folderId"),
            is_encoded=bool(asset.get("moderationStatus") or asset.get("length")),
            uploaded_at=_parse_iso(d.get("createdAt") or d.get("uploadedAt")),
        )


class AsyncLividClient:
    """Async Livid API client using httpx."""

    def __init__(self, session_token: str):
        self.client = httpx.AsyncClient(
            headers={
                "Origin": "https://livid.com",
                "Referer": "https://livid.com/",
                "Accept": "application/json, text/plain, */*",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/150.0.0.0 Safari/537.36",
            },
            cookies={"__Secure-livid.session_token": session_token},
            timeout=30.0,
        )

    async def aclose(self) -> None:
        await self.client.aclose()

    # ---------- paging ----------

    async def _paged_get(self, path: str, params: dict, extract) -> tuple[list, dict]:
        """GET `path`, following `nextCursor` until the listing runs out.

        `extract(body)` pulls the (items, next_cursor) pair out of one response
        so the same loop serves both response shapes. Returns every item along
        with the first response body, so callers that need the rest of that body
        (get_folder's "folder" block) don't have to request it twice.
        """
        params = {**params, "limit": PAGE_LIMIT}
        r = await self.client.get(f"{API_BASE}{path}", params=params)
        raise_for_status(r)
        first = r.json()
        page, cursor = extract(first)
        items = list(page)

        seen = set()
        while cursor and cursor not in seen:
            seen.add(cursor)
            r = await self.client.get(f"{API_BASE}{path}", params={**params, "cursor": cursor})
            raise_for_status(r)
            page, cursor = extract(r.json())
            if not page:
                break
            items.extend(page)
        return items, first

    # ---------- folders ----------

    async def list_folders(self) -> list[dict]:
        folders, _ = await self._paged_get(
            "/v2/folders", {"orderByField": "name", "orderByDirection": "asc"}, _folders_page
        )
        return _by_name(folders)

    async def get_folder(self, folder_id: str) -> dict:
        """Returns {"folder": {...}, "childFolders": {"folders": [...]}}. The
        child folders are sorted A-Z here so every caller (get_folder and
        list_subfolders alike) gets the same alphabetical listing."""
        folders, data = await self._paged_get(
            f"/v2/folders/{folder_id}", {"orderByField": "name", "orderByDirection": "asc"}, _folders_page
        )
        child = data.setdefault("childFolders", {})
        child["folders"] = _by_name(folders)
        child.pop("nextCursor", None)  # every page is folded in, so it's stale
        return data

    async def list_subfolders(self, folder_id: str) -> list[dict]:
        data = await self.get_folder(folder_id)
        return data["childFolders"]["folders"]

    async def folder_video_counts(self, folder_ids: list[str]) -> dict[str, int]:
        """POST /v2/folders/video-counts -> {folderId: count}.

        Use this, not folder["_count"]["videos"]: since Dec 2026 Livid returns
        0 there for every folder, even ones holding videos.

        Each count includes the videos in the folder's subfolders. Only pass
        sibling folders: if one id is an ancestor of another, Livid folds the
        descendant into the ancestor's total and drops it from the reply.
        """
        if not folder_ids:
            return {}
        r = await self.client.post(f"{API_BASE}/v2/folders/video-counts", json={"ids": folder_ids})
        raise_for_status(r)
        return {k: int(v or 0) for k, v in (r.json() or {}).items()}

    # ---------- folders: write ----------
    # From the web app's own code (Dec 2026): its "New folder" button sends
    # POST /v1/folders {name, parentFolderId}, and its delete button sends
    # POST /v1/folders/delete {areAllFoldersSelected, currentFolderId, ids}.

    async def create_folder(self, name: str, parent_folder_id: Optional[str]) -> dict:
        """Create a folder under parent_folder_id (None = top level) and return
        it ({"id", "name", ...}). Livid does not stop duplicate names, so check
        the parent's subfolders first (see main.py)."""
        name = (name or "").strip()
        if not name:
            raise ValueError("A folder needs a name.")
        if len(name) > FOLDER_NAME_MAX:
            raise ValueError(f"Folder names can be at most {FOLDER_NAME_MAX} characters.")
        r = await self.client.post(
            f"{API_BASE}/v1/folders", json={"name": name, "parentFolderId": parent_folder_id}
        )
        raise_for_status(r)
        data = r.json() or {}
        # Accept either {"id": ...} or {"folder": {"id": ...}}.
        folder = data.get("folder") if isinstance(data.get("folder"), dict) else data
        if not folder.get("id"):
            raise RuntimeError(f"Livid didn't return the new folder's id: {data}")
        return folder

    async def delete_folder(self, folder_id: str, parent_folder_id: Optional[str]) -> dict:
        """Delete ONE folder (and anything in it). areAllFoldersSelected is
        always False: True would delete every folder in the parent. Not wired
        to any bot button; used for clean-up."""
        if not folder_id:
            raise ValueError("folder_id is required")
        r = await self.client.post(
            f"{API_BASE}/v1/folders/delete",
            json={"areAllFoldersSelected": False, "currentFolderId": parent_folder_id, "ids": [folder_id]},
        )
        raise_for_status(r)
        return r.json() if r.content else {}

    # ---------- videos: read ----------

    async def list_videos(self, folder_id: str) -> list[VideoPreview]:
        """Every video in the folder -- all pages, not just the API's first 25 --
        newest first by VideoPreview.sort_date (title date, else upload date).
        Videos with the same date put the later upload first, then go A-Z."""
        raw, _ = await self._paged_get(
            "/v1/videos/previews",
            {"folderId": folder_id, "orderByField": "createdAt", "orderByDirection": "desc"},
            _videos_page,
        )
        videos = sorted((VideoPreview.from_json(v) for v in raw), key=lambda v: v.title.lower())
        # Stable sort: the A-Z order above survives among exact ties.
        videos.sort(key=lambda v: (v.sort_date, v.uploaded_at or _EPOCH), reverse=True)
        return videos

    async def find_video(self, folder_id: str, video_id: str) -> Optional[VideoPreview]:
        for v in await self.list_videos(folder_id):
            if v.id == video_id:
                return v
        return None

    async def get_video(self, video_id: str) -> dict:
        r = await self.client.get(f"{API_BASE}/v1/videos/id/{video_id}")
        raise_for_status(r)
        return r.json()

    # ---------- videos: metadata / privacy / appearance ----------

    async def update_video(self, video_id: str, **fields) -> dict:
        """PUT /v1/videos/id/{id} -- rename, privacy, password, embedEnabled."""
        r = await self.client.put(f"{API_BASE}/v1/videos/id/{video_id}", json=fields)
        raise_for_status(r)
        return r.json() if r.content else {}

    async def set_privacy(self, video_id: str, privacy: str, *, embed_enabled: Optional[bool] = None) -> dict:
        body = {"privacyPage": privacy}
        if embed_enabled is not None:
            body["embedEnabled"] = embed_enabled
        return await self.update_video(video_id, **body)

    async def set_password(self, video_id: str, password: str) -> dict:
        await self.set_privacy(video_id, "password")
        return await self.update_video(video_id, privacyPassword=password)

    async def update_appearance(self, video_id: str, **fields) -> dict:
        """PUT /v1/player-configurations/{id}. Resolves the config id from the
        video detail (video['playerConfiguration']['id'])."""
        detail = await self.get_video(video_id)
        pc_id = (detail.get("playerConfiguration") or {}).get("id")
        if not pc_id:
            raise RuntimeError(f"video {video_id} has no playerConfiguration.id")
        r = await self.client.put(f"{API_BASE}/v1/player-configurations/{pc_id}", json=fields)
        raise_for_status(r)
        return r.json() if r.content else {}

    # ---------- transcript ----------

    async def generate_transcript(self, video_id: str) -> dict:
        r = await self.client.post(f"{API_BASE}/v1/videos/id/{video_id}/generate-transcript")
        raise_for_status(r)
        return r.json() if r.content else {}

    # ---------- encode status (poll + SSE early-wake) ----------

    async def batch_status(self, video_ids: list[str]) -> dict:
        r = await self.client.post(f"{API_BASE}/v1/videos/batch-status", json={"videoIds": video_ids})
        raise_for_status(r)
        return r.json()

    async def _pump_stream_events(self, stream_url: str, wake: "asyncio.Event") -> None:
        """Listen to a Livid SSE stream forever, setting `wake` on every real
        push ('data:'/'event:' line). Keep-alive comment lines (': ...') are
        ignored. Reconnects on any hiccup. Cancel the task to stop it.

        This is only an *early-wake hint*: the caller still polls on a fixed
        cadence, so correctness never depends on the stream actually pushing --
        it just makes the caller react sooner when it does."""
        sse_timeout = httpx.Timeout(connect=15.0, read=120.0, write=15.0, pool=15.0)
        while True:
            try:
                async with self.client.stream(
                    "GET", stream_url,
                    headers={"Accept": "text/event-stream"}, timeout=sse_timeout,
                ) as r:
                    raise_for_status(r)
                    async for line in r.aiter_lines():
                        if line.startswith("data:") or line.startswith("event:"):
                            wake.set()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                log.debug("SSE %s hiccup (%s); reconnecting", stream_url, exc)
                await asyncio.sleep(3)

    async def _wait_until(self, check, stream_url: str, timeout_seconds: int, poll_seconds: int) -> dict:
        """Poll `check()` on a fixed cadence (the reliable backbone), but wake
        early whenever the SSE stream pushes an event. `check()` returns a
        truthy value to stop (returned here) or None to keep waiting."""
        got = await check()
        if got is not None:
            return got

        wake = asyncio.Event()
        pump = asyncio.create_task(self._pump_stream_events(stream_url, wake))
        try:
            deadline = time.monotonic() + timeout_seconds
            while time.monotonic() < deadline:
                try:
                    await asyncio.wait_for(wake.wait(), timeout=poll_seconds)
                except asyncio.TimeoutError:
                    pass  # cadence tick -- check anyway
                wake.clear()
                got = await check()
                if got is not None:
                    return got
            raise TimeoutError(f"timed out waiting on {stream_url}")
        finally:
            pump.cancel()
            try:
                await pump
            except (asyncio.CancelledError, Exception):
                pass

    async def wait_for_encode(self, video_id: str, timeout_seconds: int = 7200, poll_seconds: int = 15) -> dict:
        """Wait until the video finishes transcoding. Polls batch-status every
        `poll_seconds` (guaranteed progress) and wakes early on updates-stream
        pushes. Returns the batch-status entry."""
        async def check():
            video = (await self.batch_status([video_id]))["videos"][0]
            if video.get("encodeStatus") == "FAILED":
                raise RuntimeError(f"encode failed for {video_id}")
            return video if video.get("isEncoded") else None

        url = f"{API_BASE}/v1/videos/id/{video_id}/updates-stream"
        return await self._wait_until(check, url, timeout_seconds, poll_seconds)


def build_embed_snippet(slug: str, title: str) -> str:
    """The full 'Share & Embed' block: responsive iframe + an 'Open in Full
    Screen' button, matching what Livid's share modal hands out."""
    embed_url = f"{EMBED_BASE}/{slug}"
    safe_title = html.escape(title, quote=True)
    return f'''<div style="padding:56.25% 0 0 0;position:relative;width:100%;"><iframe style="position:absolute;top:0;left:0;width:100%;height:100%;" allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture; web-share" allowfullscreen frameborder="0" referrerpolicy="strict-origin-when-cross-origin" src="{embed_url}" title="{safe_title}"></iframe></div>

<div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; text-align: center; width: 100%;">

  <!-- THE COMPLEMENTARY FULLSCREEN BUTTON -->
  <div style="padding-top: 14px;">
    <a href="{embed_url}" target="_blank" style="display: inline-block; background-color: #111111; color: #ffffff; padding: 10px 20px; font-size: 14px; font-weight: 500; text-decoration: none; border-radius: 6px;">
      Open in Full Screen ↗
    </a>
  </div>

</div>'''
