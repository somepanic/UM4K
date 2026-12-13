<!-- Slim translucent Modern (2027) floating menu frame (mockups-1002):
     Zero full-screen dim; GPU-tinted static white 9-slice panel, border, focused row pill,
     visibility-gated On/Off toggle slider, radio circle, submenu chevron, and hairline divider.
     Shared by SelectDialog, WideSelectDialog, SidebarMenuDialog, UserMenuDialog,
     SettingsPickerDialog, and VideoSettingsDialog (inline_values=True). -->
<control type="group" id="200">
    {% if osd_settings %}
    <visible>!Window.IsVisible(sliderdialog) + !Window.IsVisible(osdvideosettings) + !Window.IsVisible(osdaudiosettings) + !Window.IsVisible(osdsubtitlesettings) + !Window.IsVisible(subtitlesearch) + !Window.IsActive(selectdialog) + !Window.IsVisible(osdcmssettings)</visible>
    {% else %}
    <!-- out of the way of what its choices open: Kodi's subtitle search and the delay slider -->
    <visible>!Window.IsVisible(subtitlesearch) + !Window.IsVisible(sliderdialog)</visible>
    <!-- A sidebar section's menu (SelectDialog's beside_sidebar): panel left edge at 325, list at 337,
         positioned on frame 0 so slower devices never flash at the right edge first. -->
    <animation effect="slide" end="{{ 337 - frame_x }},0" time="0" condition="!String.IsEmpty(Window.Property(beside_sidebar))">Conditional</animation>
    {% endif %}
    <posx>{{ frame_x }}</posx>
    <posy>{{ frame_y|vscale }}</posy>
    <control type="image" id="202">
        <posx>-52</posx>
        <posy>{{ shadow_y|vscale }}</posy>
        <width>{{ shadow_width }}</width>
        <height>{{ shadow_height|vscale }}</height>
        <texture border="42">script.plex/drop-shadow.png</texture>
    </control>
    <control type="image" id="201">
        <posx>-12</posx>
        <posy>{{ backdrop_y|vscale }}</posy>
        <width>{{ backdrop_width }}</width>
        <height>{{ backdrop_height|vscale }}</height>
        <texture border="16">script.plex/menu/panel-fill-15.png</texture>
        <colordiffuse>$INFO[Window.Property(menu.surface)]</colordiffuse>
    </control>
    <control type="image" id="203">
        <posx>-12</posx>
        <posy>{{ backdrop_y|vscale }}</posy>
        <width>{{ backdrop_width }}</width>
        <height>{{ backdrop_height|vscale }}</height>
        <texture border="16">script.plex/menu/panel-border-15.png</texture>
        <colordiffuse>$INFO[Window.Property(menu.border)]</colordiffuse>
    </control>
    <control type="label" id="204">
        <visible>!String.IsEmpty(Window.Property(heading))</visible>
        <posx>16</posx>
        <posy>{{ vscale(-42) }}</posy>
        <width>{{ list_width - 32 }}</width>
        <height>{{ vscale(36) }}</height>
        <font>font20_title</font>
        <align>left</align>
        <aligny>center</aligny>
        <textcolor>B8FFFFFF</textcolor>
        <scroll>true</scroll>
        <scrollspeed>15</scrollspeed>
        <label>$INFO[Window.Property(heading)]</label>
    </control>
    <control type="list" id="100">
        <posx>0</posx>
        <posy>0</posy>
        <width>{{ list_width }}</width>
        <height>{{ list_height|vscale }}</height>
        <onup>noop</onup>
        <ondown>noop</ondown>
        <onleft>noop</onleft>
        <onright>{% if settings_tree %}noop{% else %}101{% endif %}</onright>
        <scrolltime>160</scrolltime>
        <orientation>vertical</orientation>
        <pagecontrol>101</pagecontrol>
        <itemlayout height="{{ row_height|vscale }}">
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(divider))</visible>
                <posx>12</posx>
                <posy>0</posy>
                <width>{{ list_width - 24 }}</width>
                <height>1</height>
                <texture>script.plex/white-square.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.divider)]</colordiffuse>
            </control>
            <control type="group">
                <visible>String.IsEmpty(ListItem.Property(group))</visible>
                {% if settings_tree %}
                <animation effect="fade" end="45" time="0" condition="!String.IsEmpty(ListItem.Property(disabled))">Conditional</animation>
                {% endif %}
                {% if inline_values %}
                <!-- Key/value setting row (VideoSettingsDialog): title left, current value right -->
                <control type="label">
                    <visible>!String.IsEmpty(ListItem.Label2) + String.IsEmpty(ListItem.Property(toggle))</visible>
                    <posx>16</posx>
                    <posy>0</posy>
                    <width>{{ key_width }}</width>
                    <height>{{ row_height|vscale }}</height>
                    <font>font20_title</font>
                    <align>left</align>
                    <aligny>center</aligny>
                    <textcolor>E6FFFFFF</textcolor>
                    <label>$INFO[ListItem.Label]</label>
                </control>
                <control type="label">
                    <visible>!String.IsEmpty(ListItem.Label2) + String.IsEmpty(ListItem.Property(toggle))</visible>
                    <posx>{{ key_width + 24 }}</posx>
                    <posy>0</posy>
                    <width>{{ list_width - key_width - 40 }}</width>
                    <height>{{ row_height|vscale }}</height>
                    <font>font8</font>
                    <align>right</align>
                    <aligny>center</aligny>
                    <textcolor>A6FFFFFF</textcolor>
                    <label>$INFO[ListItem.Label2]</label>
                </control>
                <control type="label">
                    <visible>String.IsEmpty(ListItem.Label2) | !String.IsEmpty(ListItem.Property(toggle))</visible>
                    <posx>16</posx>
                    <posy>0</posy>
                    <width>{{ text_width }}</width>
                    <height>{{ row_height|vscale }}</height>
                    <font>font20_title</font>
                    <align>left</align>
                    <aligny>center</aligny>
                    <textcolor>E6FFFFFF</textcolor>
                    <label>$INFO[ListItem.Label]</label>
                </control>
                {% else %}
                <control type="label">
                    <visible>String.IsEmpty(ListItem.Label2) + String.IsEmpty(ListItem.Property(menu))</visible>
                    <posx>16</posx>
                    <posy>0</posy>
                    <width>{{ text_width }}</width>
                    <height>{{ row_height|vscale }}</height>
                    <font>font8</font>
                    <align>left</align>
                    <aligny>center</aligny>
                    <textcolor>E6FFFFFF</textcolor>
                    <label>$INFO[ListItem.Label]</label>
                </control>
                <control type="label">
                    <visible>String.IsEmpty(ListItem.Label2) + !String.IsEmpty(ListItem.Property(menu))</visible>
                    <posx>16</posx>
                    <posy>0</posy>
                    <width>{{ text_width }}</width>
                    <height>{{ row_height|vscale }}</height>
                    <font>font20_title</font>
                    <align>left</align>
                    <aligny>center</aligny>
                    <textcolor>E6FFFFFF</textcolor>
                    <label>$INFO[ListItem.Label]</label>
                </control>
                <control type="label">
                    <visible>!String.IsEmpty(ListItem.Label2) + String.IsEmpty(ListItem.Property(menu))</visible>
                    <posx>16</posx>
                    <posy>{{ line1_y|vscale }}</posy>
                    <width>{{ text_width }}</width>
                    <height>{{ vscale(20) }}</height>
                    <font>font8</font>
                    <align>left</align>
                    <aligny>center</aligny>
                    <textcolor>E6FFFFFF</textcolor>
                    <label>$INFO[ListItem.Label]</label>
                </control>
                <control type="label">
                    <visible>!String.IsEmpty(ListItem.Label2) + !String.IsEmpty(ListItem.Property(menu))</visible>
                    <posx>16</posx>
                    <posy>{{ line1_y|vscale }}</posy>
                    <width>{{ text_width }}</width>
                    <height>{{ vscale(20) }}</height>
                    <font>font20_title</font>
                    <align>left</align>
                    <aligny>center</aligny>
                    <textcolor>E6FFFFFF</textcolor>
                    <label>$INFO[ListItem.Label]</label>
                </control>
                <control type="label">
                    <visible>!String.IsEmpty(ListItem.Label2)</visible>
                    <posx>16</posx>
                    <posy>{{ line2_y|vscale }}</posy>
                    <width>{{ text_width }}</width>
                    <height>{{ vscale(18) }}</height>
                    <font>font8</font>
                    <align>left</align>
                    <aligny>center</aligny>
                    <textcolor>99FFFFFF</textcolor>
                    <label>$INFO[ListItem.Label2]</label>
                </control>
                {% endif %}
                <!-- On/Off toggle slider (visibility-gated, GPU-only) -->
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                    <posx>{{ list_width - 52 }}</posx>
                    <posy>{{ vscale(16) }}</posy>
                    <width>36</width>
                    <height>{{ vscale(20) }}</height>
                    <texture>script.plex/menu/toggle-track.png</texture>
                    <colordiffuse>26FFFFFF</colordiffuse>
                </control>
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                    <posx>{{ list_width - 52 }}</posx>
                    <posy>{{ vscale(16) }}</posy>
                    <width>36</width>
                    <height>{{ vscale(20) }}</height>
                    <texture>script.plex/menu/toggle-track-border.png</texture>
                    <colordiffuse>55FFFFFF</colordiffuse>
                </control>
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                    <posx>{{ list_width - 49 }}</posx>
                    <posy>{{ vscale(19) }}</posy>
                    <width>14</width>
                    <height>{{ vscale(14) }}</height>
                    <texture>script.plex/menu/toggle-knob.png</texture>
                    <colordiffuse>CCFFFFFF</colordiffuse>
                </control>
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(checked))</visible>
                    <posx>{{ list_width - 52 }}</posx>
                    <posy>{{ vscale(16) }}</posy>
                    <width>36</width>
                    <height>{{ vscale(20) }}</height>
                    <texture>script.plex/menu/toggle-track.png</texture>
                    <colordiffuse>$INFO[Window.Property(menu.accent)]</colordiffuse>
                </control>
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(checked))</visible>
                    <posx>{{ list_width - 33 }}</posx>
                    <posy>{{ vscale(19) }}</posy>
                    <width>14</width>
                    <height>{{ vscale(14) }}</height>
                    <texture>script.plex/menu/toggle-knob.png</texture>
                    <colordiffuse>FFFFFFFF</colordiffuse>
                </control>
                <!-- Radio circle -->
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(radio)) + String.IsEmpty(ListItem.Property(selected)) + String.IsEmpty(ListItem.Property(current))</visible>
                    <posx>{{ list_width - 34 }}</posx>
                    <posy>{{ vscale(17) }}</posy>
                    <width>18</width>
                    <height>{{ vscale(18) }}</height>
                    <texture>script.plex/menu/radio-ring.png</texture>
                    <colordiffuse>$INFO[Window.Property(menu.chevron)]</colordiffuse>
                    <aspectratio>keep</aspectratio>
                </control>
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(radio)) + [!String.IsEmpty(ListItem.Property(selected)) | !String.IsEmpty(ListItem.Property(current))]</visible>
                    <posx>{{ list_width - 34 }}</posx>
                    <posy>{{ vscale(17) }}</posy>
                    <width>18</width>
                    <height>{{ vscale(18) }}</height>
                    <texture>script.plex/menu/radio-ring.png</texture>
                    <colordiffuse>$INFO[Window.Property(menu.accent)]</colordiffuse>
                    <aspectratio>keep</aspectratio>
                </control>
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(radio)) + [!String.IsEmpty(ListItem.Property(selected)) | !String.IsEmpty(ListItem.Property(current))]</visible>
                    <posx>{{ list_width - 34 }}</posx>
                    <posy>{{ vscale(17) }}</posy>
                    <width>18</width>
                    <height>{{ vscale(18) }}</height>
                    <texture>script.plex/menu/radio-dot.png</texture>
                    <colordiffuse>$INFO[Window.Property(menu.accent)]</colordiffuse>
                    <aspectratio>keep</aspectratio>
                </control>
                <!-- Legacy tick (e.g. Watch Together readiness) when row is neither toggle nor radio -->
                <control type="image">
                    <visible>String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(radio)) + [!String.IsEmpty(ListItem.Property(current)) | !String.IsEmpty(ListItem.Property(selected))]</visible>
                    <posx>{{ list_width - 36 }}</posx>
                    <posy>{{ vscale(15) }}</posy>
                    <width>22</width>
                    <height>{{ vscale(22) }}</height>
                    <texture>script.plex/indicators/tick.png</texture>
                    <colordiffuse>$INFO[Window.Property(menu.accent)]</colordiffuse>
                    <aspectratio>keep</aspectratio>
                </control>
                <!-- Submenu chevron -->
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(more)) + String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(radio)) + String.IsEmpty(ListItem.Property(current)) + String.IsEmpty(ListItem.Property(selected))</visible>
                    <posx>{{ list_width - 34 }}</posx>
                    <posy>{{ vscale(17) }}</posy>
                    <width>18</width>
                    <height>{{ vscale(18) }}</height>
                    <texture>script.plex/indicators/angle-small-right.png</texture>
                    <colordiffuse>$INFO[Window.Property(menu.chevron)]</colordiffuse>
                    <aspectratio>keep</aspectratio>
                </control>
            </control>
            <!-- Section heading row (dialog.optionGroup()) -->
            <control type="label">
                <visible>!String.IsEmpty(ListItem.Property(group))</visible>
                <posx>16</posx>
                <posy>{{ vscale(18) }}</posy>
                <width>{{ list_width - 32 }}</width>
                <height>{{ vscale(30) }}</height>
                <font>font20_title</font>
                <align>left</align>
                <aligny>center</aligny>
                <textcolor>A8FFFFFF</textcolor>
                <label>$INFO[ListItem.Label]</label>
            </control>
        </itemlayout>
        <focusedlayout height="{{ row_height|vscale }}">
            <control type="image">
                <visible>!String.IsEmpty(ListItem.Property(divider))</visible>
                <posx>12</posx>
                <posy>0</posy>
                <width>{{ list_width - 24 }}</width>
                <height>1</height>
                <texture>script.plex/white-square.png</texture>
                <colordiffuse>$INFO[Window.Property(menu.divider)]</colordiffuse>
            </control>
            <control type="group">
                <visible>String.IsEmpty(ListItem.Property(group))</visible>
                {% if settings_tree %}
                <animation effect="fade" end="45" time="0" condition="!String.IsEmpty(ListItem.Property(disabled))">Conditional</animation>
                {% endif %}
                <!-- Single focused row pill + hairline border -->
                <control type="image">
                    <visible>Control.HasFocus(100)</visible>
                    <posx>0</posx>
                    <posy>{{ vscale(3) }}</posy>
                    <width>{{ list_width }}</width>
                    <height>{{ card_height|vscale }}</height>
                    <texture border="12">script.plex/menu/row-focus-10.png</texture>
                    <colordiffuse>$INFO[Window.Property(menu.focus)]</colordiffuse>
                </control>
                <control type="image">
                    <visible>Control.HasFocus(100)</visible>
                    <posx>0</posx>
                    <posy>{{ vscale(3) }}</posy>
                    <width>{{ list_width }}</width>
                    <height>{{ card_height|vscale }}</height>
                    <texture border="12">script.plex/menu/row-border-10.png</texture>
                    <colordiffuse>$INFO[Window.Property(menu.focus_border)]</colordiffuse>
                </control>
                {% if inline_values %}
                <control type="label">
                    <visible>!String.IsEmpty(ListItem.Label2) + String.IsEmpty(ListItem.Property(toggle))</visible>
                    <posx>16</posx>
                    <posy>0</posy>
                    <width>{{ key_width }}</width>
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
                    <visible>!String.IsEmpty(ListItem.Label2) + String.IsEmpty(ListItem.Property(toggle))</visible>
                    <posx>{{ key_width + 24 }}</posx>
                    <posy>0</posy>
                    <width>{{ list_width - key_width - 40 }}</width>
                    <height>{{ row_height|vscale }}</height>
                    <font>font8</font>
                    <align>right</align>
                    <aligny>center</aligny>
                    <textcolor>E0FFFFFF</textcolor>
                    <scroll>true</scroll>
                    <scrollspeed>20</scrollspeed>
                    <label>$INFO[ListItem.Label2]</label>
                </control>
                <control type="label">
                    <visible>String.IsEmpty(ListItem.Label2) | !String.IsEmpty(ListItem.Property(toggle))</visible>
                    <posx>16</posx>
                    <posy>0</posy>
                    <width>{{ text_width }}</width>
                    <height>{{ row_height|vscale }}</height>
                    <font>font20_title</font>
                    <align>left</align>
                    <aligny>center</aligny>
                    <textcolor>FFFFFFFF</textcolor>
                    <scroll>true</scroll>
                    <scrollspeed>20</scrollspeed>
                    <label>$INFO[ListItem.Label]</label>
                </control>
                {% else %}
                <control type="label">
                    <visible>String.IsEmpty(ListItem.Label2) + String.IsEmpty(ListItem.Property(menu))</visible>
                    <posx>16</posx>
                    <posy>0</posy>
                    <width>{{ text_width }}</width>
                    <height>{{ row_height|vscale }}</height>
                    <font>font8</font>
                    <align>left</align>
                    <aligny>center</aligny>
                    <textcolor>FFFFFFFF</textcolor>
                    <scroll>true</scroll>
                    <scrollspeed>20</scrollspeed>
                    <label>$INFO[ListItem.Label]</label>
                </control>
                <control type="label">
                    <visible>String.IsEmpty(ListItem.Label2) + !String.IsEmpty(ListItem.Property(menu))</visible>
                    <posx>16</posx>
                    <posy>0</posy>
                    <width>{{ text_width }}</width>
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
                    <visible>!String.IsEmpty(ListItem.Label2) + String.IsEmpty(ListItem.Property(menu))</visible>
                    <posx>16</posx>
                    <posy>{{ line1_y|vscale }}</posy>
                    <width>{{ text_width }}</width>
                    <height>{{ vscale(20) }}</height>
                    <font>font8</font>
                    <align>left</align>
                    <aligny>center</aligny>
                    <textcolor>FFFFFFFF</textcolor>
                    <scroll>true</scroll>
                    <scrollspeed>20</scrollspeed>
                    <label>$INFO[ListItem.Label]</label>
                </control>
                <control type="label">
                    <visible>!String.IsEmpty(ListItem.Label2) + !String.IsEmpty(ListItem.Property(menu))</visible>
                    <posx>16</posx>
                    <posy>{{ line1_y|vscale }}</posy>
                    <width>{{ text_width }}</width>
                    <height>{{ vscale(20) }}</height>
                    <font>font20_title</font>
                    <align>left</align>
                    <aligny>center</aligny>
                    <textcolor>FFFFFFFF</textcolor>
                    <scroll>true</scroll>
                    <scrollspeed>20</scrollspeed>
                    <label>$INFO[ListItem.Label]</label>
                </control>
                <control type="label">
                    <visible>!String.IsEmpty(ListItem.Label2)</visible>
                    <posx>16</posx>
                    <posy>{{ line2_y|vscale }}</posy>
                    <width>{{ text_width }}</width>
                    <height>{{ vscale(18) }}</height>
                    <font>font8</font>
                    <align>left</align>
                    <aligny>center</aligny>
                    <textcolor>CCFFFFFF</textcolor>
                    <scroll>true</scroll>
                    <scrollspeed>20</scrollspeed>
                    <label>$INFO[ListItem.Label2]</label>
                </control>
                {% endif %}
                <!-- On/Off toggle slider (focused) -->
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                    <posx>{{ list_width - 52 }}</posx>
                    <posy>{{ vscale(16) }}</posy>
                    <width>36</width>
                    <height>{{ vscale(20) }}</height>
                    <texture>script.plex/menu/toggle-track.png</texture>
                    <colordiffuse>38FFFFFF</colordiffuse>
                </control>
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                    <posx>{{ list_width - 52 }}</posx>
                    <posy>{{ vscale(16) }}</posy>
                    <width>36</width>
                    <height>{{ vscale(20) }}</height>
                    <texture>script.plex/menu/toggle-track-border.png</texture>
                    <colordiffuse>75FFFFFF</colordiffuse>
                </control>
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(checked))</visible>
                    <posx>{{ list_width - 49 }}</posx>
                    <posy>{{ vscale(19) }}</posy>
                    <width>14</width>
                    <height>{{ vscale(14) }}</height>
                    <texture>script.plex/menu/toggle-knob.png</texture>
                    <colordiffuse>FFFFFFFF</colordiffuse>
                </control>
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(checked))</visible>
                    <posx>{{ list_width - 52 }}</posx>
                    <posy>{{ vscale(16) }}</posy>
                    <width>36</width>
                    <height>{{ vscale(20) }}</height>
                    <texture>script.plex/menu/toggle-track.png</texture>
                    <colordiffuse>$INFO[Window.Property(menu.accent_focus)]</colordiffuse>
                </control>
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(toggle)) + !String.IsEmpty(ListItem.Property(checked))</visible>
                    <posx>{{ list_width - 33 }}</posx>
                    <posy>{{ vscale(19) }}</posy>
                    <width>14</width>
                    <height>{{ vscale(14) }}</height>
                    <texture>script.plex/menu/toggle-knob.png</texture>
                    <colordiffuse>FFFFFFFF</colordiffuse>
                </control>
                <!-- Radio circle (focused) -->
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(radio)) + String.IsEmpty(ListItem.Property(selected)) + String.IsEmpty(ListItem.Property(current))</visible>
                    <posx>{{ list_width - 34 }}</posx>
                    <posy>{{ vscale(17) }}</posy>
                    <width>18</width>
                    <height>{{ vscale(18) }}</height>
                    <texture>script.plex/menu/radio-ring.png</texture>
                    <colordiffuse>BBFFFFFF</colordiffuse>
                    <aspectratio>keep</aspectratio>
                </control>
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(radio)) + [!String.IsEmpty(ListItem.Property(selected)) | !String.IsEmpty(ListItem.Property(current))]</visible>
                    <posx>{{ list_width - 34 }}</posx>
                    <posy>{{ vscale(17) }}</posy>
                    <width>18</width>
                    <height>{{ vscale(18) }}</height>
                    <texture>script.plex/menu/radio-ring.png</texture>
                    <colordiffuse>$INFO[Window.Property(menu.accent_focus)]</colordiffuse>
                    <aspectratio>keep</aspectratio>
                </control>
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(radio)) + [!String.IsEmpty(ListItem.Property(selected)) | !String.IsEmpty(ListItem.Property(current))]</visible>
                    <posx>{{ list_width - 34 }}</posx>
                    <posy>{{ vscale(17) }}</posy>
                    <width>18</width>
                    <height>{{ vscale(18) }}</height>
                    <texture>script.plex/menu/radio-dot.png</texture>
                    <colordiffuse>$INFO[Window.Property(menu.accent_focus)]</colordiffuse>
                    <aspectratio>keep</aspectratio>
                </control>
                <!-- Legacy tick (focused) -->
                <control type="image">
                    <visible>String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(radio)) + [!String.IsEmpty(ListItem.Property(current)) | !String.IsEmpty(ListItem.Property(selected))]</visible>
                    <posx>{{ list_width - 36 }}</posx>
                    <posy>{{ vscale(15) }}</posy>
                    <width>22</width>
                    <height>{{ vscale(22) }}</height>
                    <texture>script.plex/indicators/tick.png</texture>
                    <colordiffuse>FFFFFFFF</colordiffuse>
                    <aspectratio>keep</aspectratio>
                </control>
                <!-- Submenu chevron (focused) -->
                <control type="image">
                    <visible>!String.IsEmpty(ListItem.Property(more)) + String.IsEmpty(ListItem.Property(toggle)) + String.IsEmpty(ListItem.Property(radio)) + String.IsEmpty(ListItem.Property(current)) + String.IsEmpty(ListItem.Property(selected))</visible>
                    <posx>{{ list_width - 34 }}</posx>
                    <posy>{{ vscale(17) }}</posy>
                    <width>18</width>
                    <height>{{ vscale(18) }}</height>
                    <texture>script.plex/indicators/angle-small-right.png</texture>
                    <colordiffuse>FFFFFFFF</colordiffuse>
                    <aspectratio>keep</aspectratio>
                </control>
            </control>
            <!-- Section heading row (dialog.optionGroup()) -->
            <control type="label">
                <visible>!String.IsEmpty(ListItem.Property(group))</visible>
                <posx>16</posx>
                <posy>{{ vscale(18) }}</posy>
                <width>{{ list_width - 32 }}</width>
                <height>{{ vscale(30) }}</height>
                <font>font20_title</font>
                <align>left</align>
                <aligny>center</aligny>
                <textcolor>A8FFFFFF</textcolor>
                <label>$INFO[ListItem.Label]</label>
            </control>
        </focusedlayout>
    </control>
    <control type="scrollbar" id="101">
        <hitrect x="{{ list_width }}" y="0" w="36" h="{{ list_height|vscale }}" />
        <left>{{ list_width + 2 }}</left>
        <top>0</top>
        <width>8</width>
        <height>{{ list_height|vscale }}</height>
        <texturesliderbackground colordiffuse="30000000" border="4">script.plex/white-square-rounded.png</texturesliderbackground>
        <texturesliderbar colordiffuse="66FFFFFF" border="4">script.plex/white-square-rounded.png</texturesliderbar>
        <texturesliderbarfocus colordiffuse="DDFFFFFF" border="4">script.plex/white-square-rounded.png</texturesliderbarfocus>
        <textureslidernib>-</textureslidernib>
        <textureslidernibfocus>-</textureslidernibfocus>
        <pulseonselect>false</pulseonselect>
        <orientation>vertical</orientation>
        <showonepage>false</showonepage>
        <onleft>100</onleft>
    </control>
</control>
