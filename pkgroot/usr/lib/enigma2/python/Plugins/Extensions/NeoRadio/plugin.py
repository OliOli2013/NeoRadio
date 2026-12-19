# -*- coding: utf-8 -*-
from __future__ import print_function

import os
import io
import re
import json
import time
import unicodedata
import glob
import hashlib
import tarfile
import tempfile
from . import radio_core as radio
now = getattr(time, 'monotonic', time.time)
try:
    import subprocess
except Exception:
    subprocess = None
try:
    import socket
except Exception:
    socket = None
try:
    import ssl
except Exception:
    ssl = None
try:
    import threading
except Exception:
    threading = None
try:
    from PIL import Image
except Exception:
    Image = None
try:
    from urllib2 import Request, urlopen
    from urlparse import urlparse, urljoin
except Exception:
    from urllib.request import Request, urlopen
    from urllib.parse import urlparse, urljoin
try:
    from urllib import urlencode
except Exception:
    from urllib.parse import urlencode


from Plugins.Plugin import PluginDescriptor
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Screens.ChoiceBox import ChoiceBox
try:
    from Screens.Standby import TryQuitMainloop
except Exception:
    TryQuitMainloop = None
try:
    from Screens.VirtualKeyBoard import VirtualKeyBoard
except Exception:
    VirtualKeyBoard = None

from Components.ActionMap import ActionMap
try:
    from Components.Console import Console as ComponentsConsole
except Exception:
    ComponentsConsole = None
from Components.Label import Label
from Components.ProgressBar import ProgressBar
from Components.MenuList import MenuList
from Components.Pixmap import Pixmap
from Components.config import config, ConfigSubsection, ConfigText, ConfigYesNo, configfile
try:
    from Components.Language import language
except Exception:
    language = None
from enigma import eServiceReference, eTimer, getDesktop, iServiceInformation, ePoint
try:
    from enigma import gRGB
except Exception:
    gRGB = None
try:
    from enigma import eDVBVolumecontrol
except Exception:
    eDVBVolumecontrol = None
try:
    from enigma import iPlayableService
except ImportError:
    iPlayableService = None
from Tools.Directories import resolveFilename, SCOPE_CONFIG

PLUGIN_VERSION = "3.3.1"
PLUGIN_NAME = "NeoRadio"
PLUGIN_TITLE = "NeoRadio"
PLUGIN_DESC = "NeoRadio - internet radio for Enigma2"
PLUGIN_PATH = os.path.dirname(os.path.abspath(__file__))
CONFIG_DIR = resolveFilename(SCOPE_CONFIG)
FAV_FILE = os.path.join(CONFIG_DIR, "neoradio_favorites.json")
HISTORY_FILE = os.path.join(CONFIG_DIR, "neoradio_history.json")
USER_STATIONS_FILE = os.path.join(CONFIG_DIR, "neoradio_user_stations.json")
BASE_STATIONS_FILE = os.path.join(PLUGIN_PATH, "stations.json")
COVER_DIR = os.path.join(PLUGIN_PATH, "covers")
DEFAULT_COVER = os.path.join(PLUGIN_PATH, "cover_default.png")
DEFAULT_PICON = DEFAULT_COVER
PROJECT_URL = "https://aio-iptv-projekt.pages.dev/"
PROJECT_QR = os.path.join(PLUGIN_PATH, "website_qr.png")
SKIN_ASSET_DIR = os.path.join(PLUGIN_PATH, "skins")
DEFAULT_PICON_DIRS = [
    "/usr/share/enigma2/picon",
    "/usr/share/enigma2/piconlcd",
    "/picon",
    "/data/picon",
    "/media/hdd/picon",
    "/media/hdd/piconlcd",
    "/media/usb/picon",
    "/media/usb/piconlcd",
    "/media/mmc/picon",
    "/media/mmc/piconlcd",
]
REMOTE_PICON_CACHE_DIR = os.path.join(CONFIG_DIR, "neoradio_picon_cache")
RADIO_BROWSER_COUNTRIES_FILE = os.path.join(CONFIG_DIR, "neoradio_radiobrowser_countries.json")
RADIO_BROWSER_STATIONS_FILE = os.path.join(CONFIG_DIR, "neoradio_radiobrowser_stations.json")
RADIO_BROWSER_API_BASES = [
    "https://de1.api.radio-browser.info",
    "https://nl1.api.radio-browser.info",
    "https://at1.api.radio-browser.info",
]
RADIO_BROWSER_DEFAULT_LIMIT = 500
RADIO_BROWSER_MAX_LIMIT = 2000
RADIO_BROWSER_ONLY_MODE = False
RADIO_BROWSER_AUTO_ON_EMPTY = True
SAFE_VOLUME_MODE = True
NETWORK_META_POLL_SECS = 18
NETWORK_META_TIMEOUT = 7
NETWORK_META_READ_LIMIT = 262144
REMOTE_PICON_MAX_BYTES = 2 * 1024 * 1024
JSON_DOWNLOAD_MAX_BYTES = 16 * 1024 * 1024
UPDATE_MAX_BYTES = 64 * 1024 * 1024


PICON_ALIASES = {
    "polskie_radio_24": ["pr24", "polskieradio24", "polskie_radio24"],
    "radio_poland": ["polskieradiodlazagranicy", "radio_poland"],
    "radio_zet": ["radiozet", "radio_zet"],
    "rmf_fm": ["rmffm", "rmf_fm"],
    "rmf_classic": ["rmfclassic", "rmf_classic"],
    "rmf_maxx": ["rmfmaxx", "rmfmaxxx", "rmf_maxx", "rmfmax"],
    "polskie_radio_chopin": ["prchopin", "polskie_radio_chopin"],
    "polskie_radio_kierowcow": ["prkierowcow", "polskie_radio_kierowcow"],
    "polskie_radio_dzieciom": ["prdzieciom", "polskie_radio_dzieciom"],
    "radio_nowy_swiat": ["nowyswiat", "radio_nowy_swiat"],
    "radio_357": ["radio357", "radio_357"],
    "antyradio": ["antyradio_warszawa"],
    "melo": ["meloradio", "melo_radio"],
    "radio_plus": ["radioplus", "radio_plus"],
    "radio_pogoda": ["radiopogoda", "radio_pogoda"],
    "vox_fm": ["voxfm", "vox_fm"],
    "vox_dance": ["voxdance", "vox_dance", "voxdancefm"],
    "tok_fm": ["tokfm", "radiotok", "tok_fm"],
    "trojka": ["program3", "pr3", "polskieradio3", "trojka", "trujka"],
    "jedynka": ["program1", "pr1", "polskieradio1", "jedynka"],
    "dwojka": ["program2", "pr2", "polskieradio2", "dwojka"],
    "czworka": ["program4", "pr4", "polskieradio4", "czworka"],
    "zlote_przeboje_bialystok_101_fm": ["zloteprzeboje", "zlote_przeboje", "zloteprzebojebialystok"],
}

try:
    text_type = unicode
    binary_type = str
except NameError:
    text_type = str
    binary_type = bytes

def to_text(value):
    if value is None:
        return text_type("")
    try:
        if isinstance(value, text_type):
            return value
    except Exception:
        pass
    try:
        if isinstance(value, binary_type):
            try:
                return value.decode("utf-8")
            except Exception:
                return value.decode("latin-1", "ignore")
    except Exception:
        pass
    try:
        return text_type(value)
    except Exception:
        try:
            return text_type(str(value), "utf-8", "ignore")
        except Exception:
            return text_type("")


if not hasattr(config.plugins, "neoradio"):
    config.plugins.neoradio = ConfigSubsection()
if not hasattr(config.plugins.neoradio, "last_filter"):
    config.plugins.neoradio.last_filter = ConfigText(default="All", fixed_size=False)
if not hasattr(config.plugins.neoradio, "last_station"):
    config.plugins.neoradio.last_station = ConfigText(default="", fixed_size=False)
if not hasattr(config.plugins.neoradio, "last_url"):
    config.plugins.neoradio.last_url = ConfigText(default="", fixed_size=False)
if not hasattr(config.plugins.neoradio, "keep_playing"):
    config.plugins.neoradio.keep_playing = ConfigYesNo(default=False)
if not hasattr(config.plugins.neoradio, "autoplay_last"):
    config.plugins.neoradio.autoplay_last = ConfigYesNo(default=False)
if not hasattr(config.plugins.neoradio, "picon_paths"):
    config.plugins.neoradio.picon_paths = ConfigText(default="", fixed_size=False)
if not hasattr(config.plugins.neoradio, "default_country"):
    config.plugins.neoradio.default_country = ConfigText(default="Polska", fixed_size=False)
if not hasattr(config.plugins.neoradio, "ui_language"):
    config.plugins.neoradio.ui_language = ConfigText(default="auto", fixed_size=False)
if not hasattr(config.plugins.neoradio, "screensaver_timeout"):
    config.plugins.neoradio.screensaver_timeout = ConfigText(default="0", fixed_size=False)
if not hasattr(config.plugins.neoradio, "github_manifest_url"):
    config.plugins.neoradio.github_manifest_url = ConfigText(default="https://raw.githubusercontent.com/OliOli2013/NeoRadio/main/manifest.json", fixed_size=False)
if not hasattr(config.plugins.neoradio, "audio_balance"):
    config.plugins.neoradio.audio_balance = ConfigText(default="0", fixed_size=False)
if not hasattr(config.plugins.neoradio, "audio_treble"):
    config.plugins.neoradio.audio_treble = ConfigText(default="0", fixed_size=False)
if not hasattr(config.plugins.neoradio, "audio_bass"):
    config.plugins.neoradio.audio_bass = ConfigText(default="0", fixed_size=False)
if not hasattr(config.plugins.neoradio, "audio_theme"):
    config.plugins.neoradio.audio_theme = ConfigText(default="dark", fixed_size=False)
if not hasattr(config.plugins.neoradio, "skin_theme"):
    config.plugins.neoradio.skin_theme = ConfigText(default="default", fixed_size=False)
if not hasattr(config.plugins.neoradio, "radio_browser_countrycode"):
    config.plugins.neoradio.radio_browser_countrycode = ConfigText(default="PL", fixed_size=False)
if not hasattr(config.plugins.neoradio, "radio_browser_limit"):
    config.plugins.neoradio.radio_browser_limit = ConfigText(default=to_text(RADIO_BROWSER_DEFAULT_LIMIT), fixed_size=False)

DEFAULT_GITHUB_MANIFEST_URL = "https://raw.githubusercontent.com/OliOli2013/NeoRadio/main/manifest.json"


def slugify(value):
    value = to_text(value)
    try:
        value = unicodedata.normalize("NFKD", value)
        value = value.encode("ascii", "ignore").decode("ascii")
    except Exception:
        try:
            value = value.encode("ascii", "ignore")
        except Exception:
            pass
    value = re.sub(r"[^a-zA-Z0-9]+", "_", to_text(value)).strip("_").lower()
    return value or "station"


def load_json_file(path, default_value):
    try:
        if os.path.exists(path):
            with io.open(path, "r", encoding="utf-8-sig") as handle:
                data = json.load(handle)
            if isinstance(default_value, list) and not isinstance(data, list):
                return default_value
            return data
    except Exception:
        pass
    return default_value


def save_json_file(path, data):
    """Atomically save JSON so a power loss cannot leave a half-written config file."""
    tmp_path = to_text(path) + u".tmp"
    try:
        parent = os.path.dirname(path)
        if parent and not os.path.isdir(parent):
            os.makedirs(parent)
        payload = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
        handle = io.open(tmp_path, "w", encoding="utf-8")
        try:
            handle.write(to_text(payload))
            handle.flush()
            try:
                os.fsync(handle.fileno())
            except Exception:
                pass
        finally:
            handle.close()
        os.rename(tmp_path, path)
        return True
    except Exception:
        try:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
        except Exception:
            pass
        return False


def ensure_dir(path):
    try:
        if path and not os.path.isdir(path):
            os.makedirs(path)
        return True
    except Exception:
        return False


def is_probably_image_url(url):
    url = to_text(url).strip().lower()
    if not (url.startswith('http://') or url.startswith('https://')):
        return False
    try:
        path = urlparse(url).path.lower()
    except Exception:
        path = url
    return path.endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp', '.ico', '.bmp', '.svg')) or 'favicon' in path



def is_enigma_supported_pixmap_path(path):
    lower = to_text(path).lower()
    return lower.endswith(('.png', '.jpg', '.jpeg'))

def guess_image_extension(url, content_type=''):
    content_type = to_text(content_type).lower()
    url = to_text(url).lower()
    if 'png' in content_type or '.png' in url:
        return '.png'
    if 'jpeg' in content_type or 'jpg' in content_type or '.jpg' in url or '.jpeg' in url:
        return '.jpg'
    if 'webp' in content_type or '.webp' in url:
        return '.webp'
    if 'gif' in content_type or '.gif' in url:
        return '.gif'
    if 'icon' in content_type or '.ico' in url:
        return '.ico'
    return '.png'


def build_query_string(params):
    items = []
    for key, value in (params or {}).items():
        if value is None:
            continue
        items.append((to_text(key), to_text(value)))
    try:
        return urlencode(items)
    except Exception:
        try:
            encoded = []
            for key, value in items:
                encoded.append('%s=%s' % (to_text(key), to_text(value)))
            return '&'.join(encoded)
        except Exception:
            return ''


def fetch_json_url(url, timeout=20, max_bytes=JSON_DOWNLOAD_MAX_BYTES):
    request = Request(to_text(url), headers={
        "User-Agent": "NeoRadio/%s Enigma2" % PLUGIN_VERSION,
        "Accept": "application/json",
    })
    handle = None
    try:
        handle = urlopen(request, timeout=timeout)
        data = handle.read(int(max_bytes) + 1)
        if len(data) > int(max_bytes):
            raise Exception("JSON response too large")
        text = bytes_to_text(data)
        return json.loads(text)
    finally:
        try:
            if handle is not None:
                handle.close()
        except Exception:
            pass


def discover_radio_browser_api_bases():
    """Best-effort mirror discovery used only after configured mirrors fail."""
    result = []
    if socket is None:
        return result
    try:
        infos = socket.getaddrinfo('all.api.radio-browser.info', 443, 0, socket.SOCK_STREAM)
    except Exception:
        return result
    seen_ips = {}
    for item in infos[:12]:
        try:
            ip = to_text(item[4][0]).strip()
            if not ip or ip in seen_ips:
                continue
            seen_ips[ip] = True
            host = to_text(socket.gethostbyaddr(ip)[0]).strip().lower().rstrip('.')
            if host.endswith('.api.radio-browser.info') and host != 'all.api.radio-browser.info':
                url = 'https://' + host
                if url not in result:
                    result.append(url)
            if len(result) >= 6:
                break
        except Exception:
            pass
    return result


def radio_browser_api_json(path, params=None, timeout=25):
    query = build_query_string(params or {})
    errors = []
    attempted = {}
    # Fast path: known mirrors. Dynamic DNS discovery is a fallback only.
    bases = list(RADIO_BROWSER_API_BASES)
    for phase in (0, 1):
        if phase == 1:
            for base in discover_radio_browser_api_bases():
                if base not in bases:
                    bases.append(base)
        for base in bases:
            if base in attempted:
                continue
            attempted[base] = True
            url = base.rstrip('/') + '/' + to_text(path).strip().lstrip('/')
            if query:
                url += '?' + query
            try:
                return fetch_json_url(url, timeout=timeout)
            except Exception as e:
                errors.append('%s: %s' % (base, to_text(e)))
        if phase == 0 and not socket:
            break
    raise Exception(' | '.join(errors[-3:]) or 'Radio-Browser API error')


def clean_radio_browser_country_codes(items):
    result = []
    seen = {}
    for item in items or []:
        try:
            code = to_text(item.get('name', '')).strip().upper()
            if not code or len(code) != 2 or code in seen:
                continue
            count = safe_int(item.get('stationcount', 0), 0)
            result.append({'name': code, 'stationcount': count})
            seen[code] = True
        except Exception:
            pass
    result.sort(key=lambda x: (-safe_int(x.get('stationcount', 0), 0), to_text(x.get('name', ''))))
    return result


def radio_browser_countrycodes():
    cached = load_json_file(RADIO_BROWSER_COUNTRIES_FILE, [])
    if cached:
        try:
            if time.time() - os.path.getmtime(RADIO_BROWSER_COUNTRIES_FILE) < 86400:
                clean_cached = clean_radio_browser_country_codes(cached)
                if clean_cached:
                    return clean_cached
        except Exception:
            pass
    data = radio_browser_api_json('/json/countrycodes', {
        'hidebroken': 'true',
        'order': 'stationcount',
        'reverse': 'true',
        'limit': 1000,
    }, timeout=12)
    clean = clean_radio_browser_country_codes(data)
    save_json_file(RADIO_BROWSER_COUNTRIES_FILE, clean)
    return clean


def radio_browser_station_to_neoradio(item):
    name = to_text(item.get('name', '')).strip()
    url = to_text(item.get('url_resolved', '')).strip() or to_text(item.get('url', '')).strip()
    if not name or not url or not (url.startswith('http://') or url.startswith('https://')):
        return None
    tags = to_text(item.get('tags', '')).strip()
    tag_list = [to_text(x).strip() for x in tags.split(',') if to_text(x).strip()]
    genre = tag_list[0] if tag_list else (to_text(item.get('codec', '')).strip() or 'Radio-Browser')
    country = to_text(item.get('country', '')).strip() or to_text(item.get('countrycode', '')).strip() or 'Online'
    language = to_text(item.get('language', '')).split(',')[0].strip()
    codec = to_text(item.get('codec', '')).strip()
    bitrate = to_text(item.get('bitrate', '')).strip() or '?'
    countrycode = to_text(item.get('countrycode', '')).strip().upper()
    desc_items = [u'Radio-Browser']
    if countrycode:
        desc_items.append(u'countrycode: %s' % countrycode)
    if codec:
        desc_items.append(u'codec: %s' % codec)
    if to_text(item.get('hls', '')).strip() == '1':
        desc_items.append(u'HLS')
    homepage = to_text(item.get('homepage', '')).strip()
    picon_url = to_text(item.get('favicon', '')).strip()
    if not picon_url and homepage.startswith(('http://', 'https://')):
        try:
            picon_url = urljoin(homepage.rstrip('/') + '/', 'favicon.ico')
        except Exception:
            picon_url = ''
    return {
        'name': name,
        'url': url,
        'genre': genre,
        'group': u'Radio-Browser',
        'country': country,
        'language': language,
        'bitrate': bitrate,
        'description': u' | '.join(desc_items),
        'homepage': homepage,
        'picon': '',
        'picon_url': picon_url,
        'metadata_url': '',
        'metadata_type': 'auto',
        'metadata_title_key': '',
        'metadata_artist_key': '',
        'metadata_album_key': '',
        'metadata_text_key': '',
        'metadata_program_key': '',
        'metadata_cover_key': '',
        'radio_browser_uuid': to_text(item.get('stationuuid', '')).strip(),
    }


def radio_browser_fetch_stations(countrycode, limit=None):
    countrycode = to_text(countrycode).strip().upper()
    if not re.match(r'^[A-Z]{2}$', countrycode):
        raise Exception('invalid country code')
    limit = safe_int(limit, RADIO_BROWSER_DEFAULT_LIMIT)
    if limit <= 0:
        limit = RADIO_BROWSER_DEFAULT_LIMIT
    limit = max(25, min(RADIO_BROWSER_MAX_LIMIT, limit))
    data = radio_browser_api_json('/json/stations/search', {
        'countrycode': countrycode,
        'hidebroken': 'true',
        'order': 'clickcount',
        'reverse': 'true',
        'limit': limit,
    }, timeout=18)
    result = []
    seen = {}
    for item in data or []:
        station = radio_browser_station_to_neoradio(item)
        if not station:
            continue
        key = station_identity_key(station)
        if key and key in seen:
            continue
        seen[key] = True
        result.append(station)
    return result


def radio_browser_register_click(station_uuid):
    """Best-effort Radio-Browser click counter; never affects playback."""
    station_uuid = to_text(station_uuid).strip()
    if not re.match(r'^[0-9a-fA-F-]{16,64}$', station_uuid):
        return False
    try:
        radio_browser_api_json('/json/url/' + station_uuid, {}, timeout=5)
        return True
    except Exception:
        return False


def radio_browser_register_click_async(station_uuid):
    if threading is None:
        return
    station_uuid = to_text(station_uuid).strip()
    if not station_uuid:
        return
    try:
        worker = threading.Thread(target=radio_browser_register_click, args=(station_uuid,))
        worker.setDaemon(True)
        worker.start()
    except Exception:
        pass


COUNTRY_ALIASES = {
    "polska": u"Polska", "poland": u"Polska", "polen": u"Polska",
    "niemcy": u"Niemcy", "germany": u"Niemcy", "deutschland": u"Niemcy",
    "francja": u"Francja", "france": u"Francja", "frankreich": u"Francja",
    "wlochy": u"Włochy", "włochy": u"Włochy", "italy": u"Włochy", "italien": u"Włochy", "italia": u"Włochy",
    "arabic": u"Arabskie", "arab": u"Arabskie", "arabskie": u"Arabskie",
    "hiszpania": u"Hiszpania", "spain": u"Hiszpania", "spanien": u"Hiszpania",
    "szwajcaria": u"Szwajcaria", "switzerland": u"Szwajcaria", "schweiz": u"Szwajcaria",
    "austria": u"Austria", "osterreich": u"Austria", "oesterreich": u"Austria",
    "czechy": u"Czechy", "czechia": u"Czechy", "tschechien": u"Czechy",
    "usa": u"USA", "niederlande": u"Holandia", "netherlands": u"Holandia", "holandia": u"Holandia",
    "belgien": u"Belgia", "belgia": u"Belgia", "griechenland": u"Grecja", "grecja": u"Grecja",
    "slowakei": u"Słowacja", "slowacja": u"Słowacja", "portugal": u"Portugalia", "portugalia": u"Portugalia",
    "mexiko": u"Meksyk", "meksyk": u"Meksyk", "finland": u"Finlandia", "finlandia": u"Finlandia",
    "turkey": u"Turcja", "turcja": u"Turcja", "grossbritannien": u"Wielka Brytania", "gro_britannien": u"Wielka Brytania", "united_kingdom": u"Wielka Brytania", "uk": u"Wielka Brytania", "schottland": u"Wielka Brytania",
    "online": u"Online", "other": u"Inne", "inne": u"Inne",
}
STATION_LANGUAGE_ORDER = [u"Polski", u"Arabski", u"Francuski", u"Niemiecki", u"Włoski", u"Inne"]
LANGUAGE_BY_COUNTRY = {
    u"Polska": u"Polski",
    u"Arabskie": u"Arabski",
    u"Francja": u"Francuski",
    u"Niemcy": u"Niemiecki",
    u"Austria": u"Niemiecki",
    u"Szwajcaria": u"Niemiecki",
    u"Włochy": u"Włoski",
}
LANGUAGE_ALIASES = {
    "polski": u"Polski", "polish": u"Polski", "pl": u"Polski",
    "arabski": u"Arabski", "arabic": u"Arabski", "arab": u"Arabski", "ar": u"Arabski",
    "francuski": u"Francuski", "french": u"Francuski", "fr": u"Francuski",
    "niemiecki": u"Niemiecki", "german": u"Niemiecki", "de": u"Niemiecki",
    "wloski": u"Włoski", "wlochy": u"Włoski", "italian": u"Włoski", "it": u"Włoski",
    "inne": u"Inne", "other": u"Inne", "misc": u"Inne",
}


def normalize_country(value):
    raw = to_text(value).strip()
    if not raw:
        return u"Online"
    key = slugify(raw)
    return COUNTRY_ALIASES.get(key, raw)


def normalize_station_language(value, country=None, name=None, group=None, url=None):
    raw = to_text(value).strip()
    if raw:
        key = slugify(raw)
        if key in LANGUAGE_ALIASES:
            return LANGUAGE_ALIASES[key]
        if raw in STATION_LANGUAGE_ORDER:
            return raw
    country = normalize_country(country or u"")
    if country in LANGUAGE_BY_COUNTRY:
        return LANGUAGE_BY_COUNTRY[country]
    blob = u" %s %s %s " % (slugify(group or u""), slugify(name or u""), to_text(url or u"").lower())
    if u"arabic" in blob or u" arab " in blob or u"quran" in blob or u"koran" in blob:
        return u"Arabski"
    if u"france" in blob or u"frankreich" in blob or u"hotmix" in blob or u"prysm" in blob or u".fr/" in blob:
        return u"Francuski"
    if u"italy" in blob or u"italien" in blob or u"italia" in blob or u".it/" in blob:
        return u"Włoski"
    if u"deutschland" in blob or u"germany" in blob or u"antenne" in blob or u"hitradio" in blob or u"radio_bob" in blob or u"schlager" in blob or u".de/" in blob:
        return u"Niemiecki"
    if u"polska" in blob or u"poland" in blob or u"polen" in blob or u" rmf" in blob or u"radio_zet" in blob or u"polskie_radio" in blob or u"eska" in blob:
        return u"Polski"
    return u"Inne"


def fold_search(value):
    simple = unicodedata.normalize("NFKD", value.lower().replace(u"ł", u"l"))
    return u"".join(char for char in simple if not unicodedata.combining(char))


def normalize_stream_url_key(url):
    return radio.stream_key(to_text(url))


def station_identity_key(station):
    if not station:
        return text_type("")
    url_key = normalize_stream_url_key(station.get("url", u""))
    if url_key:
        return u"url:" + url_key
    return u"name:" + slugify(station.get("name", u"")) + u"|" + normalize_station_language(station.get("language", u""), station.get("country", u""))

def normalize_station(entry):
    name = to_text(entry.get("name", "Unknown")).strip()
    url = to_text(entry.get("url", "")).strip()
    if name.lower() in ("null", "none"):
        name = radio.public_host(url)
    logo = to_text(entry.get("picon_url", "")).strip()
    genre = to_text(entry.get("genre", "Other")).strip() or u"Other"
    group = to_text(entry.get("group", entry.get("genre", ""))).strip() or genre
    country = normalize_country(entry.get("country", "Online"))
    lang = normalize_station_language(entry.get("language", ""), country, name, group, url)
    return {
        "name": name,
        "url": url,
        "genre": genre,
        "country": country,
        "language": lang,
        "bitrate": to_text(entry.get("bitrate", "?")),
        "description": to_text(entry.get("description", "")),
        "homepage": to_text(entry.get("homepage", "")),
        "picon": to_text(entry.get("picon", "")),
        "picon_url": logo if radio.is_http(logo) else u"",
        "metadata_url": to_text(entry.get("metadata_url", "")),
        "metadata_type": to_text(entry.get("metadata_type", "auto")),
        "metadata_title_key": to_text(entry.get("metadata_title_key", "")),
        "metadata_artist_key": to_text(entry.get("metadata_artist_key", "")),
        "metadata_album_key": to_text(entry.get("metadata_album_key", "")),
        "metadata_text_key": to_text(entry.get("metadata_text_key", "")),
        "metadata_program_key": to_text(entry.get("metadata_program_key", "")),
        "metadata_cover_key": to_text(entry.get("metadata_cover_key", "")),
        "radio_browser_uuid": to_text(entry.get("radio_browser_uuid", "")).strip(),
        "group": group,
    }


def load_stations():
    stations = []
    seen_urls = {}
    sources = (RADIO_BROWSER_STATIONS_FILE,) if RADIO_BROWSER_ONLY_MODE else (USER_STATIONS_FILE, RADIO_BROWSER_STATIONS_FILE, BASE_STATIONS_FILE)
    for src in sources:
        for item in load_json_file(src, []):
            try:
                norm = normalize_station(item)
                if not norm["name"] or not radio.is_http(norm["url"]):
                    continue
                url_key = normalize_stream_url_key(norm["url"])
                if url_key in seen_urls:
                    continue
                seen_urls[url_key] = True
                stations.append(norm)
            except Exception:
                pass
    def sort_key(item):
        lang = normalize_station_language(item.get("language", ""), item.get("country", ""))
        try:
            lang_idx = STATION_LANGUAGE_ORDER.index(lang)
        except Exception:
            lang_idx = 99
        return (lang_idx, to_text(item.get("country", "")).lower(), to_text(item.get("group", item.get("genre", ""))).lower(), to_text(item.get("name", "")).lower())
    stations.sort(key=sort_key)
    return stations


def load_favorites():
    return [to_text(x) for x in load_json_file(FAV_FILE, []) if to_text(x)]




def load_history():
    result = []
    seen = {}
    for item in load_json_file(HISTORY_FILE, []):
        try:
            norm = normalize_station(item)
            if item.get("played_at"):
                norm["played_at"] = safe_int(item.get("played_at"))
            key = station_identity_key(norm)
            if key and key not in seen:
                result.append(norm)
                seen[key] = True
        except Exception:
            pass
    return result[:30]


def remember_played_station(station):
    if not station:
        return False
    try:
        norm = normalize_station(station)
        norm["played_at"] = int(time.time())
        key = station_identity_key(norm)
        clean = [norm]
        seen = {key: True}
        for item in load_history():
            item_key = station_identity_key(item)
            if item_key and item_key not in seen:
                clean.append(item)
                seen[item_key] = True
            if len(clean) >= 30:
                break
        return save_json_file(HISTORY_FILE, clean)
    except Exception:
        return False

def save_favorites(favorites):
    clean = []
    seen = {}
    for item in favorites:
        item = to_text(item)
        if item and item not in seen:
            clean.append(item)
            seen[item] = True
    return save_json_file(FAV_FILE, clean)


def unique_text_list(items):
    result = []
    seen = {}
    for item in items:
        item = to_text(item).strip()
        if item and item not in seen:
            result.append(item)
            seen[item] = True
    return result


def split_picon_paths(raw_value):
    raw_value = to_text(raw_value)
    if not raw_value:
        return []
    parts = re.split(r"[;,:\n]+", raw_value)
    return unique_text_list(parts)


def discover_mount_picon_dirs():
    result = []
    patterns = ["/media/*", "/autofs/*", "/mnt/*"]
    suffixes = [
        "picon",
        "piconlcd",
        "usr/share/enigma2/picon",
        "usr/share/enigma2/piconlcd",
        "enigma2/picon",
        "enigma2/piconlcd",
    ]
    for pattern in patterns:
        for base in glob.glob(pattern):
            for suffix in suffixes:
                result.append(os.path.join(base, suffix))
    return unique_text_list(result)


def normalize_lookup_name(value):
    value = slugify(value).replace("_", "")
    value = value.replace("polskieradio", "pr")
    return value


def country_to_filter_label(country):
    country = to_text(country).strip()
    return u"Kraj: %s" % country if country else u"Kraj: Online"


I18N = {
    "en": {
        "plugin_desc": u"Modern internet radio for Enigma2 / Python 2/3",
        "stations_online": u"Online stations",
        "header_title": u"NeoRadio Online",
        "help": u"OK/Green=Play  Yellow=Fav  Blue=Filters  Menu=Settings  Info=Details",
        "status_ready": u"Status: ready",
        "by_author": u"by Paweł Pawełek",
        "station_desc_title": u"Station description",
        "spectrum_title": u"Audio spectrum",
        "np_header": u"RDS / ICY / Now playing",
        "np_title": u"Title: -",
        "np_artist": u"Artist: -",
        "np_album": u"Album/Source: -",
        "np_wait": u"Metadata: waiting",
        "red_exit": u"Red: Exit",
        "green_play": u"Green: Play",
        "yellow_fav": u"Yellow: Fav",
        "blue_search": u"Blue: Search",
        "blue_filter": u"Blue: Filters",
        "menu_cfg": u"Menu: Filters/Settings",
        "info_details": u"Info: Details",
        "picon_title": u"Station logo",
        "all": u"All",
        "favorites": u"Favorites",
        "recent": u"Recently played",
    "online": u"Online",
    "other": u"Inne",
    "equalizer_visual": u"Wizualny EQ",
        "online": u"Online",
        "other": u"Other",
        "equalizer_visual": u"Visual EQ",
        "country_filter": u"Country: %s",
        "genre_filter": u"Genre: %s",
        "language_filter": u"Language: %s",
        "main_country": u"Main country",
        "all_countries": u"All countries",
        "filter": u"filter",
        "search": u"Search",
        "none": u"-",
        "no_stations": u"(no stations for selected filter)",
        "summary": u"Main country: %s | filter: %s | total: %d",
        "no_station": u"No station",
        "add_or_change": u"Add stations or change filter.",
        "nothing_to_show": u"No entries to display.",
        "fav_yes": u"YES",
        "fav_no": u"NO",
        "fav_label": u"Favorite: %s",
        "meta_line": u"%s | %s | %s kbps | Favorite: %s",
        "extra_line": u"WWW: %s\nUser stations file: %s",
        "removed_fav": u"Removed from favorites: %s",
        "added_fav": u"Added to favorites: %s",
        "status_prefix": u"Status: %s",
        "search_station": u"Search station",
        "no_keyboard": u"No on-screen keyboard in this Enigma2 image.",
        "title_fmt": u"Title: %s",
        "artist_fmt": u"Artist: %s",
        "album_fmt": u"Album/Source: %s",
        "metadata_active": u"Metadata: active (ICY/RDS from stream)",
        "metadata_missing": u"Metadata: not available in this stream or image does not expose it",
        "metadata_network_active": u"Metadata: active (Enigma2/network)",
        "metadata_source_service": u"Source: Enigma2 service",
        "metadata_source_icy": u"Source: ICY stream",
        "metadata_source_endpoint": u"Source: station endpoint",
        "metadata_source_hybrid": u"Source: ICY + endpoint",
        "details_title": u"Details",
        "details_text": u"NeoRadio Online %s\n\nName: %s\nGenre: %s\nCountry: %s\nBitrate: %s kbps\n\nDescription:\n%s\n\nURL:\n%s\n\nWWW:\n%s",
        "menu_title": u"NeoRadio - Menu",
        "menu_filter": u"Filter: %s",
        "menu_clear_search": u"Clear search",
        "menu_search": u"Search station",
        "menu_choose_filter": u"Choose station filter / bouquet",
        "menu_station_language": u"Station language: %s",
        "filter_title": u"NeoRadio - Filters / bouquets",
        "choose_station_language": u"Choose station language",
        "station_language_set": u"station language = %s",
        "menu_keep": u"Toggle: Keep playing after exit = %s",
        "menu_autoplay": u"Toggle: Autoplay last station = %s",
        "yes": u"YES",
        "no": u"NO",
        "menu_country": u"Main country: %s",
        "menu_lang": u"Language: %s",
        "menu_saver": u"Screensaver: %s",
        "menu_audio_theme": u"Premium audio theme: %s",
        "menu_skin_theme": u"Interface skin: %s",
        "menu_picons": u"Picon paths: %s",
        "menu_reload": u"Reload station list",
        "menu_github_url": u"GitHub update URL: %s",
        "menu_github_check": u"Check / install updates from GitHub",
        "menu_radiobrowser": u"Radio-Browser Online: choose country / download stations",
        "radiobrowser_country_title": u"Radio-Browser - choose country",
        "radiobrowser_country_item": u"%s - %d stations",
        "radiobrowser_downloading": u"Downloading Radio-Browser stations for %s...",
        "radiobrowser_done": u"Radio-Browser: %s downloaded, %d stations saved",
        "radiobrowser_empty": u"Radio-Browser returned no stations for %s",
        "radiobrowser_fail": u"Radio-Browser error: %s",
        "radiobrowser_clear": u"Clear Radio-Browser downloaded stations",
        "radiobrowser_cleared": u"Radio-Browser cache cleared",
        "radiobrowser_busy": u"A Radio-Browser operation is already running.",
        "volume_status": u"Volume: %s",
        "volume_muted": u"MUTE",
        "volume_missing": u"Volume unavailable",
        "menu_about": u"Plugin information / project website",
        "about_title": u"NeoRadio • AIO project",
        "about_version": u"Version: %s",
        "about_intro": u"Internet radio for Enigma2 with Radio-Browser, favorites, search, RDS/ICY metadata, local/SAT/IPTV picons and audio controls.",
        "about_scan": u"Scan the QR code to visit the creator's website",
        "about_website": u"Website: %s",
        "about_author": u"Author: Paweł Pawełek",
        "about_close": u"Red / OK: close",
        "github_update_busy": u"An update operation is already running.",
        "github_download_fail": u"Update %s could not be prepared safely.\n\n%s",
        "no_keyboard_settings": u"No on-screen keyboard. You can also set the path manually in Enigma2 settings.",
        "picon_paths_title": u"Picon paths (separate with ;) ",
        "reloaded": u"station list refreshed",
        "about_text": u"NeoRadio Online %s\n\nModern Enigma2 plugin for internet radio.\nFeatures:\n- internet radio\n- favorite stations\n- search and filters\n- country and station language selection\n- picons from SAT/IPTV\n- RDS/ICY metadata\n- UI PL/EN\n- optional screensaver\n- GitHub update support\n\nConfiguration files:\n%s\n%s",
        "choose_country": u"Choose main country",
        "country_set": u"main country = %s",
        "country_all": u"main country = all",
        "auto": u"Auto",
        "polish": u"Polish",
        "english": u"English",
        "choose_language": u"Choose UI language",
        "lang_set": u"language = %s",
        "screensaver_off": u"Off",
        "screensaver_min": u"%s min",
        "choose_saver": u"Choose screensaver timeout",
        "choose_audio_theme": u"Choose premium audio theme",
        "choose_skin_theme": u"Choose interface skin",
        "skin_default": u"Default",
        "skin_retro": u"Retro radio",
        "skin_future": u"Future radio",
        "skin_theme_set": u"interface skin = %s",
        "skin_reopen_hint": u"Skin saved. Close and reopen NeoRadio to load the new interface.",
        "theme_dark_premium": u"Dark premium",
        "theme_blue_premium": u"Blue premium",
        "theme_set": u"premium audio theme = %s",
        "saver_set": u"screensaver = %s",
        "saved_picons": u"saved custom picon paths",
        "auto_picons": u"automatic picon search enabled",
        "play_missing": u"No station to play.",
        "play_resolve_fail": u"Could not resolve stream URL for this station.",
        "playing": u"playing - %s",
        "playlist_resolved": u"Metadata: playing after playlist resolve (PLS/M3U/ASX)",
        "metadata_waiting": u"Metadata: waiting for ICY/RDS...",
        "github_not_set": u"GitHub update URL is not configured yet.",
        "github_checking": u"Checking GitHub updates...",
        "github_up_to_date": u"NeoRadio is up to date.",
        "github_new_version": u"New version available: %s",
        "github_install_prompt": u"New version available: %s\n\nChangelog:\n%s\n\nDownload and install now?",
        "github_installing": u"installing update %s",
        "github_install_ok": u"Update %s installed successfully.\n\nRestart Enigma2 GUI now?",
        "github_install_fail": u"Update %s failed.\n\n%s",
        "github_missing_ipk": u"Manifest does not contain an IPK download URL.",
        "github_restarting": u"restarting Enigma2 GUI...",
        "github_restart_later": u"update installed - restart GUI later",
        "github_error": u"Could not check GitHub updates.",
        "audio_title": u"Premium audio knobs   [0 theme] [5 reset]",
        "audio_balance": u"Balance",
        "audio_treble": u"Treble",
        "audio_bass": u"Bass",
        "audio_help": u"",
        "audio_balance_help": u"1 left   3 right",
        "audio_treble_help": u"4 lower   6 raise",
        "audio_bass_help": u"7 lower   9 raise",
        "audio_status": u"Audio: %s",
        "audio_reset_status": u"audio controls reset",
        "screensaver_hint": u"Press any key to return",
        "screensaver_title": u"NeoRadio screensaver",
    },
    "pl": {}
}
I18N["pl"] = {
    "plugin_desc": u"Nowoczesne radio internetowe dla Enigma2 / Python 2/3",
    "stations_online": u"Stacje online",
    "header_title": u"NeoRadio Online",
    "help": u"OK/Green=Play  Yellow=Fav  Blue=Filtry  Menu=Ustawienia  Info=Szczegóły",
    "status_ready": u"Stan: gotowy",
    "by_author": u"by Paweł Pawełek",
    "station_desc_title": u"Opis stacji",
    "spectrum_title": u"Widmo audio",
    "np_header": u"RDS / ICY / Teraz gra",
    "np_title": u"Tytuł: -",
    "np_artist": u"Wykonawca: -",
    "np_album": u"Album/Źródło: -",
    "np_wait": u"Metadane: oczekiwanie",
    "red_exit": u"Czerwony: Wyjdź",
    "green_play": u"Zielony: Play",
    "yellow_fav": u"Żółty: Fav",
    "blue_search": u"Niebieski: Szukaj",
    "blue_filter": u"Niebieski: Filtry",
    "menu_cfg": u"Menu: Filtr/Ustawienia",
    "info_details": u"Info: Szczegóły",
    "picon_title": u"Logo stacji",
    "all": u"Wszystkie",
    "favorites": u"Ulubione",
    "recent": u"Ostatnio odtwarzane",
    "online": u"Online",
    "other": u"Inne",
    "equalizer_visual": u"Wizualny EQ",
    "country_filter": u"Kraj: %s",
    "genre_filter": u"Gatunek: %s",
    "language_filter": u"Język: %s",
    "main_country": u"Kraj główny",
    "all_countries": u"Wszystkie kraje",
    "filter": u"filtr",
    "search": u"Szukaj",
    "none": u"-",
    "no_stations": u"(brak stacji dla wybranego filtra)",
    "summary": u"Kraj główny: %s | filtr: %s | razem: %d",
    "no_station": u"Brak stacji",
    "add_or_change": u"Dodaj stacje lub zmień filtr.",
    "nothing_to_show": u"Brak pozycji do wyświetlenia.",
    "fav_yes": u"TAK",
    "fav_no": u"NIE",
    "fav_label": u"Ulubione: %s",
    "meta_line": u"%s | %s | %s kbps | Ulubione: %s",
    "extra_line": u"WWW: %s\nPlik własnych stacji: %s",
    "removed_fav": u"Usunięto z ulubionych: %s",
    "added_fav": u"Dodano do ulubionych: %s",
    "status_prefix": u"Stan: %s",
    "search_station": u"Szukaj stacji",
    "no_keyboard": u"Brak klawiatury ekranowej w tym obrazie Enigma2.",
    "title_fmt": u"Tytuł: %s",
    "artist_fmt": u"Wykonawca: %s",
    "album_fmt": u"Album/Źródło: %s",
    "metadata_active": u"Metadane: aktywne (ICY/RDS ze streamu)",
    "metadata_missing": u"Metadane: brak w tym strumieniu lub image ich nie udostępnia",
    "metadata_network_active": u"Metadane: aktywne (Enigma2/sieć)",
    "metadata_source_service": u"Źródło: usługa Enigma2",
    "metadata_source_icy": u"Źródło: strumień ICY",
    "metadata_source_endpoint": u"Źródło: endpoint stacji",
    "metadata_source_hybrid": u"Źródło: ICY + endpoint",
    "details_title": u"Szczegóły",
    "details_text": u"NeoRadio Online %s\n\nNazwa: %s\nGatunek: %s\nKraj: %s\nBitrate: %s kbps\n\nOpis:\n%s\n\nURL:\n%s\n\nWWW:\n%s",
    "menu_title": u"NeoRadio - Menu",
    "menu_filter": u"Filtr: %s",
    "menu_clear_search": u"Wyczyść wyszukiwanie",
    "menu_search": u"Szukaj stacji",
    "menu_choose_filter": u"Wybierz filtr / bukiet stacji",
    "menu_station_language": u"Język stacji: %s",
    "filter_title": u"NeoRadio - filtry / bukiety",
    "choose_station_language": u"Wybierz język stacji",
    "station_language_set": u"język stacji = %s",
    "menu_keep": u"Przełącz: Odtwarzaj po wyjściu = %s",
    "menu_autoplay": u"Przełącz: Autoplay ostatniej stacji = %s",
    "yes": u"TAK",
    "no": u"NIE",
    "menu_country": u"Kraj główny: %s",
    "menu_lang": u"Język: %s",
    "menu_saver": u"Wygaszacz: %s",
    "menu_audio_theme": u"Motyw premium audio: %s",
    "menu_skin_theme": u"Skin interfejsu: %s",
    "menu_picons": u"Ścieżki piconów: %s",
    "menu_reload": u"Przeładuj listę stacji",
    "menu_github_url": u"URL aktualizacji GitHub: %s",
    "menu_github_check": u"Sprawdź / zainstaluj aktualizacje z GitHub",
    "menu_radiobrowser": u"Radio-Browser Online: wybierz kraj / pobierz stacje",
    "radiobrowser_country_title": u"Radio-Browser - wybierz kraj",
    "radiobrowser_country_item": u"%s - %d stacji",
    "radiobrowser_downloading": u"Pobieram stacje Radio-Browser dla %s...",
    "radiobrowser_done": u"Radio-Browser: %s pobrano, zapisano %d stacji",
    "radiobrowser_empty": u"Radio-Browser nie zwrócił stacji dla %s",
    "radiobrowser_fail": u"Błąd Radio-Browser: %s",
    "radiobrowser_clear": u"Wyczyść pobrane stacje Radio-Browser",
    "radiobrowser_cleared": u"Wyczyszczono cache Radio-Browser",
    "radiobrowser_busy": u"Operacja Radio-Browser już trwa.",
    "volume_status": u"Głośność: %s",
    "volume_muted": u"CISZA",
    "volume_missing": u"Regulacja głośności niedostępna",
    "menu_about": u"Informacje / strona projektu",
    "about_title": u"NeoRadio • projekt AIO",
    "about_version": u"Wersja: %s",
    "about_intro": u"Radio internetowe dla Enigma2 z Radio-Browser, ulubionymi, wyszukiwaniem, metadanymi RDS/ICY, piconami lokalnymi/SAT/IPTV i sterowaniem dźwiękiem.",
    "about_scan": u"Zeskanuj kod QR, aby odwiedzić stronę twórcy",
    "about_website": u"Strona: %s",
    "about_author": u"Autor: Paweł Pawełek",
    "about_close": u"Czerwony / OK: zamknij",
    "github_update_busy": u"Operacja aktualizacji już trwa.",
    "github_download_fail": u"Nie udało się bezpiecznie przygotować aktualizacji %s.\n\n%s",
    "no_keyboard_settings": u"Brak klawiatury ekranowej. Ścieżkę możesz też ustawić ręcznie w ustawieniach Enigma2.",
    "picon_paths_title": u"Ścieżki piconów (oddzielaj średnikiem ;)",
    "reloaded": u"lista stacji odświeżona",
    "about_text": u"NeoRadio Online %s\n\nNowoczesna wtyczka Enigma2 do radia internetowego.\nFunkcje:\n- radio internetowe\n- ulubione\n- wyszukiwanie i filtry\n- wybór kraju i języka stacji\n- picony z SAT/IPTV\n- metadane RDS/ICY\n- interfejs PL/EN\n- opcjonalny wygaszacz\n- obsługa aktualizacji z GitHub\n\nPliki konfiguracyjne:\n%s\n%s",
    "choose_country": u"Wybierz kraj główny",
    "country_set": u"kraj główny = %s",
    "country_all": u"kraj główny = wszystkie",
    "auto": u"Auto",
    "polish": u"Polski",
    "english": u"English",
    "choose_language": u"Wybierz język interfejsu",
    "lang_set": u"język = %s",
    "screensaver_off": u"Wyłączony",
    "screensaver_min": u"%s min",
    "choose_saver": u"Wybierz czas wygaszacza",
    "choose_audio_theme": u"Wybierz motyw premium audio",
    "choose_skin_theme": u"Wybierz skin interfejsu",
    "skin_default": u"Domyślny",
    "skin_retro": u"Retro radio",
    "skin_future": u"Radio przyszłości",
    "skin_theme_set": u"skin interfejsu = %s",
    "skin_reopen_hint": u"Skin został zapisany. Zamknij i uruchom ponownie NeoRadio, aby wczytać nowy wygląd.",
    "theme_dark_premium": u"Dark premium",
    "theme_blue_premium": u"Blue premium",
    "theme_set": u"motyw premium audio = %s",
    "saver_set": u"wygaszacz = %s",
    "saved_picons": u"zapisano własne ścieżki piconów",
    "auto_picons": u"włączono automatyczne szukanie piconów",
    "play_missing": u"Brak stacji do odtworzenia.",
    "play_resolve_fail": u"Nie udało się ustalić adresu strumienia dla tej stacji.",
    "playing": u"odtwarzanie - %s",
    "playlist_resolved": u"Metadane: odtwarzanie po rozwiązaniu playlisty (PLS/M3U/ASX)",
    "metadata_waiting": u"Metadane: oczekiwanie na ICY/RDS...",
    "github_not_set": u"URL aktualizacji GitHub nie jest jeszcze ustawiony.",
    "github_checking": u"Sprawdzanie aktualizacji GitHub...",
    "github_up_to_date": u"NeoRadio jest aktualne.",
    "github_new_version": u"Dostępna nowa wersja: %s",
    "github_install_prompt": u"Dostępna nowa wersja: %s\n\nLista zmian:\n%s\n\nPobrać i zainstalować teraz?",
    "github_installing": u"instalacja aktualizacji %s",
    "github_install_ok": u"Aktualizacja %s została zainstalowana.\n\nZrestartować teraz GUI Enigma2?",
    "github_install_fail": u"Aktualizacja %s nie powiodła się.\n\n%s",
    "github_missing_ipk": u"Manifest nie zawiera linku do pliku IPK.",
    "github_restarting": u"restart GUI Enigma2...",
    "github_restart_later": u"aktualizacja zainstalowana - zrestartuj GUI później",
    "github_error": u"Nie udało się sprawdzić aktualizacji GitHub.",
    "audio_title": u"Premium gałki audio   [0 motyw] [5 reset]",
    "audio_balance": u"Balans",
    "audio_treble": u"Wysokie",
    "audio_bass": u"Niskie",
    "audio_help": u"",
    "audio_balance_help": u"1 lewo   3 prawo",
    "audio_treble_help": u"4 mniej   6 więcej",
    "audio_bass_help": u"7 mniej   9 więcej",
    "audio_status": u"Audio: %s",
    "audio_reset_status": u"potencjometry audio wyzerowane",
    "screensaver_hint": u"Naciśnij dowolny klawisz, aby wrócić",
    "screensaver_title": u"Wygaszacz NeoRadio",
}

I18N['pl'].update({
    'sleep': u'Wyłącznik czasowy', 'sleep_off': u'Wyłączony', 'sleep_hint': u'8   Wyłącznik',
    'sleep_until': u'Koniec za %s', 'stopped': u'Radio zatrzymane', 'stop': u'Zatrzymaj radio',
    'locate': u'Pokaż słuchaną stację', 'start_hint': u'Wybierz stację i naciśnij OK',
    'save_failed': u'Nie zapisano zmian. Sprawdź wolne miejsce.',
    'playing': u'Gra   /   %s', 'resolving': u'Łączenie z %s',
    'play_failed': u'Nie udało się odtworzyć stacji. Naciśnij OK, aby spróbować ponownie.',
    'np_header': u'TERAZ GRA', 'np_wait': u'Oczekiwanie na dane utworu',
    'metadata_missing': u'Stacja nie podaje tytułu utworu',
    'metadata_active': u'Metadane ze strumienia', 'metadata_network_active': u'Metadane online',
    'red_exit': u'Wyjdź', 'green_play': u'Odtwórz', 'yellow_fav': u'Ulubione',
    'blue_filter': u'Filtry', 'menu_cfg': u'MENU   Opcje', 'info_details': u'INFO   Szczegóły',
    'stations_online': u'Stacje', 'station_desc_title': u'NA LIŚCIE', 'audio_title': u'DŹWIĘK',
    'help': u'5   Reset     0   Kolor', 'audio_help': u'5   Reset     0   Kolor',
    'audio_balance': u'Balans', 'audio_treble': u'Wysokie', 'audio_bass': u'Niskie',
    'audio_inactive': u'Zapisano ustawienie. Regulacja niedostępna na tym odbiorniku.',
    'balance_safe': u'Tryb bezpieczny zachowuje systemowy balans głośności.',
    'skin_default': u'Studio (domyślny)', 'theme_dark_premium': u'Miętowy', 'theme_blue_premium': u'Błękitny',
    'about_intro': u'Radio internetowe dla Enigma2. Wyszukuj stacje klawiszem 2, ustaw wyłącznik klawiszem 8 i wracaj do słuchanej stacji z MENU.',
    'github_missing_ipk': u'Brak zgodnej paczki, sumy SHA-256 lub menedżera pakietów.',
})
I18N['en'].update({
    'sleep': u'Sleep timer', 'sleep_off': u'Off', 'sleep_hint': u'8   Sleep timer',
    'sleep_until': u'Stop in %s', 'stopped': u'Radio stopped', 'stop': u'Stop radio',
    'locate': u'Find playing station', 'start_hint': u'Select a station and press OK',
    'save_failed': u'Could not save changes. Check free space.',
    'playing': u'Playing   /   %s', 'resolving': u'Connecting to %s',
    'play_failed': u'Could not play this station. Press OK to retry.',
    'np_header': u'NOW PLAYING', 'np_wait': u'Waiting for track information',
    'metadata_missing': u'No track information available',
    'metadata_active': u'Stream metadata', 'metadata_network_active': u'Online metadata',
    'red_exit': u'Exit', 'green_play': u'Play', 'yellow_fav': u'Favourites',
    'blue_filter': u'Filters', 'menu_cfg': u'MENU   Options', 'info_details': u'INFO   Details',
    'stations_online': u'Stations', 'station_desc_title': u'SELECTED', 'audio_title': u'SOUND',
    'help': u'5   Reset     0   Colour', 'audio_help': u'5   Reset     0   Colour',
    'audio_balance': u'Balance', 'audio_treble': u'Treble', 'audio_bass': u'Bass',
    'audio_inactive': u'Setting saved. Control unavailable on this receiver.',
    'balance_safe': u'Safe mode preserves the system volume balance.',
    'skin_default': u'Studio (default)', 'theme_dark_premium': u'Mint', 'theme_blue_premium': u'Blue',
    'about_intro': u'Internet radio for Enigma2. Press 2 to search, 8 to set a sleep timer and MENU to return to the playing station.',
    'github_missing_ipk': u'No compatible package, SHA-256 or package manager available.',
})


def detect_system_language():
    try:
        if language is not None and hasattr(language, 'getLanguage'):
            code = to_text(language.getLanguage()).lower()
            if code.startswith('pl'):
                return 'pl'
    except Exception:
        pass
    return 'en'



def detect_system_countrycode():
    raw = text_type("")
    try:
        if language is not None and hasattr(language, 'getLanguage'):
            raw = to_text(language.getLanguage()).strip()
    except Exception:
        raw = text_type("")
    lowered = raw.lower().replace('-', '_')
    try:
        parts = [x for x in lowered.split('_') if x]
        if len(parts) >= 2 and len(parts[1]) == 2:
            return parts[1].upper()
        if len(parts) >= 1:
            lang_code = parts[0]
        else:
            lang_code = get_active_language()
    except Exception:
        lang_code = get_active_language()
    mapping = {
        'pl': 'PL', 'en': 'GB', 'de': 'DE', 'fr': 'FR', 'it': 'IT', 'es': 'ES', 'pt': 'PT',
        'nl': 'NL', 'cs': 'CZ', 'sk': 'SK', 'hu': 'HU', 'ru': 'RU', 'uk': 'UA', 'be': 'BY',
        'ro': 'RO', 'bg': 'BG', 'hr': 'HR', 'sl': 'SI', 'sr': 'RS', 'lt': 'LT', 'lv': 'LV',
        'et': 'EE', 'el': 'GR', 'tr': 'TR', 'da': 'DK', 'sv': 'SE', 'no': 'NO', 'fi': 'FI',
        'ar': 'SA', 'he': 'IL', 'ja': 'JP', 'ko': 'KR', 'zh': 'CN'
    }
    return mapping.get(to_text(lang_code).lower(), 'PL')

def get_active_language():
    value = to_text(getattr(config.plugins.neoradio.ui_language, 'value', 'auto')).strip().lower()
    if value in ('pl', 'en'):
        return value
    return detect_system_language()


WEEKDAY_NAMES = {
    'en': [u'Monday', u'Tuesday', u'Wednesday', u'Thursday', u'Friday', u'Saturday', u'Sunday'],
    'pl': [u'poniedziałek', u'wtorek', u'środa', u'czwartek', u'piątek', u'sobota', u'niedziela'],
}

def localized_weekday_name(ts=None):
    if ts is None:
        ts = time.localtime()
    try:
        idx = int(time.strftime('%w', ts))
    except Exception:
        idx = 0
    # Python strftime %w => Sunday=0
    idx = (idx - 1) % 7
    lang = get_active_language()
    return WEEKDAY_NAMES.get(lang, WEEKDAY_NAMES['en'])[idx]


def format_ui_date(ts=None, with_weekday=True):
    if ts is None:
        ts = time.localtime()
    base = to_text(time.strftime('%d.%m.%Y', ts))
    if with_weekday:
        return u'%s  •  %s' % (base, localized_weekday_name(ts))
    return base


def format_ui_stamp(ts=None):
    if ts is None:
        ts = time.localtime()
    return to_text(time.strftime('%Y-%m-%d  %H:%M:%S', ts))

def tr(key, *args):
    lang = get_active_language()
    payload = I18N.get(lang, {}).get(key, I18N['en'].get(key, key))
    try:
        if args:
            return payload % args
    except Exception:
        pass
    return payload

def format_country_filter(country):
    country = to_text(country).strip()
    return tr('country_filter', country if country else tr('online'))

def format_genre_filter(genre):
    genre = to_text(genre).strip()
    return tr('genre_filter', genre if genre else tr('other'))

def format_language_filter(lang):
    lang = normalize_station_language(lang)
    return tr('language_filter', lang if lang else tr('other'))

def language_label(value):
    value = to_text(value).strip().lower()
    if value == 'pl':
        return tr('polish')
    if value == 'en':
        return tr('english')
    return tr('auto')

def get_screensaver_timeout_minutes():
    raw = to_text(getattr(config.plugins.neoradio.screensaver_timeout, 'value', '0')).strip()
    try:
        return max(0, int(raw))
    except Exception:
        return 0

def screensaver_timeout_label(value=None):
    minutes = get_screensaver_timeout_minutes() if value is None else int(value)
    if minutes <= 0:
        return tr('screensaver_off')
    return tr('screensaver_min', to_text(minutes))


def audio_theme_label(value=None):
    raw = to_text(getattr(config.plugins.neoradio.audio_theme, 'value', 'dark') if value is None else value).strip().lower()
    if raw == 'blue':
        return tr('theme_blue_premium')
    return tr('theme_dark_premium')


def skin_theme_label(value=None):
    raw = to_text(getattr(config.plugins.neoradio.skin_theme, 'value', 'default') if value is None else value).strip().lower()
    if raw == 'retro':
        return tr('skin_retro')
    if raw == 'future':
        return tr('skin_future')
    return tr('skin_default')


def get_skin_theme_value():
    raw = to_text(getattr(config.plugins.neoradio.skin_theme, 'value', 'default')).strip().lower()
    if raw not in ('default', 'retro', 'future'):
        raw = 'default'
    return raw


def parse_version_tuple(value):
    numbers = re.findall(r'\d+', to_text(value))
    if not numbers:
        return (0,)
    try:
        return tuple([int(x) for x in numbers[:6]])
    except Exception:
        return (0,)


def is_remote_version_newer(remote_version, local_version):
    return parse_version_tuple(remote_version) > parse_version_tuple(local_version)


def extract_manifest_ipk_url(info):
    for key in ('ipk', 'ipk_url', 'download', 'url'):
        value = to_text(info.get(key, u'')).strip()
        if value:
            return value
    return text_type('')


def fetch_playlist(url):
    request = Request(url, headers={"User-Agent": "NeoRadio/%s Enigma2" % PLUGIN_VERSION})
    handle = urlopen(request, timeout=6)
    try:
        # Some directories redirect a .pls link straight to a live stream.
        target = to_text(handle.geturl())
        content_type = to_text(handle.info().get("Content-Type", "")).split(";")[0].lower()
        if content_type in ("audio/mpeg", "audio/aac", "audio/aacp", "audio/ogg"):
            return u"#EXT-X-STREAM-INF", target
        return bytes_to_text(handle.read(65536)), target
    finally:
        handle.close()


def fetch_text_url(url, timeout=8):
    request = Request(url, headers={"User-Agent": "NeoRadio/%s Enigma2" % PLUGIN_VERSION})
    handle = urlopen(request, timeout=timeout)
    try:
        if urlparse(handle.geturl()).scheme.lower() != 'https':
            raise ValueError("manifest must use HTTPS")
        return bytes_to_text(handle.read(65535))
    finally:
        handle.close()


def download_url_to_file(url, target_path, timeout=25, max_bytes=UPDATE_MAX_BYTES):
    url = to_text(url).strip()
    parsed = urlparse(url)
    if to_text(parsed.scheme).lower() != 'https':
        raise Exception('update package must use HTTPS')
    request = Request(url, headers={"User-Agent": "NeoRadio/%s Enigma2" % PLUGIN_VERSION})
    response = None
    total = 0
    digest = hashlib.sha256()
    tmp_path = to_text(target_path) + u'.part'
    try:
        response = urlopen(request, timeout=timeout)
        if urlparse(response.geturl()).scheme.lower() != 'https':
            raise ValueError('update redirect must use HTTPS')
        with open(tmp_path, 'wb') as handle:
            while True:
                chunk = response.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > int(max_bytes):
                    raise Exception('update package too large')
                digest.update(chunk)
                handle.write(chunk)
            handle.flush()
            try:
                os.fsync(handle.fileno())
            except Exception:
                pass
        if total < 256:
            raise Exception('downloaded update package is too small')
        os.rename(tmp_path, target_path)
        return digest.hexdigest()
    finally:
        try:
            if response is not None:
                response.close()
        except Exception:
            pass
        try:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
        except Exception:
            pass


def read_ipk_control(path):
    """Read CONTROL/control from an ar-based IPK without executing external tools."""
    with open(path, 'rb') as handle:
        if handle.read(8) != b'!<arch>\n':
            raise Exception('invalid IPK/ar header')
        control_blob = None
        while True:
            header = handle.read(60)
            if not header:
                break
            if len(header) != 60 or header[58:60] != b'`\n':
                raise Exception('invalid IPK member header')
            name = bytes_to_text(header[:16]).strip().rstrip('/')
            try:
                size = int(bytes_to_text(header[48:58]).strip())
            except Exception:
                raise Exception('invalid IPK member size')
            if size < 0 or size > UPDATE_MAX_BYTES:
                raise Exception('invalid IPK member size')
            data = handle.read(size)
            if len(data) != size:
                raise Exception('truncated IPK member')
            if size % 2:
                handle.read(1)
            if name in ('control.tar.gz', 'control.tar'):
                control_blob = data
                break
        if control_blob is None:
            raise Exception('IPK has no control archive')
    mode = 'r:gz' if control_blob[:2] == b'\x1f\x8b' else 'r:'
    archive = tarfile.open(fileobj=io.BytesIO(control_blob), mode=mode)
    try:
        member = None
        for candidate in ('control', './control'):
            try:
                member = archive.getmember(candidate)
                break
            except Exception:
                pass
        if member is None:
            for item in archive.getmembers():
                if to_text(item.name).lstrip('./') == 'control':
                    member = item
                    break
        if member is None:
            raise Exception('IPK control file missing')
        fh = archive.extractfile(member)
        raw = fh.read() if fh is not None else b''
    finally:
        archive.close()
    fields = {}
    for line in bytes_to_text(raw).splitlines():
        if ':' not in line:
            continue
        key, value = line.split(':', 1)
        fields[to_text(key).strip()] = to_text(value).strip()
    return fields


def validate_update_ipk(path, expected_version=None, expected_sha256=None):
    if not os.path.exists(path):
        raise Exception('update package not found')
    size = os.path.getsize(path)
    if size < 256 or size > UPDATE_MAX_BYTES:
        raise Exception('invalid update package size')
    if not expected_sha256:
        raise ValueError('missing SHA-256')
    expected = to_text(expected_sha256).strip().lower()
    if len(expected) != 64:
        raise Exception('invalid SHA-256 in manifest')
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    if digest.hexdigest().lower() != expected:
        raise Exception('SHA-256 mismatch')
    fields = read_ipk_control(path)
    if fields.get('Package') != 'enigma2-plugin-extensions-neoradio':
        raise Exception('unexpected package name')
    version = to_text(fields.get('Version', '')).strip()
    if expected_version and version != to_text(expected_version).strip():
        raise Exception('package version does not match manifest')
    return fields


def select_package(info):
    for manager, suffix in (("opkg", "ipk"), ("dpkg", "deb")):
        executable = next((path for path in ("/usr/bin/"+manager, "/bin/"+manager, "/usr/sbin/"+manager)
                           if os.access(path, os.X_OK)), None)
        if not executable:
            continue
        if suffix == "ipk":
            url, digest = extract_manifest_ipk_url(info), info.get("sha256")
        else:
            url, digest = info.get("deb"), info.get("sha256_deb")
        url, digest = to_text(url).strip(), to_text(digest).strip()
        if not url.startswith("https://") or not re.match(r"^[0-9a-fA-F]{64}$", digest):
            return None
        return dict(manager=executable, suffix=suffix, url=url, sha256=digest, version=info["version"])
    return None


def remove_download(path):
    if path:
        try:
            if os.path.isfile(path):
                os.unlink(path)
            os.rmdir(os.path.dirname(path))
        except OSError:
            pass


def prepare_update(info):
    folder = tempfile.mkdtemp(prefix="neoradio-", dir="/tmp")
    path = os.path.join(folder, "package." + info["suffix"])
    try:
        download_url_to_file(info["url"], path, timeout=30)
        validate_update_ipk(path, info["version"], info["sha256"])
        return path
    except Exception:
        remove_download(path)
        raise


def shorten_text(value, limit):
    value = to_text(value).strip()
    if len(value) <= int(limit):
        return value
    return value[:max(0, int(limit) - 3)].rstrip() + u"..."


def safe_int(value, default=0):
    try:
        return int(to_text(value).strip())
    except Exception:
        return default


def bytes_to_text(payload):
    if payload is None:
        return text_type("")
    try:
        if isinstance(payload, binary_type):
            try:
                return payload.decode('utf-8')
            except Exception:
                return payload.decode('latin-1', 'ignore')
    except Exception:
        pass
    return to_text(payload)


def first_byte_value(payload):
    if payload is None:
        return 0
    try:
        if isinstance(payload, int):
            return int(payload)
    except Exception:
        pass
    try:
        return ord(payload[:1])
    except Exception:
        return 0


def read_exact_bytes(handle, size):
    size = max(0, safe_int(size, 0))
    if size <= 0:
        return b''
    chunks = []
    remaining = size
    while remaining > 0:
        chunk = handle.read(remaining)
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    if not chunks:
        return b''
    try:
        return b''.join(chunks)
    except Exception:
        output = b''
        for item in chunks:
            output += item
        return output


def parse_icy_metadata_blob(blob):
    text = bytes_to_text(blob).replace(u'\x00', u' ').strip()
    if not text:
        return {}
    result = {}
    for key, value in re.findall(r"([A-Za-z0-9_]+)='(.*?)'(?=;|$)", text, re.S):
        result[to_text(key).strip().lower()] = to_text(value).strip()
    if not result and u'StreamTitle=' in text:
        match = re.search(r"StreamTitle='([^']*)'", text)
        if match:
            result['streamtitle'] = to_text(match.group(1)).strip()
    return result


def split_artist_title(value):
    value = to_text(value).strip()
    if not value:
        return text_type(''), text_type('')
    separators = [u' - ', u' – ', u' — ', u' | ']
    for sep in separators:
        if sep in value:
            left, right = value.split(sep, 1)
            left = left.strip()
            right = right.strip()
            if left and right:
                return left, right
    return text_type(''), value


def extract_nested_value(data, key_path):
    key_path = to_text(key_path).strip()
    if not key_path or data is None:
        return text_type('')
    current = data
    for part in [p for p in key_path.split('.') if p]:
        if isinstance(current, dict):
            if part in current:
                current = current.get(part)
                continue
            lowered = {}
            try:
                lowered = dict((to_text(k).lower(), v) for k, v in current.items())
            except Exception:
                lowered = {}
            current = lowered.get(part.lower())
        elif isinstance(current, list):
            idx = safe_int(part, -1)
            if idx < 0 or idx >= len(current):
                return text_type('')
            current = current[idx]
        else:
            return text_type('')
    if isinstance(current, (dict, list)):
        try:
            return to_text(json.dumps(current, ensure_ascii=False))
        except Exception:
            return text_type('')
    return to_text(current).strip()


def first_present_value(data, keys):
    for key in keys:
        value = extract_nested_value(data, key)
        if value:
            return value
    return text_type('')


def open_stream_request(url, timeout=NETWORK_META_TIMEOUT):
    if socket is None:
        raise Exception('socket unavailable')
    if not radio.is_http(url):
        raise ValueError("invalid ICY URL")
    parsed = urlparse(to_text(url))
    scheme = to_text(parsed.scheme or 'http').lower()
    host = to_text(parsed.hostname or '')
    if not host:
        raise Exception('missing host')
    port = parsed.port or (443 if scheme == 'https' else 80)
    path = to_text(parsed.path or '/')
    if parsed.query:
        path += '?' + to_text(parsed.query)
    sock = socket.create_connection((host, port), timeout)
    try:
        if scheme == 'https':
            if ssl is None:
                raise Exception('ssl unavailable')
            context = ssl.create_default_context()
            sock = context.wrap_socket(sock, server_hostname=host)
        request = (
            'GET %s HTTP/1.0\r\n'
            'Host: %s\r\n'
            'User-Agent: NeoRadio/%s\r\n'
            'Icy-MetaData: 1\r\n'
            'Accept: */*\r\n'
            'Connection: close\r\n\r\n'
        ) % (path, parsed.netloc.rsplit("@", 1)[-1], PLUGIN_VERSION)
        try:
            sock.sendall(request.encode('utf-8'))
        except Exception:
            sock.sendall(binary_type(request))
        handle = sock.makefile('rb')
        status_line = bytes_to_text(handle.readline(8192)).strip()
        headers = {}
        for _ in range(100):
            raw_line = handle.readline(8192)
            if not raw_line or raw_line in (b'\r\n', b'\n'):
                break
            line = bytes_to_text(raw_line).strip()
            if ':' not in line:
                continue
            key, value = line.split(':', 1)
            headers[to_text(key).strip().lower()] = to_text(value).strip()
        return sock, handle, status_line, headers
    except Exception:
        try:
            sock.close()
        except Exception:
            pass
        raise


def parse_status_code(status_line):
    match = re.search(r'(\d{3})', to_text(status_line))
    if match:
        return safe_int(match.group(1), 0)
    return 0


def fetch_icy_stream_metadata(url, timeout=NETWORK_META_TIMEOUT, redirects=2):
    current_url = to_text(url).strip()
    attempt = 0
    while current_url and attempt <= redirects:
        attempt += 1
        sock = None
        handle = None
        try:
            sock, handle, status_line, headers = open_stream_request(current_url, timeout=timeout)
            status_code = parse_status_code(status_line)
            if status_code in (301, 302, 303, 307, 308):
                redirect_url = to_text(headers.get('location', '')).strip()
                if redirect_url:
                    current_url = urljoin(current_url, redirect_url)
                    try:
                        handle.close()
                    except Exception:
                        pass
                    try:
                        sock.close()
                    except Exception:
                        pass
                    continue
            if status_code != 200:
                raise ValueError("unexpected ICY response")
            meta = {
                'source_kind': 'icy',
                'stream_name': to_text(headers.get('icy-name', '')).strip(),
                'stream_description': to_text(headers.get('icy-description', '')).strip(),
                'stream_genre': to_text(headers.get('icy-genre', '')).strip(),
                'stream_homepage': to_text(headers.get('icy-url', '')).strip(),
                'stream_bitrate': to_text(headers.get('icy-br', '')).strip(),
                'metaint': safe_int(headers.get('icy-metaint', '0'), 0),
                'stream_url': current_url,
            }
            metaint = meta.get('metaint', 0)
            if metaint > 0 and metaint <= NETWORK_META_READ_LIMIT:
                read_exact_bytes(handle, metaint)
                size_byte = handle.read(1)
                block_len = first_byte_value(size_byte) * 16
                if block_len > 0 and block_len <= NETWORK_META_READ_LIMIT:
                    payload = parse_icy_metadata_blob(read_exact_bytes(handle, block_len))
                    raw_title = to_text(payload.get('streamtitle', '')).strip()
                    raw_url = to_text(payload.get('streamurl', '')).strip()
                    if raw_title:
                        artist, title = split_artist_title(raw_title)
                        meta['raw_title'] = raw_title
                        meta['radio_text'] = raw_title
                        meta['title'] = title or raw_title
                        meta['artist'] = artist
                    if raw_url:
                        meta['info_url'] = raw_url
            try:
                handle.close()
            except Exception:
                pass
            try:
                sock.close()
            except Exception:
                pass
            if meta.get('title') or meta.get('radio_text') or meta.get('stream_name') or meta.get('stream_description'):
                return meta
            return None
        except Exception:
            try:
                if handle is not None:
                    handle.close()
            except Exception:
                pass
            try:
                if sock is not None:
                    sock.close()
            except Exception:
                pass
            return None
    return None


def fetch_station_endpoint_metadata(station, timeout=NETWORK_META_TIMEOUT):
    if not station:
        return None
    metadata_url = to_text(station.get('metadata_url', '')).strip()
    if not metadata_url:
        return None
    try:
        request = Request(metadata_url, headers={'User-Agent': 'NeoRadio/%s' % PLUGIN_VERSION, 'Accept': 'application/json,text/plain,*/*'})
        handle = urlopen(request, timeout=timeout)
        payload = handle.read(65535)
        content_type = to_text(handle.info().get('Content-Type', '')).lower()
        try:
            handle.close()
        except Exception:
            pass
    except Exception:
        return None
    metadata_type = to_text(station.get('metadata_type', 'auto')).strip().lower()
    text_payload = bytes_to_text(payload).strip()
    info = {
        'source_kind': 'endpoint',
        'stream_url': metadata_url,
    }
    if metadata_type in ('json', 'auto') or 'json' in content_type:
        try:
            data = json.loads(text_payload)
            title = extract_nested_value(data, station.get('metadata_title_key', '')) or first_present_value(data, ['title', 'song.title', 'song.name', 'song', 'now_playing.song.title', 'now_playing.song.text', 'now_playing.title', 'currentSong.title', 'current.title'])
            artist = extract_nested_value(data, station.get('metadata_artist_key', '')) or first_present_value(data, ['artist', 'song.artist', 'now_playing.song.artist', 'currentSong.artist', 'current.artist'])
            album = extract_nested_value(data, station.get('metadata_album_key', '')) or first_present_value(data, ['album', 'song.album', 'now_playing.song.album', 'currentSong.album'])
            radio_text = extract_nested_value(data, station.get('metadata_text_key', '')) or first_present_value(data, ['text', 'radio_text', 'now_playing.song.text', 'song.text', 'message'])
            program = extract_nested_value(data, station.get('metadata_program_key', '')) or first_present_value(data, ['program', 'show', 'audycja', 'current_show', 'now_playing.show'])
            cover_url = extract_nested_value(data, station.get('metadata_cover_key', '')) or first_present_value(data, ['art', 'artwork', 'cover', 'cover_url', 'image', 'song.art'])
            if title:
                info['title'] = title
            if artist:
                info['artist'] = artist
            if album:
                info['album'] = album
            if radio_text:
                info['radio_text'] = radio_text
            if program:
                info['program'] = program
            if cover_url:
                info['cover_url'] = cover_url
            if info.get('title') or info.get('artist') or info.get('program') or info.get('radio_text'):
                return info
        except Exception:
            pass
    cleaned = re.sub(r'\s+', ' ', text_payload).strip()
    if cleaned:
        artist, title = split_artist_title(cleaned)
        info['raw_title'] = cleaned
        info['radio_text'] = cleaned
        info['title'] = title or cleaned
        if artist:
            info['artist'] = artist
        return info
    return None


def merge_metadata_payloads(primary, secondary):
    primary = dict(primary or {})
    secondary = dict(secondary or {})
    merged = {}
    for key in set(list(primary.keys()) + list(secondary.keys())):
        merged[key] = primary.get(key) or secondary.get(key)
    return merged


def fetch_station_network_metadata(station, stream_url):
    endpoint_meta = fetch_station_endpoint_metadata(station, timeout=NETWORK_META_TIMEOUT) or {}
    icy_meta = fetch_icy_stream_metadata(stream_url, timeout=NETWORK_META_TIMEOUT) or {}
    if endpoint_meta and icy_meta:
        merged = merge_metadata_payloads(endpoint_meta, icy_meta)
        merged['source_kind'] = 'hybrid'
        return merged
    if endpoint_meta:
        return endpoint_meta
    if icy_meta:
        return icy_meta
    return None


def service_ref_to_picon_key(service_ref):
    ref = to_text(service_ref).strip()
    if not ref:
        return text_type("")
    ref = ref.split('::', 1)[0].split('#', 1)[0].strip()
    ref = ref.replace(':', '_').strip('_')
    return ref


def image_size_tuple(path):
    try:
        # PNG dimensions are available even on receivers without python3-pillow.
        with open(path, "rb") as handle:
            header = handle.read(24)
        if header.startswith(b"\x89PNG\r\n\x1a\n") and len(header) == 24:
            import struct
            return struct.unpack(">II", header[16:24])
        if Image is not None:
            with Image.open(path) as img:
                return img.size
        return (0, 0)
    except Exception:
        return (0, 0)


def is_usable_picon_image(path):
    width, height = image_size_tuple(path)
    if width <= 0 or height <= 0:
        return True
    ratio = float(width) / float(height)
    # Radio-Browser often provides favicons (16x16/32x32) or very wide station logos.
    # Do not reject valid radio logos only because they are not classic SAT picons.
    if ratio > 8.0 or ratio < 0.12:
        return False
    if width < 12 or height < 12:
        return False
    if width > 3000 or height > 3000:
        return False
    return True


def get_skin(theme=None):
    from .skin_layouts import create_theme_skin
    theme = theme or get_skin_theme_value()
    fhd = getDesktop(0).size().width() >= 1920
    if theme in ("future", "retro"):
        filename = 'skin_%s_%s.png' % (theme, 'fhd' if fhd else 'hd')
        if not os.path.isfile(os.path.join(SKIN_ASSET_DIR, filename)):
            theme = "default"
    return create_theme_skin(theme, fhd, SKIN_ASSET_DIR)


class SingleLine(Label):
    """Ellipsize using the current Enigma2 skin font when metrics are available."""
    def setText(self, text):
        text = to_text(text)
        instance = getattr(self, 'instance', None)
        if instance is not None:
            if getattr(self, '_last_text', None) == text:
                return
            self._last_text = text
            try:
                def measure(candidate):
                    instance.setText(candidate)
                    return instance.calculateSize().width()
                text = radio.fit_text(text, instance.size().width() - 3, measure)
            except Exception:
                text = u" ".join(text[:512].split())
        Label.setText(self, text)
        if instance is not None:
            instance.setText(text)


def get_about_skin():
    width = getDesktop(0).size().width()
    if width >= 1920:
        return """
        <screen name="NeoRadioAbout" position="center,center" size="1120,650" title="NeoRadio" backgroundColor="#0008121f">
            <eLabel position="0,0" size="1120,86" backgroundColor="#00101f35" />
            <eLabel position="34,112" size="650,430" backgroundColor="#000d1829" />
            <eLabel position="712,112" size="374,430" backgroundColor="#00101f35" />
            <eLabel position="0,584" size="1120,66" backgroundColor="#00101f35" />
            <widget name="title" position="38,20" size="650,46" font="Regular;38" foregroundColor="#00ffffff" backgroundColor="#00101f35" transparent="0" />
            <widget name="version" position="760,24" size="300,36" font="Regular;27" foregroundColor="#0065c4ff" backgroundColor="#00101f35" halign="right" transparent="0" />
            <widget name="intro" position="62,146" size="590,180" font="Regular;27" foregroundColor="#00edf2fa" backgroundColor="#000d1829" transparent="0" />
            <widget name="author" position="62,354" size="590,34" font="Regular;26" foregroundColor="#00ffd27d" backgroundColor="#000d1829" transparent="0" />
            <widget name="website" position="62,402" size="590,72" font="Regular;23" foregroundColor="#008fd3ff" backgroundColor="#000d1829" transparent="0" />
            <widget name="scan" position="62,486" size="590,40" font="Regular;23" foregroundColor="#00b5bfd1" backgroundColor="#000d1829" transparent="0" />
            <widget name="qr" position="754,146" size="290,290" alphatest="blend" />
            <widget name="qr_hint" position="740,456" size="318,62" font="Regular;23" foregroundColor="#00ffffff" backgroundColor="#00101f35" halign="center" transparent="0" />
            <widget name="close_hint" position="38,600" size="1040,34" font="Regular;25" foregroundColor="#00ffffff" backgroundColor="#00101f35" halign="center" transparent="0" />
        </screen>
        """
    return """
    <screen name="NeoRadioAbout" position="center,center" size="820,470" title="NeoRadio" backgroundColor="#0008121f">
        <eLabel position="0,0" size="820,62" backgroundColor="#00101f35" />
        <eLabel position="24,80" size="472,320" backgroundColor="#000d1829" />
        <eLabel position="514,80" size="282,320" backgroundColor="#00101f35" />
        <eLabel position="0,420" size="820,50" backgroundColor="#00101f35" />
        <widget name="title" position="26,14" size="470,34" font="Regular;28" foregroundColor="#00ffffff" backgroundColor="#00101f35" transparent="0" />
        <widget name="version" position="540,16" size="240,30" font="Regular;22" foregroundColor="#0065c4ff" backgroundColor="#00101f35" halign="right" transparent="0" />
        <widget name="intro" position="42,104" size="430,120" font="Regular;20" foregroundColor="#00edf2fa" backgroundColor="#000d1829" transparent="0" />
        <widget name="author" position="42,246" size="430,26" font="Regular;20" foregroundColor="#00ffd27d" backgroundColor="#000d1829" transparent="0" />
        <widget name="website" position="42,282" size="430,52" font="Regular;18" foregroundColor="#008fd3ff" backgroundColor="#000d1829" transparent="0" />
        <widget name="scan" position="42,346" size="430,36" font="Regular;18" foregroundColor="#00b5bfd1" backgroundColor="#000d1829" transparent="0" />
        <widget name="qr" position="552,110" size="208,208" alphatest="blend" />
        <widget name="qr_hint" position="534,330" size="244,54" font="Regular;18" foregroundColor="#00ffffff" backgroundColor="#00101f35" halign="center" transparent="0" />
        <widget name="close_hint" position="28,432" size="764,28" font="Regular;19" foregroundColor="#00ffffff" backgroundColor="#00101f35" halign="center" transparent="0" />
    </screen>
    """


class NeoRadioAbout(Screen):
    skin = get_about_skin()

    def __init__(self, session):
        Screen.__init__(self, session)
        self.setTitle(tr('about_title'))
        self['title'] = Label(tr('about_title'))
        self['version'] = Label(tr('about_version', PLUGIN_VERSION))
        self['intro'] = Label(tr('about_intro'))
        self['author'] = Label(tr('about_author'))
        self['website'] = Label(tr('about_website', PROJECT_URL))
        self['scan'] = Label(tr('about_scan'))
        self['qr_hint'] = Label(tr('about_scan'))
        self['close_hint'] = Label(tr('about_close'))
        self['qr'] = Pixmap()
        self['actions'] = ActionMap(['OkCancelActions', 'ColorActions'], {
            'ok': self.close,
            'cancel': self.close,
            'red': self.close,
        }, -1)
        self.onLayoutFinish.append(self.load_qr)

    def load_qr(self):
        try:
            if os.path.exists(PROJECT_QR):
                try:
                    self['qr'].instance.setScale(1)
                except Exception:
                    pass
                self['qr'].instance.setPixmapFromFile(PROJECT_QR)
        except Exception:
            pass



# The legacy standalone NeoRadioSaver class was removed in 3.0.0.
# The active screensaver is the lightweight overlay managed by NeoRadioMain.

_kept_service = None


def same_service(a, b):
    if a is None or b is None:
        return False
    try:
        return a.toString() == b.toString()
    except Exception:
        return a == b


class NeoRadioMain(Screen):
    skin = ""

    def __init__(self, session):
        self.theme = get_skin_theme_value()
        self.skin = get_skin(self.theme)
        if '<ePixmap' not in self.skin:
            self.theme = "default"
        Screen.__init__(self, session)
        self.session = session
        self.setTitle(PLUGIN_TITLE)
        self.is_fhd = getDesktop(0).size().width() >= 1920
        self.ui_width = 1680 if self.is_fhd else 1180
        self.ui_height = 940 if self.is_fhd else 660
        self.base_stations = load_stations()
        self.favorites = load_favorites()
        self.current_filter = text_type("")
        self.search_term = text_type("")
        self.filtered_stations = []
        self.previous_service = self.session.nav.getCurrentlyPlayingServiceReference()
        self.current_service = None
        self.started_at = None
        self.sleep_deadline = None
        self.closed_radio = False
        self.refreshing = False
        self.play_id = 0
        self.resolver = None
        self.pending_play = None
        self.play_result = None
        self.pixmap_paths = {}
        self.pixmap_boxes = {}
        self.current_cover_path = DEFAULT_COVER
        self.current_picon_path = DEFAULT_PICON
        self.last_meta_blob = text_type("")
        self.picon_cache = {}
        self.picon_dir_cache = None
        self.bouquet_picon_name_map = None
        self.bouquet_service_map = None
        self.playing_station_data = None
        self.playing_url = None
        self.silenced = False
        self.service_problem = None
        self.pending_start = None
        self.remote_picon_cache = {}
        self.remote_picon_discovery_cache = {}
        self.remote_picon_worker_id = 0
        self.remote_picon_jobs = {}
        self.github_console = None
        self.github_update_info = {}
        self.github_update_running = False
        self.github_update_result = None
        self.github_update_error = None
        self.github_check_running = False
        self.github_check_result = None
        self.github_check_error = None
        self.network_meta = {}
        self.network_meta_worker_id = 0
        self.network_result = None
        self.network_meta_last_update = 0
        self.saver_visible = False
        self.saver_clock_x = 0
        self.saver_clock_y = 0
        self.saver_dx = 18 if self.is_fhd else 12
        self.saver_dy = 14 if self.is_fhd else 10
        self.audio_balance_value = self.get_config_audio_value("audio_balance", 0)
        self.audio_treble_value = self.get_config_audio_value("audio_treble", 0)
        self.audio_bass_value = self.get_config_audio_value("audio_bass", 0)
        self.volume_display_state = None
        self.audio_master_volume = None
        self.audio_initialized = False
        self.audio_last_left = None
        self.audio_last_right = None
        # Register only components that actually exist in this skin.
        for name in re.findall(r'<widget [^>]*?name="([^"]+)"', self.skin):
            if name in ("cover", "picon", "saver_picon"):
                self[name] = Pixmap()
            elif name == "station_list":
                self[name] = MenuList([])
            elif name.endswith("_card"):
                self[name] = ProgressBar()
            else:
                self[name] = SingleLine(u"")

        try:
            self["station_list"].onSelectionChanged.append(self.on_selection_changed)
        except Exception:
            pass

        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions", "DirectionActions", "MenuActions", "InfobarActions", "InfobarEPGActions", "InfoActions", "NumberActions", "VolumeActions", "GlobalActions"],
            {
                "ok": self.play_current,
                "cancel": self.close_plugin,
                "red": self.close_plugin,
                "green": self.play_current,
                "yellow": self.toggle_favorite,
                "blue": self.open_filter_menu,
                "menu": self.open_main_menu,
                # INFO differs between Enigma2 images. Keep all common aliases
                # on one handler so OpenATV/OpenPLi and older images behave alike.
                "showEventInfo": self.show_details,
                "info": self.show_details,
                "InfoPressed": self.show_details,
                "IPressed": self.show_details,
                "up": self.move_up,
                "down": self.move_down,
                "left": self.page_up,
                "right": self.page_down,
                "2": self.open_search,
                "8": self.choose_sleep,
                "1": self.audio_balance_left,
                "3": self.audio_balance_right,
                "4": self.audio_treble_down,
                "6": self.audio_treble_up,
                "7": self.audio_bass_down,
                "9": self.audio_bass_up,
                "0": self.audio_toggle_theme_shortcut,
                "5": self.audio_reset,
                "volumeUp": self.volume_up,
                "volumeDown": self.volume_down,
                "volumeMute": self.volume_mute,
                # The repeated key events carry the individual steps. Do not let
                # a long press turn on acceleration in the global TV keymap.
                "volumeUpLong": self.volume_key_boundary,
                "volumeDownLong": self.volume_key_boundary,
                "volumeUpStop": self.volume_key_boundary,
                "volumeDownStop": self.volume_key_boundary,
            },
            -1,
        )

        self.timer = eTimer()
        try:
            self.timer.callback.append(self.on_timer)
        except Exception:
            self.timer_conn = self.timer.timeout.connect(self.on_timer)
        self.saver_timer = eTimer()
        try:
            self.saver_timer.callback.append(self.on_screensaver_timeout)
        except Exception:
            self.saver_timer_conn = self.saver_timer.timeout.connect(self.on_screensaver_timeout)
        self.play_timer = eTimer()
        try:
            self.play_timer.callback.append(self.poll_playlist)
        except Exception:
            self.play_timer_conn = self.play_timer.timeout.connect(self.poll_playlist)
        self.rb_auto_timer = eTimer()
        try:
            self.rb_auto_timer.callback.append(self.on_radio_browser_auto_timer)
        except Exception:
            self.rb_auto_timer_conn = self.rb_auto_timer.timeout.connect(self.on_radio_browser_auto_timer)
        self.rb_manual_timer = eTimer()
        try:
            self.rb_manual_timer.callback.append(self.on_radio_browser_manual_timer)
        except Exception:
            self.rb_manual_timer_conn = self.rb_manual_timer.timeout.connect(self.on_radio_browser_manual_timer)
        self.remote_picon_timer = eTimer()
        try:
            self.remote_picon_timer.callback.append(self.on_remote_picon_timer)
        except Exception:
            self.remote_picon_timer_conn = self.remote_picon_timer.timeout.connect(self.on_remote_picon_timer)
        self.github_update_timer = eTimer()
        try:
            self.github_update_timer.callback.append(self.on_github_update_timer)
        except Exception:
            self.github_update_timer_conn = self.github_update_timer.timeout.connect(self.on_github_update_timer)
        self.github_check_timer = eTimer()
        try:
            self.github_check_timer.callback.append(self.on_github_check_timer)
        except Exception:
            self.github_check_timer_conn = self.github_check_timer.timeout.connect(self.on_github_check_timer)
        self.rb_auto_running = False
        self.rb_auto_result = None
        self.rb_auto_error = None
        self.rb_auto_code = text_type("")
        self.rb_manual_running = False
        self.rb_manual_mode = text_type("")
        self.rb_manual_code = text_type("")
        self.rb_manual_result = None
        self.rb_manual_error = None
        self.last_activity_ts = time.time()
        self.saver_open = False
        self.saver_deadline = 0
        if iPlayableService is not None and hasattr(self.session.nav, "event"):
            self.session.nav.event.append(self.playback_event)
        self.onClose.append(self.shutdown)
        self.onLayoutFinish.append(self.on_layout_ready)
        self.apply_language()

    def reset_network_metadata(self):
        self.network_meta_worker_id += 1
        self.service_metadata_at = None
        self.network_result = None
        self.network_meta = {}
        self.network_meta_last_update = 0

    def start_network_metadata_worker(self, station, stream_url):
        self.reset_network_metadata()
        if threading is None:
            return
        worker_id = self.network_meta_worker_id
        safe_station = dict(station or {})
        safe_stream_url = to_text(stream_url).strip()
        if not safe_stream_url:
            return
        try:
            worker = threading.Thread(target=self.network_metadata_worker, args=(worker_id, safe_station, safe_stream_url))
            worker.setDaemon(True)
            worker.start()
        except Exception:
            pass

    def network_metadata_worker(self, worker_id, station, stream_url):
        # Give native playback a chance to deliver tags before opening another stream.
        time.sleep(2)
        while getattr(self, "network_meta_worker_id", -1) == worker_id:
            try:
                if self.service_metadata_at and now() - self.service_metadata_at < 5:
                    payload = {}
                else:
                    payload = fetch_station_network_metadata(station, stream_url)
            except Exception:
                payload = {}
            if getattr(self, "network_meta_worker_id", -1) != worker_id:
                return
            if payload:
                payload['updated_at'] = format_ui_stamp()
                self.network_result = (worker_id, now(), payload)
            sleep_left = NETWORK_META_POLL_SECS
            while sleep_left > 0:
                if getattr(self, "network_meta_worker_id", -1) != worker_id:
                    return
                time.sleep(1)
                sleep_left -= 1


    def radio_browser_cache_has_stations(self):
        try:
            data = load_json_file(RADIO_BROWSER_STATIONS_FILE, [])
            return bool(data)
        except Exception:
            return False

    def start_radio_browser_default_autoload(self, force=False):
        if not RADIO_BROWSER_AUTO_ON_EMPTY and not force:
            return
        if self.rb_auto_running or self.rb_manual_running:
            return
        if self.radio_browser_cache_has_stations() and not force:
            return
        code = detect_system_countrycode()
        if not code:
            code = 'PL'
        self.rb_auto_code = code
        self.rb_auto_result = None
        self.rb_auto_error = None
        try:
            self["status_label"].setText(tr("status_prefix", tr("radiobrowser_downloading", code)))
        except Exception:
            pass
        if threading is None:
            try:
                stations = radio_browser_fetch_stations(code, safe_int(getattr(config.plugins.neoradio.radio_browser_limit, 'value', RADIO_BROWSER_DEFAULT_LIMIT), RADIO_BROWSER_DEFAULT_LIMIT))
                self.finish_radio_browser_autoload(code, stations, None)
            except Exception as e:
                self.finish_radio_browser_autoload(code, None, e)
            return
        self.rb_auto_running = True
        try:
            worker = threading.Thread(target=self.radio_browser_auto_worker, args=(code,))
            worker.setDaemon(True)
            worker.start()
            self.rb_auto_timer.start(700)
        except Exception as e:
            self.rb_auto_running = False
            self.finish_radio_browser_autoload(code, None, e)

    def radio_browser_auto_worker(self, code):
        try:
            limit = safe_int(getattr(config.plugins.neoradio.radio_browser_limit, 'value', RADIO_BROWSER_DEFAULT_LIMIT), RADIO_BROWSER_DEFAULT_LIMIT)
            self.rb_auto_result = radio_browser_fetch_stations(code, limit)
            self.rb_auto_error = None
        except Exception as e:
            self.rb_auto_result = None
            self.rb_auto_error = e

    def on_radio_browser_auto_timer(self):
        if not self.rb_auto_running:
            try:
                self.rb_auto_timer.stop()
            except Exception:
                pass
            return
        if self.rb_auto_result is None and self.rb_auto_error is None:
            return
        try:
            self.rb_auto_timer.stop()
        except Exception:
            pass
        self.rb_auto_running = False
        self.finish_radio_browser_autoload(self.rb_auto_code, self.rb_auto_result, self.rb_auto_error)

    def finish_radio_browser_autoload(self, code, stations, error=None):
        if error is not None:
            try:
                self["status_label"].setText(tr("status_prefix", tr("radiobrowser_fail", shorten_text(to_text(error), 120))))
            except Exception:
                pass
            return
        if not stations:
            try:
                self["status_label"].setText(tr("status_prefix", tr("radiobrowser_empty", code)))
            except Exception:
                pass
            return
        save_json_file(RADIO_BROWSER_STATIONS_FILE, stations)
        try:
            config.plugins.neoradio.radio_browser_countrycode.value = code
            config.plugins.neoradio.radio_browser_countrycode.save()
            configfile.save()
        except Exception:
            pass
        selected = self.get_current_station() or {}
        self.clear_picon_cache()
        self.base_stations = load_stations()
        self.refresh_list(select_url=selected.get("url"))
        try:
            self["status_label"].setText(tr("playing", self.playing_station_data["name"]) if self.playing_station_data
                                         else tr("radiobrowser_done", code, len(stations)))
        except Exception:
            pass

    def on_layout_ready(self):
        self.touch_activity()
        self.prepare_pixmaps()
        self.setup_screensaver_overlay()
        self.apply_language()
        self.current_filter = self.get_start_filter()
        settings = config.plugins.neoradio
        name, url = to_text(settings.last_station.value), to_text(settings.last_url.value)
        self.refresh_list(select_name=name, select_url=url)
        self.timer.start(1000)
        self.on_timer()
        self.start_radio_browser_default_autoload(force=False)
        global _kept_service
        kept, _kept_service = _kept_service, None
        if kept and same_service(self.previous_service, kept[0]):
            self.current_service, self.previous_service, self.playing_station_data, self.playing_url, self.started_at = kept
            self.refresh_playing()
            return
        station = self.get_current_station()
        if settings.autoplay_last.value and station:
            if (url and normalize_stream_url_key(station["url"]) == normalize_stream_url_key(url)) or (
                    not url and name and name == station["name"]):
                self.play_current()

    def optional_label(self, name, value):
        if name in self:
            self[name].setText(value)

    def apply_language(self):
        self.refresh_volume(force=True)
        self["list_title"].setText(tr('stations_online'))
        self.optional_label("header_title", u"NeoRadio")
        credit = u"%s    /    Paweł Pawełek    /    AIO Team" % PLUGIN_VERSION
        self["credits_footer"].setText(credit if self.theme == "default" else u"NeoRadio " + credit)
        self["spectrum_label"].setText(u"")
        self["sleep_label"].setText(tr("sleep_hint"))
        self["status_label"].setText(tr("start_hint"))
        self.optional_label("audio_title", tr('audio_title'))
        self["audio_balance_title"].setText(tr('audio_balance'))
        self["audio_balance_help"].setText(tr('audio_balance_help'))
        self["audio_treble_title"].setText(tr('audio_treble'))
        self["audio_treble_help"].setText(tr('audio_treble_help'))
        self["audio_bass_title"].setText(tr('audio_bass'))
        self["audio_bass_help"].setText(tr('audio_bass_help'))
        self.optional_label("audio_help", tr('audio_help'))
        self.update_audio_controls_labels()
        self["station_desc_title"].setText(tr('station_desc_title'))
        self.optional_label("np_header", tr("np_header"))
        self["np_title"].setText(tr("start_hint"))
        self["np_artist"].setText(u"")
        self.optional_label("np_album", u"")
        self["np_status"].setText(u"")
        self.last_meta_blob = None
        self["key_red"].setText(tr('red_exit'))
        self["key_green"].setText(tr('green_play'))
        self["key_yellow"].setText(tr('yellow_fav'))
        self["key_blue"].setText(tr('blue_filter'))
        self["key_menu"].setText(tr('menu_cfg'))
        self["key_info"].setText(tr('info_details'))
        self["picon_large_title"].setText((self.playing_station_data or {}).get("name") or u"NeoRadio")

    def setup_screensaver_overlay(self):
        for widget_name in ("saver_bg", "saver_clock", "saver_date", "saver_station", "saver_hint", "saver_picon"):
            try:
                self[widget_name].hide()
            except Exception:
                pass
        try:
            self["saver_picon"].instance.setScale(1)
        except Exception:
            pass

    def hide_screensaver_overlay(self):
        self.saver_visible = False
        for widget_name in ("saver_bg", "saver_clock", "saver_date", "saver_station", "saver_hint", "saver_picon"):
            try:
                self[widget_name].hide()
            except Exception:
                pass

    def show_screensaver_overlay(self):
        self.saver_visible = True
        self.saver_clock_x = 140 if self.is_fhd else 80
        self.saver_clock_y = 120 if self.is_fhd else 70
        self.saver_dx = abs(self.saver_dx) or (18 if self.is_fhd else 12)
        self.saver_dy = abs(self.saver_dy) or (14 if self.is_fhd else 10)
        for widget_name in ("saver_bg", "saver_clock", "saver_date", "saver_station", "saver_hint", "saver_picon"):
            try:
                self[widget_name].show()
            except Exception:
                pass
        self.update_screensaver_overlay(reset=True)

    def move_widget_to(self, widget_name, x, y):
        try:
            self[widget_name].instance.move(ePoint(int(x), int(y)))
        except Exception:
            pass

    def update_screensaver_overlay(self, reset=False):
        if not self.saver_visible:
            return
        scale = 1.0 if self.is_fhd else 1180.0 / 1680
        # The clock, logo, track and hint move together as one bounded group.
        pad = int(24 * scale)
        max_x = self.ui_width - int(820 * scale) - pad
        max_y = self.ui_height - int(270 * scale) - pad
        if not reset:
            self.saver_clock_x += self.saver_dx
            self.saver_clock_y += self.saver_dy
            if self.saver_clock_x <= pad or self.saver_clock_x >= max_x:
                self.saver_dx = -self.saver_dx
            if self.saver_clock_y <= pad or self.saver_clock_y >= max_y:
                self.saver_dy = -self.saver_dy
        x = self.saver_clock_x = min(max_x, max(pad, self.saver_clock_x))
        y = self.saver_clock_y = min(max_y, max(pad, self.saver_clock_y))
        station = self.playing_station_data or {}
        self["saver_clock"].setText(to_text(time.strftime("%H:%M:%S")))
        self["saver_date"].setText(format_ui_date(with_weekday=True))
        self["saver_station"].setText(station.get("name", u"NeoRadio"))
        self["saver_hint"].setText(tr("sleep_until", radio.duration(self.sleep_deadline - now()))
                                   if self.sleep_deadline else tr("screensaver_hint"))
        self.set_pixmap_file("saver_picon", self.current_picon_path or DEFAULT_PICON)
        for key, dx, dy in (("clock", 0, 0), ("date", 0, 96), ("picon", 560, 0),
                            ("station", 0, 154), ("hint", 0, 220)):
            offx, offy = self.pixmap_boxes.get("offset:saver_" + key, (0, 0))
            self.move_widget_to("saver_" + key, x + int(dx * scale) + offx, y + int(dy * scale) + offy)

    def consume_screensaver_key(self):
        if not self.saver_visible:
            return False
        self.hide_screensaver_overlay()
        self.touch_activity()
        return True

    def get_screensaver_station(self):
        return self.playing_station_data or self.get_current_station()

    def schedule_screensaver(self):
        timeout_min = get_screensaver_timeout_minutes()
        self.saver_deadline = 0
        try:
            self.saver_timer.stop()
        except Exception:
            pass
        if timeout_min <= 0:
            return
        timeout_ms = int(timeout_min * 60 * 1000)
        self.saver_deadline = time.time() + (timeout_min * 60)
        try:
            self.saver_timer.start(timeout_ms, True)
        except TypeError:
            self.saver_timer.start(timeout_ms)

    def touch_activity(self):
        self.last_activity_ts = time.time()
        if self.saver_visible:
            self.hide_screensaver_overlay()
        if self.saver_open:
            self.saver_open = False
        self.schedule_screensaver()

    def on_screensaver_timeout(self):
        timeout_min = get_screensaver_timeout_minutes()
        if timeout_min <= 0 or self.saver_visible:
            return
        self.show_screensaver_overlay()

    def maybe_open_screensaver(self):
        timeout_min = get_screensaver_timeout_minutes()
        if timeout_min <= 0 or self.saver_visible:
            return
        if not self.saver_deadline:
            self.schedule_screensaver()
            return
        if time.time() >= self.saver_deadline:
            self.show_screensaver_overlay()

    def screensaver_closed(self, *args, **kwargs):
        self.hide_screensaver_overlay()
        self.schedule_screensaver()

    def prepare_pixmaps(self):
        for name in ("cover", "picon", "saver_picon"):
            if name not in self:
                continue
            try:
                view = self[name].instance
                view.setScale(1)
                point, size = view.position(), view.size()
                self.pixmap_boxes[name] = (point.x(), point.y(), size.width(), size.height())
            except Exception:
                pass

    def set_pixmap_file(self, name, path):
        if name not in self:
            return False
        path = path if path and os.path.isfile(path) else DEFAULT_COVER
        if self.pixmap_paths.get(name) == path:
            return True
        view = self[name].instance
        try:
            if name in self.pixmap_boxes:
                from enigma import eSize
                x, y, w, h = self.pixmap_boxes[name]
                iw, ih = image_size_tuple(path)
                if iw > 0 and ih > 0:
                    scale = min(float(w) / iw, float(h) / ih)
                    nw, nh = max(1, int(iw * scale)), max(1, int(ih * scale))
                    dx, dy = (w-nw)//2, (h-nh)//2
                    self.pixmap_boxes["offset:"+name] = dx, dy
                    view.resize(eSize(nw, nh))
                    view.move(ePoint(x+dx, y+dy))
        except Exception:
            pass
        try:
            view.setPixmapFromFile(path)
            self.pixmap_paths[name] = path
            return True
        except Exception:
            if path != DEFAULT_COVER:
                return self.set_pixmap_file(name, DEFAULT_COVER)
            return False

    def on_timer(self):
        if self.closed_radio:
            return
        self["clock_label"].setText(to_text(time.strftime("%H:%M:%S")))
        self.optional_label("hero_date", format_ui_date(with_weekday=True))
        self.refresh_volume()
        self.update_sleep()
        self.check_stream()
        if self.playing_station_data:
            if not self.owns_service() and now() - self.started_at > 3:
                self.silenced = self.session.nav.getCurrentlyPlayingServiceReference() is None
                self.forget_stream()
                self["status_label"].setText(tr("stopped"))
            elif self.owns_service():
                self["spectrum_label"].setText(radio.duration(now() - self.started_at))
                self.update_now_playing()
        if self.saver_visible:
            self.update_screensaver_overlay()
        else:
            self.maybe_open_screensaver()

    def get_available_countries(self):
        countries = []
        seen = {}
        for station in self.base_stations:
            country = to_text(station.get("country", u"Online")).strip() or u"Online"
            if country not in seen:
                countries.append(country)
                seen[country] = True
        countries.sort()
        return countries

    def get_default_country(self):
        value = to_text(getattr(config.plugins.neoradio.default_country, "value", u"")).strip()
        if value in (u"", u"All", u"Wszystkie", u"Wszystkie kraje"):
            return u""
        return value

    def get_default_filter(self):
        country = self.get_default_country()
        if country and country in self.get_available_countries():
            return format_country_filter(country)
        return tr("all")

    def get_start_filter(self):
        saved = to_text(getattr(config.plugins.neoradio.last_filter, "value", u"")).strip()
        filters = self.get_filters()
        if saved and saved in filters:
            return saved
        legacy = saved.lower()
        if legacy in ("all", "wszystkie"):
            return tr("all")
        if legacy in ("favorites", "ulubione"):
            return tr("favorites")
        if legacy in ("recently played", "ostatnio odtwarzane"):
            return tr("recent")
        for prefix in (u"Kraj:", u"Country:"):
            if saved.startswith(prefix):
                country = normalize_country(saved.split(u":", 1)[1].strip())
                label = format_country_filter(country)
                if label in filters:
                    return label
        for prefix in (u"Język:", u"Language:"):
            if saved.startswith(prefix):
                lang = normalize_station_language(saved.split(u":", 1)[1].strip())
                label = format_language_filter(lang)
                if label in filters:
                    return label
        return self.get_default_filter()

    def get_filters(self):
        items = [tr("all"), tr("favorites"), tr("recent")]
        countries = {}
        genres = {}
        languages = {}
        for station in self.base_stations:
            country = normalize_country(station.get("country", u"Online")) or u"Online"
            genre = to_text(station.get("genre", u"Other")).strip() or u"Other"
            lang = normalize_station_language(station.get("language", u""), country, station.get("name", u""), station.get("group", u""), station.get("url", u""))
            countries[country] = True
            genres[genre] = True
            languages[lang] = True
        for country in sorted(countries.keys()):
            label = format_country_filter(country)
            if label not in items:
                items.append(label)
        for lang in STATION_LANGUAGE_ORDER:
            if lang in languages:
                label = format_language_filter(lang)
                if label not in items:
                    items.append(label)
        for lang in sorted(languages.keys()):
            if lang not in STATION_LANGUAGE_ORDER:
                label = format_language_filter(lang)
                if label not in items:
                    items.append(label)
        for genre in sorted(genres.keys()):
            label = format_genre_filter(genre)
            if label not in items:
                items.append(label)
        return items

    def station_matches_search(self, station, term):
        if not term:
            return True
        country = normalize_country(station.get("country", u""))
        genre = to_text(station.get("genre", u""))
        lang = normalize_station_language(station.get("language", u""), country, station.get("name", u""), station.get("group", u""), station.get("url", u""))
        blob = u"%s %s %s %s %s" % (
            to_text(station.get("name", u"")),
            genre,
            country,
            lang,
            to_text(station.get("description", u"")),
        )
        folded = fold_search(blob)
        return all(word in folded for word in term.split())

    def apply_filters(self):
        result = []
        term = fold_search(to_text(self.search_term).strip())
        selected_country = None
        selected_genre = None
        selected_language = None
        country_prefix = tr("country_filter", "").split("%s", 1)[0]
        genre_prefix = tr("genre_filter", "").split("%s", 1)[0]
        language_prefix = tr("language_filter", "").split("%s", 1)[0]
        if country_prefix and self.current_filter.startswith(country_prefix):
            selected_country = normalize_country(self.current_filter.split(u":", 1)[1].strip())
        elif language_prefix and self.current_filter.startswith(language_prefix):
            selected_language = normalize_station_language(self.current_filter.split(u":", 1)[1].strip())
        elif genre_prefix and self.current_filter.startswith(genre_prefix):
            selected_genre = self.current_filter.split(u":", 1)[1].strip()
        if self.current_filter == tr("recent"):
            station_map = {}
            for station in self.base_stations:
                station_map[station_identity_key(station)] = station
            for item in load_history():
                station = station_map.get(station_identity_key(item))
                if station and self.station_matches_search(station, term):
                    result.append(station)
            self.filtered_stations = result
            return
        for station in self.base_stations:
            include = True
            country = normalize_country(station.get("country", u""))
            genre = to_text(station.get("genre", u""))
            lang = normalize_station_language(station.get("language", u""), country, station.get("name", u""), station.get("group", u""), station.get("url", u""))
            if self.current_filter == tr("favorites"):
                include = self.is_favorite(station)
            elif selected_country is not None:
                include = country == selected_country
            elif selected_language is not None:
                include = lang == selected_language
            elif selected_genre is not None:
                include = genre == selected_genre
            if include and not self.station_matches_search(station, term):
                include = False
            if include:
                result.append(station)
        self.filtered_stations = result

    def is_favorite(self, station):
        return bool(self.favorites) and (station["name"] in self.favorites or
                                        radio.favorite_key(station["url"]) in self.favorites)

    def refresh_list(self, select_name=None, select_url=None):
        self.favorites = load_favorites()
        valid_filters = self.get_filters()
        if self.current_filter not in valid_filters:
            self.current_filter = self.get_default_filter()
        self.apply_filters()
        self.render_list(select_url, select_name)

    def render_list(self, select_url=None, select_name=None):
        target = normalize_stream_url_key(select_url or "")
        playing = station_identity_key(self.playing_station_data)
        index = 0
        entries = []
        duplicates = {}
        names = set()
        for station in self.filtered_stations:
            if station["name"] in names:
                duplicates[station["name"]] = 0
            names.add(station["name"])
        for i, station in enumerate(self.filtered_stations):
            name = station["name"]
            if (target and normalize_stream_url_key(station["url"]) == target) or (
                    not target and select_name == name):
                index = i
            prefix = u"> " if playing and station_identity_key(station) == playing else u"  "
            if self.is_favorite(station):
                prefix += u"* "
            if name in duplicates:
                duplicates[name] += 1
                rate = station["bitrate"]
                info = rate + u"k" if rate.isdigit() and int(rate) else radio.public_host(station["url"])
                name = u"%s  /  %d  ·  %s" % (name, duplicates[name], info)
            entries.append(prefix + name)
        self.refreshing = True
        try:
            self["station_list"].setList(entries or [tr("no_stations")])
            self["station_list"].moveToIndex(index)
        finally:
            self.refreshing = False
        self["filter_label"].setText(u"%s   /   %d" % (self.current_filter, len(self.filtered_stations)))
        self["search_label"].setText(u"2   %s   %s" % (tr("search"), self.search_term or u""))
        self.on_selection_changed()

    def get_current_station(self):
        try:
            idx = self["station_list"].getSelectedIndex()
        except Exception:
            idx = 0
        if idx < 0 or idx >= len(self.filtered_stations):
            return None
        return self.filtered_stations[idx]

    def station_cover_path(self, station):
        if not station:
            return DEFAULT_COVER
        path = os.path.join(COVER_DIR, slugify(station.get("name", u"station")) + ".png")
        if os.path.exists(path):
            return path
        return DEFAULT_COVER

    def update_cover(self, station):
        path = self.station_cover_path(station)
        if station and path == DEFAULT_COVER and self.theme == "retro":
            path = self.get_cached_remote_picon(station) or path
        self.current_cover_path = path
        self.set_pixmap_file("cover", path)

    def get_picon_station(self):
        if self.playing_station_data:
            return self.playing_station_data
        return self.get_current_station()

    def clear_picon_cache(self):
        self.picon_cache = {}
        self.picon_dir_cache = None
        self.bouquet_picon_name_map = None
        self.bouquet_service_map = None

    def get_picon_dirs(self):
        if self.picon_dir_cache is not None:
            return self.picon_dir_cache
        candidates = []
        candidates.extend(DEFAULT_PICON_DIRS)
        candidates.extend(discover_mount_picon_dirs())
        candidates.extend(split_picon_paths(config.plugins.neoradio.picon_paths.value))
        result = []
        seen = {}
        for path in candidates:
            path = to_text(path).strip()
            if not path:
                continue
            if os.path.isdir(path) and path not in seen:
                result.append(path)
                seen[path] = True
        self.picon_dir_cache = result
        return result

    def scan_bouquet_service_refs(self):
        if getattr(self, "bouquet_picon_name_map", None) is not None and getattr(self, "bouquet_service_map", None) is not None:
            return
        if not hasattr(self, "bouquet_picon_name_map"):
            self.bouquet_picon_name_map = None
        if not hasattr(self, "bouquet_service_map"):
            self.bouquet_service_map = None
        name_map = {}
        service_map = {}
        bouquet_files = []
        for pattern in ("/etc/enigma2/*.tv", "/etc/enigma2/*.radio"):
            bouquet_files.extend(glob.glob(pattern))
        def add_entry(name, service_ref):
            norm = normalize_lookup_name(name)
            key = service_ref_to_picon_key(service_ref)
            if not norm or not key:
                return
            if norm not in name_map:
                name_map[norm] = []
            if key not in name_map[norm]:
                name_map[norm].append(key)
            service_map[key] = service_ref
        for path in bouquet_files:
            try:
                lines = io.open(path, "r", encoding="utf-8", errors="ignore").read().splitlines()
            except TypeError:
                try:
                    lines = io.open(path, "r", encoding="utf-8").read().splitlines()
                except Exception:
                    continue
            except Exception:
                continue
            pending_ref = None
            pending_name = None
            for raw in lines:
                line = to_text(raw).strip()
                if line.startswith("#SERVICE "):
                    payload = line[9:].strip()
                    if 'FROM BOUQUET' in payload:
                        pending_ref = None
                        pending_name = None
                        continue
                    pending_ref = payload
                    pending_name = None
                    if '::' in payload:
                        pending_name = payload.split('::', 1)[1].strip()
                        add_entry(pending_name, payload)
                elif line.startswith("#DESCRIPTION ") and pending_ref:
                    pending_name = line[13:].strip()
                    add_entry(pending_name, pending_ref)
        self.bouquet_picon_name_map = name_map
        self.bouquet_service_map = service_map

    def bouquet_picon_candidates(self, station):
        try:
            self.scan_bouquet_service_refs()
        except Exception:
            return []
        result = []
        if not station:
            return result
        names = [to_text(station.get("name", u"")), to_text(station.get("picon", u""))]
        for name in names:
            norm = normalize_lookup_name(name)
            if norm and norm in self.bouquet_picon_name_map:
                result.extend(self.bouquet_picon_name_map.get(norm, []))
        return unique_text_list(result)

    def station_picon_candidates(self, station):
        items = []
        if not station:
            return items
        for raw in (to_text(station.get("picon", u"")), to_text(station.get("name", u""))):
            raw = to_text(raw).strip()
            if not raw:
                continue
            base = raw.replace(".png", "")
            slug = slugify(base)
            compact = slug.replace("_", "")
            dehyphen = base.replace("-", " ")
            items.extend([
                raw,
                base,
                dehyphen,
                base.replace(" ", "_"),
                base.replace(" ", ""),
                base.replace("-", "_"),
                base.replace("-", ""),
                slug,
                compact,
            ])
            parts = [p for p in slug.split("_") if p]
            if len(parts) > 1:
                items.append("_".join(parts[:2]))
                items.append("".join(parts))
            if slug.startswith("radio_"):
                items.extend([slug[6:], slug[6:].replace("_", "")])
            if slug.startswith("polskie_radio_"):
                tail = slug[len("polskie_radio_"):]
                items.extend([tail, "pr_" + tail, "polskieradio_" + tail, "polskieradio" + tail.replace("_", "")])
            if slug.endswith("_fm"):
                items.append(slug[:-3] + "fm")
            for alias in PICON_ALIASES.get(slug, []):
                alias = to_text(alias).strip()
                if not alias:
                    continue
                items.extend([
                    alias,
                    alias.replace("_", ""),
                    alias.replace("-", "_"),
                    alias.replace("-", ""),
                ])
        normalized = []
        for x in items:
            x = to_text(x).strip()
            if not x:
                continue
            normalized.extend([
                x,
                x.replace(" ", "_"),
                x.replace(" ", ""),
                x.replace("-", "_"),
                x.replace("-", ""),
            ])
        return unique_text_list([x for x in normalized if x])

    def get_remote_picon_url(self, station):
        if not station:
            return None
        base = to_text(station.get("picon_url", u"")).strip()
        homepage = to_text(station.get("homepage", u"")).strip()
        if not base and homepage.startswith(('http://', 'https://')):
            try:
                base = urljoin(homepage.rstrip('/') + '/', 'favicon.ico')
            except Exception:
                base = ''
        if not base:
            return None
        if base in self.remote_picon_discovery_cache:
            return self.remote_picon_discovery_cache.get(base)
        resolved = base if (base.startswith('http://') or base.startswith('https://')) else None
        self.remote_picon_discovery_cache[base] = resolved
        return resolved

    def get_cached_remote_picon(self, station):
        source_url = self.get_remote_picon_url(station)
        if not source_url:
            return None
        cached = self.remote_picon_cache.get(source_url)
        if cached and os.path.exists(cached):
            return cached
        digest = hashlib.md5(to_text(source_url).encode('utf-8')).hexdigest()
        for ext in ('.png', '.jpg', '.jpeg'):
            candidate = os.path.join(REMOTE_PICON_CACHE_DIR, digest + ext)
            if os.path.exists(candidate) and os.path.getsize(candidate) > 0 and is_usable_picon_image(candidate):
                self.remote_picon_cache[source_url] = candidate
                return candidate
        return None

    def download_remote_picon(self, station):
        """Download a small station logo without invoking a shell command."""
        if not station:
            return None
        source_url = self.get_remote_picon_url(station)
        if not source_url:
            return None
        cached = self.get_cached_remote_picon(station)
        if cached:
            return cached
        ensure_dir(REMOTE_PICON_CACHE_DIR)
        digest = hashlib.md5(to_text(source_url).encode('utf-8')).hexdigest()
        target_png = os.path.join(REMOTE_PICON_CACHE_DIR, digest + '.png')
        response = None
        try:
            request = Request(source_url, headers={"User-Agent": "NeoRadio/%s Enigma2" % PLUGIN_VERSION})
            response = urlopen(request, timeout=5)
            data = response.read(REMOTE_PICON_MAX_BYTES + 1)
            if len(data) > REMOTE_PICON_MAX_BYTES:
                raise Exception('remote picon too large')
            content_type = to_text(response.info().get('Content-Type', ''))
        except Exception:
            data = None
            content_type = ''
        finally:
            try:
                if response is not None:
                    response.close()
            except Exception:
                pass
        if not data:
            self.remote_picon_cache[source_url] = None
            return None
        try:
            if Image is not None:
                stream = io.BytesIO(data)
                image = Image.open(stream)
                width, height = image.size
                if min(width, height) < 12 or max(width, height) > 3000:
                    return None
                image.thumbnail((440, 440))
                if image.mode not in ('RGB', 'RGBA'):
                    image = image.convert('RGBA')
                image.save(target_png, 'PNG')
                if os.path.exists(target_png) and os.path.getsize(target_png) > 0:
                    self.remote_picon_cache[source_url] = target_png
                    return target_png
        except Exception:
            return None
        if data.startswith(b'\x89PNG\r\n\x1a\n'):
            ext = '.png'
        elif data.startswith(b'\xff\xd8\xff'):
            ext = '.jpg'
        else:
            self.remote_picon_cache[source_url] = None
            return None
        fallback_target = os.path.join(REMOTE_PICON_CACHE_DIR, digest + ext)
        try:
            with open(fallback_target, 'wb') as handle:
                handle.write(data)
            if os.path.exists(fallback_target) and os.path.getsize(fallback_target) > 0 and is_usable_picon_image(fallback_target):
                self.remote_picon_cache[source_url] = fallback_target
                return fallback_target
        except Exception:
            pass
        self.remote_picon_cache[source_url] = None
        return None

    def start_remote_picon_worker(self, station):
        if threading is None or not station:
            return
        if self.get_cached_remote_picon(station):
            return
        if not self.get_remote_picon_url(station):
            return
        self.remote_picon_worker_id += 1
        worker_id = self.remote_picon_worker_id
        safe_station = dict(station)
        try:
            worker = threading.Thread(target=self.remote_picon_worker, args=(worker_id, safe_station))
            worker.setDaemon(True)
            worker.start()
            self.remote_picon_timer.start(300)
        except Exception:
            pass

    def remote_picon_worker(self, worker_id, station):
        path = None
        try:
            path = self.download_remote_picon(station)
        except Exception:
            path = None
        if worker_id == getattr(self, "remote_picon_worker_id", -1):
            self.remote_picon_jobs[worker_id] = (station, path)

    def on_remote_picon_timer(self):
        worker_id = self.remote_picon_worker_id
        result = self.remote_picon_jobs.pop(worker_id, None)
        for old_id in list(self.remote_picon_jobs.keys()):
            if old_id < worker_id:
                self.remote_picon_jobs.pop(old_id, None)
        if result is None:
            return
        try:
            self.remote_picon_timer.stop()
        except Exception:
            pass
        station, path = result
        if not path or not os.path.exists(path):
            return
        current = self.playing_station_data or self.get_current_station()
        if station_identity_key(current) != station_identity_key(station):
            return
        cache_key = u"|".join([
            station_identity_key(station),
            to_text(station.get("name", u"")),
            to_text(station.get("picon", u"")),
            to_text(station.get("picon_url", u"")),
        ])
        self.picon_cache[cache_key] = path
        self.current_picon_path = path
        self.set_pixmap_file("picon", path)
        if station_identity_key(station) == station_identity_key(self.get_current_station()):
            self.update_cover(station)

    def find_picon_path(self, station):
        if not station:
            return None
        cache_key = u"|".join([
            station_identity_key(station),
            to_text(station.get("name", u"")),
            to_text(station.get("picon", u"")),
            to_text(station.get("picon_url", u"")),
        ])
        if cache_key in self.picon_cache:
            return self.picon_cache.get(cache_key)
        explicit = to_text(station.get("picon", u""))
        if explicit and os.path.isabs(explicit) and os.path.exists(explicit) and is_usable_picon_image(explicit):
            self.picon_cache[cache_key] = explicit
            return explicit
        dirs = self.get_picon_dirs()
        candidates = unique_text_list(self.station_picon_candidates(station))
        exact_variants = []
        for candidate in candidates:
            candidate = to_text(candidate).strip()
            if not candidate:
                continue
            exact_variants.extend(unique_text_list([
                candidate,
                candidate.lower(),
                candidate.replace(" ", "_"),
                candidate.replace(" ", ""),
                candidate.replace("_", ""),
                candidate.replace("-", "_"),
                candidate.replace("-", ""),
                candidate.replace("_", "-") if "_" in candidate else candidate,
                candidate.replace("_", "").replace("-", ""),
            ]))
        exact_variants = unique_text_list(exact_variants)
        for directory in dirs:
            for variant in exact_variants:
                for ext in ("", ".png", ".jpg", ".jpeg", ".webp"):
                    path = os.path.join(directory, variant + ext)
                    if os.path.exists(path) and is_usable_picon_image(path):
                        self.picon_cache[cache_key] = path
                        return path
        bouquet_variants = self.bouquet_picon_candidates(station)
        for directory in dirs:
            for variant in bouquet_variants:
                for ext in ("", ".png", ".jpg", ".jpeg", ".webp"):
                    path = os.path.join(directory, variant + ext)
                    if os.path.exists(path) and is_usable_picon_image(path):
                        self.picon_cache[cache_key] = path
                        return path
        remote = self.get_cached_remote_picon(station)
        if remote and is_usable_picon_image(remote):
            self.picon_cache[cache_key] = remote
            return remote
        fallback = self.station_cover_path(station)
        self.picon_cache[cache_key] = fallback
        return fallback

    def update_picon(self, station):
        try:
            path = self.find_picon_path(station) or DEFAULT_PICON
        except Exception:
            path = DEFAULT_PICON
        self.current_picon_path = path
        self.set_pixmap_file("picon", path)
        self["picon_large_title"].setText(self.playing_station_data["name"] if self.playing_station_data
                                         else u"NeoRadio")

    def on_selection_changed(self):
        if self.refreshing:
            return
        station = self.get_current_station()
        if not station:
            self["station_name"].setText(tr("no_station"))
            self["station_meta"].setText(tr("add_or_change"))
            self["station_url"].setText(text_type(""))
            self["station_desc"].setText(tr("nothing_to_show"))
            self.optional_label("station_extra", text_type(""))
            self.optional_label("detail_bitrate", text_type(""))
            self.optional_label("detail_country", text_type(""))
            self.optional_label("detail_favorite", text_type(""))
            self.update_cover(None)
            self.update_picon(self.get_picon_station())
            return
        name = to_text(station.get("name", u"Unknown"))
        genre = to_text(station.get("genre", u"Other"))
        country = to_text(station.get("country", u"Online"))
        bitrate = to_text(station.get("bitrate", u"?"))
        if not bitrate.isdigit() or bitrate == "0":
            bitrate = u"-"
        fav = tr("fav_yes") if self.is_favorite(station) else tr("fav_no")
        meta = tr("meta_line", genre, country, bitrate, fav)
        self.optional_label("detail_bitrate", shorten_text(u"%s kbps" % bitrate, 20))
        self.optional_label("detail_country", shorten_text(country, 15))
        self.optional_label("detail_favorite", tr("fav_label", fav))
        desc = to_text(station.get("description", u""))
        if not desc:
            desc = to_text(station.get("group", ""))
        url_line = to_text(station.get("homepage", u"")).strip() or to_text(station.get("url", u"")).strip()
        self["station_name"].setText(name)
        self["station_meta"].setText(genre if self.theme == "future" else meta)
        self["station_url"].setText(radio.public_host(url_line) or radio.public_host(station["url"]))
        self["station_desc"].setText(desc)
        self.optional_label("station_extra", to_text(station.get("language", "")))
        self.update_cover(station)
        self.update_picon(self.get_picon_station())

    def move_up(self):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        self["station_list"].up()

    def move_down(self):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        self["station_list"].down()

    def page_up(self):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        self["station_list"].pageUp()

    def page_down(self):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        self["station_list"].pageDown()

    @staticmethod
    def volume_channels(controller):
        # Read before writing. Never guess a default level if the mixer is unavailable.
        try:
            if callable(getattr(controller, "getVolumeLeft", None)) and callable(getattr(controller, "getVolumeRight", None)):
                levels = (controller.getVolumeLeft(), controller.getVolumeRight())
            else:
                value = controller.getVolume()
                levels = value if isinstance(value, (tuple, list)) else (value, value)
            left, right = (int(x) for x in levels)
            if 0 <= left <= 100 and 0 <= right <= 100:
                return left, right
        except Exception:
            pass
        return None

    def refresh_volume(self, force=False):
        controller = self.get_audio_volume_controller()
        levels = self.volume_channels(controller) if controller is not None else None
        try:
            muted = bool(controller.isMuted()) if levels is not None else False
        except Exception:
            muted = False
        value = max(levels) if levels is not None else None
        state = (value, muted)
        if force or state != self.volume_display_state:
            text = u"VOL --" if value is None else u"%s  %d%%" % (tr("volume_muted") if muted else "VOL", value)
            self.optional_label("volume_label", text)
            if "volume_card" in self:
                self["volume_card"].setValue(0 if muted or value is None else value)
            self.volume_display_state = state
        if levels is not None:
            self.audio_master_volume = value
        return value

    def adjust_system_volume(self, delta):
        if not self.consume_screensaver_key():
            self.touch_activity()
        controller = self.get_audio_volume_controller()
        levels = self.volume_channels(controller) if controller is not None else None
        if levels is not None:
            change = 1 if delta > 0 else -1
            # Adjust both channels independently. Clamp only at the mixer limits.
            if (change > 0 and max(levels) == 100) or (change < 0 and max(levels) == 0):
                self.refresh_volume()
                return
            try:
                setter = getattr(controller, "setVolume", None)
                if callable(setter):
                    setter(*(max(0, min(100, level + change)) for level in levels))
                else:
                    # On these images a call without explicit arguments uses the TV step.
                    step = controller.volumeUp if change > 0 else controller.volumeDown
                    step(1, 1)
                self.refresh_volume()
                return
            except Exception:
                pass
        self.refresh_volume()
        self["status_label"].setText(tr("volume_missing"))

    def volume_key_boundary(self):
        return 1

    def volume_up(self):
        self.adjust_system_volume(1)

    def volume_down(self):
        self.adjust_system_volume(-1)

    def volume_mute(self):
        if not self.consume_screensaver_key():
            self.touch_activity()
        controller = self.get_audio_volume_controller()
        for name in ("volumeToggleMute", "toggleMute"):
            method = getattr(controller, name, None)
            if callable(method):
                try:
                    method()
                    self.refresh_volume(force=True)
                    return
                except Exception:
                    break
        else:
            try:
                method = controller.volumeUnMute if controller.isMuted() else controller.volumeMute
                method()
                self.refresh_volume(force=True)
                return
            except Exception:
                pass
        self["status_label"].setText(tr("volume_missing"))

    def cancel_request(self):
        self.play_id += 1
        self.pending_start = None
        self.pending_play = None
        self.play_result = None
        self.play_timer.stop()

    def play_current(self):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        station = self.get_current_station()
        if not station:
            self["status_label"].setText(tr("play_missing"))
            return
        self.cancel_request()
        url = station["url"]
        if not radio.playlist_url(url):
            self.start_stream(station, url)
            return
        self["status_label"].setText(tr("resolving", station["name"]))
        # At most one outstanding HTTP request, plus the MOST RECENT choice.
        self.pending_play = (self.play_id, dict(station))
        self.play_timer.start(125)
        self.poll_playlist()

    def resolve_playlist(self, token, station):
        try:
            url = radio.resolve_stream(station["url"], fetch_playlist,
                                       lambda: token != getattr(self, "play_id", -1))
        except Exception:
            url = None
        if token == getattr(self, "play_id", -1):
            self.play_result = (token, station, url)

    def poll_playlist(self):
        if self.closed_radio:
            return
        if self.resolver and self.resolver.is_alive():
            return
        self.resolver = None
        if self.pending_play:
            args, self.pending_play = self.pending_play, None
            try:
                self.resolver = threading.Thread(target=self.resolve_playlist, args=args)
                self.resolver.daemon = True
                self.resolver.start()
                return
            except Exception:
                self.resolver = None
                self.play_result = (args[0], args[1], None)
        self.play_timer.stop()
        result, self.play_result = self.play_result, None
        if not result or result[0] != self.play_id:
            return
        if result[2]:
            self.start_stream(result[1], result[2])
        else:
            self["status_label"].setText(tr("play_resolve_fail"))

    def owns_service(self):
        if self.current_service is None:
            return False
        try:
            return same_service(self.current_service, self.session.nav.getCurrentlyPlayingServiceReference())
        except Exception:
            return False

    def start_stream(self, station, url):
        if self.closed_radio:
            return
        if not radio.is_http(url):
            self["status_label"].setText(tr("play_resolve_fail"))
            return
        nav = self.session.nav
        try:
            ref = eServiceReference(4097, 0, url)
            ref.setName(station["name"])
            before = nav.getCurrentlyPlayingServiceReference()
            if before and not same_service(self.current_service, before):
                self.previous_service = before
            if same_service(ref, before) and self.owns_service():
                self["status_label"].setText(tr("playing", station["name"]))
                return
            self.service_problem = None
            if nav.playService(ref) not in (0, None):
                raise ValueError("playService rejected stream")
        except Exception:
            if not self.owns_service():
                self.forget_stream()
            self["status_label"].setText(tr("play_failed"))
            return
        self.current_service = ref
        self.service_problem = None
        if not self.owns_service():
            # Some images schedule a short retry after switching streams.
            self.pending_start = (station, url, now() + 4)
            self.network_meta_worker_id += 1
            self.playing_station_data = None
            self["status_label"].setText(tr("resolving", station["name"]))
            return
        self.record_start(station, url)

    def playback_event(self, event):
        if self.closed_radio or self.current_service is None:
            return
        if event in (getattr(iPlayableService, "evEOF", -1), getattr(iPlayableService, "evTuneFailed", -1)):
            if self.owns_service():
                self.service_problem = self.current_service
        elif event == getattr(iPlayableService, "evStart", -1):
            self.service_problem = None

    def check_stream(self):
        if self.service_problem is not None and self.service_problem is self.current_service:
            self.service_problem = None
            self.stop_radio()
            self["status_label"].setText(tr("play_failed"))
        if self.pending_start:
            station, url, deadline = self.pending_start
            if self.owns_service():
                self.pending_start = None
                self.record_start(station, url)
            elif now() >= deadline:
                self.pending_start = None
                self.silenced = self.session.nav.getCurrentlyPlayingServiceReference() is None
                self.forget_stream()
                self["status_label"].setText(tr("play_failed"))

    def record_start(self, station, url):
        self.playing_station_data = dict(station)
        self.playing_url = url
        self.started_at = now()
        self.silenced = False
        saved = remember_played_station(station)
        try:
            cfg = config.plugins.neoradio
            for field, value in ((cfg.last_station, station["name"]), (cfg.last_url, station["url"]),
                                 (cfg.last_filter, self.current_filter)):
                field.value = value
                field.save()
            configfile.save()
        except Exception:
            saved = False
        radio_browser_register_click_async(station.get("radio_browser_uuid", ""))
        self.refresh_playing()
        if not saved:
            self["status_label"].setText(tr("save_failed"))

    def refresh_playing(self):
        station = self.playing_station_data
        selected = self.get_current_station() or station
        self.last_meta_blob = None
        if not self.audio_initialized:
            self.audio_initialized = True
            for tone in ("treble", "bass"):
                if getattr(self, "audio_" + tone + "_value"):
                    self.apply_audio_tone(tone)
        self["status_label"].setText(tr("playing", station["name"]))
        self.start_network_metadata_worker(station, self.playing_url)
        if self.current_filter == tr("recent"):
            self.apply_filters()
        self.render_list(selected.get("url"))
        self.start_remote_picon_worker(station)
        self.update_now_playing()
        self.schedule_screensaver()

    def forget_stream(self):
        self.service_problem = self.pending_start = None
        self.current_service = self.playing_station_data = self.playing_url = self.started_at = None
        self.reset_network_metadata()
        self.remote_picon_worker_id += 1
        self.remote_picon_timer.stop()
        self.last_meta_blob = None
        self["np_title"].setText(tr("start_hint"))
        for key in ("np_artist", "np_album", "np_status", "spectrum_label"):
            self.optional_label(key, u"")
        self.optional_label("np_header", tr("np_header"))
        self.render_list((self.get_current_station() or {}).get("url"))

    def stop_radio(self):
        self.cancel_request()
        self.sleep_deadline = None
        if self.owns_service():
            try:
                self.session.nav.stopService()
                self.silenced = True
            except Exception:
                self["status_label"].setText(tr("play_failed"))
                return
        self.forget_stream()
        self["status_label"].setText(tr("stopped"))
        self["sleep_label"].setText(tr("sleep_hint"))

    def locate_station(self):
        if self.playing_station_data:
            self.current_filter = tr("all")
            self.search_term = u""
            self.refresh_list(select_url=self.playing_station_data["url"])

    def choose_sleep(self):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        options = [(tr("sleep_off"), 0)] + [(u"%d min" % n, n) for n in (15, 30, 45, 60, 90, 120)]
        scope = u"w otwartej wtyczce" if get_active_language() == "pl" else u"while NeoRadio is open"
        title = tr("sleep") + (u"   /   " + scope if self.sleep_deadline is None else
                               u"   /   " + radio.duration(self.sleep_deadline - now()))
        self.session.openWithCallback(self.set_sleep, ChoiceBox, title=title, list=options)

    def set_sleep(self, answer):
        if answer:
            minutes = answer[1]
            self.sleep_deadline = now() + 60 * minutes if minutes else None
            self.touch_activity()
            self.update_sleep()

    def update_sleep(self):
        if self.sleep_deadline is None:
            self["sleep_label"].setText(tr("sleep_hint"))
        elif now() >= self.sleep_deadline:
            self.stop_radio()
        else:
            self["sleep_label"].setText(tr("sleep_until", radio.duration(self.sleep_deadline - now())))

    def clamp_audio_value(self, value, min_value=-10, max_value=10):
        try:
            value = int(to_text(value).strip())
        except Exception:
            value = 0
        return max(int(min_value), min(int(max_value), value))

    def get_config_audio_value(self, name, default_value=0):
        try:
            item = getattr(config.plugins.neoradio, name)
            return self.clamp_audio_value(getattr(item, 'value', default_value))
        except Exception:
            return self.clamp_audio_value(default_value)

    def save_audio_config_value(self, name, value):
        try:
            item = getattr(config.plugins.neoradio, name)
            item.value = to_text(self.clamp_audio_value(value))
            item.save()
            return True
        except Exception:
            return False

    def save_audio_controls(self):
        self.save_audio_config_value("audio_balance", self.audio_balance_value)
        self.save_audio_config_value("audio_treble", self.audio_treble_value)
        self.save_audio_config_value("audio_bass", self.audio_bass_value)
        try:
            configfile.save()
        except Exception:
            pass

    def signed_audio_value(self, value):
        value = self.clamp_audio_value(value)
        if value > 0:
            return u"+%d" % value
        return u"%d" % value

    def audio_control_value_text(self, control_name):
        if control_name == 'balance':
            bal_value = self.clamp_audio_value(self.audio_balance_value)
            if bal_value < 0:
                return u"L%d" % abs(bal_value)
            if bal_value > 0:
                return u"R%d" % bal_value
            return u"C"
        if control_name == 'treble':
            return self.signed_audio_value(self.audio_treble_value)
        return self.signed_audio_value(self.audio_bass_value)

    def update_audio_control_cards(self):
        blue = config.plugins.neoradio.audio_theme.value == "blue"
        accent = 0x0053BFFF if blue else (0x00FFDB91 if self.theme == "retro" else 0x0046E6BC)
        for tone in ("balance", "treble", "bass"):
            name = "audio_" + tone
            bar = self[name + "_card"]
            value = self.clamp_audio_value(getattr(self, name + "_value"))
            bar.setValue((value + 10) * 5)
            if gRGB is not None and getattr(bar, "instance", None) is not None:
                try:
                    bar.instance.setForegroundColor(gRGB(accent))
                except Exception:
                    pass

    def update_audio_controls_labels(self):
        for tone in ("balance", "treble", "bass"):
            self["audio_" + tone].setText(self.audio_control_value_text(tone))
        self.update_audio_control_cards()

    def audio_summary_text(self):
        bal = self.clamp_audio_value(self.audio_balance_value)
        if bal < 0:
            bal_text = u"L%d" % abs(bal)
        elif bal > 0:
            bal_text = u"R%d" % bal
        else:
            bal_text = u"C"
        return u"%s %s | %s %s | %s %s" % (tr('audio_balance'), bal_text, tr('audio_treble'), self.signed_audio_value(self.audio_treble_value), tr('audio_bass'), self.signed_audio_value(self.audio_bass_value))

    def get_audio_volume_controller(self):
        if eDVBVolumecontrol is None:
            return None
        try:
            return eDVBVolumecontrol.getInstance()
        except Exception:
            return None

    def get_current_audio_volume(self):
        levels = self.volume_channels(self.get_audio_volume_controller())
        return max(levels) if levels is not None else None

    def apply_audio_balance(self):
        controller = self.get_audio_volume_controller()
        if controller is None:
            return False
        current_volume = self.get_current_audio_volume()
        if SAFE_VOLUME_MODE:
            if current_volume is not None:
                self.audio_master_volume = current_volume
            return True
        if self.audio_master_volume is None:
            self.audio_master_volume = current_volume if current_volume is not None else 50
        volume = self.audio_master_volume
        if current_volume is not None and self.clamp_audio_value(self.audio_balance_value) == 0:
            volume = current_volume
            self.audio_master_volume = current_volume
        volume = max(0, min(100, int(volume)))
        balance = self.clamp_audio_value(self.audio_balance_value)
        left = volume
        right = volume
        if balance < 0:
            right = int(round(float(volume) * float(10 + balance) / 10.0))
        elif balance > 0:
            left = int(round(float(volume) * float(10 - balance) / 10.0))
        left = max(0, min(100, left))
        right = max(0, min(100, right))
        try:
            controller.setVolume(left, right)
            self.audio_last_left = left
            self.audio_last_right = right
            return True
        except Exception:
            return False

    def write_audio_proc_value(self, paths, value, percent):
        for path in paths:
            try:
                if not os.path.exists(path):
                    continue
            except Exception:
                continue
            for payload in (to_text(value), to_text(percent)):
                try:
                    handle = open(path, 'w')
                    handle.write(payload)
                    handle.close()
                    return True
                except Exception:
                    try:
                        handle.close()
                    except Exception:
                        pass
        return False

    def run_amixer_control(self, control_name, percent):
        if subprocess is None:
            return False
        devnull = None
        try:
            devnull = open(os.devnull, 'w')
            for args in (
                ['amixer', '-q', 'sset', control_name, '%d%%' % int(percent)],
                ['amixer', '-q', '-c', '0', 'sset', control_name, '%d%%' % int(percent)],
            ):
                try:
                    if subprocess.call(args, stdout=devnull, stderr=devnull) == 0:
                        return True
                except Exception:
                    pass
        finally:
            try:
                if devnull:
                    devnull.close()
            except Exception:
                pass
        return False

    def apply_audio_tone(self, tone_name):
        tone_name = to_text(tone_name).strip().lower()
        value = self.audio_bass_value if tone_name == 'bass' else self.audio_treble_value
        value = self.clamp_audio_value(value)
        percent = int(round(float(value + 10) * 5.0))
        percent = max(0, min(100, percent))
        if tone_name == 'bass':
            if self.write_audio_proc_value(['/proc/stb/audio/bass', '/proc/stb/audio/bass_level'], value, percent):
                return True
            controls = ['Bass', 'bass', 'Bass Playback Volume', 'Tone Control - Bass']
        else:
            if self.write_audio_proc_value(['/proc/stb/audio/treble', '/proc/stb/audio/treble_level'], value, percent):
                return True
            controls = ['Treble', 'treble', 'Treble Playback Volume', 'Tone Control - Treble']
        for control in controls:
            if self.run_amixer_control(control, percent):
                return True
        return False

    def apply_audio_controls(self):
        self.apply_audio_balance()
        self.apply_audio_tone('treble')
        self.apply_audio_tone('bass')
        self.update_audio_controls_labels()

    def adjust_audio_control(self, control_name, delta):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        control_name = to_text(control_name).strip().lower()
        if control_name == 'balance':
            self.audio_balance_value = self.clamp_audio_value(self.audio_balance_value + int(delta))
            applied = self.apply_audio_balance()
        elif control_name == 'treble':
            self.audio_treble_value = self.clamp_audio_value(self.audio_treble_value + int(delta))
            applied = self.apply_audio_tone('treble')
        elif control_name == 'bass':
            self.audio_bass_value = self.clamp_audio_value(self.audio_bass_value + int(delta))
            applied = self.apply_audio_tone('bass')
        else:
            return
        self.save_audio_controls()
        self.update_audio_controls_labels()
        message = tr("audio_status", self.audio_summary_text()) if applied else tr("audio_inactive")
        if SAFE_VOLUME_MODE and control_name == "balance":
            message = tr("balance_safe")
        self["status_label"].setText(message)

    def audio_balance_left(self):
        self.adjust_audio_control('balance', -1)

    def audio_balance_right(self):
        self.adjust_audio_control('balance', 1)

    def audio_treble_down(self):
        self.adjust_audio_control('treble', -1)

    def audio_treble_up(self):
        self.adjust_audio_control('treble', 1)

    def audio_bass_down(self):
        self.adjust_audio_control('bass', -1)

    def audio_bass_up(self):
        self.adjust_audio_control('bass', 1)

    def audio_reset(self):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        self.audio_balance_value = 0
        self.audio_treble_value = 0
        self.audio_bass_value = 0
        current_volume = self.get_current_audio_volume()
        if current_volume is not None:
            self.audio_master_volume = current_volume
        self.apply_audio_controls()
        self.save_audio_controls()
        self["status_label"].setText(tr("status_prefix", tr("audio_reset_status")))

    def toggle_favorite(self):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        station = self.get_current_station()
        if not station:
            return
        name = to_text(station.get("name"))
        key = radio.favorite_key(station["url"])
        updated = list(self.favorites)
        if self.is_favorite(station):
            # Preserve the other streams when splitting an old name-only favourite.
            if name in updated:
                updated.remove(name)
                updated.extend(radio.favorite_key(s["url"]) for s in self.base_stations
                               if s["name"] == name and s["url"] != station["url"])
            updated = [value for value in updated if value != key]
            msg = tr("removed_fav", name)
        else:
            updated.append(key)
            msg = tr("added_fav", name)
        if not save_favorites(updated):
            msg = tr("save_failed")
        self.refresh_list(select_url=station["url"])
        self["status_label"].setText(msg)

    def open_search(self):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        if VirtualKeyBoard is None:
            self.session.open(MessageBox, tr("no_keyboard"), MessageBox.TYPE_INFO, timeout=6)
            return
        self.session.openWithCallback(self.search_callback, VirtualKeyBoard, title=tr("search_station"), text=to_text(self.search_term))

    def search_callback(self, text=None):
        self.touch_activity()
        if text is None:
            return
        self.search_term = to_text(text).strip()
        self.refresh_list()

    def safe_info_string(self, info, attr_name):
        try:
            tag = getattr(iServiceInformation, attr_name, None)
            if tag is None:
                return text_type("")
            return to_text(info.getInfoString(tag)).strip()
        except Exception:
            return text_type("")

    def update_now_playing(self):
        station = self.playing_station_data
        if not station or not self.owns_service():
            return
        result = self.network_result
        if result and result[0] == self.network_meta_worker_id and result[1] > self.network_meta_last_update:
            self.network_meta_last_update, self.network_meta = result[1], result[2]
        if now() - self.network_meta_last_update > 3 * NETWORK_META_POLL_SECS:
            self.network_meta = {}
        network = self.network_meta
        try:
            info = self.session.nav.getCurrentService().info()
        except Exception:
            info = None
        title = self.safe_info_string(info, "sTagTitle")
        artist = self.safe_info_string(info, "sTagArtist")
        album = self.safe_info_string(info, "sTagAlbum")
        comment = self.safe_info_string(info, "sTagComment")
        if title in (station["name"], self.playing_url, "-"):
            title = u""
        if not title and " - " in comment:
            title = comment
        if not artist and " - " in title:
            artist, title = [part.strip() for part in title.split(" - ", 1)]
        source = u"Enigma2" if title or artist else u""
        if source:
            self.service_metadata_at = now()
        # A previous network sample must never supply the artist for a new service title.
        if not title and not artist:
            title = network.get("title") or network.get("radio_text") or network.get("program")
            artist = network.get("artist")
            album = network.get("album") or network.get("program") or network.get("stream_name")
            if title or artist:
                source = {"endpoint": u"API", "hybrid": u"ICY + API"}.get(network.get("source_kind"), u"ICY")
        values = (title, artist, album, source)
        if values == self.last_meta_blob:
            return
        self.last_meta_blob = values
        self["np_title"].setText(title or (station["name"] if artist else tr("metadata_missing")))
        self["np_artist"].setText(artist or u"")
        self.optional_label("np_album", album if album and album != title else u"")
        if self.theme == "default" and source:
            source = u"%s    /    %s" % (source, tr("metadata_active" if source == "Enigma2" else "metadata_network_active"))
        self["np_status"].setText(source or u"RADIO")

    def show_details(self):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        # Prefer the highlighted station; if the list is temporarily empty,
        # fall back to the station that is currently playing. Never fail
        # silently on INFO.
        station = self.get_current_station() or self.playing_station_data
        if not station:
            self.open_about()
            return
        text = tr("details_text", PLUGIN_VERSION, to_text(station.get("name", u"-")), to_text(station.get("genre", u"-")), to_text(station.get("country", u"-")), to_text(station.get("bitrate", u"-")), to_text(station.get("description", u"-")), radio.public_host(station.get("url")) or u"-", radio.public_host(station.get("homepage")) or u"-")
        try:
            self.session.open(MessageBox, text, MessageBox.TYPE_INFO)
        except Exception:
            self.open_about()

    def open_about(self):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        try:
            self.session.open(NeoRadioAbout)
            return
        except Exception:
            pass
        # Compatibility fallback for images that cannot render the custom
        # about skin. The project information must remain reachable.
        fallback = u"%s\n%s\n\n%s\n%s\n\n%s" % (
            tr('about_title'),
            tr('about_version', PLUGIN_VERSION),
            tr('about_author'),
            tr('about_website', PROJECT_URL),
            tr('about_scan'),
        )
        try:
            self.session.open(MessageBox, fallback, MessageBox.TYPE_INFO)
        except Exception:
            pass

    def open_filter_menu(self):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        options = []
        for item in self.get_filters():
            options.append((item, ("filter", item)))
        self.session.openWithCallback(self.menu_callback, ChoiceBox, title=tr("filter_title"), list=options)

    def open_main_menu(self):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        options = []
        if self.playing_station_data:
            options.append((tr("locate"), ("locate", None)))
            options.append((tr("stop"), ("stop", None)))
        options.append((tr("sleep"), ("sleep", None)))
        options.append((tr("menu_choose_filter"), ("choose_filter", None)))
        options.append((tr("menu_search"), ("open_search", None)))
        options.append((tr("menu_clear_search"), ("search", text_type(""))))
        options.append((tr("menu_keep", tr("yes") if config.plugins.neoradio.keep_playing.value else tr("no")), ("toggle_keep", None)))
        options.append((tr("menu_autoplay", tr("yes") if config.plugins.neoradio.autoplay_last.value else tr("no")), ("toggle_autoplay", None)))
        country_value = self.get_default_country() or tr("all_countries")
        picon_value = to_text(config.plugins.neoradio.picon_paths.value).strip() or u"auto"
        if len(picon_value) > 52:
            picon_value = picon_value[:49] + u"..."
        options.append((tr("menu_country", country_value), ("choose_country", None)))
        options.append((tr("menu_station_language", tr("all")), ("choose_station_language", None)))
        options.append((tr("menu_lang", language_label(config.plugins.neoradio.ui_language.value)), ("choose_language", None)))
        options.append((tr("menu_saver", screensaver_timeout_label()), ("choose_screensaver", None)))
        options.append((tr("menu_audio_theme", audio_theme_label()), ("choose_audio_theme", None)))
        options.append((tr("menu_skin_theme", skin_theme_label()), ("choose_skin_theme", None)))
        options.append((tr("menu_picons", picon_value), ("picon_paths", None)))
        options.append((tr("menu_radiobrowser"), ("radio_browser", None)))
        options.append((tr("menu_github_check"), ("github_check", None)))
        options.append((tr("menu_reload"), ("reload", None)))
        options.append((tr("menu_about"), ("about", None)))
        self.session.openWithCallback(self.menu_callback, ChoiceBox, title=tr("menu_title"), list=options)

    def menu_callback(self, answer):
        if not answer:
            return
        self.touch_activity()
        value = answer[1]
        action = value[0]
        payload = value[1]
        if action == "locate":
            self.locate_station()
        elif action == "sleep":
            self.choose_sleep()
        elif action == "stop":
            self.stop_radio()
        elif action == "filter":
            self.current_filter = to_text(payload)
            self.refresh_list()
        elif action == "choose_filter":
            self.open_filter_menu()
        elif action == "open_search":
            self.open_search()
        elif action == "search":
            self.search_term = text_type("")
            self.refresh_list()
        elif action == "toggle_keep":
            config.plugins.neoradio.keep_playing.value = not config.plugins.neoradio.keep_playing.value
            config.plugins.neoradio.keep_playing.save()
            configfile.save()
            self["status_label"].setText(tr("status_prefix", tr("menu_keep", tr("yes") if config.plugins.neoradio.keep_playing.value else tr("no"))))
        elif action == "toggle_autoplay":
            config.plugins.neoradio.autoplay_last.value = not config.plugins.neoradio.autoplay_last.value
            config.plugins.neoradio.autoplay_last.save()
            configfile.save()
            self["status_label"].setText(tr("status_prefix", tr("menu_autoplay", tr("yes") if config.plugins.neoradio.autoplay_last.value else tr("no"))))
        elif action == "choose_country":
            self.choose_country()
        elif action == "choose_language":
            self.choose_language()
        elif action == "choose_station_language":
            self.choose_station_language()
        elif action == "choose_screensaver":
            self.choose_screensaver()
        elif action == "choose_audio_theme":
            self.choose_audio_theme()
        elif action == "choose_skin_theme":
            self.choose_skin_theme()
        elif action == "picon_paths":
            current = to_text(config.plugins.neoradio.picon_paths.value)
            if VirtualKeyBoard is None:
                self.session.open(MessageBox, tr("no_keyboard_settings"), MessageBox.TYPE_INFO, timeout=7)
            else:
                self.session.openWithCallback(self.picon_paths_callback, VirtualKeyBoard, title=tr("picon_paths_title"), text=current)
        elif action == "radio_browser":
            self.open_radio_browser_country_menu()
        elif action == "github_check":
            self.check_github_updates()
        elif action == "reload":
            self.clear_picon_cache()
            self.base_stations = load_stations()
            self.refresh_list(select_name=to_text(config.plugins.neoradio.last_station.value), select_url=to_text(getattr(config.plugins.neoradio, "last_url", "").value))
            self.update_picon(self.get_picon_station())
            self["status_label"].setText(tr("status_prefix", tr("reloaded")))
        elif action == "about":
            self.open_about()

    def open_radio_browser_country_menu(self):
        if self.consume_screensaver_key():
            return
        self.touch_activity()
        self.start_radio_browser_manual_job('countries')

    def start_radio_browser_manual_job(self, mode, code=''):
        if self.rb_manual_running or self.rb_auto_running:
            self.session.open(MessageBox, tr('radiobrowser_busy'), MessageBox.TYPE_INFO, timeout=5)
            return
        mode = to_text(mode).strip()
        code = to_text(code).strip().upper()
        self.rb_manual_mode = mode
        self.rb_manual_code = code
        self.rb_manual_result = None
        self.rb_manual_error = None
        label = code if mode == 'stations' else 'countries'
        try:
            self["status_label"].setText(tr("status_prefix", tr("radiobrowser_downloading", label)))
        except Exception:
            pass
        if threading is None:
            try:
                self.rb_manual_result = self.radio_browser_manual_fetch(mode, code)
            except Exception as e:
                self.rb_manual_error = to_text(e)
            self.finish_radio_browser_manual_job()
            return
        self.rb_manual_running = True
        try:
            worker = threading.Thread(target=self.radio_browser_manual_worker, args=(mode, code))
            worker.setDaemon(True)
            worker.start()
            self.rb_manual_timer.start(250)
        except Exception as e:
            self.rb_manual_running = False
            self.rb_manual_error = to_text(e)
            self.finish_radio_browser_manual_job()

    def radio_browser_manual_fetch(self, mode, code):
        if mode == 'countries':
            return radio_browser_countrycodes()
        if mode == 'stations':
            limit = safe_int(getattr(config.plugins.neoradio.radio_browser_limit, 'value', RADIO_BROWSER_DEFAULT_LIMIT), RADIO_BROWSER_DEFAULT_LIMIT)
            return radio_browser_fetch_stations(code, limit)
        raise Exception('invalid Radio-Browser operation')

    def radio_browser_manual_worker(self, mode, code):
        try:
            self.rb_manual_result = self.radio_browser_manual_fetch(mode, code)
            self.rb_manual_error = None
        except Exception as e:
            self.rb_manual_result = None
            self.rb_manual_error = to_text(e)

    def on_radio_browser_manual_timer(self):
        if self.rb_manual_result is None and self.rb_manual_error is None:
            return
        try:
            self.rb_manual_timer.stop()
        except Exception:
            pass
        self.rb_manual_running = False
        self.finish_radio_browser_manual_job()

    def finish_radio_browser_manual_job(self):
        mode = self.rb_manual_mode
        code = self.rb_manual_code
        if self.rb_manual_error:
            self.session.open(MessageBox, tr("radiobrowser_fail", to_text(self.rb_manual_error)), MessageBox.TYPE_INFO, timeout=10)
            return
        if mode == 'countries':
            countries = self.rb_manual_result or []
            options = [(tr("radiobrowser_clear"), "__clear__")]
            for item in countries:
                item_code = to_text(item.get('name', '')).strip().upper()
                count = safe_int(item.get('stationcount', 0), 0)
                if item_code:
                    options.append((tr("radiobrowser_country_item", item_code, count), item_code))
            self.session.openWithCallback(self.radio_browser_country_callback, ChoiceBox, title=tr("radiobrowser_country_title"), list=options)
            return
        stations = self.rb_manual_result or []
        if not stations:
            self.session.open(MessageBox, tr("radiobrowser_empty", code), MessageBox.TYPE_INFO, timeout=8)
            return
        save_json_file(RADIO_BROWSER_STATIONS_FILE, stations)
        try:
            config.plugins.neoradio.radio_browser_countrycode.value = code
            config.plugins.neoradio.radio_browser_countrycode.save()
            configfile.save()
        except Exception:
            pass
        self.clear_picon_cache()
        self.base_stations = load_stations()
        self.current_filter = tr("all")
        self.refresh_list(select_name=to_text(stations[0].get('name', '')), select_url=to_text(stations[0].get('url', '')))
        self["status_label"].setText(tr("status_prefix", tr("radiobrowser_done", code, len(stations))))

    def radio_browser_country_callback(self, answer):
        if not answer:
            return
        self.touch_activity()
        code = to_text(answer[1]).strip().upper()
        if code == "__CLEAR__":
            save_json_file(RADIO_BROWSER_STATIONS_FILE, [])
            self.base_stations = load_stations()
            self.refresh_list()
            self["status_label"].setText(tr("status_prefix", tr("radiobrowser_cleared")))
            return
        if code:
            self.start_radio_browser_manual_job('stations', code)

    def choose_country(self):
        options = [(tr("all_countries"), u"")]
        for country in self.get_available_countries():
            options.append((country, country))
        self.session.openWithCallback(self.country_choice_callback, ChoiceBox, title=tr("choose_country"), list=options)

    def country_choice_callback(self, answer):
        if not answer:
            return
        value = to_text(answer[1]).strip()
        config.plugins.neoradio.default_country.value = value
        config.plugins.neoradio.default_country.save()
        configfile.save()
        self.current_filter = self.get_default_filter()
        self.refresh_list()
        if value:
            self["status_label"].setText(tr("status_prefix", tr("country_set", value)))
        else:
            self["status_label"].setText(tr("status_prefix", tr("country_all")))

    def get_available_station_languages(self):
        seen = {}
        result = []
        for station in self.base_stations:
            lang = normalize_station_language(station.get("language", u""), station.get("country", u""), station.get("name", u""), station.get("group", u""), station.get("url", u""))
            if lang and lang not in seen:
                seen[lang] = True
        for lang in STATION_LANGUAGE_ORDER:
            if lang in seen:
                result.append(lang)
        for lang in sorted(seen.keys()):
            if lang not in result:
                result.append(lang)
        return result

    def choose_station_language(self):
        options = [(tr("all"), u"")]
        for lang in self.get_available_station_languages():
            options.append((lang, lang))
        self.session.openWithCallback(self.station_language_choice_callback, ChoiceBox, title=tr("choose_station_language"), list=options)

    def station_language_choice_callback(self, answer):
        if not answer:
            return
        value = normalize_station_language(answer[1]) if to_text(answer[1]).strip() else u""
        self.current_filter = format_language_filter(value) if value else tr("all")
        config.plugins.neoradio.last_filter.value = self.current_filter
        config.plugins.neoradio.last_filter.save()
        configfile.save()
        self.refresh_list(select_name=to_text(config.plugins.neoradio.last_station.value), select_url=to_text(getattr(config.plugins.neoradio, "last_url", "").value))
        if value:
            self["status_label"].setText(tr("status_prefix", tr("station_language_set", value)))

    def choose_language(self):
        options = [(tr("auto"), "auto"), (tr("polish"), "pl"), (tr("english"), "en")]
        self.session.openWithCallback(self.language_choice_callback, ChoiceBox, title=tr("choose_language"), list=options)

    def language_choice_callback(self, answer):
        if not answer:
            return
        value = to_text(answer[1]).strip() or 'auto'
        config.plugins.neoradio.ui_language.value = value
        config.plugins.neoradio.ui_language.save()
        configfile.save()
        self.apply_language()
        self.current_filter = self.get_default_filter() if self.current_filter in (tr("all"), tr("favorites")) else self.current_filter
        self.refresh_list(select_name=to_text(config.plugins.neoradio.last_station.value), select_url=to_text(getattr(config.plugins.neoradio, "last_url", "").value))
        self["status_label"].setText(tr("status_prefix", tr("lang_set", language_label(value))))

    def choose_screensaver(self):
        options = [(tr("screensaver_off"), "0"), (screensaver_timeout_label(1), "1"), (screensaver_timeout_label(2), "2"), (screensaver_timeout_label(3), "3"), (screensaver_timeout_label(5), "5"), (screensaver_timeout_label(10), "10")]
        self.session.openWithCallback(self.screensaver_choice_callback, ChoiceBox, title=tr("choose_saver"), list=options)

    def screensaver_choice_callback(self, answer):
        if not answer:
            return
        value = to_text(answer[1]).strip() or '0'
        config.plugins.neoradio.screensaver_timeout.value = value
        config.plugins.neoradio.screensaver_timeout.save()
        configfile.save()
        self.touch_activity()
        self["status_label"].setText(tr("status_prefix", tr("saver_set", screensaver_timeout_label(int(value)))))

    def choose_audio_theme(self):
        options = [(tr("theme_dark_premium"), "dark"), (tr("theme_blue_premium"), "blue")]
        self.session.openWithCallback(self.audio_theme_choice_callback, ChoiceBox, title=tr("choose_audio_theme"), list=options)

    def audio_theme_choice_callback(self, answer):
        if not answer:
            return
        value = to_text(answer[1]).strip().lower() or 'dark'
        if value not in ('dark', 'blue'):
            value = 'dark'
        config.plugins.neoradio.audio_theme.value = value
        config.plugins.neoradio.audio_theme.save()
        configfile.save()
        self.update_audio_control_cards()
        self["status_label"].setText(tr("status_prefix", tr("theme_set", audio_theme_label(value))))

    def audio_toggle_theme_shortcut(self):
        if self.consume_screensaver_key():
            return
        current = to_text(getattr(config.plugins.neoradio.audio_theme, 'value', 'dark')).strip().lower()
        value = 'blue' if current == 'dark' else 'dark'
        config.plugins.neoradio.audio_theme.value = value
        config.plugins.neoradio.audio_theme.save()
        configfile.save()
        self.touch_activity()
        self.update_audio_control_cards()
        self["status_label"].setText(tr("status_prefix", tr("theme_set", audio_theme_label(value))))

    def choose_skin_theme(self):
        options = [(tr("skin_default"), "default"), (tr("skin_retro"), "retro"), (tr("skin_future"), "future")]
        self.session.openWithCallback(self.skin_theme_choice_callback, ChoiceBox, title=tr("choose_skin_theme"), list=options)

    def skin_theme_choice_callback(self, answer):
        if not answer:
            return
        value = to_text(answer[1]).strip().lower() or 'default'
        if value not in ('default', 'retro', 'future'):
            value = 'default'
        config.plugins.neoradio.skin_theme.value = value
        config.plugins.neoradio.skin_theme.save()
        configfile.save()
        self.touch_activity()
        self["status_label"].setText(tr("status_prefix", tr("skin_theme_set", skin_theme_label(value))))
        try:
            self.session.open(MessageBox, tr("skin_reopen_hint"), MessageBox.TYPE_INFO, timeout=6)
        except Exception:
            pass

    def github_url_callback(self, text=None):
        if text is None:
            return
        value = to_text(text).strip()
        config.plugins.neoradio.github_manifest_url.value = value
        config.plugins.neoradio.github_manifest_url.save()
        configfile.save()
        self["status_label"].setText(tr("status_prefix", tr("menu_github_url", value or tr("none"))))

    def check_github_updates(self):
        url = to_text(config.plugins.neoradio.github_manifest_url.value).strip() or DEFAULT_GITHUB_MANIFEST_URL
        if not url:
            self.session.open(MessageBox, tr("github_not_set"), MessageBox.TYPE_INFO, timeout=6)
            return
        try:
            if to_text(urlparse(url).scheme).lower() != 'https':
                raise Exception('update manifest must use HTTPS')
        except Exception:
            self.session.open(MessageBox, tr("github_error"), MessageBox.TYPE_INFO, timeout=6)
            return
        if self.github_check_running or self.github_update_running:
            self.session.open(MessageBox, tr("github_update_busy"), MessageBox.TYPE_INFO, timeout=5)
            return
        self["status_label"].setText(tr("status_prefix", tr("github_checking")))
        self.github_check_result = None
        self.github_check_error = None
        if threading is None:
            try:
                self.github_check_result = self.fetch_github_manifest(url)
            except Exception as e:
                self.github_check_error = to_text(e)
            self.finish_github_check()
            return
        self.github_check_running = True
        try:
            worker = threading.Thread(target=self.github_check_worker, args=(url,))
            worker.setDaemon(True)
            worker.start()
            self.github_check_timer.start(250)
        except Exception as e:
            self.github_check_running = False
            self.github_check_error = to_text(e)
            self.finish_github_check()

    def fetch_github_manifest(self, url):
        raw = fetch_text_url(url, timeout=10)
        info = json.loads(raw)
        if not isinstance(info, dict):
            raise Exception('invalid manifest')
        remote_version = to_text(info.get('version', u'')).strip()
        if not remote_version:
            raise Exception('missing version')
        return info

    def github_check_worker(self, url):
        try:
            self.github_check_result = self.fetch_github_manifest(url)
            self.github_check_error = None
        except Exception as e:
            self.github_check_result = None
            self.github_check_error = to_text(e)

    def on_github_check_timer(self):
        if self.github_check_result is None and self.github_check_error is None:
            return
        try:
            self.github_check_timer.stop()
        except Exception:
            pass
        self.github_check_running = False
        self.finish_github_check()

    def finish_github_check(self):
        if self.github_check_error:
            self.session.open(MessageBox, tr("github_error"), MessageBox.TYPE_INFO, timeout=6)
            return
        info = self.github_check_result or {}
        remote_version = to_text(info.get('version', u'')).strip()
        if is_remote_version_newer(remote_version, PLUGIN_VERSION):
            package = select_package(info)
            if not package:
                self.session.open(MessageBox, tr("github_missing_ipk"), MessageBox.TYPE_INFO, timeout=8)
                return
            self.github_update_info = package
            changelog = to_text(info.get('changelog', u'-')).strip() or u'-'
            prompt = tr("github_install_prompt", remote_version, changelog)
            self.session.openWithCallback(self.github_install_prompt_callback, MessageBox, prompt, MessageBox.TYPE_YESNO)
        else:
            self.session.open(MessageBox, tr("github_up_to_date"), MessageBox.TYPE_INFO, timeout=6)

    def github_install_prompt_callback(self, answer):
        if not answer or self.github_update_running or self.closed_radio:
            return
        self.touch_activity()
        self.github_update_result = self.github_update_error = None
        self.github_update_running = True
        self["status_label"].setText(tr("github_installing", self.github_update_info["version"]))
        try:
            worker = threading.Thread(target=self.github_update_worker)
            worker.daemon = True
            worker.start()
            self.github_update_timer.start(300)
        except Exception as error:
            self.github_update_error = to_text(error)
            self.on_github_update_timer()

    def github_update_worker(self):
        try:
            self.github_update_result = prepare_update(self.github_update_info)
            if self.closed_radio:
                remove_download(self.github_update_result)
        except Exception as error:
            self.github_update_error = to_text(error)

    def on_github_update_timer(self):
        if self.github_update_result is None and self.github_update_error is None:
            return
        self.github_update_timer.stop()
        info = self.github_update_info
        if self.github_update_error is not None:
            self.github_update_running = False
            msg = tr("github_download_fail", info["version"], self.github_update_error)
            self["status_label"].setText(tr("github_error"))
            self.session.open(MessageBox, msg, MessageBox.TYPE_INFO, timeout=12)
            return
        args = [info["manager"], "install" if info["suffix"] == "ipk" else "-i", self.github_update_result]
        try:
            if ComponentsConsole is not None:
                self.github_console = ComponentsConsole()
                self.github_console.ePopen(" ".join(args), self.github_install_finished)
            else:
                self.github_install_finished("", subprocess.call(args))
        except Exception as error:
            self.github_install_finished(to_text(error), 1)

    def github_install_finished(self, result, retval, extra_args=None):
        remove_download(self.github_update_result)
        self.github_update_running = False
        if self.closed_radio:
            return
        remote_version = self.github_update_info["version"]
        if retval == 0:
            self["status_label"].setText(tr("github_restart_later"))
            self.session.openWithCallback(self.github_restart_callback, MessageBox,
                                          tr("github_install_ok", remote_version), MessageBox.TYPE_YESNO)
        else:
            self["status_label"].setText(tr("github_error"))
            output = to_text(result).strip()[-700:] or u"Exit code %s" % retval
            msg = tr("github_install_fail", remote_version, output)
            self.session.open(MessageBox, msg, MessageBox.TYPE_INFO, timeout=12)

    def github_restart_callback(self, answer):
        if answer:
            self["status_label"].setText(tr("status_prefix", tr("github_restarting")))
            if TryQuitMainloop is not None:
                try:
                    self.session.open(TryQuitMainloop, 3)
                    return
                except Exception:
                    pass
            self["status_label"].setText(tr("github_restart_later"))
        else:
            self["status_label"].setText(tr("status_prefix", tr("github_restart_later")))

    def picon_paths_callback(self, text=None):
        if text is None:
            return
        value = to_text(text).strip()
        config.plugins.neoradio.picon_paths.value = value
        config.plugins.neoradio.picon_paths.save()
        configfile.save()
        self.clear_picon_cache()
        self.update_picon(self.get_picon_station())
        if value:
            self["status_label"].setText(tr("status_prefix", tr("saved_picons")))
        else:
            self["status_label"].setText(tr("status_prefix", tr("auto_picons")))

    def close_plugin(self):
        if self.consume_screensaver_key():
            return
        if self.github_update_running:
            self["status_label"].setText(tr("github_update_busy"))
            return
        self.shutdown()
        self.close()

    def shutdown(self):
        global _kept_service
        if self.closed_radio:
            return
        self.closed_radio = True
        events = getattr(self.session.nav, "event", [])
        if self.playback_event in events:
            events.remove(self.playback_event)
        if self.github_update_result and self.github_console is None:
            remove_download(self.github_update_result)
        self.cancel_request()
        self.network_meta_worker_id += 1
        self.remote_picon_worker_id += 1
        for timer_obj in (self.timer, self.saver_timer, self.rb_auto_timer, self.rb_manual_timer,
                          self.remote_picon_timer, self.github_update_timer, self.github_check_timer):
            timer_obj.stop()
        try:
            nav = self.session.nav
            owned = self.owns_service()
            if owned and self.playing_station_data and config.plugins.neoradio.keep_playing.value:
                _kept_service = (self.current_service, self.previous_service, self.playing_station_data,
                                 self.playing_url, self.started_at)
            elif owned or (self.silenced and nav.getCurrentlyPlayingServiceReference() is None):
                if self.previous_service is not None:
                    nav.playService(self.previous_service)
                elif owned:
                    nav.stopService()
        except Exception:
            pass


def main(session, **kwargs):
    session.open(NeoRadioMain)


def Plugins(**kwargs):
    return [PluginDescriptor(name=PLUGIN_TITLE, description=tr("plugin_desc"), where=[PluginDescriptor.WHERE_PLUGINMENU, PluginDescriptor.WHERE_EXTENSIONSMENU], icon="plugin.png", fnc=main)]
