# >>> a4k2ta v1 >>>
# This block was added by script.a4k2ta; do not edit it manually.
# To remove it, run the add-on and select "Remove from A4K menu".
#
# A4KStreaming's "..." menu is not a Kodi context menu; it is a list built
# in Python in its own window. That is why the row is added by wrapping the
# function that builds the menu. This block only adds that row; no other A4K
# file is touched, and the block is reversible.

_A4K2TA_LABEL = __A4K2TA_LABEL__


def _a4k2ta_imdb(title):
    if not isinstance(title, dict) or title.get('titleType') == 'person':
        return ''
    if title.get('titleType') in ('tvEpisode', 'tvSeason'):
        imdb = title.get('tvshowid') or title.get('id')
    else:
        imdb = title.get('id')
    if not imdb:
        return ''
    imdb = str(imdb)
    return imdb if imdb.startswith('tt') else ''


def _a4k2ta_install():
    original = globals().get('title_context_menu')
    if not callable(original) or getattr(original, '_a4k2ta', False):
        return

    def title_context_menu(core, title, autoplay=None):
        items = list(original(core, title, autoplay) or [])
        imdb = _a4k2ta_imdb(title)
        if imdb:
            items.append((
                _A4K2TA_LABEL,
                'RunScript(script.a4k2ta,show,%s)' % imdb,
            ))
        return items

    title_context_menu._a4k2ta = True
    globals()['title_context_menu'] = title_context_menu


try:
    _a4k2ta_install()
except Exception:
    pass
# <<< a4k2ta v1 <<<
