{# The slim menu scrollbar beside a list: a rounded 8 px bar, its click area (hitrect) the strip right of the list.
   Parameters: bar_id, visible (Kodi condition, "" for always), x (the list's right edge), area (the strip's width),
   inset (the bar's offset into the strip), height (already scaled), list_id (Left goes back to it). #}
<control type="scrollbar" id="{{ bar_id }}">
    {% if visible %}<visible>{{ visible }}</visible>{% endif %}
    <hitrect x="{{ x }}" y="0" w="{{ area }}" h="{{ height }}" />
    <left>{{ x + inset }}</left>
    <top>0</top>
    <width>8</width>
    <height>{{ height }}</height>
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
