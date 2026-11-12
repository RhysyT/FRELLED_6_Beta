"""Shared, bounded SIMBAD mirror selection. No Blender or durable settings."""
from contextlib import contextmanager
from contextvars import ContextVar
import queue
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

ROOTS = ('https://simbad.cds.unistra.fr', 'https://simbad.cfa.harvard.edu')
LABELS = ('Strasbourg', 'Harvard mirror')
DEADLINE = 5.
CACHE_SECONDS = 120.
_choice = None
_session = ContextVar('frelled_simbad_session', default=None)


def label(root):
    return LABELS[ROOTS.index(root)]


def route(url, root):
    if root not in ROOTS:
        raise ValueError('Unknown SIMBAD server.')
    parsed = urlsplit(url)
    if parsed.hostname not in {urlsplit(r).hostname for r in ROOTS} | {'simbad.u-strasbg.fr'}:
        return url
    target = urlsplit(root)
    return urlunsplit((target.scheme, target.netloc, parsed.path, parsed.query, parsed.fragment))


def describe(exc):
    if isinstance(exc, HTTPError): return f'HTTP {exc.code}'
    if isinstance(exc, URLError): return describe(exc.reason)
    if isinstance(exc, TimeoutError): return 'timed out'
    if isinstance(exc, ConnectionError): return 'connection failed'
    return str(exc)


class Unavailable(ValueError):
    def __init__(self, failures, name_of=label):
        self.failures = failures
        super().__init__('; '.join(f'{name_of(root)}: {describe(error)}' for root, error in failures))


def race(operation, timeout=DEADLINE, roots=ROOTS, name_of=label):
    """First valid read-only answer, without waiting for an unresponsive peer.

    Daemon readers are essential for the short-lived navigation worker: executor
    shutdown would otherwise wait for the failed peer before the process exits.
    """
    replies = queue.Queue()
    deadline = time.monotonic() + timeout
    def run(root):
        try: replies.put((root, operation(root, max(.1, deadline-time.monotonic())), None))
        except Exception as exc: replies.put((root, None, exc))
    for root in roots:
        threading.Thread(target=run, args=(root,), daemon=True, name='FRELLED-SIMBAD').start()
    failures, pending = [], set(roots)
    while pending:
        try: root, result, error = replies.get(timeout=max(0., deadline-time.monotonic()))
        except queue.Empty: break
        pending.discard(root)
        if error is None: return result, root
        failures.append((root, error))
    failures.extend((root, TimeoutError('timed out')) for root in roots if root in pending)
    raise Unavailable(failures, name_of)


def _probe(root, timeout):
    with urlopen(Request(root+'/simbad/sim-tap/availability', headers={'User-Agent': 'FRELLED/6'}),
                 timeout=timeout) as response:
        body = response.read(65537)
    if len(body) > 65536: raise ValueError('availability response too large')
    xml = ET.fromstring(body)
    value = next((n.text for n in xml.iter() if n.tag.split('}')[-1] == 'available'), '')
    if value.strip().lower() != 'true': raise ValueError('service reports unavailable')
    return root


def remember(root):
    global _choice
    _choice = (root, time.monotonic())


def current():
    return _choice[0] if _choice else ROOTS[0]


def select(status=None):
    if _choice and time.monotonic()-_choice[1] < CACHE_SECONDS:
        root = _choice[0]
    else:
        try: _, root = race(_probe)
        except Unavailable as exc:
            raise ValueError('SIMBAD servers unavailable ('+str(exc)+'). Try again later.') from exc
        remember(root)
    if status: status('Using SIMBAD '+label(root)+'.')
    return root


@contextmanager
def session():
    """Keep stable catalogue-ID pagination on one mirror for the whole result."""
    token = _session.set({})
    try: yield
    finally: _session.reset(token)


def sync(data, status=None, max_body=8*1024*1024):
    from . import query_transport
    state = _session.get()
    pinned = state.get('root') if state is not None else None
    root = pinned or select(status)
    candidates = [root] if pinned else [root, *(r for r in ROOTS if r != root)]
    for index, candidate in enumerate(candidates):
        try:
            result = query_transport.request(candidate+'/simbad/sim-tap/sync', data=data,
                status=status, max_body=max_body, attempts=1)
        except Exception as exc:
            cause = exc.__cause__ or exc
            if not query_transport.transient(cause): raise
            if index+1 == len(candidates):
                raise ValueError('SIMBAD '+label(candidate)+' '+describe(cause)+
                    '. Run the query again. Existing results retained.') from exc
            if status: status('SIMBAD '+label(candidate)+' unavailable. Trying '+label(candidates[index+1])+'.')
        else:
            remember(candidate)
            if state is not None: state['root'] = candidate
            return result
