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


def _pick_subtitle(subtitles, pref):
    sig = pref.get('track_signature')
    if not isinstance(sig, dict):
        sig = {}
    language = _language(pref.get('subtitle_language') or sig.get('language'))
    source = sig.get('source')  # 'external' or 'embedded'
    has_forced = 'forced' in sig
    want_forced = bool(sig.get('forced')) if has_forced else None
    has_hi = 'hearing_impaired' in sig
    want_hi = bool(sig.get('hearing_impaired')) if has_hi else None
    label = str(sig.get('label') or '')
    codec = str(sig.get('codec') or '').lower()
    mode = pref.get('subtitle_mode')
    index = pref.get('subtitle_track_index')
    at_index = (
        subtitles[index]
        if isinstance(index, int) and not isinstance(index, bool) and 0 <= index < len(subtitles)
        else None
    )

    def source_matches(stream):
        if source == 'external':
            return bool(stream.get('key'))
        if source == 'embedded':
            return not bool(stream.get('key'))
        return True

    def flags_match(stream):
        if has_forced and _is_flag(stream, 'forced') != want_forced:
            return False
        if has_hi and _is_flag(stream, 'hearingImpaired') != want_hi:
            return False
        return True

    def lang_matches(stream):
        return bool(language) and stream.get('languageCode') == language

    def label_matches(stream):
        return bool(label) and (stream.get('title') or '') == label

    def codec_matches(stream):
        return bool(codec) and (stream.get('codec') or '').lower() == codec

    # Exact saved index when it still matches the saved language and signature traits.
    if at_index is not None:
        lang_ok = (not language) or lang_matches(at_index)
        label_ok = (not label) or label_matches(at_index)
        codec_ok = (not codec) or codec_matches(at_index)
        if lang_ok and source_matches(at_index) and flags_match(at_index) and label_ok and codec_ok:
            return at_index

    if language:
        same_lang = [s for s in subtitles if lang_matches(s)]
        if same_lang:
            if label and codec:
                hit = next(
                    (
                        s
                        for s in same_lang
                        if source_matches(s) and flags_match(s) and label_matches(s) and codec_matches(s)
                    ),
                    None,
                )
                if hit is not None:
                    return hit
            if label:
                hit = next(
                    (s for s in same_lang if source_matches(s) and flags_match(s) and label_matches(s)),
                    None,
                )
                if hit is not None:
                    return hit
            if sig:
                hit = next((s for s in same_lang if source_matches(s) and flags_match(s)), None)
                if hit is not None:
                    return hit
                hit = next((s for s in same_lang if flags_match(s)), None)
                if hit is not None:
                    return hit
                if has_forced:
                    hit = next(
                        (s for s in same_lang if source_matches(s) and _is_flag(s, 'forced') == want_forced),
                        None,
                    )
                    if hit is not None:
                        return hit
                    hit = next((s for s in same_lang if _is_flag(s, 'forced') == want_forced), None)
                    if hit is not None:
                        return hit
                hit = next((s for s in same_lang if source_matches(s)), None)
                if hit is not None:
                    return hit
            if mode == 'forced':
                hit = next((s for s in same_lang if _is_flag(s, 'forced')), None)
                if hit is not None:
                    return hit
            elif not has_forced:
                # Language-only pref without forced=True: prefer a full (non-forced) track over a forced one.
                hit = next((s for s in same_lang if not _is_flag(s, 'forced')), None)
                if hit is not None:
                    return hit
            return same_lang[0]

    if at_index is not None and (not language or lang_matches(at_index)) and source_matches(at_index):
        return at_index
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
