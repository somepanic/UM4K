"""Load movie versions off the UI thread. Only the active page can receive results."""

from plexnet import versions
from plexnet import plexapp
from lib import util, version_sources, version_ranking as ranking
from .dialog import showOptionsDialog
from . import copies

_active = None


def current():
    window = _active() if _active else None
    if window and not window._writeGuard.closed and window.versionLookup.scope == versions.scope(window.versionOrigin):
        return window
    return None


def automatic(window, prefs):
    eligible = ranking.current_edition(window.versionChoices, window.video)
    return ranking.rank(eligible, prefs, str(window.versionOrigin.get('librarySectionID')))


def describe(source):
    return copies.copyLabel(source.item, False, source.media)


def load(window):
    global _active
    video = window.video
    if video.TYPE != 'movie' or getattr(window, 'tasks', None) is None:
        return
    guard = window._writeGuard
    active = getattr(plexapp.SERVERMANAGER, 'selectedServer', None)

    token = object()
    window.versionToken = token
    ref = util.windowRef(window)

    def stale():
        target = ref() if ref else None
        return (
            guard.closed
            or (target is not None and (target.video is not video or target.versionToken is not token))
            or active is not getattr(plexapp.SERVERMANAGER, 'selectedServer', None)
        )

    lookup = version_sources.Lookup(video, stale)
    window.versionLookup = lookup
    window.versionOrigin = video
    window.versionChoices = version_sources.sources(video)
    _active = ref
    if not ranking.enabled(video.server, 'movie'):
        return

    def finish():
        results = lookup.run()
        with guard.lock:
            if lookup.stale() or window.versionToken is not token or window.video is not video:
                return
            window.versionChoices = results
            if (len(results) > 1 and not window.playBtnClicked and not window.fromPlayback
                    and not versions.requested(video) and not video.viewOffset.asInt()):
                selected = ranking.apply_automatic(results)
                if selected and selected.item is not video:
                    window.video = selected.item
                    window.setInfo()
            window.setBoolProperty('media.multiple', len(results) > 1 or lookup.failed)

    window.postpone_simple(finish)


def choose(window):
    lookup = getattr(window, 'versionLookup', None)
    if not isinstance(lookup, version_sources.Lookup) or lookup.scope != versions.scope(window.versionOrigin):
        return False
    choices = window.versionChoices
    if not lookup.failed and len(choices) < 2:
        return False

    options = []
    for index, source in enumerate(choices):
        label = describe(source)
        if source.edition:
            label = source.edition + ' - ' + label
        options.append((index, label))
    best, reason = automatic(window, ranking.read(window.video.server))
    if best:
        options.insert(0, ('auto', 'Automatic - ' + describe(best) + ' (' + reason + ')'))
    if lookup.failed:
        options.append(('retry', 'Retry version lookup'))
    picked = showOptionsDialog('Choose Version', options, non_playback=True, menu=True)
    if window.versionLookup is not lookup or lookup.scope != versions.scope(window.versionOrigin):
        return True
    if picked == 'retry':
        load(window)
    elif picked == 'auto' and best:
        eligible = ranking.current_edition(choices, window.video)
        for item in {s.item for s in eligible}:
            versions.clear(item)
        ranking.apply_automatic([best])
        window.video = best.item
        window.setInfo()
    elif picked is not None:
        source = choices[picked]
        versions.remember(source.item, source.media)
        window.video = source.item
        window.setInfo()
        window.setBoolProperty('media.multiple', len(choices) > 1)
    return True
