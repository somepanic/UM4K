"""Small per-profile records. Source paths, credentials and display names stay out of keys."""

import hashlib
import json
from plexnet import versions
from lib import util, version_sources


def key(item, kind, identity):
    if not versions.manager_for(item):
        return None
    data = [versions.scope(item)[:3], kind, identity]
    return 'version.' + hashlib.sha256(json.dumps(data).encode()).hexdigest()


def get(item, kind, identity):
    name = key(item, kind, identity)
    if name:
        try:
            value = json.loads(util.getSetting(name, '{}'))
            if isinstance(value, dict):
                return value
        except (ValueError, TypeError):
            pass
    return {}


def put(item, kind, identity, value):
    name = key(item, kind, identity)
    if name:
        util.setSetting(name, json.dumps(value))


def title(item):
    ids = version_sources.external_ids(item)
    identifier = version_sources.agent_id(item) or next((k + '://' + v for k, v in ids.items()), str(item.ratingKey))
    parent = ''
    if item.TYPE == 'episode':
        parent = (
            str(
                item.get('versionSeries')
                or item.get('grandparentGuid')
                or item.get('grandparentRatingKey')
                or item.ratingKey
            ),
            str(item.get('versionShowEdition')),
            str(item.get('parentIndex')),
            str(item.get('index')),
            str(item.get('indexEnd') or item.get('index')),
        )
    return item.TYPE, identifier, parent


def saved(item, edition):
    record = get(item, 'choice', (title(item), edition))
    known = record.get('ids', {})
    ids = version_sources.external_ids(item)
    if ids.keys() & known.keys() and not version_sources.compatible(ids, known):
        return {}
    return record


def remember(source, manual):
    item = source.item
    value = {}
    if manual:
        value = dict(versions.identity(source.media), item=str(item.ratingKey), ids=version_sources.external_ids(item))
    put(item, 'choice', (title(item), source.edition_id), value)
    put(item, 'edition', title(item), {'edition': source.edition_id, 'manual': manual, 'item': str(item.ratingKey)})


def match(choices, record):
    for source in choices:
        if str(source.item.ratingKey) == record.get('item') and versions.resolve(source.item, record) is source.media:
            return source
    return None
