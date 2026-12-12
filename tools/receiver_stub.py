"""Small offline Enigma2 surface used by regression tests and skin previews."""
import importlib
import sys
import types
from pathlib import Path
from unittest.mock import Mock
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_DIR = ROOT / "pkgroot/usr/lib/enigma2/python/Plugins/Extensions/NeoRadio"
WIDTH = 1920
FONT = None


def module(name, **kwargs):
    obj = types.ModuleType(name)
    vars(obj).update(kwargs)
    sys.modules[name] = obj
    return obj


class Point:
    def __init__(self, x, y):
        self.pair = x, y

    def x(self):
        return self.pair[0]

    def y(self):
        return self.pair[1]

    width = x
    height = y


def pair(value):
    return tuple(map(int, value.split(",")))


class Widget:
    instance = None

    def __init__(self, text=""):
        self.text = text
        self.visible = True
        self.path = None

    def bind(self, element):
        self.instance = self
        self.pos = Point(*pair(element.get("position")))
        self.dim = Point(*pair(element.get("size")))
        self.font = int(element.get("font", "Regular;20").split(";")[1])

    def setScale(self, scale):
        self.scale = scale

    def move(self, point):
        self.pos = point

    def resize(self, size):
        self.dim = size

    def position(self):
        return self.pos

    def size(self):
        return self.dim

    def calculateSize(self):
        width = FONT(self.font).getlength(self.text) if FONT else len(self.text)*self.font*.52
        return Point(int(width), self.font)

    def setPixmapFromFile(self, path):
        assert Path(path).exists()
        self.path = path

    def setText(self, text):
        self.text = text

    def setValue(self, value):
        self.value = value

    def hide(self):
        self.visible = False

    def show(self):
        self.visible = True


class Label(Widget):
    def bind(self, element):
        # The native eLabel is a separate object, with its own text.
        super().bind(element)
        self.instance = Widget(self.text)
        self.instance.bind(element)


class Screen(dict):
    def __init__(self, session):
        super().__init__()
        self.session = session
        self.onClose, self.onLayoutFinish = [], []

    def setTitle(self, title):
        self.title = title

    def layout(self):
        self.xml = ET.fromstring(self.skin)
        for tag in self.xml.findall("widget"):
            self[tag.get("name")].bind(tag)
        for callback in self.onLayoutFinish:
            callback()
        return self

    def close(self):
        for callback in self.onClose:
            callback()


class Timer:
    def __init__(self):
        self.callback = []
        self.active = False

    def start(self, *args):
        self.active = True

    def stop(self):
        self.active = False


class ListWidget(Widget):
    def __init__(self, entries):
        super().__init__()
        self.onSelectionChanged = []
        self.setList(entries)

    def setList(self, entries):
        self.entries = entries
        self.moveToIndex(0)

    def moveToIndex(self, index):
        self.index = min(max(0, index), max(0, len(self.entries)-1))
        for callback in self.onSelectionChanged:
            callback()

    def getSelectedIndex(self):
        return self.index

    def down(self):
        self.moveToIndex(self.index+1)

    def up(self):
        self.moveToIndex(self.index-1)

    pageUp = up
    pageDown = down


class Reference:
    def __init__(self, kind, flags, url):
        self.url = url

    def setName(self, value):
        self.name = value

    def toString(self):
        return self.url


class Navigation:
    def __init__(self):
        self.current = Reference(1, 0, "tv")
        self.starts = []
        self.reject = False
        self.tags = {}
        self.event = []

    def getCurrentlyPlayingServiceReference(self):
        return self.current

    def getCurrentService(self):
        return self

    def info(self):
        return self

    def getInfoString(self, tag):
        return self.tags.get(tag, "")

    def playService(self, ref):
        if self.reject:
            return 1
        self.current = ref
        self.starts.append(ref.url)
        return 0

    def stopService(self):
        self.current = None


class Session:
    def __init__(self):
        self.nav = Navigation()
        self.open = Mock()
        self.openWithCallback = Mock()


def config_field(default=None, **kwargs):
    return types.SimpleNamespace(value=default, save=Mock())


module("Plugins", __path__=[])
module("Plugins.Plugin", PluginDescriptor=Mock())
module("Screens", __path__=[])
module("Screens.Screen", Screen=Screen)
module("Screens.MessageBox", MessageBox=Mock())
module("Screens.ChoiceBox", ChoiceBox=Mock())
module("Screens.VirtualKeyBoard", VirtualKeyBoard=Mock())
module("Components", __path__=[])
module("Components.ActionMap", ActionMap=lambda contexts, actions, *args: actions)
module("Components.Label", Label=Label)
module("Components.Pixmap", Pixmap=Widget)
module("Components.ProgressBar", ProgressBar=Widget)
module("Components.MenuList", MenuList=ListWidget)
module("Components.config", config=types.SimpleNamespace(plugins=types.SimpleNamespace()),
       ConfigSubsection=types.SimpleNamespace, ConfigText=config_field, ConfigYesNo=config_field, configfile=Mock())
module("Tools", __path__=[])
module("Tools.Directories", resolveFilename=lambda *a: "/nonexistent", SCOPE_CONFIG=0)
module("enigma", eTimer=Timer, eServiceReference=Reference, ePoint=Point, eSize=Point,
       iServiceInformation=types.SimpleNamespace(sTagTitle="title", sTagArtist="artist",
                                                sTagAlbum="album", sTagComment="comment"),
       getDesktop=lambda i: types.SimpleNamespace(size=lambda: Point(WIDTH, WIDTH*9//16)))
sys.path.insert(0, str(PLUGIN_DIR.parent))
plugin = importlib.import_module("NeoRadio.plugin")
cfg = plugin.config.plugins.neoradio
plugin.RADIO_BROWSER_AUTO_ON_EMPTY = False
plugin.radio_browser_register_click_async = Mock()
plugin.NeoRadioMain.start_remote_picon_worker = Mock()
plugin.NeoRadioMain.start_network_metadata_worker = lambda self, *_: self.reset_network_metadata()
plugin.NeoRadioMain.get_picon_dirs = lambda self: []
plugin.NeoRadioMain.bouquet_picon_candidates = lambda *args: []


def setup(folder, sample=True):
    cfg.ui_language.value = "pl"
    cfg.last_filter.value = "All"
    cfg.autoplay_last.value = cfg.keep_playing.value = False
    cfg.last_station.value = cfg.last_url.value = ""
    cfg.screensaver_timeout.value = "0"
    plugin._kept_service = None
    for name in ("USER_STATIONS_FILE", "HISTORY_FILE", "FAV_FILE", "RADIO_BROWSER_STATIONS_FILE"):
        setattr(plugin, name, str(Path(folder)/name))
    plugin.BASE_STATIONS_FILE = str(PLUGIN_DIR/"stations.json")
    if sample:
        plugin.BASE_STATIONS_FILE = str(Path(folder)/"base.json")
        plugin.save_json_file(plugin.BASE_STATIONS_FILE, [
            {"name": name, "url": "https://radio.example/%s" % index,
             "bitrate": "192", "country": "Polska", "genre": "Pop",
             "description": "Muzyka, wiadomości i audycje na żywo", "language": "Polski"}
            for index, name in enumerate(("Antyradio", "ChilliZet", "Czwórka", "Dwójka", "Jedynka",
                                          "Polskie Radio 24", "Radio 357", "Radio Eska", "Radio Łódź",
                                          "Radio Nowy Świat", "Radio ZET", "RMF Classic", "RMF FM", "Trójka"))
        ])


def screen(theme="default", width=1920, session=None):
    global WIDTH
    WIDTH = width
    cfg.skin_theme.value = theme
    return plugin.NeoRadioMain(session or Session()).layout()
