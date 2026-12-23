# coding=utf-8
"""
Post-render XML aspect-ratio scaling for non-16:9 displays.

Kodi addon WindowXML windows always run in a 1920x1080 virtual coordinate grid (1080i)
stretched to the physical display:
  - Wider than 16:9 (e.g. 21:9, 32:9, 20:9): physical pixels are stretched horizontally by
    AR / (16/9). Scaling UI horizontal geometry by h_ratio = (16/9) / AR and centering it
    over full-bleed backgrounds restores exact 2:3 posters, 1:1 circles/icons, and 16:9
    proportions across every theme without cropping or distortion.
  - Narrower than 16:9 (e.g. 16:10, 3:2, 4:3, 5:4): templates already scale vertical
    geometry via vscale() by v_ratio = AR / (16/9), while Kodi keeps fonts at full 1080p
    height and widens glyphs horizontally by 1 / v_ratio. Uniformly zooming labels and
    textboxes by v_ratio (over an expanded 1 / v_ratio layout box) restores 16:9 line
    wrapping and eliminates vertical text collisions, and 9-slice texture borders scale
    their vertical edges to stay round.
"""
from __future__ import absolute_import

import re
import xml.etree.ElementTree as ET

from lib import aspectratio

TEXTURE_TAGS = (
    "texture",
    "texturefocus",
    "texturenofocus",
    "texturesliderbackground",
    "texturesliderbar",
    "texturesliderbarfocus",
    "textureslidernib",
    "textureslidernibfocus",
    "texturebg",
    "lefttexture",
    "midtexture",
    "righttexture",
    "overlaytexture",
    "alttexturefocus",
    "alttexturenofocus",
)

FULL_BLEED_IDS = frozenset(("2109", "2110"))
_NUM_RE = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*$")
_RIGHT_R_RE = re.compile(r"^\s*(-?\d+(?:\.\d+)?)r\s*$")


def _fmt(value):
    rounded = round(float(value), 2)
    if rounded == 0:
        return "0"
    if abs(rounded - int(round(rounded))) < 1e-6:
        return str(int(round(rounded)))
    return ("{:.2f}".format(rounded)).rstrip("0").rstrip(".")


def _parse_num(text):
    if text is None:
        return None
    m = _NUM_RE.match(text)
    return float(m.group(1)) if m else None


def _scale_border_attr(border_text, sx, sy):
    parts = [p.strip() for p in border_text.split(",")]
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        return border_text
    if len(nums) == 1:
        b = nums[0]
        vals = [b * sx, b * sy, b * sx, b * sy]
    elif len(nums) == 2:
        bx, by = nums
        vals = [bx * sx, by * sy, bx * sx, by * sy]
    elif len(nums) == 4:
        l, t, r, b = nums
        vals = [l * sx, t * sy, r * sx, b * sy]
    else:
        return border_text
    # Keep non-zero borders at least 1 so Kodi 9-slice remains active.
    orig = [nums[0]] * 4 if len(nums) == 1 else (
        [nums[0], nums[1], nums[0], nums[1]] if len(nums) == 2 else nums
    )
    out = []
    for raw, scaled in zip(orig, vals):
        if raw > 0:
            out.append(str(max(1, int(round(scaled)))))
        else:
            out.append("0")
    return ",".join(out)


def _scale_borders(elem, sx, sy):
    for child in elem:
        if child.tag in TEXTURE_TAGS and "border" in child.attrib:
            child.set("border", _scale_border_attr(child.attrib["border"], sx, sy))


def _is_hero_art_cutout(ctrl):
    if ctrl.get("type") != "image":
        return False
    tex = ctrl.find("texture")
    return tex is not None and "hero-art-cutout.png" in tex.get("diffuse", "")


def _is_full_bleed_image(ctrl):
    if ctrl.get("type") != "image":
        return False
    if ctrl.get("id") in FULL_BLEED_IDS:
        return True
    if ctrl.find("right") is not None:
        return False
    x = _parse_num(ctrl.findtext("posx"))
    if x is None:
        x = _parse_num(ctrl.findtext("left"))
    w = _parse_num(ctrl.findtext("width"))
    if (x is None or abs(x) < 1e-6) and w is not None and w >= 1920.0:
        return True
    return False


def _has_horizontal_slide(ctrl):
    for anim in ctrl.findall("animation"):
        if anim.get("effect") == "slide":
            for attr in ("start", "end"):
                val = anim.get(attr)
                if val and "," in val:
                    dx = _parse_num(val.split(",", 1)[0])
                    if dx:
                        return True
        for eff in anim.findall("effect"):
            if eff.get("type") == "slide":
                for attr in ("start", "end"):
                    val = eff.get(attr)
                    if val and "," in val:
                        dx = _parse_num(val.split(",", 1)[0])
                        if dx:
                            return True
    return False


def _is_fullscreen_wrapper(ctrl):
    if ctrl.get("type") != "group":
        return False
    if ctrl.find("right") is not None or _has_horizontal_slide(ctrl):
        return False
    x = _parse_num(ctrl.findtext("posx"))
    if x is None:
        x = _parse_num(ctrl.findtext("left"))
    if x is not None and abs(x) > 1e-6:
        return False
    w = _parse_num(ctrl.findtext("width"))
    if w is not None and w < 1920.0:
        return False
    for child in ctrl.findall("control"):
        if _is_full_bleed_image(child) or _is_hero_art_cutout(child) or _is_fullscreen_wrapper(child):
            return True
    return False


def _scale_pair_x(pair_text, h_ratio, offset=0.0):
    if not pair_text or "," not in pair_text:
        return pair_text
    x_part, y_part = pair_text.split(",", 1)
    x_val = _parse_num(x_part)
    if x_val is None:
        return pair_text
    return "{},{}".format(_fmt(offset + x_val * h_ratio), y_part.strip())


def _scale_animations_h(elem, h_ratio, center_offset):
    for anim in elem.findall("animation"):
        eff_type = anim.get("effect")
        if eff_type == "slide":
            for attr in ("start", "end"):
                if attr in anim.attrib:
                    anim.set(attr, _scale_pair_x(anim.attrib[attr], h_ratio))
        elif eff_type == "zoom" and "center" in anim.attrib and anim.attrib["center"].strip().lower() != "auto":
            anim.set("center", _scale_pair_x(anim.attrib["center"], h_ratio, offset=center_offset))
        for eff in anim.findall("effect"):
            et = eff.get("type")
            if et == "slide":
                for attr in ("start", "end"):
                    if attr in eff.attrib:
                        eff.set(attr, _scale_pair_x(eff.attrib[attr], h_ratio))
            elif et == "zoom" and "center" in eff.attrib and eff.attrib["center"].strip().lower() != "auto":
                eff.set("center", _scale_pair_x(eff.attrib["center"], h_ratio, offset=center_offset))


def _scale_existing_zoom_h(ctrl, h_ratio):
    scaled = False
    for anim in ctrl.findall("animation"):
        if anim.get("effect") == "zoom":
            for attr in ("start", "end"):
                raw = anim.get(attr)
                if raw is None:
                    continue
                if "," in raw:
                    parts = [p.strip() for p in raw.split(",")]
                    if len(parts) == 2:
                        vx, vy = _parse_num(parts[0]), _parse_num(parts[1])
                        if vx is not None and vy is not None:
                            anim.set(attr, "{},{}".format(_fmt(vx * h_ratio), _fmt(vy)))
                            scaled = True
                else:
                    v = _parse_num(raw)
                    if v is not None:
                        anim.set(attr, "{},{}".format(_fmt(v * h_ratio), _fmt(v)))
                        scaled = True
        for eff in anim.findall("effect"):
            if eff.get("type") == "zoom":
                for attr in ("start", "end"):
                    raw = eff.get(attr)
                    if raw is None:
                        continue
                    if "," in raw:
                        parts = [p.strip() for p in raw.split(",")]
                        if len(parts) == 2:
                            vx, vy = _parse_num(parts[0]), _parse_num(parts[1])
                            if vx is not None and vy is not None:
                                eff.set(attr, "{},{}".format(_fmt(vx * h_ratio), _fmt(vy)))
                                scaled = True
                    else:
                        v = _parse_num(raw)
                        if v is not None:
                            eff.set(attr, "{},{}".format(_fmt(v * h_ratio), _fmt(v)))
                            scaled = True
    return scaled


def _transform_control_h(ctrl, h_ratio, x_offset, shifted, parent_w=None, in_horiz_grouplist=False):
    if not shifted and _is_full_bleed_image(ctrl):
        _scale_borders(ctrl, h_ratio, 1.0)
        return

    if not shifted and _is_hero_art_cutout(ctrl):
        w_el = ctrl.find("width")
        w_val = _parse_num(w_el.text) if w_el is not None else None
        if w_val is not None:
            new_w = w_val * h_ratio
            w_el.text = _fmt(new_w)
            px_el = ctrl.find("posx")
            if px_el is None:
                px_el = ctrl.find("left")
            if px_el is None:
                px_el = ET.SubElement(ctrl, "posx")
            px_el.text = _fmt(aspectratio.REF_W - new_w)
        _scale_borders(ctrl, h_ratio, 1.0)
        return

    if not shifted and _is_fullscreen_wrapper(ctrl):
        for child in ctrl.findall("control"):
            _transform_control_h(child, h_ratio, x_offset, shifted=False, parent_w=aspectratio.REF_W)
        return

    offset = 0.0 if shifted else x_offset
    ctype = ctrl.get("type")

    # Position tags
    posx_el = ctrl.find("posx")
    left_el = ctrl.find("left")
    right_el = ctrl.find("right")
    width_el = ctrl.find("width")

    has_pos = False
    cx = None
    if posx_el is not None and posx_el.text:
        mr = _RIGHT_R_RE.match(posx_el.text)
        if mr:
            scaled_r = offset + float(mr.group(1)) * h_ratio
            posx_el.text = "{}r".format(_fmt(scaled_r))
            if parent_w is not None:
                cx = parent_w - scaled_r
            has_pos = True
        else:
            v = _parse_num(posx_el.text)
            if v is not None:
                scaled_x = offset + v * h_ratio
                posx_el.text = _fmt(scaled_x)
                cx = scaled_x
                has_pos = True
    if left_el is not None and left_el.text:
        v = _parse_num(left_el.text)
        if v is not None:
            scaled_x = offset + v * h_ratio
            left_el.text = _fmt(scaled_x)
            if cx is None:
                cx = scaled_x
            has_pos = True
    if right_el is not None and right_el.text:
        v = _parse_num(right_el.text)
        if v is not None:
            scaled_r = offset + v * h_ratio
            right_el.text = _fmt(scaled_r)
            if cx is None and parent_w is not None:
                cx = parent_w - scaled_r
            has_pos = True
    if not has_pos and offset != 0.0:
        px = ET.Element("posx")
        px.text = _fmt(offset)
        ctrl.insert(0, px)
        cx = offset
    elif cx is None:
        cx = 0.0

    _scale_borders(ctrl, h_ratio, 1.0)
    _scale_animations_h(ctrl, h_ratio, center_offset=offset)

    # Fixed-width labels and textboxes on ultrawide: Kodi stretches fonts horizontally by 1/h_ratio,
    # so keep their 16:9 layout width and horizontally zoom by (h_ratio*100, 100) around their anchor edge.
    # This restores natural 1:1 glyph proportions and prevents clipping/truncation (e.g. clock, pills).
    zoomed_text = False
    w_val = _parse_num(width_el.text) if (width_el is not None and width_el.text) else None
    if ctype in ("label", "textbox") and not in_horiz_grouplist:
        if _scale_existing_zoom_h(ctrl, h_ratio):
            zoomed_text = True
        elif w_val is not None and w_val > 0 and cx is not None:
            pct = _fmt(h_ratio * 100.0)
            anim = ET.Element(
                "animation",
                {
                    "effect": "zoom",
                    "start": "{},100".format(pct),
                    "end": "{},100".format(pct),
                    "time": "0",
                    "center": "{},0".format(_fmt(cx)),
                    "reversible": "false",
                    "condition": "true",
                },
            )
            anim.text = "Conditional"
            ctrl.insert(0, anim)
            zoomed_text = True

    scaled_w = None
    if width_el is not None and width_el.text and not zoomed_text:
        if w_val is not None:
            scaled_w = w_val * h_ratio
            width_el.text = _fmt(scaled_w)
    elif w_val is not None:
        scaled_w = w_val * h_ratio

    # Horizontal text offsets & horizontal grouplist itemgaps
    if not zoomed_text:
        tx_el = ctrl.find("textoffsetx")
        if tx_el is not None:
            v = _parse_num(tx_el.text)
            if v is not None:
                tx_el.text = _fmt(v * h_ratio)

    is_horiz = (ctrl.findtext("orientation") or "").strip().lower() == "horizontal"
    if is_horiz:
        ig_el = ctrl.find("itemgap")
        if ig_el is not None:
            v = _parse_num(ig_el.text)
            if v is not None:
                ig_el.text = _fmt(v * h_ratio)

    # Hitrect
    hr_el = ctrl.find("hitrect")
    if hr_el is not None:
        hx = _parse_num(hr_el.get("x"))
        hw = _parse_num(hr_el.get("w"))
        if hx is not None:
            hr_el.set("x", _fmt(offset + hx * h_ratio))
        if hw is not None:
            hr_el.set("w", _fmt(hw * h_ratio))

    child_parent_w = scaled_w if scaled_w is not None else parent_w
    child_in_horiz_gl = (ctype == "grouplist" and is_horiz)

    # Container item layouts
    for layout_tag in ("itemlayout", "focusedlayout"):
        for layout in ctrl.findall(layout_tag):
            lw = _parse_num(layout.get("width"))
            layout_w = None
            if lw is not None:
                layout_w = lw * h_ratio
                layout.set("width", _fmt(layout_w))
            for child in layout.findall("control"):
                _transform_control_h(
                    child, h_ratio, x_offset, shifted=True,
                    parent_w=layout_w if layout_w is not None else child_parent_w,
                )

    # Child controls inside groups / grouplists
    for child in ctrl.findall("control"):
        _transform_control_h(
            child, h_ratio, x_offset, shifted=True,
            parent_w=child_parent_w,
            in_horiz_grouplist=child_in_horiz_gl,
        )


def _scale_existing_zoom(ctrl, v_ratio):
    scaled = False
    for anim in ctrl.findall("animation"):
        if anim.get("effect") == "zoom":
            for attr in ("start", "end"):
                v = _parse_num(anim.get(attr))
                if v is not None:
                    anim.set(attr, _fmt(v * v_ratio))
                    scaled = True
        for eff in anim.findall("effect"):
            if eff.get("type") == "zoom":
                for attr in ("start", "end"):
                    v = _parse_num(eff.get(attr))
                    if v is not None:
                        eff.set(attr, _fmt(v * v_ratio))
                        scaled = True
    return scaled


def _zoom_text_control_v(ctrl, v_ratio, parent_w, parent_h):
    if _scale_existing_zoom(ctrl, v_ratio):
        return

    h_el = ctrl.find("height")
    h_val = _parse_num(h_el.text) if h_el is not None else None
    if h_val is None or h_val <= 0:
        return

    # Skip bottom-anchored text where top y cannot be determined statically.
    if ctrl.find("bottom") is not None:
        return

    py_text = ctrl.findtext("posy")
    top_text = ctrl.findtext("top")
    y_val = None
    if py_text is not None:
        mr = _RIGHT_R_RE.match(py_text)
        if mr:
            if parent_h is None:
                return
            y_val = parent_h - float(mr.group(1))
        else:
            y_val = _parse_num(py_text)
    elif top_text is not None:
        mr = _RIGHT_R_RE.match(top_text)
        if mr:
            if parent_h is None:
                return
            y_val = parent_h - float(mr.group(1))
        else:
            y_val = _parse_num(top_text)
    else:
        y_val = 0.0

    if y_val is None:
        return

    w_el = ctrl.find("width")
    w_text = (w_el.text or "").strip() if w_el is not None else ""
    w_val = _parse_num(w_text)
    is_auto_w = w_text.lower() == "auto"

    px_text = ctrl.findtext("posx")
    left_text = ctrl.findtext("left")
    right_text = ctrl.findtext("right")

    cx = None
    if px_text is not None:
        mr = _RIGHT_R_RE.match(px_text)
        if mr:
            if parent_w is None:
                return
            cx = parent_w - float(mr.group(1))
        else:
            cx = _parse_num(px_text)
    elif left_text is not None:
        cx = _parse_num(left_text)
    elif right_text is not None:
        r_val = _parse_num(right_text)
        if r_val is None or parent_w is None:
            return
        # Right-anchored: pin right edge at parent_w - r_val.
        cx = parent_w - r_val
    else:
        cx = 0.0

    if cx is None:
        return

    # Expand box by 1/v_ratio so zooming by v_ratio around (cx, y_val) lands on the exact target rect.
    h_el.text = _fmt(h_val / v_ratio)
    if w_val is not None and w_val > 0:
        w_el.text = _fmt(w_val / v_ratio)
    elif not is_auto_w and w_el is not None:
        return

    for off_tag in ("textoffsetx", "textoffsety"):
        off_el = ctrl.find(off_tag)
        if off_el is not None:
            ov = _parse_num(off_el.text)
            if ov is not None:
                off_el.text = _fmt(ov / v_ratio)

    pct = _fmt(v_ratio * 100.0)
    anim = ET.Element(
        "animation",
        {
            "effect": "zoom",
            "start": pct,
            "end": pct,
            "time": "0",
            "center": "{},{}".format(_fmt(cx), _fmt(y_val)),
            "reversible": "false",
            "condition": "true",
        },
    )
    anim.text = "Conditional"
    ctrl.insert(0, anim)


def _transform_control_v(ctrl, v_ratio, parent_w, parent_h):
    _scale_borders(ctrl, 1.0, v_ratio)

    ctype = ctrl.get("type")
    if ctype in ("label", "textbox"):
        _zoom_text_control_v(ctrl, v_ratio, parent_w, parent_h)
        return

    own_w = _parse_num(ctrl.findtext("width"))
    own_h = _parse_num(ctrl.findtext("height"))
    child_parent_w = own_w if own_w is not None else parent_w
    child_parent_h = own_h if own_h is not None else parent_h

    for layout_tag in ("itemlayout", "focusedlayout"):
        for layout in ctrl.findall(layout_tag):
            lw = _parse_num(layout.get("width"))
            lh = _parse_num(layout.get("height"))
            for child in layout.findall("control"):
                _transform_control_v(
                    child,
                    v_ratio,
                    lw if lw is not None else child_parent_w,
                    lh if lh is not None else child_parent_h,
                )

    for child in ctrl.findall("control"):
        _transform_control_v(child, v_ratio, child_parent_w, child_parent_h)


def apply_aspect_scaling(xml_text, resolution, needs_scaling=True):
    """Transform rendered 1080i Kodi window XML for non-16:9 display resolutions."""
    if not needs_scaling or not resolution or len(resolution) < 2:
        return xml_text
    w, h = resolution[0], resolution[1]
    if not aspectratio.needs_scaling(w, h):
        return xml_text

    h_ratio = aspectratio.h_ar_ratio(w, h)
    v_ratio = aspectratio.v_ar_ratio(w, h)
    if h_ratio == 1.0 and v_ratio == 1.0:
        return xml_text

    root = ET.fromstring(xml_text)
    controls = root.find("controls")
    if controls is None:
        return xml_text

    if h_ratio < 1.0:
        x_offset = aspectratio.h_x_offset(w, h)
        for child in controls.findall("control"):
            _transform_control_h(child, h_ratio, x_offset, shifted=False, parent_w=aspectratio.REF_W)
    elif v_ratio < 1.0:
        for child in controls.findall("control"):
            _transform_control_v(child, v_ratio, parent_w=aspectratio.REF_W, parent_h=aspectratio.REF_H)

    header = ""
    if xml_text.lstrip().startswith("<?xml"):
        header = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    return header + ET.tostring(root, encoding="unicode")
