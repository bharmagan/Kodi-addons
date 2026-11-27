# Kodi add-ons

Two small Kodi add-ons developed for A4KStreaming on Android TV. Both add a single
row to A4KStreaming's own `...` menu by appending a small, reversible block to
`a4kStreaming/listing.py`. No other A4KStreaming file is modified.

| Add-on | ID | Version | Purpose |
| --- | --- | --- | --- |
| [A4K to Elementum](script.a4k2elementum/) | `script.a4k2elementum` | 1.2.1 | Opens Elementum's own source-selection window (seeds, peers, size) for the current title. |
| [A4K - TurkceAltyazi](script.a4k2ta/) | `script.a4k2ta` | 1.0.0 | Shows the TurkceAltyazi rating, vote/comment counts and the first three comments. |

## Why a patch block is used

A4KStreaming's `...` menu is not a Kodi context menu. It is built in Python in
`a4kStreaming/listing.py` (`title_context_menu`), so `context.*` add-ons never
appear there. Each add-on therefore wraps that function and appends one row.
The appended block is marked, can be removed from the add-on's own menu, and
leaves a backup (`listing.py.<addon-id>.bak`) of the unpatched file.

## Ready-to-install ZIP files

- [script.a4k2elementum-1.2.1.zip](script.a4k2elementum-1.2.1.zip)
- [script.a4k2ta-1.0.0.zip](script.a4k2ta-1.0.0.zip)

Each ZIP contains a single folder named after the add-on id, with `addon.xml`
first, so it can be installed directly in Kodi.

## Installation

1. Download one of the ZIP files above onto the Kodi device, then use
   **Settings → Add-ons → Install from ZIP file**. Alternatively, copy the
   add-on folder (for example `script.a4k2ta`) into `.../kodi/addons/`.
2. Open the add-on from **Add-ons → Program add-ons**.
3. Choose **Add row to A4K menu**.
4. Restart A4KStreaming (or Kodi).

To undo the change, open the add-on again and choose **Remove row from A4K menu**.
When A4KStreaming is updated, `listing.py` is replaced; run the add-on once more
to reapply the row.

## Requirements

- Kodi 19+ (developed and tested on Kodi 21.2 / Android TV)
- `plugin.video.a4kstreaming`
- Elementum add-on for `script.a4k2elementum`
- `script.module.requests` for `script.a4k2ta`

## Legal note

Neither add-on hosts or distributes media. They only read public web pages and
launch other locally installed add-ons. User comments may contain spoilers and
remain the property of their authors.
