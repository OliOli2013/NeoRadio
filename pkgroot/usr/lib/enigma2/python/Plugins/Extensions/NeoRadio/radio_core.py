# -*- coding: utf-8 -*-
"""Pure station and playlist helpers, shared by the GUI and offline tests."""
from __future__ import print_function

import hashlib
import re
try:
    from urllib.parse import urljoin, urlsplit, urlunsplit
except ImportError:
    from urlparse import urljoin, urlsplit, urlunsplit


def stream_key(url):
    """Only scheme and host are case insensitive. Mounts and signatures are not."""
    url = url.strip()
    try:
        scheme, netloc, path, query, _ = urlsplit(url)
        credentials, separator, host = netloc.rpartition('@')
        if not host:
            return url
        return urlunsplit((scheme.lower(), credentials + separator + host.lower(),
                           path or '/', query, ''))
    except ValueError:
        return url


def favorite_key(url):
    # Avoid duplicating user credentials in the favourites file.
    return u"stream:" + hashlib.sha256(stream_key(url).encode('utf-8')).hexdigest()


def public_host(url):
    try:
        return urlsplit(url.strip()).hostname or u""
    except (ValueError, AttributeError):
        return u""


def is_http(url):
    try:
        return (urlsplit(url).scheme.lower() in ('http', 'https') and
                bool(public_host(url)) and not re.search(r'[\x00-\x20\x7f]', url))
    except ValueError:
        return False


def playlist_url(url):
    try:
        # HLS masters and media playlists must go straight to the player.
        return urlsplit(url).path.lower().endswith(('.m3u', '.pls', '.asx', '.xspf'))
    except ValueError:
        return False


def playlist_entry(text, base):
    """Select the first playable entry. An HLS playlist is itself the stream."""
    text = text.lstrip(u'\ufeff \t\r\n')
    if not text:
        return None
    if re.search(r'(?im)^\s*#EXT-X-', text):
        return base
    if text.startswith('<'):
        if re.search(r'(?i)<(?:html|!doctype\s+html)\b', text):
            return None
        entries = re.findall(r'(?i)<(?:\w+:)?location\b[^>]*>([^<]+)</', text)
        entries += re.findall(r'''(?i)<ref\b[^>]*\bhref\s*=\s*['"]([^'"]+)['"]''', text)
        entries = [item.replace('&amp;', '&') for item in entries]
    elif re.search(r'(?im)^\s*(?:\[playlist\]|file\d+\s*=)', text):
        entries = re.findall(r'(?im)^\s*file\d+\s*=\s*([^\r\n]+)', text)
    else:
        entries = [line.strip() for line in text.splitlines()
                   if line.strip() and not line.lstrip().startswith(('#', ';'))]
    for entry in entries:
        entry = entry.strip()
        if not entry or re.search(r'[\x00-\x20\x7f]', entry):
            continue
        if not is_http(entry) and not (entry.startswith(('/', './', '../', '?')) or
                                       '.' in entry or '/' in entry):
            continue
        try:
            candidate = urljoin(base, entry)
            if is_http(candidate):
                return candidate
        except ValueError:
            continue
    return None


def resolve_stream(url, fetch, cancelled=lambda: False):
    seen = set()
    for _ in range(3):
        if cancelled() or not is_http(url):
            return None
        if not playlist_url(url):
            return url
        if stream_key(url) in seen:
            return None
        seen.add(stream_key(url))
        data, effective_url = fetch(url)
        if not data or not is_http(effective_url) or cancelled():
            return None
        if re.search(r'(?im)^\s*#EXT-X-', data):
            return effective_url
        url = playlist_entry(data, effective_url)
        if not url:
            return None
    return url if not playlist_url(url) and is_http(url) else None


def duration(seconds):
    minutes, seconds = divmod(max(0, int(seconds)), 60)
    hours, minutes = divmod(minutes, 60)
    return u'%02d:%02d:%02d' % (hours, minutes, seconds) if hours else u'%02d:%02d' % (minutes, seconds)


def fit_text(raw, limit, measure):
    """Use actual font metrics from the image. Bound work for malformed metadata."""
    value = u' '.join(raw[:1024].split())
    if not value or limit <= 0 or measure(value) <= limit:
        return value
    low, high = 0, len(value)
    while low < high:
        n = (high + low + 1) // 2
        if measure(value[:n] + u'...') <= limit:
            low = n
        else:
            high = n - 1
    return value[:low].rstrip() + u'...'
