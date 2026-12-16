"""Preferences apply to generated TV queues only. Keep curated lists intact."""

from plexnet import versions
from lib.i18n import T
from lib import util, version_ranking as ranking, version_state as state, version_sources as sources


def series(item):
    if item.TYPE == 'show':
        return str(item.get('guid') or item.ratingKey)
    return str(item.get('grandparentGuid') or item.get('grandparentRatingKey'))


def preferences(item):
    if not series(item) or not ranking.enabled(item.server, 'show'):
        return []
    season = str(item.get('parentIndex'))
    return [
        record
        for number in (season, '*')
        if number
        for record in [state.get(item, 'tv', (series(item), number))]
        if record
    ]


def prefer(source):
    item = source.item
    wanted = {k: v[0] for k in ranking.CRITERIA for v in [ranking.values(source, k)] if v}
    state.put(item, 'tv', (series(item), str(item.parentIndex)), wanted)


def coverage(episodes, quality):
    count = sum(any(ranking.resolution(m) == quality for m in ep.media or ()) for ep in episodes)
    return T(35546, '{} available for {} of {} episodes').format(ranking.RESOLUTIONS[quality], count, len(episodes))


def replace(items, selected, original=None):
    # An unmatched element would make BasePlaylist.setCurrent replace the last item.
    result = list(items)
    # The picker verified the original row before replacing it with a different library's copy.
    # Fresh allLeaves rows can lack that verification metadata. Retain the original slot by ID.
    if original is not None and original.server is selected.server:
        for pos, item in enumerate(result):
            if item.server is original.server and item.ratingKey == original.ratingKey:
                result[pos] = selected
                return result
    for pos, item in enumerate(result):
        if item.ratingKey == selected.ratingKey or sources.same_episode(item, selected):
            result[pos] = selected
            return result
    return [selected]


def resolve(item):
    from lib.windows import version_menu

    selected = version_menu.direct(item)
    prefs = preferences(item)
    if (
        selected
        and prefs
        and prefs[0].get('library')
        and 'library' not in ranking.read(item.server).get('disabled', [])
    ):
        library = selected.get('librarySectionID')
        if library and prefs[0]['library'] != library:
            util.showNotification(
                T(35568, 'Preferred library unavailable. Playing {}').format(
                    selected.get('librarySectionTitle') or T(35569, 'another copy')
                )
            )
    return selected


def prepare(queue):
    item = queue.current()
    if item.TYPE != 'episode' or getattr(queue, 'versionQueue', False) is not True:
        return item
    if vars(item).pop('versionPrepared', None) == versions.scope(item):
        return item
    item.softReload(checkFiles=1, includeChapters=1, includeMarkers=1)
    selected = resolve(item)
    if selected is None:
        from plexnet.serverdecision import DecisionFailure

        raise DecisionFailure('cancelled', T(35552, 'Playback cancelled'))
    selected.versionPrepared = None
    if selected is not item:
        index = queue._shuffle[queue.pos] if queue._shuffle else queue.pos
        queue._items[index] = selected
    return selected
