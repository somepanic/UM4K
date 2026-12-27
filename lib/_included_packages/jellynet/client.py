"""
The HTTP client every jellynet call goes through: Jellyfin's MediaBrowser Authorization header, per-user DeviceId
derivation, session-end handling on 401, and 503/network unavailability. Tokens and secrets never reach the log.
"""

import hashlib
from threading import RLock
from urllib.parse import quote

import requests
from kodi_six import xbmc
from requests.structures import CaseInsensitiveDict

from .errors import JellyfinAuthError, JellyfinError, JellyfinUnavailable


def log(message):
    xbmc.log('jellynet: ' + message, xbmc.LOGDEBUG)


class ClientIdentity:
    """This Kodi installation as Jellyfin sees it."""

    def __init__(self, client, version, device, device_uuid):
        self.client = client
        self.version = version
        self.device = device
        self.device_uuid = device_uuid


def device_id_for(identity, username):
    """Stable DeviceId per device and lower-cased username so multiple users on one Kodi never share a token."""
    normalized = (username or '').strip().lower()
    if not normalized:
        return identity.device_uuid
    digest = hashlib.sha256(f'{identity.device_uuid}:{normalized}'.encode()).hexdigest()[:16]
    return f'{identity.device_uuid}-{digest}'


def _quote_header_value(value):
    return quote(str(value), safe=' -._~:/+=')


def authorization_header(identity, username=None, token=None):
    """Build Jellyfin's MediaBrowser Authorization header with quoted values; omit Token when unauthenticated."""
    parts = []
    if token:
        parts.append(f'Token="{_quote_header_value(token)}"')
    parts.append(f'Client="{_quote_header_value(identity.client)}"')
    parts.append(f'Version="{_quote_header_value(identity.version)}"')
    parts.append(f'DeviceId="{_quote_header_value(device_id_for(identity, username))}"')
    parts.append(f'Device="{_quote_header_value(identity.device)}"')
    return 'MediaBrowser ' + ', '.join(parts)


def _retry_after(response):
    value = response.headers.get('Retry-After', '').strip()
    return int(value) if value.isdigit() else None


def _error_message(response):
    try:
        body = response.json()
    except ValueError:
        body = None
    if isinstance(body, dict):
        message = body.get('detail') or body.get('title') or body.get('Message')
        if message:
            return str(message)
    elif isinstance(body, str) and body.strip():
        return body.strip()
    header_message = (response.headers.get('Message') or '').strip()
    if header_message:
        return header_message
    text = (getattr(response, 'text', '') or '').strip()
    if text and not text.lstrip().startswith('<'):
        return text[:200]
    return f'HTTP {response.status_code}'


class JellyfinClient:
    def __init__(self, base_url, identity, token=None, username=None, session=None, timeout=(5, 30)):
        self.base_url = base_url.rstrip('/')
        self.identity = identity
        self.token = token
        self.username = username
        self.user_id = None
        self.viewer_generation = 0
        self._viewer_listeners = []
        self.session = session or requests.Session()
        self.timeout = timeout
        self.onSessionEnded = None
        self._ended_token = None
        self.sessionLock = RLock()

    def addViewerListener(self, callback):
        if callback not in self._viewer_listeners:
            self._viewer_listeners.append(callback)

    def setViewer(self, user_id, token, username):
        new_uid = str(user_id) if user_id else None
        with self.sessionLock:
            changed = (new_uid != self.user_id) or (token != self.token) or (username != self.username)
            self.user_id = new_uid
            self.token = token
            self.username = username
            if changed:
                self.viewer_generation += 1
            listeners = list(self._viewer_listeners) if changed else ()
        for listener in listeners:
            try:
                listener()
            except Exception:
                pass

    def __repr__(self):
        return f'<JellyfinClient authenticated={bool(self.token)}>'

    def auth_header(self):
        return authorization_header(self.identity, self.username, self.token)

    def _headers(self, extra=None, authenticated=True):
        auth = self.auth_header() if authenticated else authorization_header(self.identity, None, None)
        headers = CaseInsensitiveDict({
            'Accept': 'application/json',
            'Authorization': auth,
        })
        if extra:
            headers.update(extra)
        return headers

    def request(
        self,
        method,
        path,
        *,
        params=None,
        json=None,
        headers=None,
        expected_viewer_generation=None,
        authenticated=True,
    ):
        """Send a Jellyfin API request and return decoded JSON (or None for 204/empty). Raises JellyfinError types."""
        clean_path = path if path.startswith('/') else '/' + path
        log(f'{method} {clean_path}')
        with self.sessionLock:
            if expected_viewer_generation is not None and self.viewer_generation != expected_viewer_generation:
                log(f'{method} {clean_path} dropped (stale viewer generation)')
                return None
            request_headers = self._headers(headers, authenticated=authenticated)
        try:
            response = self.session.request(
                method,
                self.base_url + clean_path,
                params=params,
                json=json,
                headers=request_headers,
                timeout=self.timeout,
            )
        except requests.RequestException as e:
            log(f'{method} {clean_path} failed: {type(e).__name__}')
            raise JellyfinUnavailable(0, type(e).__name__)
        return self._result(response, method, clean_path, request_headers, authenticated=authenticated)

    def get(self, path, *, params=None, headers=None, expected_viewer_generation=None, authenticated=True):
        return self.request(
            'GET',
            path,
            params=params,
            headers=headers,
            expected_viewer_generation=expected_viewer_generation,
            authenticated=authenticated,
        )

    def post(self, path, *, params=None, json=None, headers=None, expected_viewer_generation=None, authenticated=True):
        return self.request(
            'POST',
            path,
            params=params,
            json=json,
            headers=headers,
            expected_viewer_generation=expected_viewer_generation,
            authenticated=authenticated,
        )

    def delete(self, path, *, params=None, headers=None, expected_viewer_generation=None, authenticated=True):
        return self.request(
            'DELETE',
            path,
            params=params,
            headers=headers,
            expected_viewer_generation=expected_viewer_generation,
            authenticated=authenticated,
        )

    def close(self):
        self.session.close()

    def dropIdleConnections(self):
        pass  # requests' session opens new connections itself after a sleep

    def _result(self, response, method, path, request_headers, authenticated=True):
        status = response.status_code
        if status < 400:
            if status == 204 or not response.content:
                return None
            try:
                return response.json()
            except ValueError:
                raise JellyfinError(status, 'Invalid JSON response')

        log(f'{method} {path} answered {status}')
        message = _error_message(response)
        if status == 401:
            if authenticated:
                prepared = getattr(response, 'request', None)
                sent = prepared.headers if prepared is not None else request_headers
                with self.sessionLock:
                    if (
                        self.token
                        and self._ended_token != self.token
                        and sent.get('Authorization') == self.auth_header()
                    ):
                        self._ended_token = self.token
                        if self.onSessionEnded:
                            self.onSessionEnded()
            raise JellyfinAuthError(status, message)
        if status == 503:
            raise JellyfinUnavailable(status, message, retry_after=_retry_after(response))
        raise JellyfinError(status, message)
