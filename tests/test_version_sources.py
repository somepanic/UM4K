"""Version discovery is bounded by the selected item, server and viewer."""

from unittest import mock
from xml.etree import ElementTree as ET

from kodienv import ENV

ENV.abort_requested = True
from plexnet import video  # noqa: E402
from lib.windows import kodigui, preplay, version_menu  # noqa: E402

from .base import KodiTestCase, ensure_plex_interface  # noqa: E402


def film(key, guid='plex://movie/a', edition=''):
    node = ET.Element(
        'Video',
        type='movie',
        ratingKey=key,
        key='/library/metadata/' + key,
        guid=guid,
        title='Example',
        editionTitle=edition,
        librarySectionID=key,
    )
    media = ET.SubElement(node, 'Media', id='media-' + key)
    ET.SubElement(media, 'Part', id='file-' + key)
    return node


def response(*nodes):
    root = ET.Element('MediaContainer', size=str(len(nodes)))
    root.extend(nodes)
    return root


class SourcesTest(KodiTestCase):
    def setUp(self):
        super().setUp()
        ensure_plex_interface()
        self.server = mock.Mock(uuid='one', sourceType='plex')

    def test_unknown_last_part_duration_preserves_known_total(self):
        from silonet import detail

        mov = {
            'type': 'movie',
            'content_id': 'movie1',
            'duration_seconds': 3700,
            'playback_variants': [
                {
                    'parts': [
                        {'part_index': 1, 'versions': [{'file_id': 'a', 'duration': 1800}]},
                        {'part_index': 2, 'versions': [{'file_id': 'b'}]},
                    ]
                }
            ],
        }
        node = detail.detailElement(mov)
        self.assertEqual(node.get('duration'), '3700000')
        self.assertNotEqual(node.find('Media').get('duration'), '1800000')
        del mov['duration_seconds']
        self.assertFalse(detail.detailElement(mov).get('duration'))

    def test_only_matching_ids_reach_the_detail_batch(self):
        from lib.version_sources import discover

        original = video.Movie(film('1'), server=self.server)
        self.server.query.side_effect = [
            response(film('1'), film('2', edition='Extended'), film('3', 'local://a')),
            response(film('2', edition='Extended')),
        ]
        result = discover(original)
        self.assertEqual(
            [(s.item.ratingKey, s.edition, s.parts) for s in result],
            [('1', '', ('file-1',)), ('2', 'Extended', ('file-2',))],
        )
        self.assertEqual(
            [call.args[0] for call in self.server.query.call_args_list], ['/library/all', '/library/metadata/2']
        )
        self.assertEqual(original.ratingKey, '1')

    def test_jellyfin_pages_skip_box_sets_and_conflicting_imdb_ids(self):
        from jellynet import detail
        from lib.version_sources import discover
        from .jellynet_items import jid, make_server, media_source, movie, page, view, video_stream

        first = movie(jid(1), MediaSources=[media_source('hd', [])])
        uhd = movie(jid(2), MediaSources=[media_source('uhd', [video_stream(VideoRangeType='HDR10Plus')])])
        conflict = movie(jid(3), ProviderIds={'Tmdb': '1', 'Imdb': 'tt888'})

        def items(params):
            if 'ids' in params:
                return page([uhd])
            return page([conflict] if not params['startIndex'] else [uhd], total=2)

        server, session = make_server({'GET /UserViews': page([view(jid(9), 'UHD', 'movies')]), 'GET /Items': items})
        original = video.Movie(detail.detailElement(first), server=server)
        found = discover(original)
        self.assertEqual([s.parts for s in found], [('hd',), ('uhd',)])
        self.assertEqual(found[1].library, 'UHD')
        self.assertEqual(found[1].media.parts[0].streams[0].videoRangeType, 'HDR10Plus')
        params = session.asked('GET /Items')
        self.assertEqual(params[0]['collapseBoxSetItems'], 'false')
        self.assertEqual(params[0]['enableUserData'], 'false')
        self.assertEqual(params[-1]['ids'], jid(2))
        discover(original)
        self.assertEqual(len([p for p in session.asked('GET /Items') if 'startIndex' in p]), 2)

    def test_silo_edition_key_groups_spelling_variants_only(self):
        from silonet import detail
        from lib import version_sources, version_ranking

        self.server.sourceType = 'silo'
        files = [
            {'file_id': '1', 'edition_key': 'dc', 'edition_raw': "Director's Cut"},
            {'file_id': '2', 'edition_key': 'dc', 'edition_raw': 'Directors Cut'},
            {'file_id': '3', 'edition_key': 'other', 'edition_raw': "Director's Cut"},
        ]
        node = detail.detailElement(dict(type='movie', content_id='m', title='Film', versions=files))
        item = video.Movie(node, server=self.server)
        eligible = version_ranking.current_edition(version_sources.sources(item), item)
        self.assertEqual([s.media.id for s in eligible], ['1', '2'])

    def test_silo_later_parts_are_never_independent_choices(self):
        from lib.version_sources import discover
        from silonet import detail

        self.server.sourceType = 'silo'
        first = {'file_id': '11', 'duration': 100}
        second = {'file_id': '22', 'duration': 90}
        variant = {
            'edition_key': 'cut',
            'edition_raw': 'Extended',
            'total_duration': 190,
            'parts': [{'part_index': 1, 'versions': [first]}, {'part_index': 2, 'versions': [second]}],
        }
        data = {
            'type': 'movie',
            'content_id': 'title',
            'title': 'Film',
            'versions': [first, second],
            'playback_variants': [variant],
        }
        found = discover(video.Movie(detail.detailElement(data), server=self.server))
        self.assertEqual([(s.parts, s.edition, s.library_id) for s in found], [(('11', '22'), 'Extended', '')])
        self.assertEqual(found[0].media.duration.asInt(), 190000)

    def test_failure_keeps_original_and_cancellation_discards_results(self):
        from lib.version_sources import Lookup

        original = video.Movie(film('1'), server=self.server)
        self.server.query.side_effect = TimeoutError
        lookup = Lookup(original)
        self.assertEqual([s.item for s in lookup.run()], [original])
        self.assertTrue(lookup.failed)
        self.assertEqual(Lookup(original, lambda: True).run(), [])

    def test_an_unanswered_search_or_batch_is_a_failure_not_no_copies(self):
        from lib.version_sources import Lookup

        # PlexServer.query() answers None for a timeout or a lost connection
        for answers in ([None], [response(film('1'), film('2')), None]):
            with self.subTest(answers=len(answers)):
                server = mock.Mock(uuid='one', sourceType='plex')
                server.query.side_effect = answers
                original = video.Movie(film('1'), server=server)
                lookup = Lookup(original)
                self.assertEqual([s.item for s in lookup.run()], [original])
                self.assertTrue(lookup.failed)

    def test_local_ids_do_not_trigger_cross_library_queries(self):
        from lib.version_sources import discover

        original = video.Movie(film('1', 'local://1'), server=self.server)
        self.assertEqual([s.item for s in discover(original)], [original])
        self.server.query.assert_not_called()

    def test_late_lookup_cannot_change_another_title_or_move_focus(self):
        first = video.Movie(film('1'), server=self.server)
        window = mock.Mock(video=first, _writeGuard=kodigui.WriteGuard())
        window.tasks = []
        version_menu.load(window)
        window.video = video.Movie(film('3'), server=self.server)
        window.postpone_simple.call_args.args[0]()
        window.setBoolProperty.assert_not_called()
        window.setFocusId.assert_not_called()
        self.server.query.assert_not_called()

    def test_choose_another_library_without_replacing_the_grid_item(self):
        first = video.Movie(film('1'), server=self.server)
        self.server.query.side_effect = [response(film('2')), response(film('2'))]
        window = mock.Mock(video=first, _writeGuard=kodigui.WriteGuard())
        window.tasks = []
        version_menu.load(window)
        window.postpone_simple.call_args.args[0]()
        window.setBoolProperty.assert_any_call('media.multiple', True)
        with mock.patch.object(version_menu, 'showOptionsDialog', return_value=1):
            preplay.PrePlayWindow.mediaButtonClicked(window)
        self.assertEqual(window.video.mediaChoice.part.id, 'file-2')
        self.assertEqual(first.ratingKey, '1')
        self.assertIsNone(first.mediaChoice)
