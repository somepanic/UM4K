# coding=utf-8

REF_W = 1920.0
REF_H = 1080.0
REF_AR = REF_W / REF_H

V_AR_RATIO = None
H_AR_RATIO = None


def needs_v_scaling(w, h):
    if not w or not h:
        return False
    return round(w / float(h), 2) < round(REF_AR, 2)


def needs_h_scaling(w, h):
    if not w or not h:
        return False
    return round(w / float(h), 2) > round(REF_AR, 2)


def needs_scaling(w, h):
    return needs_v_scaling(w, h) or needs_h_scaling(w, h)


def v_ar_ratio(w, h):
    """Vertical scale factor (< 1 for aspect ratios narrower than 16:9, 1.0 otherwise)."""
    global V_AR_RATIO
    if not needs_v_scaling(w, h):
        V_AR_RATIO = 1.0
        return 1.0
    hratio = REF_H / REF_W
    hratio2 = h / float(w)
    V_AR_RATIO = hratio / hratio2
    return V_AR_RATIO


def h_ar_ratio(w, h):
    """Horizontal scale factor (< 1 for aspect ratios wider than 16:9, 1.0 otherwise)."""
    global H_AR_RATIO
    if not needs_h_scaling(w, h):
        H_AR_RATIO = 1.0
        return 1.0
    ar = w / float(h)
    H_AR_RATIO = REF_AR / ar
    return H_AR_RATIO


def h_x_offset(w, h):
    """Left virtual-canvas offset that centers the 16:9 viewport on wider-than-16:9 displays."""
    ratio = h_ar_ratio(w, h)
    if ratio >= 1.0:
        return 0.0
    return round(REF_W * (1.0 - ratio) / 2.0, 2)
