"""
The playback settings dialog in the Modern (2027) theme (themes/modern-2027/script-plex-video_settings_dialog.xml.tpl): its list as
many rows high as there are, up to 13 (then it scrolls), in the option pickers' frame - not PM4K's widening of the
list to 1000 when it's opened away from the player, which ran it out of the frame.
"""

from unittest import mock

from kodienv import ENV

ENV.abort_requested = True
from lib import util
from lib.windows import kodigui, playersettings

from .base import KodiTestCase


class FrameTest(KodiTestCase):
    def dialog(self):
        dlg = playersettings.VideoSettingsDialog.__new__(playersettings.VideoSettingsDialog)
        dlg.settingsList = mock.Mock()
        dlg.nonPlayback = True
        self.controls = {}
        dlg.getControl = lambda cid: self.controls.setdefault(cid, mock.Mock())
        return dlg

    def test_the_list_fits_its_rows_in_the_frame(self):
        dlg = self.dialog()
        dlg.heading = 'Settings'
        dlg.anchor = None
        with mock.patch.object(kodigui, 'themeShipsTemplates', return_value=True):
            dlg.fitList(3)
        list_h = 3 * dlg.ROW_HEIGHT
        expected_h = list_h + util.vscalei(dlg.HEADER_HEIGHT + dlg.PAD_Y)
        dlg.settingsList.setHeight.assert_called_once_with(list_h)
        dlg.settingsList.setWidth.assert_not_called()
        self.controls[dlg.FRAME_BACKDROP_ID].setHeight.assert_called_once_with(expected_h)
        self.controls[dlg.FRAME_BORDER_ID].setHeight.assert_called_once_with(expected_h)
        self.controls[dlg.FRAME_GROUP_ID].setPosition.assert_called_once_with(
            dlg.FRAME_X, util.vscalei(dlg.FRAME_TOP + dlg.HEADER_HEIGHT)
        )

    def test_pm4ks_wider_list_away_from_the_player(self):
        dlg = self.dialog()
        with mock.patch.object(kodigui, 'themeShipsTemplates', return_value=False):
            dlg.fitList(3)
        dlg.settingsList.setWidth.assert_called_once_with(1000)
        dlg.settingsList.setHeight.assert_not_called()
