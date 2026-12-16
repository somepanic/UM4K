{% extends "base.xml.tpl" %}
{% block window_animation %}{% include "includes/dialog_close_fade.xml.tpl" %}{% endblock %}
{% block backgroundcolor %}{% endblock %}
{% block headers %}
<onload>SetProperty(dropdown,1)</onload>
<defaultcontrol>100</defaultcontrol>
{% endblock %}
{% block controls %}
<!-- Modern (2027) card list (dropdown.CardListDialog: Libraries picker, Manage Hubs):
     Zero full-screen dim; GPU-tinted translucent panel surface + hairline border, borderless unfocused rows,
     focused row pill, GPU-tinted On/Off toggle slider when ListItem.Property(toggle) is set (Manage Hubs)
     or pin icon when empty (Libraries picker), and Move arrows with picker.column (open/pin/move) focus. -->
<control type="button" id="700">
    <!-- dummy for clicks off list -->
    <posx>0</posx>
    <posy>0</posy>
    <width>1920</width>
    <height>1080</height>
    <texturefocus>-</texturefocus>
    <texturenofocus>-</texturenofocus>
</control>
<control type="group" id="100">
    <defaultcontrol>250</defaultcontrol>
    <visible>!String.IsEmpty(Window.Property(show))</visible>
    <posx>0</posx>
    <posy>0</posy>
    <control type="image" id="110">
        <posx>-60</posx>
        <posy>{{ vperc(vscale(-106)) }}</posy>
        <width>720</width>
        <height>{{ vscale(146) }}</height>
        <texture border="42">script.plex/drop-shadow.png</texture>
    </control>
    <control type="group">
        <visible>!String.IsEmpty(Window.Property(header))</visible>
        <posx>-20</posx>
        <posy>{{ vscale(-66) }}</posy>
        <control type="image" id="111">
            <posx>0</posx>
            <posy>0</posy>
            <width>640</width>
            <height>{{ vscale(132) }}</height>
            <texture border="16">script.plex/menu/panel-fill-15.png</texture>
            <colordiffuse>$INFO[Window.Property(menu.surface)]</colordiffuse>
        </control>
        <control type="image" id="112">
            <posx>0</posx>
            <posy>0</posy>
            <width>640</width>
            <height>{{ vscale(132) }}</height>
            <texture border="16">script.plex/menu/panel-border-15.png</texture>
            <colordiffuse>$INFO[Window.Property(menu.border)]</colordiffuse>
        </control>
        <control type="label">
            <posx>28</posx>
            <posy>0</posy>
            <width>584</width>
            <height>{{ vscale(66) }}</height>
            <font>font25_title</font>
            <align>left</align>
            <aligny>center</aligny>
            <textcolor>CCFFFFFF</textcolor>
            <scroll>true</scroll>
            <scrollspeed>15</scrollspeed>
            <label>$INFO[Window.Property(header)]</label>
        </control>
    </control>
    {% for list_id, bar_id, row_height, card_height, list_height, icon_y, toggle_y, knob_y, tall in ((250, 1152, 61, 55, 793, 17.5, 20.5, 23.5, False), (251, 1153, 84, 78, 756, 29, 32, 35, True)) %}
    <control type="list" id="{{ list_id }}">
        <visible>{% if tall %}!{% endif %}String.IsEmpty(Window.Property(tall))</visible>
        <posx>0</posx>
        <posy>0</posy>
        <width>600</width>
        <height>{{ list_height|vscale }}</height>
        <!-- Left/Right choose a column (CardListDialog.onAction()), never leave the list -->
        <onleft>noop</onleft>
        <onright>noop</onright>
        <onup>noop</onup>
        <ondown>noop</ondown>
        <scrolltime>200</scrolltime>
        <orientation>vertical</orientation>
        <pagecontrol>{{ bar_id }}</pagecontrol>
        <itemlayout height="{{ row_height|vscale }}">
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(separator))</visible>
                <posx>12</posx>
                <posy>{{ (row_height - 1)|vscale }}</posy>
                <width>576</width>
                <height>1</height>
                <texture>script.plex/white-square.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.divider)]</colordiffuse>
            </control>
            <!-- one line, or the title over its server in font8 -->
            <control type="label">
                <visible>String.IsEmpty(ListItem.Property(subtitle))</visible>
                <posx>20</posx>
                <posy>0</posy>
                <width>432</width>
                <height>{{ row_height|vscale }}</height>
                <font>font20_title</font>
                <align>left</align>
                <aligny>center</aligny>
                <textcolor>E6FFFFFF</textcolor>
                <scroll>true</scroll>
                <scrollspeed>20</scrollspeed>
                <label>$INFO[ListItem.Label]</label>
            </control>
            <control type="label">
                <visible>!String.IsEmpty(ListItem.Property(subtitle))</visible>
                <posx>20</posx>
                <posy>{{ vscale(12) }}</posy>
                <width>432</width>
                <height>{{ vscale(36) }}</height>
                <font>font20_title</font>
                <align>left</align>
                <aligny>center</aligny>
                <textcolor>E6FFFFFF</textcolor>
                <scroll>true</scroll>
                <scrollspeed>20</scrollspeed>
                <label>$INFO[ListItem.Label]</label>
            </control>
            <control type="label">
                <visible>!String.IsEmpty(ListItem.Property(subtitle))</visible>
                <posx>20</posx>
                <posy>{{ vscale(48) }}</posy>
                <width>432</width>
                <height>{{ vscale(22) }}</height>
                <font>font8</font>
                <align>left</align>
                <aligny>center</aligny>
                <textcolor>99FFFFFF</textcolor>
                <label>$INFO[ListItem.Property(subtitle)]</label>
            </control>
            <!-- Toggle slider (Manage Hubs: ListItem.Property(toggle) set) -->
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>490</posx>
                <posy>{{ toggle_y|vscale }}</posy>
                <width>36</width>
                <height>{{ vscale(20) }}</height>
                <texture>script.plex/menu/toggle-track.png</texture>
                <colordiffuse>26FFFFFF</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>490</posx>
                <posy>{{ toggle_y|vscale }}</posy>
                <width>36</width>
                <height>{{ vscale(20) }}</height>
                <texture>script.plex/menu/toggle-track-border.png</texture>
                <colordiffuse>55FFFFFF</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>493</posx>
                <posy>{{ knob_y|vscale }}</posy>
                <width>14</width>
                <height>{{ vscale(14) }}</height>
                <texture>script.plex/menu/toggle-knob.png</texture>
                <colordiffuse>CCFFFFFF</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>490</posx>
                <posy>{{ toggle_y|vscale }}</posy>
                <width>36</width>
                <height>{{ vscale(20) }}</height>
                <texture>script.plex/menu/toggle-track.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.accent)]</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>509</posx>
                <posy>{{ knob_y|vscale }}</posy>
                <width>14</width>
                <height>{{ vscale(14) }}</height>
                <texture>script.plex/menu/toggle-knob.png</texture>
                <colordiffuse>FFFFFFFF</colordiffuse>
            </control>
            <!-- Single-button toggle slider -->
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>554</posx>
                <posy>{{ toggle_y|vscale }}</posy>
                <width>36</width>
                <height>{{ vscale(20) }}</height>
                <texture>script.plex/menu/toggle-track.png</texture>
                <colordiffuse>26FFFFFF</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>554</posx>
                <posy>{{ toggle_y|vscale }}</posy>
                <width>36</width>
                <height>{{ vscale(20) }}</height>
                <texture>script.plex/menu/toggle-track-border.png</texture>
                <colordiffuse>55FFFFFF</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>557</posx>
                <posy>{{ knob_y|vscale }}</posy>
                <width>14</width>
                <height>{{ vscale(14) }}</height>
                <texture>script.plex/menu/toggle-knob.png</texture>
                <colordiffuse>CCFFFFFF</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>554</posx>
                <posy>{{ toggle_y|vscale }}</posy>
                <width>36</width>
                <height>{{ vscale(20) }}</height>
                <texture>script.plex/menu/toggle-track.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.accent)]</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>573</posx>
                <posy>{{ knob_y|vscale }}</posy>
                <width>14</width>
                <height>{{ vscale(14) }}</height>
                <texture>script.plex/menu/toggle-knob.png</texture>
                <colordiffuse>FFFFFFFF</colordiffuse>
            </control>
            <!-- Pin icon (Libraries Picker: ListItem.Property(toggle) empty) -->
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(indicator.dim))</visible>
                <posx>495</posx>
                <posy>{{ icon_y|vscale }}</posy>
                <width>26</width>
                <height>{{ vscale(26) }}</height>
                <texture colordiffuse="FFFFFFFF">$INFO[ListItem.Thumb]</texture>
                <aspectratio>keep</aspectratio>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(indicator.dim))</visible>
                <posx>495</posx>
                <posy>{{ icon_y|vscale }}</posy>
                <width>26</width>
                <height>{{ vscale(26) }}</height>
                <texture colordiffuse="66FFFFFF">$INFO[ListItem.Thumb]</texture>
                <aspectratio>keep</aspectratio>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(indicator.dim))</visible>
                <posx>559</posx>
                <posy>{{ icon_y|vscale }}</posy>
                <width>26</width>
                <height>{{ vscale(26) }}</height>
                <texture colordiffuse="FFFFFFFF">$INFO[ListItem.Thumb]</texture>
                <aspectratio>keep</aspectratio>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(indicator.dim))</visible>
                <posx>559</posx>
                <posy>{{ icon_y|vscale }}</posy>
                <width>26</width>
                <height>{{ vscale(26) }}</height>
                <texture colordiffuse="66FFFFFF">$INFO[ListItem.Thumb]</texture>
                <aspectratio>keep</aspectratio>
            </control>
            <!-- Move arrows -->
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + String.IsEmpty(ListItem.Property(nomove))</visible>
                <posx>559</posx>
                <posy>{{ icon_y|vscale }}</posy>
                <width>26</width>
                <height>{{ vscale(26) }}</height>
                <texture colordiffuse="66FFFFFF">script.plex/indicators/move.png</texture>
                <aspectratio>keep</aspectratio>
            </control>
        </itemlayout>
        <focusedlayout height="{{ row_height|vscale }}">
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(separator))</visible>
                <posx>12</posx>
                <posy>{{ (row_height - 1)|vscale }}</posy>
                <width>576</width>
                <height>1</height>
                <texture>script.plex/white-square.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.divider)]</colordiffuse>
            </control>
            <!-- Full-width focused pill on plain action rows (Reset order, Refresh Hub List, Reset to Default) -->
            <control type="image">
                <visible>String.IsEmpty(ListItem.Property(buttons))</visible>
                <posx>0</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>600</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-focus-10.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.focus)]</colordiffuse>
            </control>
            <control type="image">
                <visible>String.IsEmpty(ListItem.Property(buttons))</visible>
                <posx>0</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>600</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-border-10.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.focus_border)]</colordiffuse>
            </control>
            <!-- Column-focused pills on multi-column rows -->
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + String.IsEqual(Window.Property(picker.column),open) + String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>0</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>472</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-focus-10.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.focus)]</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + String.IsEqual(Window.Property(picker.column),open) + String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>0</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>472</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-border-10.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.focus_border)]</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + !String.IsEqual(Window.Property(picker.column),open) + String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>0</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>472</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-focus-10.png</texture>
                <colordiffuse>20FFFFFF</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + String.IsEqual(Window.Property(picker.column),open) + String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>0</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>536</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-focus-10.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.focus)]</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + String.IsEqual(Window.Property(picker.column),open) + String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>0</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>536</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-border-10.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.focus_border)]</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + !String.IsEqual(Window.Property(picker.column),open) + String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>0</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>536</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-focus-10.png</texture>
                <colordiffuse>20FFFFFF</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + String.IsEqual(Window.Property(picker.column),pin) + String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>480</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>56</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-focus-10.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.focus)]</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + String.IsEqual(Window.Property(picker.column),pin) + String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>480</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>56</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-border-10.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.focus_border)]</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + String.IsEqual(Window.Property(picker.column),pin) + String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>544</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>56</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-focus-10.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.focus)]</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + String.IsEqual(Window.Property(picker.column),pin) + String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>544</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>56</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-border-10.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.focus_border)]</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + String.IsEqual(Window.Property(picker.column),move) + String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>544</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>56</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-focus-10.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.focus)]</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + String.IsEqual(Window.Property(picker.column),move) + String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>544</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>56</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-border-10.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.focus_border)]</colordiffuse>
            </control>
            <!-- Picked up to move: full-row lifted highlight -->
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + !String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>0</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>600</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-focus-10.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.focus)]</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + !String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>0</posx>
                <posy>{{ vscale(3) }}</posy>
                <width>600</width>
                <height>{{ card_height|vscale }}</height>
                <texture border="12">script.plex/menu/row-border-10.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.accent_focus)]</colordiffuse>
            </control>
            <!-- one line, or the title over its server in font8 -->
            <control type="label">
                <visible>String.IsEmpty(ListItem.Property(subtitle))</visible>
                <posx>20</posx>
                <posy>0</posy>
                <width>432</width>
                <height>{{ row_height|vscale }}</height>
                <font>font20_title</font>
                <align>left</align>
                <aligny>center</aligny>
                <textcolor>FFFFFFFF</textcolor>
                <scroll>true</scroll>
                <scrollspeed>20</scrollspeed>
                <label>$INFO[ListItem.Label]</label>
            </control>
            <control type="label">
                <visible>!String.IsEmpty(ListItem.Property(subtitle))</visible>
                <posx>20</posx>
                <posy>{{ vscale(12) }}</posy>
                <width>432</width>
                <height>{{ vscale(36) }}</height>
                <font>font20_title</font>
                <align>left</align>
                <aligny>center</aligny>
                <textcolor>FFFFFFFF</textcolor>
                <scroll>true</scroll>
                <scrollspeed>20</scrollspeed>
                <label>$INFO[ListItem.Label]</label>
            </control>
            <control type="label">
                <visible>!String.IsEmpty(ListItem.Property(subtitle))</visible>
                <posx>20</posx>
                <posy>{{ vscale(48) }}</posy>
                <width>432</width>
                <height>{{ vscale(22) }}</height>
                <font>font8</font>
                <align>left</align>
                <aligny>center</aligny>
                <textcolor>FFFFFFFF</textcolor>
                <label>$INFO[ListItem.Property(subtitle)]</label>
            </control>
            <!-- Toggle slider (focused) -->
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>490</posx>
                <posy>{{ toggle_y|vscale }}</posy>
                <width>36</width>
                <height>{{ vscale(20) }}</height>
                <texture>script.plex/menu/toggle-track.png</texture>
                <colordiffuse>38FFFFFF</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>490</posx>
                <posy>{{ toggle_y|vscale }}</posy>
                <width>36</width>
                <height>{{ vscale(20) }}</height>
                <texture>script.plex/menu/toggle-track-border.png</texture>
                <colordiffuse>75FFFFFF</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>493</posx>
                <posy>{{ knob_y|vscale }}</posy>
                <width>14</width>
                <height>{{ vscale(14) }}</height>
                <texture>script.plex/menu/toggle-knob.png</texture>
                <colordiffuse>FFFFFFFF</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>490</posx>
                <posy>{{ toggle_y|vscale }}</posy>
                <width>36</width>
                <height>{{ vscale(20) }}</height>
                <texture>script.plex/menu/toggle-track.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.accent_focus)]</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>509</posx>
                <posy>{{ knob_y|vscale }}</posy>
                <width>14</width>
                <height>{{ vscale(14) }}</height>
                <texture>script.plex/menu/toggle-knob.png</texture>
                <colordiffuse>FFFFFFFF</colordiffuse>
            </control>
            <!-- Single-button toggle slider (focused) -->
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>554</posx>
                <posy>{{ toggle_y|vscale }}</posy>
                <width>36</width>
                <height>{{ vscale(20) }}</height>
                <texture>script.plex/menu/toggle-track.png</texture>
                <colordiffuse>38FFFFFF</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>554</posx>
                <posy>{{ toggle_y|vscale }}</posy>
                <width>36</width>
                <height>{{ vscale(20) }}</height>
                <texture>script.plex/menu/toggle-track-border.png</texture>
                <colordiffuse>75FFFFFF</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>557</posx>
                <posy>{{ knob_y|vscale }}</posy>
                <width>14</width>
                <height>{{ vscale(14) }}</height>
                <texture>script.plex/menu/toggle-knob.png</texture>
                <colordiffuse>FFFFFFFF</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>554</posx>
                <posy>{{ toggle_y|vscale }}</posy>
                <width>36</width>
                <height>{{ vscale(20) }}</height>
                <texture>script.plex/menu/toggle-track.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.accent_focus)]</colordiffuse>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + !String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(checked))</visible>
                <posx>573</posx>
                <posy>{{ knob_y|vscale }}</posy>
                <width>14</width>
                <height>{{ vscale(14) }}</height>
                <texture>script.plex/menu/toggle-knob.png</texture>
                <colordiffuse>FFFFFFFF</colordiffuse>
            </control>
            <!-- Pin icon (focused, Libraries Picker) -->
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(indicator.dim))</visible>
                <posx>495</posx>
                <posy>{{ icon_y|vscale }}</posy>
                <width>26</width>
                <height>{{ vscale(26) }}</height>
                <texture colordiffuse="FFFFFFFF">$INFO[ListItem.Thumb]</texture>
                <aspectratio>keep</aspectratio>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(indicator.dim)) + String.IsEqual(Window.Property(picker.column),pin) + String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>495</posx>
                <posy>{{ icon_y|vscale }}</posy>
                <width>26</width>
                <height>{{ vscale(26) }}</height>
                <texture colordiffuse="99FFFFFF">$INFO[ListItem.Thumb]</texture>
                <aspectratio>keep</aspectratio>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(indicator.dim)) + ![String.IsEqual(Window.Property(picker.column),pin) + String.IsEmpty(ListItem.Property(moving))]</visible>
                <posx>495</posx>
                <posy>{{ icon_y|vscale }}</posy>
                <width>26</width>
                <height>{{ vscale(26) }}</height>
                <texture colordiffuse="66FFFFFF">$INFO[ListItem.Thumb]</texture>
                <aspectratio>keep</aspectratio>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(indicator.dim))</visible>
                <posx>559</posx>
                <posy>{{ icon_y|vscale }}</posy>
                <width>26</width>
                <height>{{ vscale(26) }}</height>
                <texture colordiffuse="FFFFFFFF">$INFO[ListItem.Thumb]</texture>
                <aspectratio>keep</aspectratio>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(indicator.dim)) + String.IsEqual(Window.Property(picker.column),pin) + String.IsEmpty(ListItem.Property(moving))</visible>
                <posx>559</posx>
                <posy>{{ icon_y|vscale }}</posy>
                <width>26</width>
                <height>{{ vscale(26) }}</height>
                <texture colordiffuse="99FFFFFF">$INFO[ListItem.Thumb]</texture>
                <aspectratio>keep</aspectratio>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(single)) + String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(indicator.dim)) + ![String.IsEqual(Window.Property(picker.column),pin) + String.IsEmpty(ListItem.Property(moving))]</visible>
                <posx>559</posx>
                <posy>{{ icon_y|vscale }}</posy>
                <width>26</width>
                <height>{{ vscale(26) }}</height>
                <texture colordiffuse="66FFFFFF">$INFO[ListItem.Thumb]</texture>
                <aspectratio>keep</aspectratio>
            </control>
            <!-- Move arrows (focused) -->
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + String.IsEmpty(ListItem.Property(nomove)) + [String.IsEqual(Window.Property(picker.column),move) | !String.IsEmpty(ListItem.Property(moving))]</visible>
                <posx>559</posx>
                <posy>{{ icon_y|vscale }}</posy>
                <width>26</width>
                <height>{{ vscale(26) }}</height>
                <texture colordiffuse="FFFFFFFF">script.plex/indicators/move.png</texture>
                <aspectratio>keep</aspectratio>
            </control>
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(buttons)) + String.IsEmpty(ListItem.Property(single)) + String.IsEmpty(ListItem.Property(nomove)) + ![String.IsEqual(Window.Property(picker.column),move) | !String.IsEmpty(ListItem.Property(moving))]</visible>
                <posx>559</posx>
                <posy>{{ icon_y|vscale }}</posy>
                <width>26</width>
                <height>{{ vscale(26) }}</height>
                <texture colordiffuse="66FFFFFF">script.plex/indicators/move.png</texture>
                <aspectratio>keep</aspectratio>
            </control>
        </focusedlayout>
    </control>
    <control type="scrollbar" id="{{ bar_id }}">
        <hitrect x="600" y="0" w="50" h="{{ list_height|vscale }}" />
        <left>604</left>
        <top>0</top>
        <width>8</width>
        <height>{{ list_height|vscale }}</height>
        <visible>{% if tall %}!{% endif %}String.IsEmpty(Window.Property(tall))</visible>
        <texturesliderbackground colordiffuse="30000000" border="4">script.plex/white-square-rounded.png</texturesliderbackground>
        <texturesliderbar colordiffuse="66FFFFFF" border="4">script.plex/white-square-rounded.png</texturesliderbar>
        <texturesliderbarfocus colordiffuse="DDFFFFFF" border="4">script.plex/white-square-rounded.png</texturesliderbarfocus>
        <textureslidernib>-</textureslidernib>
        <textureslidernibfocus>-</textureslidernibfocus>
        <pulseonselect>false</pulseonselect>
        <orientation>vertical</orientation>
        <showonepage>false</showonepage>
        <onleft>{{ list_id }}</onleft>
    </control>
    {% endfor %}
</control>
{% endblock controls %}
