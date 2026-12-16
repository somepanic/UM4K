"""
Play holds the film and its resume decision while it prepares (menu-M10, menu-m21): discovery finishing meanwhile
neither swaps the page's copy nor moves its cursor, and runs again when Play is cancelled.
"""

from unittest import mock
from xml.etree import ElementTree as ET

from kodienv import ENV

ENV.abort_requested = True
from plexnet import video  # noqa: E402

from lib.windows import kodigui, preplay, version_menu  # noqa: E402

from .base import KodiTestCase, ensure_plex_interface  # noqa: E402
from .test_version_sources import film, response  # noqa: E402


class PlayHoldsTargetTest(KodiTestCase):
    def setUp(self):
        super().setUp()
        ensure_plex_interface()
        self.server = mock.Mock(sourceType='plex', uuid='server')

    def test_discovery_finishing_while_play_prepares_leaves_the_target_alone(self):
        node = film('1')
        node.attrib.update(duration='7200000', viewOffset='0', librarySectionTitle='Movies')
        first = video.Movie(node, server=self.server)
        resumed = film('2')
        resumed.attrib.update(duration='7200000', viewOffset='1200000', lastViewedAt='50')
        self.server.query.side_effect = [response(film('2')), response(resumed)]
        window = mock.Mock(
            video=first, _writeGuard=kodigui.WriteGuard(), tasks=[], playBtnClicked=False, fromPlayback=False
        )
        version_menu.load(window)
        finish = window.postpone_simple.call_args.args[0]
        window.versionHeld = True  # Play is preparing this film
        finish()
        self.assertIs(window.video, first)
        self.assertEqual(first.viewOffset.asInt(), 0)
        self.assertTrue(window.versionDeferred)

    def window(self):
        win = preplay.PrePlayWindow.__new__(preplay.PrePlayWindow)
        win.video = video.Movie(film('1'), server=self.server)
        win.video.available = mock.Mock(return_value=True)
        win.playBtnClicked = False
        win.startOver = False
        win.processCommand = mock.Mock()
        return win

    def test_play_holds_the_target_until_it_is_cancelled_then_discovery_runs_again(self):
        win = self.window()
        held = []

        def asked(*args):
            held.append(win.versionHeld)
            win.versionDeferred = True  # discovery finished while the resume menu was open
            return None  # cancelled

        with (
            mock.patch.object(version_menu, 'ready', return_value=True),
            mock.patch.object(win, 'resumeChoice', side_effect=asked, create=True),
            mock.patch.object(version_menu, 'load') as load,
        ):
            win.playVideo()
        self.assertEqual(held, [True])
        self.assertFalse(win.versionHeld)
        self.assertFalse(win.playBtnClicked)
        load.assert_called_once_with(win)
