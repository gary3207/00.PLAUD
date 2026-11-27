"""Browser-free PLAUD workspace API and current-user macOS Keychain credentials."""
from contextlib import ExitStack, contextmanager
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time

from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from .web_media import ImageWebError, PublicHTTPSHandler, _ids, _plain_path, validate_image_url

MAX_API_BYTES = 2 * 1024 * 1024
MAX_AUTH_BYTES = 65536


class _Unauthorized(Exception):
    pass


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ImageWebError('IMAGE_WEB_API_FAILED')


def _request(auth, endpoint, *, refresh=False):
    headers = {'Authorization': 'Bearer ' + auth['refresh_token' if refresh else 'access_token'],
               'Accept': 'application/json', 'X-Scope-Type': 'workspace',
               'X-Scope-Id': auth['workspace_id'],
               'User-Agent': 'Hermes-PLAUD-Obsidian (direct API client)'}
    request = Request(_origin(auth['api_domain']) + endpoint, headers=headers,
                      data=b'{}' if refresh else None, method='POST' if refresh else 'GET')
    if refresh:
        request.add_header('Content-Type', 'application/json')
    opener = build_opener(ProxyHandler({}), PublicHTTPSHandler(debuglevel=0), _NoRedirect())
    try:
        with opener.open(request, timeout=15) as response:
            if response.status == 401:
                raise _Unauthorized
            if response.status != 200:
                raise ImageWebError('IMAGE_WEB_API_FAILED')
            raw = response.read(MAX_API_BYTES + 1)
            if len(raw) > MAX_API_BYTES:
                raise ImageWebError('IMAGE_WEB_RESPONSE_INVALID')
    except HTTPError as error:
        with error:
            unauthorized = error.code == 401
        if unauthorized:
            raise _Unauthorized from None
        raise ImageWebError('IMAGE_WEB_API_FAILED') from None
    try:
        result = json.loads(raw)
        # Workspace token expiry can arrive inside an HTTP 200 envelope.
        if isinstance(result, dict) and type(result.get('status')) is int and result['status'] in (401, -419):
            raise _Unauthorized
        if not isinstance(result, dict) or type(result.get('status')) is not int or result['status'] != 0:
            raise ValueError
        if not isinstance(result.get('data'), dict):
            raise ValueError
        return result['data']
    except _Unauthorized:
        raise
    except Exception:
        raise ImageWebError('IMAGE_WEB_RESPONSE_INVALID') from None


def _refresh(path, auth):
    try:
        data = _request(auth, '/user-app/auth/workspace/refresh/' + auth['workspace_id'], refresh=True)
        response = dict(workspace_id=auth['workspace_id'], refresh_token=auth['refresh_token'],
                        refresh_expires_in=auth['refresh_expires_at'] - time.time())
        response.update(data)
        rotated = _normalize(auth['api_domain'], auth['workspace_id'], response)
        if 'refresh_expires_in' not in data:
            rotated['refresh_expires_at'] = auth['refresh_expires_at']
    except _Unauthorized:
        raise ImageWebError('IMAGE_WEB_LOGIN_REQUIRED') from None
    except ImageWebError as error:
        if error.args in (('IMAGE_WEB_AUTH_INVALID',), ('IMAGE_WEB_RESPONSE_INVALID',)):
            raise ImageWebError('IMAGE_WEB_LOGIN_REQUIRED') from None
        raise
    _write_auth(path, rotated)
    return rotated


def _relogin(settings):
    """Re-issue credentials through the already signed-in Aside web session; True on success.
    shortcut: needs web.plaud.ai signed in inside Aside; if that session expired this returns False and the
    caller reports LOGIN_REQUIRED (a human sign-in is then unavoidable)."""
    try:
        from .web_media import _aside_command
        from .workspace_login import bootstrap_web_auth
        aside = _aside_command(settings)
        for attempt in range(15):  # Aside app may be running with its browser profile disconnected
            shown = subprocess.run([*aside[:1], 'host', 'profiles'], capture_output=True, text=True, timeout=15).stdout
            if '\tconnected' in shown:
                break
            if attempt == 0:
                subprocess.run(['/usr/bin/open', '-a', 'Aside'], capture_output=True, timeout=15)
            time.sleep(2)
        else:
            return False
        return bootstrap_web_auth(settings).get('authenticated') is True
    except Exception:
        return False


class WorkspaceAPI:
    def __init__(self, settings):
        self.settings = settings

    def _get(self, endpoint):
        """_get_once, plus one automatic re-login when credentials are missing/undecryptable/expired."""
        try:
            return self._get_once(endpoint)
        except ImageWebError as error:
            if error.args not in (('IMAGE_WEB_LOGIN_REQUIRED',), ('IMAGE_WEB_AUTH_INVALID',)) or not _relogin(self.settings):
                raise
        return self._get_once(endpoint)  # lock is released, so the re-login could write credentials

    def _get_once(self, endpoint):
        """One authenticated GET: proactive refresh, one refresh-and-retry on 401, fail closed."""
        path = _auth_path(self.settings)
        with _auth_lock(path):
            auth = _load_auth(path)
            now = time.time()
            if auth['refresh_expires_at'] <= now:
                raise ImageWebError('IMAGE_WEB_LOGIN_REQUIRED')
            refreshed = auth['expires_at'] <= now + 60
            if refreshed:
                auth = _refresh(path, auth)
            try:
                return _request(auth, endpoint)
            except _Unauthorized:
                if refreshed:
                    raise ImageWebError('IMAGE_WEB_LOGIN_REQUIRED') from None
                auth = _refresh(path, auth)
                try:
                    return _request(auth, endpoint)
                except _Unauthorized:
                    raise ImageWebError('IMAGE_WEB_LOGIN_REQUIRED') from None

    def folder_content(self, node_id, cursor=None):
        """One page of a My files folder ('root' = top level); {'items': [...], 'next_cursor': ...}."""
        if not isinstance(node_id, str) or not re.fullmatch(r'root|n_[A-Za-z0-9_]{1,100}', node_id):
            raise ValueError('FOLDER_ID_INVALID')
        query = 'node_id=' + node_id + '&page_size=300'
        if cursor is not None:
            if not isinstance(cursor, str) or not re.fullmatch(r'[A-Za-z0-9_=.+/-]{1,512}', cursor):
                raise ValueError('FOLDER_PAGINATION')
            query += '&cursor=' + quote(cursor, safe='')
        try:
            return self._get('/file-app/v4/folders/content?' + query)
        except ImageWebError:
            raise
        except Exception:
            raise ImageWebError('IMAGE_WEB_API_FAILED') from None

    def image_url(self, record_id, card_id):
        _ids(record_id, card_id)
        try:
            data = self._get('/file-app/v4/files/detail/' + record_id)
            try:
                if data['meta']['file_id'] != record_id or not isinstance(data['relation_content_mapping'], dict):
                    raise ValueError
                return validate_image_url(data['relation_content_mapping'][card_id])
            except Exception:
                raise ImageWebError('IMAGE_WEB_RESPONSE_INVALID') from None
        except ImageWebError:
            raise
        except Exception:
            raise ImageWebError('IMAGE_WEB_API_FAILED') from None

KEYCHAIN_SERVICE = 'hermes-plaud'
KEYCHAIN_ACCOUNT = 'web-auth-key'
KEYCHAIN_FILE = None  # None = login Keychain; tests point it at a throwaway keychain file
_MAGIC = b'HPK1'
_SECURITY = '/usr/bin/security'


def _keychain(*args, stdin=None):
    return subprocess.run([_SECURITY, *args], input=stdin, capture_output=True, text=True, timeout=15)


def _keychain_key():
    found = _keychain('find-generic-password', '-s', KEYCHAIN_SERVICE, '-a', KEYCHAIN_ACCOUNT, '-w',
                      *([KEYCHAIN_FILE] if KEYCHAIN_FILE else []))
    return bytes.fromhex(found.stdout.strip()) if found.returncode == 0 else None


def _file_key(path, create):
    """0600 key file next to credentials: the login Keychain is unreadable from launchd Background sessions
    (security rc=36), where Jobs run. shortcut: key sits beside the ciphertext, so protection is file
    permissions only; upgrade if the state dir becomes shared."""
    try:
        return bytes.fromhex(path.read_text().strip())
    except FileNotFoundError:
        if not create:
            return None
    key = _keychain_key() or os.urandom(32)  # seed from a legacy Keychain key so older credentials still decrypt
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as stream:
        stream.write(key.hex())
    return key


def _seal(data, *, decrypt=False, key_path):
    """AES-256-GCM; key file first, legacy Keychain key as decrypt fallback."""
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        if decrypt:
            if data[:4] != _MAGIC:
                raise ValueError
            for key in (_file_key(key_path, False), _keychain_key()):
                try:
                    out = AESGCM(key).decrypt(data[4:16], data[16:], _MAGIC) if key else None
                except Exception:
                    out = None
                if out:
                    break
            else:
                raise ValueError
        else:
            nonce = os.urandom(12)
            out = _MAGIC + nonce + AESGCM(_file_key(key_path, True)).encrypt(nonce, data, _MAGIC)
        if not 0 < len(out) <= MAX_AUTH_BYTES:
            raise ValueError
        return out
    except Exception:
        raise ImageWebError('IMAGE_WEB_AUTH_INVALID') from None


def _origin(value):
    if not isinstance(value, str) or not re.fullmatch(r'https://api(?:-[a-z0-9-]+)?\.plaud\.ai', value):
        raise ImageWebError('IMAGE_WEB_AUTH_INVALID')
    return value


def _workspace(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,159}', value):
        raise ImageWebError('IMAGE_WEB_AUTH_INVALID')
    return value


def _token(value):
    if not isinstance(value, str) or not re.fullmatch(r'[\x21-\x7e]{1,8192}', value):
        raise ImageWebError('IMAGE_WEB_AUTH_INVALID')
    return value


def _positive(value) -> float:
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ImageWebError('IMAGE_WEB_AUTH_INVALID')
    return value


def _normalize(api_domain, workspace_id, response):
    if not isinstance(response, dict) or response.get('workspace_id') != workspace_id:
        raise ImageWebError('IMAGE_WEB_AUTH_INVALID')
    now = time.time()
    access = response.get('workspace_token')
    if access is None:
        access = response.get('access_token')
    return dict(version=1, api_domain=_origin(api_domain), workspace_id=_workspace(workspace_id),
                access_token=_token(access), refresh_token=_token(response.get('refresh_token')),
                expires_at=_positive(now + _positive(response.get('expires_in'))),
                refresh_expires_at=_positive(now + _positive(response.get('refresh_expires_in'))))


def _auth_path(settings):
    from .engine import paths
    try:
        # macOS: state may sit behind system symlinks (/var, ~/OneDrive); check the resolved path like the engine does.
        path = paths(settings)[1] / 'web-auth' / 'credentials.bin'
        _plain_path(path)
        _plain_path(path.parent / 'writer.lock')
        return path
    except Exception:
        raise ImageWebError('IMAGE_WEB_AUTH_INVALID') from None


@contextmanager
def _auth_lock(path):
    from .engine import writer_lock
    try:
        _plain_path(path)
        _plain_path(path.parent / 'writer.lock')
    except Exception:
        raise ImageWebError('IMAGE_WEB_AUTH_INVALID') from None
    with ExitStack() as stack:
        try:
            stack.enter_context(writer_lock(path.parent))
        except PermissionError:
            # Windows may reject writer.lock's initial read before its explicit lock attempt.
            raise ImageWebError('IMAGE_WEB_AUTH_BUSY') from None
        except RuntimeError as error:
            if type(error) is RuntimeError and error.args == ('IMPORT_ALREADY_RUNNING',):
                raise ImageWebError('IMAGE_WEB_AUTH_BUSY') from None
            raise
        yield


def _write_auth(path, auth):
    from .engine import atomic_write
    raw = json.dumps(auth, allow_nan=False, separators=(',', ':')).encode('utf-8')
    if not 0 < len(raw) <= MAX_AUTH_BYTES:
        raise ImageWebError('IMAGE_WEB_AUTH_INVALID')
    encrypted = _seal(raw, key_path=path.parent / 'key.bin')
    if not 0 < len(encrypted) <= MAX_AUTH_BYTES:
        raise ImageWebError('IMAGE_WEB_AUTH_INVALID')
    _plain_path(path)
    atomic_write(path, encrypted)


def _load_auth(path):
    _plain_path(path)
    if not path.exists():
        raise ImageWebError('IMAGE_WEB_LOGIN_REQUIRED')
    if not path.is_file() or not 0 < path.stat().st_size <= MAX_AUTH_BYTES:
        raise ImageWebError('IMAGE_WEB_AUTH_INVALID')
    try:
        with path.open('rb') as stream:
            encrypted = stream.read(MAX_AUTH_BYTES + 1)
        if len(encrypted) > MAX_AUTH_BYTES:
            raise ValueError
        raw = _seal(encrypted, decrypt=True, key_path=path.parent / 'key.bin')
        if not 0 < len(raw) <= MAX_AUTH_BYTES:
            raise ValueError
        auth = json.loads(raw)
        if not isinstance(auth, dict) or type(auth.get('version')) is not int or auth['version'] != 1:
            raise ValueError
        _origin(auth.get('api_domain'))
        _workspace(auth.get('workspace_id'))
        for key in ('access_token', 'refresh_token'):
            _token(auth.get(key))
        for key in ('expires_at', 'refresh_expires_at'):
            _positive(auth.get(key))
        return auth
    except Exception:
        raise ImageWebError('IMAGE_WEB_AUTH_INVALID') from None


def save_auth(settings, api_domain, workspace_id, response):
    """Persist a newly issued workspace response; return no credentials."""
    try:
        auth = _normalize(api_domain, workspace_id, response)
        path = _auth_path(settings)
        with _auth_lock(path):
            _write_auth(path, auth)
        return {key: auth[key] for key in ('api_domain', 'workspace_id', 'expires_at', 'refresh_expires_at')}
    except ImageWebError as error:
        if error.args == ('IMAGE_WEB_AUTH_BUSY',):
            raise
        raise ImageWebError('IMAGE_WEB_AUTH_INVALID') from None
    except Exception:
        raise ImageWebError('IMAGE_WEB_AUTH_INVALID') from None
