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
    if item.TYPE != 'episode' or versions.requested(item) or not ranking.enabled(item.server, 'episode'):
        return item
    if versions.provider(item.server) == 'silo' and item.server.pinnedFiles.get(str(item.ratingKey)):
        return item
    prefs = preferences(item)
    lookup = sources.Lookup(item)
    choices = lookup.run()
    eligible = ranking.current_edition(choices, item)
    if not eligible:
        return item
    saved = state.saved(item, eligible[0].edition)
    if saved:
        source = state.match(eligible, saved)
        if source:
            versions.select(source.item, source.media)
            return source.item
        from plexnet.serverdecision import DecisionFailure

        raise DecisionFailure('version', T(35574, 'Saved version unavailable. Choose a version on the episode screen.'))
    choice = ranking.apply_automatic(choices, prefs)
    if not choice:
        return item
    if (
        prefs
        and 'library' not in ranking.read(item.server).get('disabled', [])
        and prefs[0].get('library')
        and prefs[0]['library'] != choice.library_id
    ):
        util.showNotification(
            T(35568, 'Preferred library unavailable. Playing {}').format(choice.library or T(35569, 'another copy'))
        )
    return choice.item


def prepare(queue):
    item = queue.current()
    if item.TYPE != 'episode' or getattr(queue, 'versionQueue', False) is not True:
        return item
    selected = resolve(item)
    if selected is not item:
        index = queue._shuffle[queue.pos] if queue._shuffle else queue.pos
        queue._items[index] = selected
    return selected
