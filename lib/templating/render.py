# coding=utf-8
import hashlib
import json
import os
import time
import copy

from .core import engine, build_stack
# noinspection PyUnresolvedReferences
from lib import util as _util
from lib.util import (DEF_THEME, ADDON, PROFILE, getSetting, translatePath, THEME_VERSION, setSetting, DEBUG_LOG, LOG,
                      T, MONITOR, xbmcvfs, addonSettings)
from .context import TEMPLATE_CONTEXTS
from lib import panel_texture
from lib import skin_fonts
from .util import deep_update
from lib.os_utils import fast_glob
from lib.windows.busy import ProgressDialog

DISPLAY_RESOLUTION = _util.DISPLAY_RESOLUTION
NEEDS_SCALING = _util.NEEDS_SCALING

MANIFEST_FILENAME = ".render_manifest.json"


STEP_MAP = {
    "custom_templates": 33063,
    "default": 33064,
    "complete": 33065
}


def _parse_resolution(raw):
    try:
        parts = str(raw or "").split("x")
        if len(parts) == 2:
            return [int(parts[0]), int(parts[1])]
    except (TypeError, ValueError):
        pass
    return None


def _read_manifest(target_dir):
    path = os.path.join(target_dir, MANIFEST_FILENAME)
    if not os.path.exists(path):
        return False, None
    try:
        with open(path, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        return True, data if isinstance(data, dict) else None
    except (OSError, ValueError, TypeError):
        return True, None


def _write_manifest(target_dir, manifest):
    path = os.path.join(target_dir, MANIFEST_FILENAME)
    tmp = path + ".tmp"
    try:
        payload = json.dumps(manifest, sort_keys=True)
        with open(tmp, "w", encoding="utf-8") as fp:
            fp.write(payload)
        os.replace(tmp, path)
    except OSError:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass


def render_templates(theme=None, templates=None, force=False):
    # Re-read the active display/window resolution so window resizes or monitor switches recompile cleanly.
    global DISPLAY_RESOLUTION, NEEDS_SCALING
    _util.refreshDisplayResolution()
    DISPLAY_RESOLUTION = display_resolution = _util.DISPLAY_RESOLUTION
    NEEDS_SCALING = needs_scaling = _util.NEEDS_SCALING
    # apply theme if version changed
    theme = theme or getSetting('theme', DEF_THEME)
    target_dir = os.path.join(translatePath(ADDON.getAddonInfo('path')), "resources", "skins", "Main", "1080i")

    # try to find custom theme_overrides.json in userdata
    custom_context_data_fn = os.path.join(PROFILE, "context_overrides.json")
    context = copy.deepcopy(TEMPLATE_CONTEXTS)
    overrides_hash = ""
    if xbmcvfs.exists(custom_context_data_fn):
        try:
            f = xbmcvfs.File(custom_context_data_fn)
            try:
                data = f.read()
            finally:
                f.close()
            if data:
                js = json.loads(data)
                candidate = copy.deepcopy(TEMPLATE_CONTEXTS)
                deep_update(candidate, js)
                # Validate theme inheritance has no cycles before adopting overrides.
                build_stack({"INHERIT": theme}, candidate["themes"])
                context = candidate
                raw_bytes = data if isinstance(data, bytes) else data.encode("utf-8")
                overrides_hash = hashlib.sha256(raw_bytes).hexdigest()
                LOG("Loaded context overrides definitions from: {}".format(custom_context_data_fn))
        except Exception as exc:
            LOG("Couldn't load {}: {}", custom_context_data_fn, exc)
            context = copy.deepcopy(TEMPLATE_CONTEXTS)
            overrides_hash = ""

    if theme not in context["themes"]:
        LOG("Unknown theme '{}', falling back to {}", theme, DEF_THEME)
        theme = DEF_THEME

    if not engine.initialized:
        engine.init(target_dir, os.path.join(target_dir, "templates"),
                    os.path.join(translatePath(PROFILE), "templates"))

    engine.context = context
    engine.debug_log = DEBUG_LOG
    panelDither = panel_texture.mode()
    engine.font_map, engine.line_heights = skin_fonts.load_active(display_resolution)
    skinRes = skin_fonts.skin_resolution()
    fontMapKey = skin_fonts.render_key(engine.font_map, engine.line_heights, skin_resolution=skinRes)

    watch_state_type = getSetting('watched_indicators', 'modern_2024')
    hub_count = getSetting('hub_count', 8)
    hide_aw_bg = getSetting('hide_aw_bg', False)
    scale_indicators = getSetting('scale_indicators', True)
    panel_crossfade = not getSetting('ui_no_crossfade', False)

    manifest = {
        "theme_version": THEME_VERSION,
        "theme": theme,
        "resolution": list(display_resolution),
        "needs_scaling": bool(needs_scaling),
        "skin_resolution": list(skinRes),
        "hub_count": hub_count,
        "watched_indicators": watch_state_type,
        "hide_aw_bg": bool(hide_aw_bg),
        "scale_indicators": bool(scale_indicators),
        "panel_dither": panelDither,
        "panel_crossfade": bool(panel_crossfade),
        "skin_font_map": fontMapKey,
        "custom_overrides_hash": overrides_hash,
    }

    def apply():
        LOG("Rendering templates")
        start = time.time()

        with ProgressDialog(T(33062, ''), "", raise_hard=True) as pd:
            def update_progress(at, length, message):
                pd.update(int(at * 100 / float(length)),
                          message=T(STEP_MAP.get(message, STEP_MAP["default"]), '').format(message))

            overrides = {
                "core": {
                    "resolution": display_resolution,
                    "needs_scaling": needs_scaling,
                    "skin_resolution": list(skinRes),
                    "hub_count": hub_count,
                    "addon_id": ADDON.getAddonInfo('id'),
                    "panel_dither": panelDither,
                    "panel_crossfade": panel_crossfade,
                },
                "indicators": {
                    "START": {
                        "INHERIT": watch_state_type,
                        "style": watch_state_type,
                        "hide_aw_bg": hide_aw_bg,
                        "use_scaling": scale_indicators,
                    }
                },
            }
            deep_update(context, overrides)

            engine.apply(theme, update_progress, templates=templates)
            end = time.time()
            MONITOR.waitForAbort(0.1)

        LOG("Rendered templates in: {:.2f}s".format(end - start))

    curThemeVer = getSetting('theme_version', 0)
    lastSeenRes = _parse_resolution(getSetting('last_resolution', "1920x1080"))

    manifest_present, existing_manifest = _read_manifest(engine.target_dir)

    # a Kodi update can bring its own dither, or Pillow: the Modern (2027) panel's template then draws it another way
    rebuild = (curThemeVer != THEME_VERSION or force or lastSeenRes != list(display_resolution)
               or getSetting('panel_dither', '') != panelDither or addonSettings.alwaysCompileTemplates
               or getSetting('last_template_theme', theme) != theme
               # another skin or font set: other fonts to stand in for the ones it lacks, other line heights
               or getSetting('skin_font_map', '{}') != fontMapKey
               # another profile sharing the same installation directory wrote different layout inputs
               or (manifest_present and existing_manifest != manifest))
    if not rebuild:
        generated = {os.path.basename(path) for path in
                     fast_glob(os.path.join(engine.target_dir, "script-plex-*.xml"))}
        for name in engine.templates_for(theme):
            fn = "script-plex-{}.xml".format(name)
            full_path = os.path.join(engine.target_dir, fn)
            try:
                if fn not in generated or xbmcvfs.Stat(full_path).st_size() <= 0:
                    rebuild = True
                    break
            except OSError:
                rebuild = True
                break
    if rebuild:
        apply()
        if templates is None:
            _write_manifest(engine.target_dir, manifest)
            setSetting('theme_version', THEME_VERSION)
            setSetting('last_resolution', "x".join(list(map(str, display_resolution))))
            setSetting('panel_dither', panelDither)
            setSetting('last_template_theme', theme)
            setSetting('skin_font_map', fontMapKey)

    # lose template cache for performance reasons
    if not addonSettings.cacheTemplates:
        engine.loader.cache = {}
