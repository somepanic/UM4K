"""Index allowed Jellyfin identities without loading artwork, streams or watch state."""

from time import monotonic

from plexnet import plexobjects, versions
from . import detail, library

KINDS = {'movie': 'Movie', 'show': 'Series', 'episode': 'Episode'}


def ids(row):
    return {
        key.lower(): str(value).lower()
        for key, value in (row.get('ProviderIds') or {}).items()
        if key.lower() in ('tmdb', 'imdb', 'tvdb') and value
    }


def libraries(server, kind):
    views = server.client.get('/UserViews') or {}
    wanted = 'movies' if kind == 'Movie' else 'tvshows'
    return {
        str(view['Id']): view.get('Name', '')
        for view in views.get('Items') or []
        if view.get('Id') and library.collectionType(view) in (wanted, library.MIXED)
    }


def index(item, kind, sections, cancelled):
    server = item.server
    key = versions.scope(item)[:3], kind, tuple(sections.items())
    cached = getattr(server, '_versionIndex', {}).get(kind)
    if cached and cached[0] == key and monotonic() < cached[1]:
        return cached[2]
    rows = {}
    for section in sections:
        offset = 0
        while not cancelled():
            response = (
                server.client.get(
                    '/Items',
                    params={
                        'parentId': section,
                        'recursive': 'true',
                        'includeItemTypes': kind,
                        'collapseBoxSetItems': 'false',
                        'fields': 'ProviderIds',
                        'enableImages': 'false',
                        'enableUserData': 'false',
                        'startIndex': offset,
                        'limit': 500,
                    },
                )
                or {}
            )
            page = response.get('Items') or []
            if not page:
                break
            for row in page:
                identifiers = ids(row)
                if row.get('Type') == kind and row.get('Id') and identifiers:
                    rows[str(row['Id'])] = (identifiers, section, row.get('SeriesId'))
            offset += len(page)
            if offset >= int(response.get('TotalRecordCount') or offset):
                break
        if cancelled():
            return {}
    if not cancelled():
        server._versionIndex = {**getattr(server, '_versionIndex', {}), kind: (key, monotonic() + 300, rows)}
    return rows


def series_keys(shows, sid, compatible):
    """Use the same local key whichever verified copy was opened first."""
    original = shows.get(sid)
    if not original:
        return ()
    keys = sorted(
        key for key, (values, _, layout) in shows.items() if layout == original[2] and compatible(original[0], values)
    )
    # A sparse ID must not bridge two shows with conflicting IDs.
    if any(not compatible(shows[a][0], shows[b][0]) for i, a in enumerate(keys) for b in keys[:i]):
        return ()
    return tuple(keys)


def matches(item, wanted, cancelled, compatible):
    kind = KINDS[item.TYPE]
    server = item.server
    sections = libraries(server, kind)
    rows = index(item, kind, sections, cancelled)
    if not wanted and item.ratingKey in rows:
        wanted = rows[item.ratingKey][0]
    if not wanted or cancelled():
        return []
    candidates = {
        key: section
        for key, (values, section, parent) in rows.items()
        if key != item.ratingKey and compatible(wanted, values)
    }
    if kind == 'Episode':
        shows = index(item, 'Series', sections, cancelled)
        original = shows.get(item.get('grandparentRatingKey'))
        candidates = {
            key: section
            for key, section in candidates.items()
            if original and rows[key][2] in shows and compatible(original[0], shows[rows[key][2]][0])
        }
    result = []
    keys = list(candidates)
    for start in range(0, len(keys), 32):
        if cancelled():
            return []
        batch = keys[start : start + 32]
        response = (
            server.client.get(
                '/Items',
                params={
                    'ids': ','.join(batch),
                    'fields': detail.DETAIL_FIELDS,
                    'enableUserData': 'true',
                    'collapseBoxSetItems': 'false',
                    'includeItemTypes': kind,
                },
            )
            or {}
        )
        for dto in response.get('Items') or []:
            key = str(dto.get('Id') or '')
            if key not in batch or dto.get('Type') != kind or not compatible(wanted, ids(dto)):
                continue
            section = candidates[key]
            root = detail.detailElement(
                dto,
                on_item=server._rememberItem,
                track_prefs=server.trackPrefs,
                section_id=section,
                section_title=sections[section],
            )
            if root is not None:
                candidate = plexobjects.buildItem(server, root, None)
                if kind == 'Episode':
                    if dto.get('SeriesId') != rows[key][2]:
                        continue
                    # The series provider IDs were verified above. Only this batch shares that proof.
                    item.versionSeries = candidate.versionSeries = str(
                        item.get('versionSeries') or item.get('grandparentRatingKey')
                    )
                    candidate.versionShowEdition = item.get('versionShowEdition')
                result.append(candidate)
    return result
