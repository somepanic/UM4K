"""
Regression tests for Modern (2027) palette persistence under native Kodi modals
and Settings-child dialog placement (Playback support, Map key to home,
Versions rank editor, live Submenu style switching).
"""

from types import SimpleNamespace
from unittest import mock

import xbmc
import xbmcgui
from kodienv import ENV

ENV.abort_requested = True

from lib import actions, menu_colors, util  # noqa: E402
from lib.windows import dialog, info, kodigui, playback_support, settings, version_settings  # noqa: E402

from .base import KodiTestCase, make_engine  # noqa: E402


class Act:
    def __init__(self, action_id, button_code=0):
        self._id = action_id
        self._code = button_code

    def getId(self):
        return self._id

    def getButtonCode(self):
        return self._code


class _FakeWindow:
    def __init__(self):
        self.props = {}

    def setProperty(self, key, value):
        self.props[key] = value

    def getProperty(self, key):
        return self.props.get(key, '')


class GlobalMenuPaletteTest(KodiTestCase):
    def test_apply_palette_writes_global_home_window_properties(self):
        win = _FakeWindow()
        pal = menu_colors.apply_palette(win, neutral=True)
        for key in menu_colors.KEYS:
            self.assertEqual(win.getProperty(key), pal[key])
            self.assertEqual(
                xbmc.getInfoLabel(f'Window(10000).Property(script.plex.{key})'),
                pal[key],
                f'Missing global Window(10000) palette property for {key}',
            )

    def test_modern2027_compiled_xml_reads_menu_palette_from_window_10000(self):
        tmp = self.mktemp()
        eng = make_engine(tmp)
        eng.apply('modern-2027', lambda *args: None)
        bare_hits = []
        global_hits = 0
        for name in sorted(eng.templates_for('modern-2027')):
            with open(f'{tmp}/script-plex-{name}.xml', encoding='utf-8') as fp:
                xml = fp.read()
            if 'Window.Property(menu.' in xml:
                bare_hits.append(name)
            global_hits += xml.count('Window(10000).Property(script.plex.menu.')
        self.assertEqual(bare_hits, [], f'Templates still read Window.Property(menu.*): {bare_hits}')
        self.assertGreater(global_hits, 0)


class PlaybackSupportModernLayoutTest(KodiTestCase):
    def test_modern2027_playback_support_opens_beside_sidebar_and_uses_themed_summary(self):
        with (
            mock.patch.object(kodigui, 'themeShipsTemplates', return_value=True),
            mock.patch.object(playback_support, 'facts', return_value={k: 'Unknown' for k in playback_support.LABELS}),
            mock.patch.object(playback_support.dialog, 'showOptionsDialog') as show,
            mock.patch.object(info, 'showSummary') as show_summary,
            mock.patch.object(xbmcgui.Dialog, 'textviewer', create=True) as textviewer,
        ):
            playback_support.PlaybackSupport().edit()
            self.assertEqual(show.call_count, 1)
            kwargs = show.call_args.kwargs
            self.assertTrue(kwargs.get('beside_sidebar'))
            self.assertIs(kwargs.get('cls'), settings.SettingsPickerDialog)

            choose = kwargs['on_choice']
            choose('help')
            show_summary.assert_called_once_with(playback_support.PlaybackSupport.label, playback_support.EXPLANATION)
            textviewer.assert_not_called()

            show.return_value = None
            choose('hdr')
            nested_kwargs = show.call_args.kwargs
            self.assertTrue(nested_kwargs.get('beside_sidebar'))
            self.assertIs(nested_kwargs.get('cls'), settings.SettingsPickerDialog)


class ModernKeyCaptureDialogTest(KodiTestCase):
    def test_modern2027_key_setting_uses_centered_options_dialog_instead_of_toast(self):
        setting = settings.KeySetting('home_button_key', 'Map key to home', None)
        created = []

        class _StubCapture(settings.KeyCaptureDialog):
            def __new__(cls, *args, **kwargs):
                obj = object.__new__(cls)
                return obj

            def __init__(self, *args, **kwargs):
                self.timeout = kwargs.get('timeout', 10)
                self.key = actions.ActionKey(61500)
                created.append(self)

            def doModal(self, **kw):
                pass

            def doClose(self, **kw):
                pass

        with (
            mock.patch.object(kodigui, 'themeShipsTemplates', return_value=True),
            mock.patch.object(settings, 'KeyCaptureDialog', _StubCapture),
        ):
            result = setting.value_setter()
        self.assertEqual(len(created), 1)
        self.assertIsInstance(result, actions.ActionKey)
        self.assertEqual(result.code, 61500)

    def test_key_capture_dialog_handles_keys_back_select_and_mouse(self):
        dlg = settings.KeyCaptureDialog.__new__(settings.KeyCaptureDialog)
        dlg.key = 'sentinel'
        dlg.doClose = mock.Mock()
        dlg._closing = False

        dlg.onAction(Act(xbmcgui.ACTION_MOUSE_MOVE, 0))
        dlg.doClose.assert_not_called()
        self.assertEqual(dlg.key, 'sentinel')

        dlg.onAction(Act(xbmcgui.ACTION_NAV_BACK, 0))
        self.assertIsNone(dlg.key)
        dlg.doClose.assert_called_once()

        dlg.doClose.reset_mock()
        dlg.onAction(Act(xbmcgui.ACTION_SELECT_ITEM, 0))
        self.assertEqual(dlg.key, -1)
        dlg.doClose.assert_called_once()

        dlg.doClose.reset_mock()
        dlg.onAction(Act(xbmcgui.ACTION_MOVE_UP, 61555))
        self.assertIsInstance(dlg.key, actions.ActionKey)
        self.assertEqual(dlg.key.code, 61555)
        dlg.doClose.assert_called_once()


class VersionSettingsAlignmentAndSubmenuSyncTest(KodiTestCase):
    def test_version_rank_editor_aligns_with_settings_top_y42(self):
        server = SimpleNamespace(library=SimpleNamespace(sections=lambda: []))
        with (
            mock.patch.object(version_settings, 'active_server', return_value=server),
            mock.patch.object(version_settings.ranking, 'read', return_value={}),
            mock.patch.object(kodigui, 'themeShipsTemplates', return_value=True),
            mock.patch.object(version_settings, 'edit_ranks') as edit_ranks,
        ):
            version_settings.Editor('order', 'Ranking priority').edit()
        self.assertEqual(edit_ranks.call_args.kwargs['anchor'], (325, util.vscalei(42), 'top-left'))

    def test_sync_floating_menu_visibility_updates_parents_on_live_style_switch(self):
        parent = _FakeWindow()
        child = _FakeWindow()
        saved = list(dialog.OPEN_FLOATING_MENUS)
        try:
            dialog.OPEN_FLOATING_MENUS[:] = [parent, child]
            parent.setProperty('submenu.hidden', '1')
            with mock.patch.object(dialog, 'submenuStyle', return_value=dialog.SUBMENU_CASCADE):
                dialog.syncFloatingMenuVisibility()
            self.assertEqual(parent.getProperty('submenu.hidden'), '')
            self.assertEqual(child.getProperty('submenu.hidden'), '')

            with mock.patch.object(dialog, 'submenuStyle', return_value=dialog.SUBMENU_REPLACE):
                dialog.syncFloatingMenuVisibility()
            self.assertEqual(parent.getProperty('submenu.hidden'), '1')
            self.assertEqual(child.getProperty('submenu.hidden'), '')
        finally:
            dialog.OPEN_FLOATING_MENUS[:] = saved
