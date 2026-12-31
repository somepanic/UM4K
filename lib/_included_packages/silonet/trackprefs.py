"""
A show's remembered audio and subtitle choice, kept by Silo per profile and series (decision D13):
GET/PUT /api/v2/audio-prefs/{series_id} and /api/v2/subtitle-prefs/{series_id}. An episode's detail marks the
remembered tracks selected (apply()), which Plex Uno's media decision engine then plays; choosing a track for an
episode saves it (SiloServer.rememberStream(), from plexnet's PlexPart.setSelectedStream()). A movie has no show, so
its choice isn't kept.
"""

from .client import log
from .detail import languageAttrs
from .errors import SiloError

AUDIO, SUBTITLE = '2', '3'  # Plex stream types

SOURCE_PRIORITY = {'embedded': 0, 'external': 1, 'downloaded': 2}
PGS_CODECS = frozenset(('pgs', 'pgssub', 'hdmv_pgs_subtitle'))
BITMAP_CODECS = PGS_CODECS | frozenset((
    'dvd_subtitle',
    'dvdsub',
    'vobsub',
    'dvb_subtitle',
    'dvbsub',
    'dvb_teletext',
))
TEXT_SUBTITLE_CODECS = frozenset((
    'srt',
    'subrip',
    'vtt',
    'webvtt',
    'ass',
    'ssa',
    'mov_text',
    'tx3g',
    'eia_608',
    'eia608',
    'cea_608',
    'cea608',
))
UNDETERMINED_LANGUAGES = frozenset(('und', 'unknown'))
ORIGINAL_LANGUAGE_ALIASES = frozenset(('x-silo-original', 'original', 'originallanguage'))
LANGUAGE_TAG_ALIASES = {
    'arabic': 'ar',
    'english': 'en',
    'spanish': 'es',
    'french': 'fr',
    'german': 'de',
    'portuguese': 'pt',
    'brazilian portuguese': 'pt-br',
    'portuguese (brazil)': 'pt-br',
    'chinese (traditional)': 'zh-hant',
    'traditional chinese': 'zh-hant',
}


def load(client, seriesId):
    """(audio preference, subtitle preference) for the series, each None when Silo remembers none."""
    found = []
    for kind in ('audio', 'subtitle'):
        try:
            found.append(client.request('GET', f'/api/v2/{kind}-prefs/{seriesId}'))
        except SiloError as e:
            if e.status != 404:
                log(f'{kind} preference of {seriesId} failed: {e.status} {e.type}')
            found.append(None)
    return tuple(found)


def _select(streams, chosen):
    for stream in streams:
        stream.set('selected', '1' if stream is chosen else '0')


def _language(code):
    return languageAttrs(code).get('languageCode') if code else None


def _is_flag(stream, attr):
    return str(stream.get(attr) or '').lower() in ('1', 'true', 'yes')


def pick_subtitle(candidates, pref, lang_of, is_ext, is_forced, is_hi, title_of, codec_of):
    """Select the best matching subtitle from candidates for a remembered preference record."""
    if not pref or not candidates or pref.get('subtitle_mode') == 'off':
        return None
    sig = pref.get('track_signature')
    if not isinstance(sig, dict):
        sig = {}
    language = _language(pref.get('subtitle_language') or sig.get('language'))
    source = sig.get('source')  # 'external' or 'embedded'
    has_forced = 'forced' in sig
    mode_forced = (pref.get('subtitle_mode') == 'forced') or bool(pref.get('show_forced_subtitles'))
    forced_explicit = has_forced or mode_forced
    want_forced = bool(sig.get('forced')) if has_forced else mode_forced
    has_hi = 'hearing_impaired' in sig
    want_hi = bool(sig.get('hearing_impaired')) if has_hi else None
    label = str(sig.get('label') or '')
    codec = str(sig.get('codec') or '').lower()
    index = pref.get('subtitle_track_index')
    at_index = (
        candidates[index]
        if isinstance(index, int) and not isinstance(index, bool) and 0 <= index < len(candidates)
        else None
    )

    def source_matches(stream):
        if source == 'external':
            return bool(is_ext(stream))
        if source == 'embedded':
            return not bool(is_ext(stream))
        return True

    def forced_matches(stream):
        return bool(is_forced(stream)) == want_forced

    def flags_match(stream):
        if not forced_matches(stream):
            return False
        if has_hi and bool(is_hi(stream)) != want_hi:
            return False
        return True

    def lang_matches(stream):
        return bool(language) and lang_of(stream) == language

    def label_matches(stream):
        return bool(label) and (title_of(stream) or '') == label

    def codec_matches(stream):
        return bool(codec) and (codec_of(stream) or '').lower() == codec

    # Exact saved index when it still matches language and saved traits.
    if at_index is not None:
        lang_ok = (not language) or lang_matches(at_index)
        forced_ok = (not forced_explicit) or forced_matches(at_index)
        hi_ok = (not has_hi) or (bool(is_hi(at_index)) == want_hi)
        label_ok = (not label) or label_matches(at_index)
        codec_ok = (not codec) or codec_matches(at_index)
        if lang_ok and source_matches(at_index) and forced_ok and hi_ok and label_ok and codec_ok:
            return at_index

    pool = [s for s in candidates if lang_matches(s)] if language else (list(candidates) if (sig or mode_forced) else [])
    if pool:
        checks = []
        if label and codec:
            checks.append(lambda s: source_matches(s) and flags_match(s) and label_matches(s) and codec_matches(s))
        if label:
            checks.append(lambda s: source_matches(s) and flags_match(s) and label_matches(s))
        if codec:
            checks.append(lambda s: source_matches(s) and flags_match(s) and codec_matches(s))
        checks.append(lambda s: source_matches(s) and flags_match(s))
        if label and codec:
            checks.append(lambda s: flags_match(s) and label_matches(s) and codec_matches(s))
        if label:
            checks.append(lambda s: flags_match(s) and label_matches(s))
        if codec:
            checks.append(lambda s: flags_match(s) and codec_matches(s))
        checks.append(flags_match)
        checks.append(lambda s: source_matches(s) and forced_matches(s))
        checks.append(forced_matches)
        if language or not forced_explicit:
            if not want_forced:
                checks.append(source_matches)
        for pred in checks:
            hit = next((s for s in pool if pred(s)), None)
            if hit is not None:
                return hit
        if language and not want_forced:
            return pool[0]

    if (
        at_index is not None
        and (not language or lang_matches(at_index))
        and source_matches(at_index)
        and (not forced_explicit or forced_matches(at_index))
    ):
        return at_index
    return None


def _pick_subtitle(subtitles, pref):
    return pick_subtitle(
        subtitles,
        pref,
        lang_of=lambda s: s.get('languageCode'),
        is_ext=lambda s: bool(s.get('key')),
        is_forced=lambda s: _is_flag(s, 'forced'),
        is_hi=lambda s: _is_flag(s, 'hearingImpaired'),
        title_of=lambda s: s.get('title') or '',
        codec_of=lambda s: s.get('codec') or '',
    )


def _norm(value):
    return str(value or '').strip().lower()


def _canonical_language(value):
    """Return (canonical_tag, base_code) for a concrete language tag, or (None, None) for unset/und/original."""
    raw = _norm(value).replace('_', '-')
    if not raw or raw in UNDETERMINED_LANGUAGES or raw in ORIGINAL_LANGUAGE_ALIASES:
        return None, None
    raw = LANGUAGE_TAG_ALIASES.get(raw, raw)
    parts = [p for p in raw.split('-') if p]
    if not parts or parts[0] in UNDETERMINED_LANGUAGES:
        return None, None
    base = _language(parts[0]) or parts[0]
    if base in UNDETERMINED_LANGUAGES:
        return None, None
    tag = '-'.join([base] + parts[1:])
    return tag, base


def _language_match_rank(candidate, preferred):
    """Exact BCP-47 tag (0) < bare base language (1) < other regional variant (2); -1 for no match."""
    cand_tag, cand_base = _canonical_language(candidate)
    pref_tag, pref_base = _canonical_language(preferred)
    if not cand_tag or not pref_tag:
        return -1
    if cand_tag == pref_tag:
        return 0
    if cand_base != pref_base:
        return -1
    return 2 if '-' in cand_tag else 1


def _same_language(left, right):
    _, left_base = _canonical_language(left)
    _, right_base = _canonical_language(right)
    return bool(left_base) and left_base == right_base


def _signature_language_matches(track_lang, sig_lang):
    track_tag, _ = _canonical_language(track_lang)
    sig_tag, _ = _canonical_language(sig_lang)
    if track_tag or sig_tag:
        return track_tag == sig_tag
    left = _norm(track_lang)
    right = _norm(sig_lang)
    left = '' if left == 'unknown' else left
    right = '' if right == 'unknown' else right
    return left == right


def is_deliverable_subtitle_codec(codec):
    """True when Silo can deliver this subtitle codec (mirrors Silo v0.24.0 subtitleCodecs.ts)."""
    normalized = _norm(codec)
    if not normalized:
        return True
    return normalized in TEXT_SUBTITLE_CODECS or normalized in BITMAP_CODECS


def _stream_source(stream):
    explicit = _norm(stream.get('subtitleSource'))
    if explicit in SOURCE_PRIORITY:
        return explicit
    return 'external' if stream.get('key') else 'embedded'


def _stream_needs_burn_in(stream, source):
    explicit = stream.get('burnIn')
    if explicit == '1':
        return True
    if explicit == '0':
        return False
    codec = _norm(stream.get('codec'))
    if codec not in BITMAP_CODECS:
        return False
    return not (codec in PGS_CODECS and source == 'embedded')


def _stream_priority(stream):
    """Canonical Silo subtitle auto-select priority (lower is better):
    burn-in (32) > forced (16) > hearing_impaired (8) > bitmap (4) > source (embedded 0, external 1, downloaded 2)."""
    source = _stream_source(stream)
    codec = _norm(stream.get('codec'))
    return (
        (32 if _stream_needs_burn_in(stream, source) else 0)
        + (16 if _is_flag(stream, 'forced') else 0)
        + (8 if _is_flag(stream, 'hearingImpaired') else 0)
        + (4 if codec in BITMAP_CODECS else 0)
        + SOURCE_PRIORITY.get(source, 0)
    )


def _stream_language_raw(stream):
    return stream.get('languageTag') or stream.get('languageCode') or ''


def _signature_exact_match(streams, signature):
    if not isinstance(signature, dict) or not signature:
        return None
    sig_source = _norm(signature.get('source'))
    sig_lang = signature.get('language')
    sig_codec = _norm(signature.get('codec'))
    sig_label = _norm(signature.get('label'))
    sig_forced = bool(signature.get('forced'))
    sig_hi = bool(signature.get('hearing_impaired'))
    first = None
    unnamed = None
    for stream in streams:
        if _stream_source(stream) != sig_source:
            continue
        if not _signature_language_matches(_stream_language_raw(stream), sig_lang):
            continue
        if _norm(stream.get('codec')) != sig_codec:
            continue
        label = _norm(stream.get('title'))
        if sig_label and label != sig_label:
            continue
        if _is_flag(stream, 'forced') != sig_forced:
            continue
        if _is_flag(stream, 'hearingImpaired') != sig_hi:
            continue
        if first is None:
            first = stream
        if not label and unnamed is None:
            unnamed = stream
    return unnamed if unnamed is not None else first


def _signature_fallback_score(stream, signature):
    if not isinstance(signature, dict) or not signature:
        return 0
    score = 0
    if _stream_source(stream) == _norm(signature.get('source')):
        score += 4
    if _is_flag(stream, 'forced') == bool(signature.get('forced')):
        score += 2
    if _is_flag(stream, 'hearingImpaired') == bool(signature.get('hearing_impaired')):
        score += 2
    if _norm(stream.get('codec')) == _norm(signature.get('codec')):
        score += 1
    if _norm(stream.get('title')) == _norm(signature.get('label')):
        score += 1
    return score


def _find_preferred_stream(streams, language, signature=None):
    best = None
    best_rank = 3
    best_score = -1
    best_priority = 10**9
    for stream in streams:
        rank = _language_match_rank(_stream_language_raw(stream), language)
        if rank < 0:
            continue
        score = _signature_fallback_score(stream, signature)
        priority = _stream_priority(stream)
        if (
            best is None
            or rank < best_rank
            or (rank == best_rank and (score > best_score or (score == best_score and priority < best_priority)))
        ):
            best = stream
            best_rank = rank
            best_score = score
            best_priority = priority
    return best


def resolve_subtitle_auto_select(
    subtitles,
    mode,
    preferred_language,
    audio_language,
    show_forced=True,
    signature=None,
):
    """Canonical Silo cross-client subtitle auto-selection (matches Silo v0.24.0 subtitleSort.ts and
    contracts/playback/subtitle-selection-conformance.json)."""
    playable = [
        s for s in subtitles
        if not _is_flag(s, 'unplayable') and is_deliverable_subtitle_codec(s.get('codec'))
    ]
    if not playable:
        return None
    normalized_mode = _norm(mode) or 'auto'
    pref_tag, _ = _canonical_language(preferred_language)
    audio_tag, _ = _canonical_language(audio_language)

    def forced_for_audio():
        if not show_forced or not audio_tag:
            return None
        forced_tracks = [s for s in playable if _is_flag(s, 'forced')]
        return _find_preferred_stream(forced_tracks, audio_tag)

    if normalized_mode in ('off', 'none'):
        return forced_for_audio()

    if normalized_mode == 'always':
        exact = _signature_exact_match(playable, signature)
        if exact is not None:
            return exact
        if not preferred_language:
            return None
        return _find_preferred_stream(playable, preferred_language, signature)

    if normalized_mode == 'forced':
        exact = _signature_exact_match(playable, signature)
        if exact is not None:
            return exact
        target_lang = pref_tag or audio_tag
        if not target_lang:
            return None
        forced_tracks = [s for s in playable if _is_flag(s, 'forced')]
        return _find_preferred_stream(forced_tracks, target_lang, signature)

    if normalized_mode == 'auto':
        exact = _signature_exact_match(playable, signature)
        if exact is not None:
            return exact
        if preferred_language == '':
            return None
        if not pref_tag or _same_language(audio_tag, pref_tag):
            return forced_for_audio()
        chosen = _find_preferred_stream(playable, preferred_language, signature)
        if chosen is not None:
            return chosen
        return forced_for_audio()

    return None


def apply(root, audio, subtitle):
    """Marks the remembered tracks selected in the detail's every version: the audio track by its index, else its
    language; subtitles off, or matched by index/signature/language."""
    for part in root.iter('Part'):
        streams = list(part.iter('Stream'))
        audios = [s for s in streams if s.get('streamType') == AUDIO]
        subtitles = [s for s in streams if s.get('streamType') == SUBTITLE]
        if audio and audios:
            index = audio.get('audio_track_index')
            language = _language(audio.get('audio_language'))
            chosen = audios[index] if isinstance(index, int) and 0 <= index < len(audios) else None
            if chosen is None and language:
                chosen = next((s for s in audios if s.get('languageCode') == language), None)
            if chosen is not None:
                _select(audios, chosen)
        if subtitle and subtitles:
            if subtitle.get('subtitle_mode') == 'off':
                _select(subtitles, None)
            else:
                chosen = _pick_subtitle(subtitles, subtitle)
                if chosen is not None:
                    _select(subtitles, chosen)


def audioUpdate(stream, ordinal):
    return {
        'audio_track_index': ordinal,
        'audio_language': str(stream.languageCode or ''),
        'track_signature': {
            'codec': str(stream.codec or ''),
            'channels': stream.channels.asInt(),
            'title': str(stream.title or ''),
            'language': str(stream.languageCode or ''),
            'default': stream.get('default').asBool(),
        },
    }


def subtitleUpdate(stream, ordinal):
    """A chosen subtitle track (its position among the version's subtitles, a hint; Silo also has the language and
    signature), or None for subtitles off."""
    if stream is None:
        return {'subtitle_track_index': -1, 'subtitle_mode': 'off'}
    return {
        'subtitle_track_index': ordinal,
        'subtitle_language': str(stream.languageCode or ''),
        'subtitle_mode': 'always',
        'track_signature': {
            'codec': str(stream.codec or ''),
            'language': str(stream.languageCode or ''),
            'label': str(stream.title or ''),
            'forced': stream.forced.asBool(),
            'hearing_impaired': stream.get('hearingImpaired').asBool(),
            'source': 'external' if stream.key else 'embedded',  # a file beside the video has its own key
        },
    }


def remember(client, seriesId, streamType, stream, streams):
    """Saves the choice for the series: streamType 2 audio, 3 subtitles (stream None: off)."""
    same = [s for s in streams if s.streamType.asInt() == streamType]
    ordinal = next((i for i, s in enumerate(same) if stream is not None and s.id == stream.id), -1)
    if streamType == 2 and stream is not None:
        kind, body = 'audio', audioUpdate(stream, ordinal)
    elif streamType == 3:
        kind, body = 'subtitle', subtitleUpdate(stream, ordinal)
    else:
        return
    try:
        client.request('PUT', f'/api/v2/{kind}-prefs/{seriesId}', json=body)
    except SiloError as e:
        log(f'remembering {kind} of {seriesId} failed: {e.status} {e.type}')
