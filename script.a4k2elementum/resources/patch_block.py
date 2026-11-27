# >>> a4k2elementum v3 >>>
# This block was added by script.a4k2elementum; do not edit it manually.
# To remove it, run the add-on and choose "Remove from A4KStreaming".
#
# Why it works this way: A4KStreaming's "..." menu is not Kodi's context menu,
# but a list built in its own window with Python (a4kStreaming/listing.py,
# title_context_menu). This is why Kodi context-menu add-ons such as
# context.elementum never appear there. We add the row here by wrapping the
# function that builds the menu: the row is appended every time the menu is built.

_A4K2E_LABEL_PICK = __A4K2E_LABEL_PICK__


def _a4k2e_query(title):
    # For a movie: "The Batman 2022"; for a series/episode: series name + year.
    if not isinstance(title, dict) or title.get('titleType') == 'person':
        return ''
    if title.get('titleType') == 'tvEpisode':
        name = title.get('tvshowtitle') or title.get('titleText') or ''
    else:
        name = title.get('titleText') or title.get('tvshowtitle') or ''
    # Drop tags such as (2022), [1080p], {TR} from the title.
    import re
    name = re.sub(r'[\(\[\{][^\)\]\}]{0,60}[\)\]\}]', ' ', name)
    name = ' '.join(name.split())
    if not name:
        return ''
    year = title.get('releaseYear') or ''
    return ('%s %s' % (name, year)).strip()


def _a4k2e_rows(title):
    query = _a4k2e_query(title)
    if not query:
        return []
    from urllib.parse import quote
    url = 'plugin://plugin.video.elementum/search?q=%s' % quote(query, safe='')
    return [
        # Elementum's own source picker: each row shows (seeds / peers),
        # file size, rip/codec and provider. `list=1` is not passed;
        # if it were, Elementum would return the list to Kodi and
        # seeds/size would not be visible.
        (_A4K2E_LABEL_PICK, 'ActivateWindow(Videos,"%s",return)' % url),
    ]


def _a4k2e_install():
    original = globals().get('title_context_menu')
    if not callable(original) or getattr(original, '_a4k2e', False):
        return

    def title_context_menu(core, title, autoplay=None):
        items = list(original(core, title, autoplay) or [])
        items.extend(_a4k2e_rows(title))
        return items

    title_context_menu._a4k2e = True
    globals()['title_context_menu'] = title_context_menu


try:
    _a4k2e_install()
except Exception:
    pass
# <<< a4k2elementum v3 <<<
