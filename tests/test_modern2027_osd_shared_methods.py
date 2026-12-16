# coding=utf-8
"""
The video OSD's two classes - the PM4K one (seekdialog.SeekDialog) and Modern (2027)'s (a subclass) - answer the same
for the things they share: these pin both, on dialogs built without Kodi (`bare`), so a method either keeps its own
copy of a rule or inherits it with the same result.
"""
from __future__ import absolute_import

from types import SimpleNamespace
from unittest import mock

from kodienv import ENV  # noqa: F401
from lib import player  # noqa: F401 - initialize player before the seek dialogs
from lib.windows import seekdialog, seekdialog_modern2027
from plexnet import plexapp
from plexnet.exceptions import ServerNotOwned
from tests.base import KodiTestCase

BASE, MODERN = seekdialog.SeekDialog, seekdialog_modern2027.Modern2027SeekDialog
BOTH = (BASE, MODERN)


def bare(cls, **attrs):
    """A dialog of that class with only these attributes: no window, no handler, nothing but what a test sets."""
    dialog = cls.__new__(cls)
    for name, value in attrs.items():
        setattr(dialog, name, value)  # not __dict__: some are slots
    return dialog


class PlaybackEndTest(KodiTestCase):
    def test_the_end_of_playback_stops_the_time_keeper(self):
        for cls in BOTH:
            for name in ('onPlayBackStopped', 'onPlayBackEnded', 'onPlayBackFailed'):
                with self.subTest(cls=cls.__name__, handler=name):
                    calls = mock.Mock()
                    dialog = bare(cls, killTimeKeeper=calls.kill, _endScan=calls.scan)
                    getattr(dialog, name)()
                    # Modern (2027) ends a running scan first; the PM4K OSD has none
                    expected = [mock.call.kill()] if cls is BASE else [mock.call.scan(), mock.call.kill()]
                    self.assertEqual(calls.mock_calls, expected)


class SkipChapterTest(KodiTestCase):
    def chapters(self):
        return [SimpleNamespace(startTime=lambda s=s: s, tag=t) for s, t in ((5000, ''), (20000, 'Two'), (40000, 'Three'))]

    def skip(self, cls, forward, offset=10000, without_osd=False):
        dialog = bare(cls, selectedOffset=offset, chapters=self.chapters(), skipByOffset=mock.Mock())
        return dialog, dialog.skipChapter(forward=forward, without_osd=without_osd)

    def test_forward_goes_to_the_next_chapter(self):
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                dialog, result = self.skip(cls, True, without_osd=True)
                self.assertTrue(result)
                dialog.skipByOffset.assert_called_once_with(10000, without_osd=True)

    def test_backward_goes_to_the_chapter_before_the_last_two_seconds(self):
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                dialog, result = self.skip(cls, False)
                self.assertTrue(result)
                dialog.skipByOffset.assert_called_once_with(-5000, without_osd=False)

    def test_no_chapter_to_go_to(self):
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                for forward, offset in ((True, 40000), (False, 1000)):
                    dialog, result = self.skip(cls, forward, offset=offset)
                    self.assertFalse(result)
                    dialog.skipByOffset.assert_not_called()

    def test_the_pm4k_osd_shows_a_chapter_s_name_as_the_seek_time(self):
        dialog, _ = self.skip(BASE, True)
        self.assertEqual(dialog.forceNextTimeAsChapter, 'Two')


class ShowPPIDialogTest(KodiTestCase):
    """The playback info panel gets the connection of the server the video plays from."""

    def dialog(self, cls, session, fallback=None):
        video = SimpleNamespace(
            ratingKey='9', anyLANConnection=None,
            server=SimpleNamespace(findVideoSession=mock.Mock(side_effect=session), anyLANConnection='the video server'))
        props = {}
        return bare(
            cls, handler=SimpleNamespace(sessionID='s1', player=SimpleNamespace(started=True, video=video)),
            lastTimelineResponse=fallback, setProperty=props.__setitem__, getProperty=lambda name: props.get(name, ''),
        ), video

    def run_ppi(self, cls, session, fallback=None):
        info = mock.Mock(return_value=SimpleNamespace(attributes={}))
        servers = SimpleNamespace(selectedServer=SimpleNamespace(anyLANConnection='the selected server'))
        patches = [mock.patch.object(module, 'VideoSessionInfo', info, create=True)
                   for module in (seekdialog, seekdialog_modern2027)]
        patches.append(mock.patch.object(plexapp, 'SERVERMANAGER', servers, create=True))
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        dialog, video = self.dialog(cls, session, fallback)
        dialog.showPPIDialog()
        return info, video

    def test_the_info_of_the_session_the_server_lists(self):
        lan = {BASE: 'the selected server', MODERN: 'the video server'}
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                info, video = self.run_ppi(cls, [object()])
                info.assert_called_once()
                args = info.call_args[0]
                self.assertEqual((args[1], args[2]), (video, lan[cls]))

    def test_the_timeline_response_when_the_session_is_not_ours(self):
        lan = {BASE: 'the selected server', MODERN: 'the video server'}
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                info, video = self.run_ppi(cls, ServerNotOwned, fallback={'a': 1})
                info.assert_called_once_with(None, video, lan[cls], incompleteSessionData={'a': 1})


class VideoSettingsHaveChangedTest(KodiTestCase):
    def dialog(self, cls, subtitle):
        video = SimpleNamespace(
            settings=SimpleNamespace(prefOverrides={'a': 1}), selectedAudioStream=lambda: 'audio',
            selectedSubtitleStream=mock.Mock(return_value=subtitle))
        return bare(cls, handler=SimpleNamespace(player=SimpleNamespace(video=video)), initialVideoSettings={'a': 1}, initialAudioStream='audio',
                    initialSubtitleStream='old', isDirectPlay=True, isTranscoded=False), video

    def test_a_new_subtitle_is_a_change_and_the_new_baseline(self):
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                with mock.patch.object(seekdialog, 'getNativeLanguages', return_value='NL', create=True), \
                        mock.patch.object(seekdialog_modern2027, 'getNativeLanguages', return_value='NL', create=True):
                    dialog, video = self.dialog(cls, 'new')
                    changed = dialog.videoSettingsHaveChanged()
                video.selectedSubtitleStream.assert_called_once_with(deselect_subtitles='NL')
                self.assertEqual((changed.subtitle, changed.audio, changed.video, changed.reload),
                                 (True, False, False, False))
                self.assertEqual(dialog.initialSubtitleStream, 'new')

    def test_nothing_changed(self):
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                dialog, _ = self.dialog(cls, 'old')
                changed = dialog.videoSettingsHaveChanged()
                self.assertFalse(any((changed.subtitle, changed.audio, changed.video, changed.reload)))


class TimeKeeperIdleTest(KodiTestCase):
    """A paused player starts the idle clock, unless Modern (2027) is the one pausing it for a scan or a seek."""

    def tick(self, cls, **extra):
        dialog = bare(
            cls, handler=SimpleNamespace(player=SimpleNamespace(isExternal=False, playerObject=object())), started=True,
            stopPlaybackOnIdle=600, idleTime=None, timeKeeperTime=0, playbackTime=0, isDirectPlay=True,
            getProperty=lambda name: '', **extra)
        with mock.patch.object(seekdialog.xbmc, 'getCondVisibility', return_value=True):
            dialog.onTimeKeeperCallback()
        return dialog

    def test_paused_starts_the_idle_clock(self):
        for cls, extra in ((BASE, {}), (MODERN, dict(_seekPaused=None, _scan=None))):
            with self.subTest(cls=cls.__name__):
                dialog = self.tick(cls, **extra)
                self.assertTrue(dialog.idleTime)
                self.assertEqual(dialog.playbackTime, 1000)

    def test_a_scan_or_a_seek_pause_does_not(self):
        for extra in (dict(_seekPaused='trickplay', _scan=None), dict(_seekPaused=None, _scan=object())):
            with self.subTest(extra=extra):
                self.assertIsNone(self.tick(MODERN, **extra).idleTime)


class HideOSDTest(KodiTestCase):
    def hide(self, cls):
        playlist = mock.Mock()
        dialog = bare(
            cls, setProperty=mock.Mock(), setFocusId=mock.Mock(), getProperty=lambda name: '', resetSeeking=mock.Mock(),
            _updateOSDSignal=mock.Mock(), playlistDialog=playlist, _playlistDialogVisible=True)
        dialog.hideOSD(skipMarkerFocus=True)
        dialog.resetSeeking.assert_called_once()
        dialog._updateOSDSignal.assert_called_once()
        return dialog, playlist

    def test_the_pm4k_osd_closes_its_playlist_dialog(self):
        dialog, playlist = self.hide(BASE)
        playlist.doClose.assert_called_once()
        self.assertIsNone(dialog.playlistDialog)
        self.assertFalse(dialog.playlistDialogVisible)

    def test_modern_2027_leaves_the_playlist_dialog_alone(self):
        dialog, playlist = self.hide(MODERN)
        playlist.doClose.assert_not_called()
        self.assertIs(dialog.playlistDialog, playlist)
