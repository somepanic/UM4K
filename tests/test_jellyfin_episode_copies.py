"""Episode identity must survive opening either Jellyfin library."""

from unittest import mock

from kodienv import ENV

ENV.abort_requested = True
from jellynet import home
from plexnet import video
from lib import version_groups
from .base import KodiTestCase, ensure_plex_interface
from .jellynet_items import episode, jid, make_server, media_source, page, series, view


class JellyfinCopiesTest(KodiTestCase):
    def setUp(self):
        super().setUp()
        self.manager = mock.Mock(_currentUserID='viewer')
        self.enterContext(mock.patch.object(ensure_plex_interface(), 'playbackManager', self.manager))

    def jelly(self, other_order='Aired'):
        shows = [series(jid(i), ProviderIds={'Tvdb': '100'}, DisplayOrder='Aired') for i in (10, 20)]
        shows[1]['DisplayOrder'] = other_order
        eps = [
            episode(
                jid(i + 1),
                jid(i),
                jid(i + 2),
                1,
                ProviderIds={'Tvdb': '101'},
                MediaSources=[media_source(str(i), [])],
            )
            for i in (10, 20)
        ]

        def items(params):
            if 'ids' in params:
                rows = shows if params.get('includeItemTypes') == 'Series' else eps
                return page([e for e in rows if e['Id'] in params['ids']])
            if params['includeItemTypes'] == 'Series':
                return page([shows[0] if params['parentId'] == jid(1) else shows[1]])
            return page([e for e in eps if e['SeriesId'] == params['parentId']])

        server, _ = make_server(
            {
                'GET /UserViews': page([view(jid(i), 'TV' + str(i), 'tvshows') for i in (1, 2)]),
                'GET /Items': items,
                'GET /Shows/NextUp': page(eps),
            }
        )
        self.manager._currentServerUUID = server.uuid
        return server, eps

    def test_next_up_checks_display_order_without_opening_an_episode(self):
        for order, expected in [('Aired', 1), ('DVD', 2), ('', 2)]:
            with self.subTest(order=order):
                server, _ = self.jelly(order)
                hub = home._nextUpHub(server.client, 10)
                rows = [video.Episode(e, server=server) for e in hub]
                self.assertEqual(len(version_groups.split(rows)), expected)
