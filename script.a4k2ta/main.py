# -*- coding: utf-8 -*-
"""script.a4k2ta - TurkceAltyazi rating and comments in A4KStreaming.

Because A4KStreaming's own "..." menu is not a Kodi context menu, this add-on
appends a small, reversible block to the end of A4K's listing.py file. The block
adds a "TurkceAltyazi: rating / comments" row to the menu. When the row is
pressed, this add-on fetches the TA page using the IMDb ID.

Default view: the TA rating, vote/comment counts and the first 3 comments from
the main page. If desired, "Comments page 1" opens the first page of the
comments section.
"""

import io
import json
import os
import sys
import time

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

ADDON = xbmcaddon.Addon()
ADDON_NAME = ADDON.getAddonInfo("name")
ADDON_PATH = ADDON.getAddonInfo("path")

if ADDON_PATH and ADDON_PATH not in sys.path:
    sys.path.insert(0, ADDON_PATH)

import ta  # noqa: E402  (after ADDON_PATH has been added to sys.path)

A4K_ID = "plugin.video.a4kstreaming"
LOGINFO = getattr(xbmc, "LOGINFO", 1)

BLOCK_FILE = os.path.join(ADDON_PATH, "resources", "patch_block.py")
BLOCK_START = "# >>> a4k2ta"
BLOCK_END = "# <<< a4k2ta"
BACKUP_SUFFIX = ".a4k2ta.bak"
LABEL = "TurkceAltyazi: rating / comments"
CACHE_TTL = 12 * 3600

ACTIONS = ("menu", "patch", "unpatch", "status", "clear", "show")


def log(message):
    xbmc.log("[script.a4k2ta] %s" % message, LOGINFO)


def notify(message, warning=False):
    xbmcgui.Dialog().notification(
        ADDON_NAME,
        message,
        xbmcgui.NOTIFICATION_WARNING if warning else xbmcgui.NOTIFICATION_INFO,
        5000,
    )


def short_error(exc):
    text = " ".join(str(exc).split())
    return text[:140] + ("..." if len(text) > 140 else "")


# ---------------------------------------------------------------- file operations

def read_text(path):
    with io.open(path, "r", encoding="utf-8", newline="") as handle:
        return handle.read()


def write_text(path, text):
    with io.open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def strip_block(text):
    """Removes a previously added a4k2ta block (regardless of version)."""
    while True:
        start = text.find(BLOCK_START)
        if start < 0:
            return text
        end = text.find(BLOCK_END, start)
        if end < 0:  # incomplete block
            return text[:start].rstrip() + "\n"
        end = text.find("\n", end)
        if end < 0:
            end = len(text)
        else:
            end += 1
        before = text[:start].rstrip("\r\n")
        after = text[end:].lstrip("\r\n")
        text = (before + "\n" + after) if after else (before + "\n")
        text = text.rstrip() + "\n"


def block_text():
    block = read_text(BLOCK_FILE)
    return block.replace("__A4K2TA_LABEL__", repr(LABEL)).rstrip() + "\n"


def a4k_listing_path():
    if not xbmc.getCondVisibility("System.HasAddon(%s)" % A4K_ID):
        return None
    try:
        addon = xbmcaddon.Addon(A4K_ID)
        root = addon.getAddonInfo("path")
    except Exception:
        return None
    path = os.path.join(root, "a4kStreaming", "listing.py")
    return path if os.path.isfile(path) else None


def patch_result():
    """(status, detail): added | updated | exists | noa4k | nofile | error"""
    path = a4k_listing_path()
    if not path:
        return ("noa4k", "")
    try:
        original = read_text(path)
        was_patched = BLOCK_START in original
        cleaned = strip_block(original)
        patched = cleaned.rstrip() + "\n\n" + block_text()
        compile(patched, path, "exec")
        if patched == original:
            return ("exists", path)
        backup = path + BACKUP_SUFFIX
        if not was_patched:
            # The file is currently unpatched (first install or an A4K update):
            # the backup should hold the current state so it can be restored.
            write_text(backup, original)
        elif not os.path.isfile(backup):
            # If there is no backup, save the unpatched state (never back up the patched state).
            write_text(backup, cleaned)
        write_text(path, patched)
        log("A4KStreaming patched: %s" % path)
        return ("updated" if was_patched else "added", path)
    except Exception as exc:
        log("Patch error: %s" % exc)
        return ("error", "%s: %s" % (path, exc))


def unpatch_result():
    path = a4k_listing_path()
    if not path:
        return ("noa4k", "")
    try:
        original = read_text(path)
        cleaned = strip_block(original)
        if cleaned == original:
            return ("clean", path)
        compile(cleaned, path, "exec")
        write_text(path, cleaned)
        log("A4KStreaming patch removed: %s" % path)
        return ("removed", path)
    except Exception as exc:
        log("Removal error: %s" % exc)
        return ("error", "%s: %s" % (path, exc))


def is_patched():
    path = a4k_listing_path()
    if not path:
        return False
    try:
        return BLOCK_START in read_text(path)
    except Exception:
        return False


# -------------------------------------------------------------------- cache

def profile_path():
    try:
        path = ADDON.getAddonInfo("profile")
    except Exception:
        path = ""
    if not path:
        path = os.path.join(ADDON_PATH, "profile")
    # Kodi gives the profile path in the form special://profile/... . os.path
    # and io.open do not understand this path; it must be translated into a real
    # file path.
    if path.startswith("special://"):
        try:
            path = xbmcvfs.translatePath(path)
        except Exception:
            try:
                path = xbmc.translatePath(path)  # older Kodi versions
            except Exception:
                pass
    return path


def cache_dir():
    path = os.path.join(profile_path(), "cache")
    try:
        if not os.path.isdir(path):
            os.makedirs(path)
    except OSError:
        pass
    return path


def cache_file(imdb, kind):
    return os.path.join(cache_dir(), "%s-%s.json" % (ta.imdb_digits(imdb), kind))


def load_cache(path):
    try:
        with io.open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:
        return None


def save_cache(path, data):
    try:
        with io.open(path, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(data, ensure_ascii=False, indent=1))
    except Exception as exc:
        log("Could not write cache: %s" % exc)


def clear_cache():
    count = 0
    try:
        for name in os.listdir(cache_dir()):
            if not name.endswith(".json"):
                continue
            try:
                os.remove(os.path.join(cache_dir(), name))
                count += 1
            except OSError:
                pass
    except OSError:
        pass
    return count


def get_title(imdb, force=False):
    digits = ta.imdb_digits(imdb)
    path = cache_file(digits, "title")
    cached = load_cache(path)
    if (
        cached
        and not force
        and time.time() - cached.get("ts", 0) < CACHE_TTL
        and cached.get("data")
    ):
        return cached["data"], False

    try:
        data = ta.fetch_title(digits)
    except Exception as exc:
        if cached and cached.get("data"):
            log("Using cached title: %s" % exc)
            return cached["data"], True
        raise
    save_cache(path, {"ts": time.time(), "data": data})
    return data, False


def get_comments(imdb, url, force=False):
    digits = ta.imdb_digits(imdb)
    path = cache_file(digits, "comments")
    cached = load_cache(path)
    if (
        cached
        and not force
        and cached.get("url") == url
        and time.time() - cached.get("ts", 0) < CACHE_TTL
        and cached.get("comments")
    ):
        return cached["comments"], False

    try:
        comments = ta.fetch_comments(url)
    except Exception as exc:
        if cached and cached.get("url") == url and cached.get("comments"):
            log("Using cached comments: %s" % exc)
            return cached["comments"], True
        raise
    save_cache(
        path, {"ts": time.time(), "url": url, "comments": comments}
    )
    return comments, False


# --------------------------------------------------------------------- display

def fmt_number(value):
    try:
        return "{:,}".format(int(value)).replace(",", ".")
    except Exception:
        return str(value)


def fmt_rating(value):
    try:
        return ("%.1f" % float(value)).replace(".", ",")
    except Exception:
        return str(value)


def fmt_summary(data, stale=False):
    lines = [data.get("display_title") or data.get("title") or "TurkceAltyazi"]
    if data.get("rating") is not None:
        line = "TA rating: %s/10" % fmt_rating(data["rating"])
        if data.get("votes"):
            line += " (%s votes)" % fmt_number(data["votes"])
        lines.append(line)
    else:
        lines.append("TA rating: -")
    if data.get("comment_count") is not None:
        lines.append("Comments: %s" % fmt_number(data["comment_count"]))
    if stale:
        lines.append("(shown from cache)")
    return "\n".join(lines)


def fmt_comment(comment):
    meta = [comment.get("author") or "?"]
    if comment.get("date"):
        meta.append(comment["date"])
    if comment.get("rating"):
        meta.append("%s/10" % comment["rating"])
    if comment.get("likes"):
        meta.append("%s likes" % fmt_number(comment["likes"]))
    return "%s\n%s" % (" | ".join(meta), comment.get("text") or "")


def fmt_list_item(comment):
    meta = [comment.get("author") or "?"]
    if comment.get("date"):
        meta.append(comment["date"])
    if comment.get("rating"):
        meta.append("%s/10" % comment["rating"])
    snippet = " ".join((comment.get("text") or "").split())
    if len(snippet) > 70:
        snippet = snippet[:67].rstrip() + "..."
    return "%s - %s" % (" | ".join(meta), snippet)


# Because Kodi's textviewer is hard to scroll through long text with a remote,
# we split the text into chunks that fit on screen. After each chunk we show an
# explicit "Next page" option; the \f character means a forced page break.
PAGE_CHARS = 850


def _split_segment(text, size=PAGE_CHARS):
    """Splits text into chunks that fit on screen, wrapping long lines too."""
    pages = []
    current = ""
    for line in (text or "").split("\n"):
        remaining = line
        while remaining:
            room = size - len(current) - (1 if current else 0)
            if room <= 0:
                pages.append(current.strip())
                current = ""
                continue
            if len(remaining) <= room:
                current += ("\n" if current else "") + remaining
                break
            # Take as much as fits in the remaining space, at a word boundary.
            cut = remaining.rfind(" ", 0, room + 1)
            if cut <= 0:
                cut = room
            part, remaining = remaining[:cut].rstrip(), remaining[cut:].lstrip()
            current += ("\n" if current else "") + part
            pages.append(current.strip())
            current = ""
    if current.strip():
        pages.append(current.strip())
    return pages


def split_pages(text, size=PAGE_CHARS):
    pages = []
    for segment in (text or "").split("\f"):
        pages.extend(_split_segment(segment, size))
    return [page for page in pages if page] or [""]


def show_paged_text(heading, text, extra_options=None):
    """Shows text page by page; returns the selected extra option (or None)."""
    pages = split_pages(text)
    index = 0
    extras = list(extra_options or [])
    while True:
        title = heading
        if len(pages) > 1:
            title = "%s (%d/%d)" % (heading, index + 1, len(pages))
        xbmcgui.Dialog().textviewer(title, pages[index])

        options = []
        if index < len(pages) - 1:
            options.append("Next page")
        if index > 0:
            options.append("Previous page")
        options.extend(extras)
        if "Close" not in options:
            options.append("Close")

        choice = xbmcgui.Dialog().select(title, options)
        if choice < 0:
            return None
        selected = options[choice]
        if selected == "Next page":
            index += 1
            continue
        if selected == "Previous page":
            index -= 1
            continue
        if selected == "Close":
            return None
        return selected


def show_first_page(imdb, data):
    url = data.get("comments_url") or ""
    if not url:
        notify("No comments page URL.", True)
        return

    heading = "TurkceAltyazi - Comments (page 1)"
    comments = []
    while True:
        if not comments:
            try:
                comments, _stale = get_comments(imdb, url, False)
            except Exception as exc:
                log("Could not get comments: %s" % exc)
                notify("Could not get comments: %s" % short_error(exc), True)
                return

        items = ["Refresh (%d comments)" % len(comments)]
        items.extend(fmt_list_item(comment) for comment in comments)
        choice = xbmcgui.Dialog().select(heading, items)
        if choice < 0:
            return

        if choice == 0:
            try:
                comments, _stale = get_comments(imdb, url, True)
            except Exception as exc:
                log("Refresh failed: %s" % exc)
                notify("Could not refresh: %s" % short_error(exc), True)
            continue

        comment = comments[choice - 1]
        show_paged_text(
            "Comment - %s" % (comment.get("author") or "?"),
            fmt_comment(comment),
        )


def show_ta(imdb, force=False):
    digits = ta.imdb_digits(imdb)
    if not digits:
        notify("No IMDb ID found.", True)
        return

    try:
        data, stale = get_title(digits, force)
    except Exception as exc:
        log("Could not get title: %s" % exc)
        notify("Could not reach TurkceAltyazi: %s" % short_error(exc), True)
        return

    comments = list(data.get("comments") or [])
    source = "Main page"
    if not comments and data.get("comments_url"):
        try:
            page_comments, page_stale = get_comments(
                digits, data["comments_url"], force
            )
            comments = page_comments[:3]
            source = "Comments page"
            stale = stale or page_stale
        except Exception as exc:
            log("Could not get comments: %s" % exc)

    text = fmt_summary(data, stale)
    if comments:
        text += "\n\n%s - first %d comments:" % (source, len(comments[:3]))
        for comment in comments[:3]:
            # We do not use a forced page break: we want the comment text to be
            # visible together with the summary on the first screen, with the
            # rest continuing via "Next page".
            text += "\n\n" + fmt_comment(comment)
    else:
        text += "\n\nNo comments found."

    heading = "TurkceAltyazi"
    options = []
    if data.get("comments_url"):
        options.append("Comments page 1")
    options.append("Yenile")

    selected = show_paged_text(heading, text, options)
    if selected == "Comments page 1":
        show_first_page(digits, data)
    elif selected == "Yenile":
        show_ta(digits, force=True)


# ------------------------------------------------------------------ menu / flow

def show_result(kind, path):
    messages = {
        "added": "Row added. Close and reopen A4KStreaming (or restart Kodi); \"TurkceAltyazi: rating / comments\" will appear in the movie/series \"...\" menu.",
        "updated": "Row updated. Close and reopen A4KStreaming.",
        "exists": "The row is already installed; nothing changed.",
        "removed": "Row removed. Close and reopen A4KStreaming.",
        "clean": "The row is not installed.",
        "noa4k": "A4KStreaming (plugin.video.a4kstreaming) is not installed.",
        "nofile": "A4KStreaming's listing.py file was not found.",
        "error": "The file could not be updated (no write permission or the file changed).",
    }
    message = messages.get(kind, messages["error"])
    if kind in ("nofile", "error") and path:
        message = "%s\n%s" % (message, path)
    log("Result: %s %s" % (kind, path))
    xbmcgui.Dialog().ok(ADDON_NAME, message)


def status_dialog():
    path = a4k_listing_path()
    if not path:
        xbmcgui.Dialog().ok(ADDON_NAME, "A4KStreaming is not installed.")
        return
    state = "Row installed." if is_patched() else "Row not installed."
    xbmcgui.Dialog().ok(ADDON_NAME, "%s\n\n%s" % (state, path))


def menu():
    options = [
        "Add row to A4K menu",
        "Remove from A4K menu",
        "Status",
        "Clear cache",
        "Close",
    ]
    choice = xbmcgui.Dialog().select(ADDON_NAME, options)
    if choice == 0:
        show_result(*patch_result())
    elif choice == 1:
        show_result(*unpatch_result())
    elif choice == 2:
        status_dialog()
    elif choice == 3:
        count = clear_cache()
        notify("Cache cleared (%d files)." % count)


def main():
    args = [value for value in sys.argv[1:] if value]
    action = "menu"
    if args and args[0] in ACTIONS:
        action = args[0]

    if action == "show":
        imdb = args[1] if len(args) > 1 else ""
        log("Show: %s" % imdb)
        show_ta(imdb)
        return

    if action == "clear":
        count = clear_cache()
        notify("Cache cleared (%d files)." % count)
        return

    if action == "patch":
        show_result(*patch_result())
    elif action == "unpatch":
        show_result(*unpatch_result())
    elif action == "status":
        status_dialog()
    else:
        menu()


if __name__ == "__main__":
    main()
