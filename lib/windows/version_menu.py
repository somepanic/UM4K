"""Load movie versions off the UI thread. Only the active page can receive results."""

from plexnet import versions
from plexnet import plexapp
from lib import version_sources
from .dialog import showOptionsDialog
from . import copies


def load(window):
    video = window.video
    if video.TYPE != 'movie' or getattr(window, 'tasks', None) is None:
        return
    guard = window._writeGuard
    active = getattr(plexapp.SERVERMANAGER, 'selectedServer', None)

    def stale():
        return (
            guard.closed
            or window.video is not video
            or window.versionLookup is not lookup
            or active is not getattr(plexapp.SERVERMANAGER, 'selectedServer', None)
        )

    lookup = version_sources.Lookup(video, stale)
    window.versionLookup = lookup
    window.versionOrigin = video
    window.versionChoices = []

    def finish():
        results = lookup.run()
        with guard.lock:
            if lookup.stale():
                return
            window.versionChoices = results
            window.setBoolProperty('media.multiple', len(results) > 1 or lookup.failed)

    window.postpone_simple(finish)


def choose(window):
    lookup = getattr(window, 'versionLookup', None)
    if not isinstance(lookup, version_sources.Lookup) or lookup.scope != versions.scope(window.versionOrigin):
        return False
    choices = window.versionChoices
    if not lookup.failed and not any(source.item is not window.video for source in choices):
        return False

    options = []
    for index, source in enumerate(choices):
        label = copies.copyLabel(source.item, False, source.media)
        if source.edition:
            label = source.edition + ' - ' + label
        options.append((index, label))
    if lookup.failed:
        options.append(('retry', 'Retry version lookup'))
    picked = showOptionsDialog('Choose Version', options, non_playback=True, menu=True)
    if picked == 'retry':
        load(window)
    elif picked is not None:
        source = choices[picked]
        versions.remember(source.item, source.media)
        window.video = source.item
        window.setInfo()
        window.setBoolProperty('media.multiple', len(choices) > 1)
    return True
