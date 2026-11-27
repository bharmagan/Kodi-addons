# A4K - TurkceAltyazi

Shows the **TurkceAltyazi rating**, **vote/comment count** and **comments** for a movie or TV series in A4KStreaming, from within Kodi.

## What it does

Adds a single row to A4KStreaming's own **`...`** menu:

> **TurkceAltyazi: rating / comments**

Pressing the row opens the TurkceAltyazi page using the IMDb ID and shows:

- The TA rating (out of 10) and the vote count
- The comment count
- The **first 3 comments** from the main page
- An option that appears after you close the text: **page 1 of the comments section** (usually 25-30 comments). Selecting a comment from the list opens its full text.

TV series main pages have no comments, so for them the first 3 comments are taken directly from the comments page.

## Why A4K has to be "patched"

A4KStreaming's `...` menu is not a Kodi context menu; it is built in Python inside the add-on's own window (`a4kStreaming/listing.py` -> `title_context_menu`). That is why `context.*` add-ons do not show up there.

This add-on appends a small, reversible block to the **end of** A4K's `listing.py` file only. The block wraps the function that builds the menu and adds a single row. No other A4K file is modified.

## Installation

1. Copy `script.a4k2ta-1.0.0.zip` to your Android TV (for example `/storage/emulated/0/Download/`).
2. Kodi -> **Settings -> Add-ons -> Install from zip file** -> select the zip.
3. Open **Add-ons -> Program add-ons -> A4K - TurkceAltyazi**.
4. Select **"Add row to A4K menu"**.
5. Close and reopen A4KStreaming (or restart Kodi).

Requirements: Kodi 19+, `plugin.video.a4kstreaming` and `script.module.requests` (usually bundled with Kodi).

## Usage

Open a movie/series in A4KStreaming -> the top-right **`...`** -> **TurkceAltyazi: rating / comments**.

- The first screen shows the rating, the vote/comment counts and the first 3 comments.
- If the text does not fit on screen, it is **split into pages automatically**: use the **"Next page"** / **"Previous page"** options at the bottom of each page to navigate with your remote or mouse (no scrolling is needed). The heading shows a page number such as `(1/4)`.
- Every page also offers **"Comments page 1"**, **"Refresh"** and **"Close"**.
- **"Comments page 1"** lists the first page of the comments section (~26-28 comments); selecting a comment opens its full text, again paged.
- **"Refresh"** bypasses the cache and fetches the page again.

Results are cached for **12 hours**. They can be deleted from the program add-on menu with **"Clear cache"**.

## Removal

1. Open the program add-on -> **"Remove from A4K menu"**.
2. Restart A4KStreaming.
3. If you wish, remove the add-on from Kodi.

Backup file: `listing.py.a4k2ta.bak` (in the A4K folder).

## Limitations

- If TurkceAltyazi changes its HTML, the parser must be updated.
- The site is behind Cloudflare; if the network or DNS is blocked you will see an "unreachable" warning. Use DNS/VPN if needed.
- The TA rating is the TurkceAltyazi users' rating out of 10; it is not the IMDb rating.
- Comments are user content and may contain spoilers.
- When A4KStreaming is updated, `listing.py` is replaced and the block is removed; open the add-on and add the row again.

## Legal note

This add-on does not host or distribute any content. It only reads information from public TurkceAltyazi pages for personal use. The rights to the comments belong to their authors.
