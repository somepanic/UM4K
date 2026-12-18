"""
The Modern (2027) theme's video player OSD (Plex Uno's, lib/windows/seekdialog_modern2027.py): the player opens it under the Modern (2027) theme
only; it keeps the server's now-playing callbacks while it's hidden between videos; its Settings dialog has Repeat,
Shuffle and one Kodi settings row in place of PM4K's OSD buttons and rows, and its Subtitles picker has Download
subtitles, Subtitle Delay and auto-sync. A seek that paused playback has the restarted stream play.
"""

import os
import weakref
import xml.etree.ElementTree as ET
from types import SimpleNamespace
from unittest import mock

from kodienv import ENV
from PIL import Image, ImageOps

ENV.abort_requested = True
from plexnet.signalsmixin import SignalsMixin  # noqa: E402
from lib import player  # noqa: E402
from lib.util import T  # noqa: E402
from lib.windows import kodigui, playersettings, seekdialog, seekdialog_modern2027  # noqa: E402

from .base import KodiTestCase  # noqa: E402


MODERN_BUTTONS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              'resources', 'skins', 'Main', 'media', 'script.plex', 'buttons', 'player', 'modern')


class TransportIconsTest(KodiTestCase):
    def test_previous_is_next_mirrored(self):
        # the OSD's Previous/Next pair (and the music player's, music_player_buttons.xml.tpl) is one icon facing both
        # ways, so the two show at the same size and in the same style as the row's other icons
        with Image.open(os.path.join(MODERN_BUTTONS, 'next.png')) as nxt, \
                Image.open(os.path.join(MODERN_BUTTONS, 'previous.png')) as prev:
            self.assertEqual(prev.size, nxt.size)
            self.assertEqual(prev.convert('RGBA').tobytes(), ImageOps.mirror(nxt.convert('RGBA')).tobytes())


class OpenTest(KodiTestCase):
    def test_modern2027_opens_its_osd(self):
        with mock.patch.object(kodigui, 'themeShipsTemplates', return_value=True):
            self.assertIs(player.seekDialogClass(), seekdialog_modern2027.Modern2027SeekDialog)

    def test_pm4k_keeps_its_own(self):
        with mock.patch.object(kodigui, 'themeShipsTemplates', return_value=False):
            self.assertIs(player.seekDialogClass(), seekdialog.SeekDialog)


class LifetimeTest(KodiTestCase):
    def setUp(self):
        super(LifetimeTest, self).setUp()
        from plexnet import plexapp
        from lib import util
        from tests.base import ensure_plex_interface
        ensure_plex_interface()
        for obj, name, value in ((plexapp.util, 'APP', SignalsMixin()),
                                 (plexapp, 'ACCOUNT', SimpleNamespace(hasPlexPass=lambda: False)),
                                 (player, 'PLAYER', SignalsMixin()),
                                 (util, 'MONITOR', SignalsMixin()),
                                 (kodigui.xbmcgui.WindowXMLDialog, 'setProperty', lambda *a, **k: None)):
            patcher = mock.patch.object(obj, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def dialog(self, server):
        handler = SimpleNamespace(player=SimpleNamespace(video=SimpleNamespace(server=server)),
                                  playlist=None, useAlternateSeek=False)
        return seekdialog_modern2027.Modern2027SeekDialog.create(show=False, handler=handler)

    def test_hidden_it_keeps_hearing_the_server_closed_for_good_it_doesnt(self):
        server = SignalsMixin()
        dialog = self.dialog(server)
        dialog.doClose(delete=False)
        self.assertTrue(server.has_signal('np:timelineResponse', dialog.timelineResponseCallback))
        dialog.doClose(delete=True)
        self.assertFalse(server.has_signal('np:timelineResponse', dialog.timelineResponseCallback))
        self.assertFalse(server.has_signal('np:streamTerminated', dialog.streamTerminatedCallback))

    def test_a_closed_dialog_is_collected(self):
        server = SignalsMixin()
        dialog = self.dialog(server)
        ref = weakref.ref(dialog)
        dialog.doClose(delete=True)
        del dialog
        import gc
        gc.collect()
        self.assertIsNone(ref())


class Parent(object):
    """The OSD, as its Settings dialog sees it."""
    MODERN2027_OSD = True
    _playerDebugActive = _playerNativePPIActive = False

    def __init__(self):
        self.player = SimpleNamespace(handler=SimpleNamespace(sessionID='s', playlist=None))
        self.handler = self.player.handler

    def getProperty(self, key):
        return ''

    def repeatMode(self):
        return 'off'

    def canShuffle(self):
        return True

    def isShuffled(self):
        return False


def settingsRows(parent):
    win = playersettings.VideoSettingsDialog.__new__(playersettings.VideoSettingsDialog)
    win.video = mock.MagicMock()
    win.video.mediaChoice.media.bitrate.asInt.return_value = 8000
    win.viaOSD = True
    win.nonPlayback = False
    win.parent = parent
    win.modern2027Osd = bool(getattr(parent, 'MODERN2027_OSD', False))
    win.shuffleAsked = win.vs10Asked = None
    win.getAudioAndSubtitleInfo = lambda: ('English', 'Off')
    shown = []
    win.settingsList = mock.MagicMock()
    win.settingsList.reset = lambda: None
    win.settingsList.addItems = shown.extend
    win.fitList = lambda rows: None
    win.setFocusId = lambda cid: None
    with mock.patch.object(playersettings.VideoSettingsDialog, 'qualityOverride', None):
        win.showSettings(True)
    return [mli.dataSource for mli in shown]


class SettingsTest(KodiTestCase):
    def test_the_modern2027_osds_rows(self):
        rows = settingsRows(Parent())
        self.assertEqual(rows[:3], ['audio', 'subs', 'quality'])
        self.assertIn('repeat', rows)
        self.assertIn('shuffle', rows)
        self.assertIn('kodi', rows)
        self.assertNotIn('download_subs', rows)
        self.assertNotIn('kodi_video', rows)

    def test_pm4ks_osd_keeps_its_rows(self):
        parent = Parent()
        parent.MODERN2027_OSD = False
        rows = settingsRows(parent)
        self.assertIn('download_subs', rows)
        self.assertIn('kodi_video', rows)
        self.assertNotIn('repeat', rows)


class Stream(SimpleNamespace):
    def getTitle(self, translate=None):
        return self.title


class SubtitlesTest(KodiTestCase):
    def video(self, selected=None):
        streams = [Stream(title='English', id=1), Stream(title='German', id=2)]
        video = mock.MagicMock()
        video.subtitleStreams = streams
        video.selectedSubtitleStream.return_value = selected
        video.hasSubtitles = video.hasSubtitle = selected is not None
        return video, streams

    def options(self, *args, **kwargs):
        with mock.patch.object(playersettings.util, 'getSetting', return_value=''), \
                mock.patch.object(playersettings.plexnet.util, 'ACCOUNT', SimpleNamespace(subtitlesForced=1)), \
                mock.patch.object(playersettings.xbmc, 'getCondVisibility', return_value=False):
            return playersettings.subtitleOptions(*args, **kwargs)

    def test_the_modern2027_osds_picker(self):
        video, streams = self.video(selected=None)
        video.selectedSubtitleStream.side_effect = [None, streams[0]]
        video.hasSubtitles = video.hasSubtitle = True
        options, idx = self.options(video, True, object())
        labels = [o[1] for o in options]
        self.assertEqual(labels[0], T(32481, 'Off'))
        self.assertIn(T(33703, 'Download subtitles'), labels)
        self.assertIn(T(32406, 'Subtitle Delay'), labels)
        self.assertEqual(idx, 0)

    def test_pm4ks_picker_unchanged(self):
        video, streams = self.video(selected=None)
        options, idx = self.options(video)
        self.assertEqual([label for _choice, label in options], ['None', 'English', 'German'])
        self.assertIsNone(idx)


class SeekPlaysOnTest(KodiTestCase):
    def handler(self, unpause):
        patcher = mock.patch.object(player.SeekPlayerHandler, 'isDirectPlay', False)
        patcher.start()
        self.addCleanup(patcher.stop)
        handler = player.SeekPlayerHandler.__new__(player.SeekPlayerHandler)
        handler.unPauseAfterSeek = unpause
        handler.player = SimpleNamespace(playState='paused', STATE_PAUSED='paused', pauseAfterPlaybackStarted=False,
                                         _playVideo=mock.Mock())
        return handler

    def test_a_pause_for_the_seek_plays_on(self):
        handler = self.handler(True)
        handler.seek(60000)
        self.assertFalse(handler.player.pauseAfterPlaybackStarted)
        self.assertFalse(handler.unPauseAfterSeek)

    def test_a_real_pause_stays(self):
        handler = self.handler(False)
        handler.seek(60000)
        self.assertTrue(handler.player.pauseAfterPlaybackStarted)

class QueueBackTest(KodiTestCase):
    def test_back_from_the_queue_closes_the_overlay_before_playback_can_stop(self):
        from lib.windows import seekdialog_modern2027
        from kodi_six import xbmcgui
        win = seekdialog_modern2027.Modern2027SeekDialog.__new__(seekdialog_modern2027.Modern2027SeekDialog)
        win.getFocusId = lambda: win.QUEUE_LIST_ID
        win._focusArrived = None
        win._ignoreInput = False
        win.resetTimeout = mock.Mock()
        win.hideOSD = mock.Mock()
        win.stop = mock.Mock()
        with mock.patch.object(seekdialog_modern2027.kodigui, 'forwardSelectDialogAction', return_value=False):
            win.onAction(xbmcgui.ACTION_NAV_BACK)
        win.hideOSD.assert_called_once_with()
        win.stop.assert_not_called()


class InlineOsdLayoutAndFocusTest(KodiTestCase):
    @staticmethod
    def compile_modern2027(template_name, panel_crossfade=True):
        import copy
        import tempfile
        import xml.etree.ElementTree as ET
        from lib.templating.context import TEMPLATE_CONTEXTS
        from lib.templating.core import prepare_template_data
        from tests.base import make_engine

        context = copy.deepcopy(TEMPLATE_CONTEXTS)
        context['core']['panel_crossfade'] = panel_crossfade
        engine = make_engine(tempfile.mkdtemp(prefix='um4k-osd-pr5-'))
        engine.prepare_loader([engine.custom_template_dir, engine.theme_dir('modern-2027'), engine.template_dir])
        return ET.fromstring(engine.compile(template_name, prepare_template_data('modern-2027', context)))

    def test_safe_zone_clock_and_ends_at_aligned_at_top_right(self):
        root = self.compile_modern2027('script-plex-seek_dialog.xml.tpl')
        labels = [ctrl for ctrl in root.iter('control') if ctrl.get('type') == 'label']

        title = next(lbl for lbl in labels if lbl.findtext('label') == '$INFO[Window.Property(osd.title)]')
        subtitle = next(lbl for lbl in labels if lbl.findtext('label') == '$INFO[Window.Property(osd.subtitle)]')
        clock = next(lbl for lbl in labels if lbl.findtext('label') == '$INFO[System.Time]')
        ends_at = [lbl for lbl in labels if 'Window.Property(time.ends_label)' in (lbl.findtext('label') or '')]

        self.assertEqual(title.findtext('posx'), '60')
        self.assertEqual(subtitle.findtext('posx'), '60')
        self.assertEqual(clock.findtext('right'), '60')
        # Title is at posy=12 inside posy=40 group (y=52); clock aligns directly with title top.
        self.assertEqual(clock.findtext('posy'), '52')
        self.assertEqual(len(ends_at), 3)
        for lbl in ends_at:
            self.assertEqual(lbl.findtext('right'), '60')
            self.assertEqual(lbl.findtext('posy'), '89')
            self.assertIsNone(lbl.find('posx'))

    def test_music_now_playing_clock_matches_60px_safe_zone(self):
        root = self.compile_modern2027('script-plex-music_player.xml.tpl')
        clock = next(
            ctrl for ctrl in root.iter('control')
            if ctrl.get('type') == 'label' and ctrl.findtext('label') == '$INFO[System.Time]'
        )
        self.assertEqual(clock.findtext('right'), '60')

    def test_inline_bar_geometry_matches_python_constants_and_menu_anchor(self):
        root = self.compile_modern2027('script-plex-seek_dialog.xml.tpl')
        cls = seekdialog_modern2027.Modern2027SeekDialog
        self.assertEqual((cls.BAR_X, cls.BAR_RIGHT, cls.SEEK_IMAGE_WIDTH), (286, 1614, 1328))
        self.assertEqual((cls.BAR_Y, cls.BAR_BOTTOM), (994, 1036))
        self.assertEqual(playersettings.OSD_MENU_ANCHOR, (1860, 978, 'bottom-right'))

        # Left transport cluster aligns right so single-button movies stay beside elapsed time
        left_cluster = root.find(".//control[@id='450']")
        self.assertEqual(left_cluster.findtext('align'), 'right')

        # Seekbar progress controls match SEEK_IMAGE_WIDTH and use 1328 mask
        for cid in ('200', '201', '206'):
            ctrl = root.find(".//control[@id='{}']".format(cid))
            self.assertEqual(ctrl.findtext('width'), '1328', cid)
            self.assertEqual(ctrl.find('midtexture').get('diffuse'), 'script.plex/masks/seekbar-mask-1328.png', cid)

        # BIF preview sits cleanly above the 994px inline bar top
        bif = root.find(".//control[@id='300']")
        self.assertEqual(bif.findtext('posy'), '806')

        # Skip pill is neutral translucent dark bordered with gold skip icon and crisp white text
        skip = root.find(".//control[@id='791']")
        self.assertEqual(skip.findtext('height'), '38')
        self.assertEqual(skip.find('texturefocus').get('colordiffuse'), 'E03A3A40')
        self.assertEqual(skip.find('texturenofocus').get('colordiffuse'), 'CC1E1E22')
        self.assertEqual(skip.findtext('textcolor'), 'FFFFFFFF')
        self.assertEqual(skip.findtext('focusedcolor'), 'FFFFFFFF')
        self.assertEqual(skip.findtext('ondown'), '403')
        skip_icons = [
            img
            for img in root.iter('control')
            if img.get('type') == 'image'
            and img.findtext('texture') == 'script.plex/modern-2027/buttons/player/osd/skip-marker.png'
        ]
        self.assertTrue(skip_icons)
        self.assertEqual(skip_icons[0].findtext('colordiffuse'), 'FFE5A00D')
        skip_overlay = next(
            gl
            for gl in root.iter('control')
            if gl.get('type') == 'grouplist'
            and any(
                img.findtext('texture') == 'script.plex/modern-2027/buttons/player/osd/skip-marker.png'
                for img in gl.iter('control')
            )
        )
        self.assertIn('show.markerSkip', skip_overlay.findtext('visible') or '')
        self.assertTrue(
            any(a.text == 'Hidden' for a in skip_overlay.findall('animation')),
            'Skip glyph overlay grouplist must own Hidden fade so spacer/label stay intact during fade',
        )
        for child in skip_overlay.findall('control'):
            self.assertIsNone(child.find('visible'))

        # Playing-item NOW badge is localized via string 35222 and wide enough for translations
        xml_text = ET.tostring(root, encoding='unicode')
        self.assertIn('[UPPERCASE]$ADDON[script.plexmod 35222][/UPPERCASE]', xml_text)
        self.assertNotIn('<label>NOW</label>', xml_text)

        # Multipart remaining-time labels with time.add enable scroll so suffixes do not truncate
        time_add_labels = [
            ctrl
            for ctrl in root.iter('control')
            if ctrl.get('type') == 'label' and 'time.add' in (ctrl.findtext('label') or '')
        ]
        self.assertEqual(len(time_add_labels), 3)
        for lbl in time_add_labels:
            self.assertEqual(lbl.findtext('scroll'), 'true')

    def test_dpad_focus_chain_across_inline_bar_skip_and_drawers(self):
        root = self.compile_modern2027('script-plex-seek_dialog.xml.tpl')

        def nav(cid):
            ctrl = root.find(".//control[@id='{}']".format(cid))
            return {
                tag: [el.text for el in ctrl.findall(tag)]
                for tag in ('onleft', 'onright', 'onup', 'ondown')
            }

        # All 6 inline buttons chain horizontally in a round-robin loop across transport <-> utility
        # clusters; Up reaches Skip pill (791) or closes OSD, Down returns to the timeline (100).
        self.assertEqual(nav('404'), {'onleft': ['403'], 'onright': ['406'], 'onup': ['791'], 'ondown': ['100']})
        self.assertEqual(nav('406'), {'onleft': ['404'], 'onright': ['409'], 'onup': ['791'], 'ondown': ['100']})
        self.assertEqual(nav('409'), {'onleft': ['406'], 'onright': ['413'], 'onup': ['791'], 'ondown': ['100']})
        self.assertEqual(nav('413'), {'onleft': ['409'], 'onright': ['412'], 'onup': ['791'], 'ondown': ['100']})
        self.assertEqual(nav('412'), {'onleft': ['413'], 'onright': ['403'], 'onup': ['791'], 'ondown': ['100']})
        self.assertEqual(nav('403'), {'onleft': ['412'], 'onright': ['404'], 'onup': ['791'], 'ondown': ['100']})
        # Timeline (100) keeps Left/Right on itself unconditionally so D-pad always seeks/scans,
        # Up enters the inline button bar (403), Down opens Chapters (501) in 1 press.
        self.assertEqual(
            nav('100'),
            {'onleft': ['noop'], 'onright': ['noop'], 'onup': ['403'], 'ondown': ['501']},
        )
        self.assertEqual(nav('501'), {'onleft': ['noop'], 'onright': ['noop'], 'onup': ['100'], 'ondown': ['511']})
        self.assertEqual(nav('511'), {'onleft': ['noop'], 'onright': ['noop'], 'onup': ['501'], 'ondown': ['noop']})

        # Verify Kodi focus traversal from default focus (100) reaches every control, including
        # when optional inline buttons (404, 409, 413, 412) are hidden.
        def kodi_move(start, direction, visible_ids):
            cur = start
            seen = set()
            while True:
                targets = nav(cur)[direction]
                if not targets or targets[0] == 'noop':
                    return start
                nxt = targets[0]
                if nxt in visible_ids:
                    return nxt
                if nxt in seen:
                    return start
                seen.add(nxt)
                cur = nxt

        all_ids = {'100', '404', '406', '409', '413', '412', '403', '791', '501', '511'}
        # From 100, Left/Right keep focus on 100 (for seeking)
        self.assertEqual(kodi_move('100', 'onleft', all_ids), '100')
        self.assertEqual(kodi_move('100', 'onright', all_ids), '100')
        # From 100, Up reaches 403 -> Left traverses all 6 buttons and wraps back to 403 -> Right wraps to 404
        self.assertEqual(kodi_move('100', 'onup', all_ids), '403')
        walk = ['403']
        for _ in range(6):
            walk.append(kodi_move(walk[-1], 'onleft', all_ids))
        self.assertEqual(walk, ['403', '412', '413', '409', '406', '404', '403'])
        self.assertEqual(kodi_move('403', 'onright', all_ids), '404')
        self.assertEqual(kodi_move('404', 'ondown', all_ids), '100')
        # From 100, Down reaches Chapters (501) -> Down reaches Play queue (511)
        self.assertEqual(kodi_move('100', 'ondown', all_ids), '501')
        self.assertEqual(kodi_move('501', 'ondown', all_ids), '511')
        # With optional buttons hidden, Left and Right both wrap Settings (403) <-> Play/Pause (406)
        minimal_ids = {'100', '406', '403', '501', '511'}
        self.assertEqual(kodi_move('403', 'onleft', minimal_ids), '406')
        self.assertEqual(kodi_move('403', 'onright', minimal_ids), '406')
        self.assertEqual(kodi_move('406', 'onleft', minimal_ids), '403')
        self.assertEqual(kodi_move('406', 'onright', minimal_ids), '403')
        # With Subtitles shown and Prev/Next/VS10 hidden, Right from Settings wraps straight to Play/Pause
        subs_only_ids = {'100', '406', '412', '403', '501', '511'}
        self.assertEqual(kodi_move('403', 'onright', subs_only_ids), '406')
        self.assertEqual(kodi_move('406', 'onleft', subs_only_ids), '403')

        cls = seekdialog_modern2027.Modern2027SeekDialog
        self.assertNotIn(cls.MAIN_BUTTON_ID, cls.OSD_TOP_IDS)
        for cid in (
            cls.PREV_BUTTON_ID,
            cls.PLAY_PAUSE_BUTTON_ID,
            cls.NEXT_BUTTON_ID,
            cls.VS10_BUTTON_ID,
            cls.SUBTITLE_BUTTON_ID,
            cls.SETTINGS_BUTTON_ID,
            cls.SKIP_MARKER_BUTTON_ID,
        ):
            self.assertIn(cid, cls.OSD_TOP_IDS)

    def test_skinny_drawer_pills_and_one_press_slide_up_animation(self):
        animated = self.compile_modern2027('script-plex-seek_dialog.xml.tpl', panel_crossfade=True)
        static = self.compile_modern2027('script-plex-seek_dialog.xml.tpl', panel_crossfade=False)

        chapters_prop = '$INFO[Window.Property(chapters.label)]'
        queue_prop = '$INFO[Window.Property(queue.label)]'

        # Centered skinny 26px bordered pills with downward chevron below inline bar
        pills_group = animated.find(".//control[@id='520']")
        self.assertIsNotNone(pills_group)
        pill_list = pills_group.find("control[@type='grouplist']")
        self.assertEqual(pill_list.findtext('align'), 'center')
        self.assertEqual(pill_list.findtext('height'), '26')
        pill_labels = [
            (grp.findtext('visible'), grp.find(".//control[@type='label']/label").text)
            for grp in pill_list.findall("control[@type='group']")
        ]
        self.assertEqual(
            pill_labels,
            [
                ('!String.IsEmpty(Window.Property(has.chapters))', chapters_prop),
                ('!String.IsEmpty(Window.Property(has.queue))', queue_prop),
            ],
        )
        for grp in pill_list.findall("control[@type='group']"):
            chevrons = [
                img
                for img in grp.iter('control')
                if img.get('type') == 'image'
                and img.findtext('texture') == 'script.plex/indicators/angle-small-down.png'
            ]
            self.assertEqual(len(chevrons), 1)
            lbl = grp.find(".//control[@type='label']")
            self.assertNotEqual(lbl.findtext('scroll'), 'true')
            if lbl.findtext('label') == queue_prop:
                self.assertGreaterEqual(int(grp.findtext('width')), 172)
                self.assertGreaterEqual(int(lbl.find('width').get('max')), 140)

        # 1-press Down slide-up animation (time=180) enabled by default, disabled when ui_no_crossfade is on
        for group_id, active_label in (('500', chapters_prop), ('510', queue_prop)):
            grp_anim = animated.find(".//control[@id='{}']".format(group_id))
            anim = grp_anim.find("animation[@type='Conditional']")
            self.assertIsNotNone(anim, group_id)
            slide = anim.find("effect[@type='slide']")
            self.assertIsNotNone(slide, group_id)
            self.assertEqual(slide.get('time'), '180')
            self.assertEqual(slide.get('end'), '0,301')

            # Drawer cards align to 60px safe-zone grid with left-aligned captions and NOW badge
            card_list = grp_anim.find("control[@type='fixedlist']")
            first_card_img = card_list.find("itemlayout/control/control[@type='image']")
            self.assertEqual(first_card_img.findtext('posx'), '60', group_id)
            first_card_lbl = card_list.find("itemlayout/control/control[@type='label']")
            self.assertEqual(first_card_lbl.findtext('align'), 'left', group_id)

            # Active drawer highlights its matching right-aligned tab pill with white label + gold dot
            tabs_gl = grp_anim.find("control[@type='grouplist']")
            self.assertEqual(tabs_gl.findtext('right'), '60')
            tab_colors = {
                tab.find(".//control[@type='label']/label").text: tab.find(".//control[@type='label']/textcolor").text
                for tab in tabs_gl.findall("control[@type='group']")
            }
            self.assertEqual(set(tab_colors.keys()), {chapters_prop, queue_prop})
            self.assertEqual(tab_colors[active_label], 'FFFFFFFF')
            for tab in tabs_gl.findall("control[@type='group']"):
                lbl = tab.find(".//control[@type='label']")
                self.assertNotEqual(lbl.findtext('scroll'), 'true', group_id)
                if lbl.findtext('label') == queue_prop:
                    self.assertGreaterEqual(int(tab.findtext('width')), 172, group_id)
                    self.assertGreaterEqual(int(lbl.find('width').get('max')), 140, group_id)

            grp_static = static.find(".//control[@id='{}']".format(group_id))
            self.assertIsNone(grp_static.find(".//effect[@type='slide']"))

    def test_play_pause_button_click_toggles_playback(self):
        win = seekdialog_modern2027.Modern2027SeekDialog.__new__(seekdialog_modern2027.Modern2027SeekDialog)
        win._ignoreInput = False
        win._playPauseInputAt = None
        ENV.builtins.clear()
        win.onClick(win.PLAY_PAUSE_BUTTON_ID)
        self.assertTrue(ENV.builtin_called('PlayerControl(Play)'))
        self.assertIsNotNone(win._playPauseInputAt)
