# -*- coding: utf-8 -*-
"""
script.a4k2elementum — searches in Elementum for the title you found in A4KStreaming.

It has two parts:

1) Adds a "Choose source in Elementum" row to A4KStreaming's own "..." menu.
   That menu is not Kodi's context menu, but a list built in the add-on's own
   window with Python; this is why Kodi context-menu add-ons (including
   context.elementum) never appear there. This add-on appends a small block that
   wraps the function generating the menu to the end of
   plugin.video.a4kstreaming/a4kStreaming/listing.py. The appended block is
   reversible and is removed when A4KStreaming is updated; simply run the add-on
   again to restore it.

2) Adds the "Search in Elementum" / "Play in Elementum" rows to the context menu
   in Kodi's own lists (Library, local lists) via kodi.context.item.

The address opened in Elementum:

    plugin://plugin.video.elementum/search?q=<title year>

`list=1` is not passed; Elementum shows its own picker, where every row displays
seeds/peers, file size, resolution and provider.
"""

import io
import os
import re
import sys

import xbmc
import xbmcaddon
import xbmcgui

try:
    from urllib.parse import quote
except ImportError:  # Python 2 / very old Kodi
    from urllib import quote

ADDON = xbmcaddon.Addon()
ADDON_NAME = ADDON.getAddonInfo("name")
ADDON_PATH = ADDON.getAddonInfo("path")
ELEMENTUM_ID = "plugin.video.elementum"
A4K_ID = "plugin.video.a4kstreaming"

LOGINFO = getattr(xbmc, "LOGINFO", 1)

# Block appended to listing.py and its boundary markers (the version suffix also covers older blocks)
BLOCK_FILE = os.path.join(ADDON_PATH, "resources", "patch_block.py")
BLOCK_START = "# >>> a4k2elementum"
BLOCK_END = "# <<< a4k2elementum"
BACKUP_SUFFIX = ".a4k2elementum.bak"

# Tags in the title such as (2019), [1080p], {TR}
_TAG_RE = re.compile(r"[\[\(\{][^\]\)\}]{0,60}[\]\)\}]")

# Quality / dubbing tags
_NOISE_RE = re.compile(
    r"\b(?:"
    r"4k|uhd|2160p|1440p|1080p|720p|480p|hdr10?|dolby\s*vision|dv|"
    r"bluray|blu-ray|brrip|bdrip|bdremux|remux|webrip|web-dl|webdl|hdrip|dvdrip|"
    r"x264|x265|h\.?264|h\.?265|hevc|avc|xvid|"
    r"aac|ac3|eac3|dts(?:-hd)?|ddp?5\.1|truehd|atmos|"
    r"t[uü]rk[cç]e\s*dublaj|t[uü]rk[cç]e\s*altyaz[iı]l[iı]|"
    r"dublaj|altyaz[iı]l[iı]|t[uü]rk[cç]e"
    r")\b",
    re.IGNORECASE,
)

_SPACE_RE = re.compile(r"\s+")

ACTIONS = ("menu", "patch", "unpatch", "status", "search", "play", "edit")


def log(message):
    xbmc.log("[script.a4k2elementum] %s" % message, LOGINFO)


def string(id):
    return ADDON.getLocalizedString(id)


# ---------------------------------------------------------------- file operations

def read_text(path):
    with io.open(path, "r", encoding="utf-8", newline="") as handle:
        return handle.read()


def write_text(path, text):
    with io.open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def strip_block(text):
    """Remove a previously appended block (regardless of its version)."""
    while True:
        start = text.find(BLOCK_START)
        if start < 0:
            return text
        end = text.find(BLOCK_END, start)
        if end < 0:  # incomplete block: up to the end of the file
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
    block = block.replace("__A4K2E_LABEL_PICK__", repr(string(32022)))
    return block.rstrip() + "\n"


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
    """(status, detail): status -> 'added' | 'exists' | 'noa4k' | 'nofile' | 'error'"""
    path = a4k_listing_path()
    if not path:
        return ("noa4k", "")
    try:
        original = read_text(path)
        was_patched = BLOCK_START in original
        cleaned = strip_block(original)
        patched = cleaned.rstrip() + "\n\n" + block_text()
        # Validate syntax before writing.
        compile(patched, path, "exec")
        if patched == original:
            return ("exists", path)
        backup = path + BACKUP_SUFFIX
        if not os.path.isfile(backup):
            write_text(backup, original)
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


# ------------------------------------------------------------------ Kodi menu

def focused_item():
    """Get the focused item's details (title, year, imdb)."""
    title = year = imdb = ""

    listitem = getattr(sys, "listitem", None)
    if listitem is not None:
        try:
            title = listitem.getLabel() or ""
        except Exception:
            pass
        try:
            tag = listitem.getVideoInfoTag()
            title = tag.getTitle() or title
            if tag.getYear():
                year = str(tag.getYear())
            imdb = tag.getIMDBNumber() or ""
        except Exception:
            pass

    if not title:
        title = xbmc.getInfoLabel("ListItem.Title") or xbmc.getInfoLabel("ListItem.Label")
    if not year:
        year = xbmc.getInfoLabel("ListItem.Year")
    if not imdb:
        imdb = xbmc.getInfoLabel("ListItem.IMDBNumber")

    return title.strip(), year.strip(), imdb.strip()


def clean_title(title):
    title = _TAG_RE.sub(" ", title)
    title = _NOISE_RE.sub(" ", title)
    title = title.replace("_", " ")
    title = _SPACE_RE.sub(" ", title)
    return title.strip(" -–—:.,;|/")


def build_query(title, year):
    query = clean_title(title)
    if not query:
        return ""
    if year.isdigit() and not re.search(r"\b%s\b" % re.escape(year), query):
        query = "%s %s" % (query, year)
    return query


def elementum_url(query, as_list):
    params = "q=" + quote(query, safe="")
    if as_list:
        params += "&list=1"
    return "plugin://%s/search?%s" % (ELEMENTUM_ID, params)


def open_in_elementum(url):
    log("Opening: %s" % url)
    # Opens without disrupting A4K's window; the Back button returns to A4K.
    xbmc.executebuiltin('ActivateWindow(Videos,"%s",return)' % url)


def search_focused(action):
    if not xbmc.getCondVisibility("System.HasAddon(%s)" % ELEMENTUM_ID):
        xbmcgui.Dialog().ok(ADDON_NAME, string(32004))
        return

    title, year, imdb = focused_item()
    query = build_query(title, year)
    log("Item: title=%r year=%r imdb=%r -> query=%r" % (title, year, imdb, query))

    if action == "edit" or not query:
        query = xbmcgui.Dialog().input(
            string(32007),
            defaultt=query or title,
            type=xbmcgui.INPUT_ALPHANUM,
        )
        if not query or not query.strip():
            return
        query = query.strip()

    if not query:
        xbmcgui.Dialog().notification(
            ADDON_NAME, string(32006), xbmcgui.NOTIFICATION_WARNING, 3000
        )
        return

    xbmcgui.Dialog().notification(
        ADDON_NAME,
        "%s: %s" % (string(32008), query),
        xbmcgui.NOTIFICATION_INFO,
        2500,
    )
    open_in_elementum(elementum_url(query, as_list=(action != "play")))


# ------------------------------------------------------------------ menu / flow

def show_result(kind, path):
    messages = {
        "added": (32014, ""),
        "updated": (32014, ""),
        "removed": (32016, ""),
        "clean": (32015, ""),
        "exists": (32015, ""),
        "noa4k": (32013, ""),
        "nofile": (32018, path),
        "error": (32017, path),
    }
    text_id, detail = messages.get(kind, (32017, path))
    message = string(text_id)
    if detail:
        message = "%s\n%s" % (message, detail)
    log("Result: %s %s" % (kind, detail))
    xbmcgui.Dialog().ok(ADDON_NAME, message)


def status_dialog():
    path = a4k_listing_path()
    if not path:
        xbmcgui.Dialog().ok(ADDON_NAME, string(32013))
        return
    state = string(32020) if is_patched() else string(32021)
    xbmcgui.Dialog().ok(ADDON_NAME, "%s\n\n%s" % (state, path))


def menu():
    options = [string(32010), string(32011), string(32012), string(32019)]
    choice = xbmcgui.Dialog().select(ADDON_NAME, options)
    if choice == 0:
        show_result(*patch_result())
    elif choice == 1:
        show_result(*unpatch_result())
    elif choice == 2:
        status_dialog()


def main():
    action = "menu"
    for value in sys.argv[1:]:
        if value in ACTIONS:
            action = value
            break

    if action in ("patch", "unpatch", "status", "menu"):
        log("Action: %s" % action)
        if action == "patch":
            show_result(*patch_result())
        elif action == "unpatch":
            show_result(*unpatch_result())
        elif action == "status":
            status_dialog()
        else:
            menu()
        return

    search_focused(action)


if __name__ == "__main__":
    main()
