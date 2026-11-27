# A4K - Elementum Bridge

Searches directly in Elementum for a movie (or TV show) you found in A4KStreaming.

Requires Kodi 19+ and `plugin.video.elementum` installed. For Elementum to be able
to search, either Burst (built-in search) or a torrent provider add-on must be
enabled.

## Why `context.elementum` does not appear in A4KStreaming

The **`...` menu** on A4KStreaming's detail page and cards **is not Kodi's context
menu.** That menu is built in the add-on's own window with Python
(`a4kStreaming/listing.py` → `title_context_menu`), and its rows are:
Rate, Add to watchlist, Add to IMDb list, More Like This…

A4KStreaming **captures the context-menu key (long press / C)** in its own window
and opens that custom list; Kodi's context menu never opens. For that reason Kodi
context-menu add-ons (`context.elementum`, or any add-on using `kodi.context.item`)
never appear there. For the same reason, context-menu rows that work in Kodi's
*own* lists do not show up inside A4K.

This add-on appends a small block that wraps the function generating A4KStreaming's
menu to the **end** of `plugin.video.a4kstreaming/a4kStreaming/listing.py`.
A single **"Choose source in Elementum (seeds / size)"** row then appears wherever
the menu is built (movie details, list cards). The block is reversible.

## Installation

1. Copy `script.a4k2elementum-1.2.1.zip` to your Android TV
   (for example `/storage/emulated/0/Download/`).
2. In Kodi: **Settings → Add-ons → Install from zip file** → select the zip.
3. Open **Add-ons → Program add-ons → A4K to Elementum**.
4. Select **"Add the 'Choose source in Elementum' row to A4KStreaming"**.
   (If a previous version is installed, this step replaces the old rows with the
   new single row.)
5. Close and reopen Kodi (or at least A4KStreaming).

From the same menu you can use **Status** to check whether the row is installed,
and **Remove from A4KStreaming** to undo it.

### If it says "Failed to install add-on from zip file"

The package is valid (it passed the Kodi 21 / Omega checks). On Android TV this
error usually comes from where the zip is located, not from the package:

- Install the zip from the device's **own internal storage, not a USB stick or a
  network share**: copy the file to `/storage/emulated/0/Download/` (Downloads)
  and select it there in Kodi.
- Check that the copy is complete: the file should be about **11 KB** (if it is
  0 KB or very small, the copy was interrupted; copy it again).
- If installation still fails, copy the folder manually:
  1. Open the zip with a file manager (X-plore, Amaze, adb).
  2. Copy the `script.a4k2elementum` folder inside it to
     `Android/data/org.xbmc.kodi/files/.kodi/addons/`
     (delete an existing `script.a4k2elementum` folder first, if present).
  3. Restart Kodi; the add-on appears under **Program add-ons**.
- If it still does not install, check `kodi.log` for lines mentioning
  `script.a4k2elementum`.

## Usage

Open a movie in A4KStreaming → at the end of the top-right **`...`** menu there is
a single row:

- **Choose source in Elementum (seeds / size)** — opens Elementum's **own source
  picker**. Each row shows `(seeds / peers)`, **file size**, resolution,
  rip/codec and provider. The source you select plays.

The Back button returns to A4KStreaming.

> **Note:** If *"Choose stream automatically for search"* is enabled in Elementum's
> settings, the picker does not appear and the first result plays directly. Turn
> that setting off to see seeds/size.

Rows also appear in the context menu of Kodi's own lists (Library, local folders):

- **Search in Elementum** — opens the results as a list.
- **Play in Elementum** — opens Elementum's own source picker.
- **Search in Elementum (edit query)** — lets you correct the query on the
  keyboard.

## How it works

The row added to the A4K menu opens this address:

```
plugin://plugin.video.elementum/search?q=<title+year>
```

`list=1` is **not** added; Elementum shows its own picker. (If `list=1` were added,
Elementum would return the results as a Kodi list and seeds/size would not be
visible.) The query is generated from A4K's title; tags such as `(2022)` and
`[1080p]` are dropped and the year is appended. For series and episodes, the
series name is used for the search.

## Limitations

- The search is text-based. Because A4K's title is usually IMDb's original title,
  it generally works well; if it does not match, use the "edit query" row in
  Kodi's own lists (the row in the A4K menu does not allow editing the query).
- The row does not appear in the menu of the large featured poster (hero) at the
  top of A4KStreaming's home screen, because the title information is not passed
  to Kodi there. It does appear on the movie detail page and on all list cards.
- When A4KStreaming is updated, `listing.py` is replaced and the block is removed;
  run the add-on again to re-add the row (backup file:
  `listing.py.a4k2elementum.bak`).
- If the file cannot be written (read-only installation), the add-on reports this
  and the row cannot be added.

## Legal note

This add-on does not host or distribute any content; it simply links Elementum's
existing search function to a shortcut. Use it only with content you own the
rights to or that is permitted to be shared.
