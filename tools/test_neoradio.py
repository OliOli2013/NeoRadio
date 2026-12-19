#!/usr/bin/env python3
"""Offline regression tests. No receiver, network, mixer or real user files required."""
import hashlib
import itertools
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import tempfile
import threading
import types
import unittest
from unittest.mock import patch

import receiver_stub as e2
from receiver_stub import cfg, plugin as p

radio = p.radio


class CoreTest(unittest.TestCase):
    def test_stream_identity(self):
        self.assertEqual(radio.stream_key("HTTPS://Radio.Example/foo#live"), "https://radio.example/foo")
        urls = ["https://r.test/live?a=1", "https://r.test/live?a=2", "https://r.test/LIVE?a=1",
                "https://r.test/live/?a=1", "https://r.test/live?a=%2F", "https://r.test/live?a=/"]
        self.assertEqual(len(set(map(radio.stream_key, urls))), len(urls))
        self.assertEqual(radio.public_host("https://a:secret@Radio.Test/token?x=key"), "radio.test")
        self.assertFalse(radio.is_http("https://a.test/hi\nx"))
        self.assertFalse(radio.is_http("http://[broken"))

    def test_playlists(self):
        base = "https://r.test/path/list.pls?q=1"
        for text, result in [
            ("[playlist]\r\nFile1=/music\r\nTitle1=Foo", "https://r.test/music"),
            ("\ufeff#EXTM3U\n#EXTINF:-1,Radio\n../a.mp3", "https://r.test/a.mp3"),
            ("<ASX><Ref HREF='https://s.test/x?a=1&amp;b=2'/></ASX>", "https://s.test/x?a=1&b=2"),
            ("<playlist><track><location>stream.mp3</location></track></playlist>", "https://r.test/path/stream.mp3"),
            ("file:///etc/passwd", None), ("<html>https://s.test/play</html>", None),
            ("#EXTM3U\n#EXT-X-TARGETDURATION:7\ncut.ts", base),
        ]:
            with self.subTest(text=text):
                self.assertEqual(radio.playlist_entry(text, base), result)

    def test_resolver(self):
        never = lambda _: self.fail("unexpected download")
        direct = "https://r.test/channel.m3u8?channel=2"
        self.assertEqual(radio.resolve_stream(direct, never), direct)
        url = "https://r.test/list.pls"
        def fetch(address):
            return ("File1=b.m3u", "https://cdn.test/redir/a.pls") if address == url else ("./live.mp3", address)
        self.assertEqual(radio.resolve_stream(url, fetch), "https://cdn.test/redir/live.mp3")
        self.assertIsNone(radio.resolve_stream(url, lambda u: (url, u)))
        self.assertIsNone(radio.resolve_stream(url, never, lambda: True))
        self.assertIsNone(radio.resolve_stream("file:///bad", never))

    def test_local_playlist_and_icy_transport(self):
        class Fixture(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(handler):
                if handler.path == "/start.pls":
                    handler.send_response(302)
                    handler.send_header("Location", "/lists/live.m3u")
                    handler.end_headers()
                elif handler.path == "/lists/live.m3u":
                    handler.send_response(200)
                    handler.end_headers()
                    handler.wfile.write(b"#EXTM3U\n../live?channel=2\n")
                elif handler.path == "/live?channel=2" and handler.headers.get("Icy-MetaData") == "1":
                    tag = "StreamTitle='Marcin - Rock'n'roll';".encode().ljust(48, b"\0")
                    handler.wfile.write(b"ICY 200 OK\r\nicy-metaint: 4\r\n\r\n1234\x03" + tag)
                else:
                    handler.send_error(404)
        with HTTPServer(("127.0.0.1", 0), Fixture) as server:
            task = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .025}, daemon=True)
            task.start()
            try:
                base = "http://127.0.0.1:%s" % server.server_port
                url = radio.resolve_stream(base+"/start.pls", p.fetch_playlist)
                self.assertEqual(url, base+"/live?channel=2")
                data = p.fetch_icy_stream_metadata(url)
                self.assertEqual(data["artist"], "Marcin")
                self.assertEqual(data["title"], "Rock'n'roll")
            finally:
                server.shutdown()
                task.join(2)

    def test_fit_and_time(self):
        self.assertEqual(radio.duration(3700), "01:01:40")
        self.assertEqual(radio.duration(-20), "00:00")
        self.assertEqual(radio.fit_text("123456789", 6, len), "123...")
        self.assertEqual(radio.fit_text("Łódź\nRadio", 12, len), "Łódź Radio")


class PlayerTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        e2.setup(self.folder.name)

    def test_all_skins(self):
        for theme, width, lang in itertools.product(("default", "retro", "future"), (1280, 1920), ("en", "pl")):
            with self.subTest(theme=theme, width=width, lang=lang):
                cfg.ui_language.value = lang
                s = e2.screen(theme, width)
                w, h = e2.pair(s.xml.get("size"))
                normal = {}
                for tag in s.xml:
                    x, y = e2.pair(tag.get("position"))
                    tw, th = e2.pair(tag.get("size"))
                    self.assertTrue(x >= 0 and y >= 0 and tw > 1 and th > 1 and x+tw <= w and y+th <= h, tag.attrib)
                    if tag.tag == "ePixmap":
                        self.assertTrue(Path(tag.get("pixmap")).exists())
                    if tag.tag == "widget" and not tag.get("name").startswith("saver_"):
                        name = tag.get("name")
                        self.assertNotIn(name, normal)
                        for other, (a, b, aw, bh) in normal.items():
                            self.assertTrue(x+tw <= a or a+aw <= x or y+th <= b or b+bh <= y, (name, other))
                        normal[name] = x, y, tw, th
                self.assertTrue({"station_list", "sleep_label", "key_info", "np_title", "credits_footer"} <= normal.keys())
                s.session.nav.tags["title"] = "Długi tytuł " * 85
                s.play_current()
                self.assertTrue(s["np_title"].text.endswith("..."))
                s.show_screensaver_overlay()
                for step in range(160):
                    s.update_screensaver_overlay()
                    for name in ("clock", "date", "hint", "station", "picon"):
                        obj = s["saver_"+name].instance
                        self.assertLessEqual(obj.pos.x()+obj.dim.width(), w)
                        self.assertLessEqual(obj.pos.y()+obj.dim.height(), h)
                s["actions"]["8"]()
                self.assertFalse(s.saver_visible)
                self.assertFalse(s.session.openWithCallback.called)
                s.close_plugin()
                self.assertFalse(any(t.active for t in vars(s).values() if isinstance(t, e2.Timer)))

    def test_about(self):
        for width in (1280, 1920):
            e2.WIDTH = width
            screen = p.NeoRadioAbout(e2.Session())
            screen.skin = p.get_about_skin()
            screen.layout()
            self.assertIn(p.PLUGIN_VERSION, screen["version"].text)
            self.assertTrue(screen["qr"].path)

    def test_catalogue(self):
        e2.setup(self.folder.name, sample=False)
        s = e2.screen()
        keys = [p.station_identity_key(i) for i in s.base_stations]
        self.assertTrue(keys)
        self.assertEqual(len(keys), len(set(keys)))
        self.assertNotIn("null", [i["picon_url"] for i in s.base_stations])

    def test_selection_not_playback(self):
        s = e2.screen()
        p.configfile.save.reset_mock()
        s.move_down()
        self.assertFalse(p.configfile.save.called)
        self.assertFalse(s.session.nav.starts)
        s.play_current()
        url = cfg.last_url.value
        self.assertTrue(url)
        s.page_down()
        s.on_timer()
        self.assertNotEqual(s.get_current_station()["url"], url)
        self.assertEqual(s.playing_station_data["url"], url)
        self.assertEqual(cfg.last_url.value, url)
        s.locate_station()
        self.assertEqual(s.get_current_station()["url"], url)
        s.close_plugin()
        self.assertEqual(s.session.nav.current.url, "tv")
        cfg.autoplay_last.value = True
        self.assertEqual(e2.screen().session.nav.starts, [url])

    def test_missing_last_does_not_play_first(self):
        cfg.last_station.value = "Antyradio"
        cfg.last_url.value = "https://r.test/gone"
        cfg.autoplay_last.value = True
        s = e2.screen()
        self.assertFalse(s.session.nav.starts)
        s.close_plugin()
        self.assertFalse(s.session.nav.starts)

    def test_failure_does_not_overwrite_history(self):
        s = e2.screen()
        s.play_current()
        s.move_down()
        s.session.nav.reject = True
        s.play_current()
        self.assertEqual(s.playing_station_data["url"], cfg.last_url.value)
        self.assertEqual(len(p.load_history()), 1)
        self.assertNotEqual(cfg.last_url.value, s.get_current_station()["url"])

    def test_delayed_play_service(self):
        s = e2.screen()
        with patch.object(s.session.nav, "playService", return_value=0):
            s.play_current()
        self.assertEqual(p.load_history(), [])
        s.session.nav.current = s.current_service
        s.on_timer()
        self.assertEqual(len(p.load_history()), 1)

    def test_end_event(self):
        events = types.SimpleNamespace(evEOF=1, evTuneFailed=2, evStart=3)
        with patch.object(p, "iPlayableService", events):
            s = e2.screen()
            s.play_current()
            s.session.nav.event[0](events.evEOF)
            s.on_timer()
            self.assertIsNone(s.playing_station_data)
            s.close_plugin()
            self.assertEqual(s.session.nav.event, [])

    def test_quick_switch_and_close(self):
        for closing in (False, True):
            with self.subTest(closing=closing):
                s = e2.screen()
                s["station_list"].moveToIndex(0)
                s.filtered_stations[0]["url"] = "https://r.test/slow.pls"
                gate = threading.Event()
                def fetch(url):
                    gate.wait(2)
                    return "https://r.test/stale", url
                with patch.object(p, "fetch_playlist", side_effect=fetch):
                    s.play_current()
                    worker = s.resolver
                    if closing:
                        s.close_plugin()
                    else:
                        s.move_down()
                        s.play_current()
                    gate.set()
                    worker.join(3)
                    s.poll_playlist()
                expected = [] if closing else [s.get_current_station()["url"]]
                self.assertEqual(s.session.nav.starts, expected)

    def test_latest_playlist(self):
        s = e2.screen()
        for i in range(3):
            s.filtered_stations[i]["url"] += ".pls"
        gate = threading.Event()
        def fetch(url):
            gate.wait(2)
            return url[:-4]+".mp3", url
        with patch.object(p, "fetch_playlist", side_effect=fetch):
            s.play_current()
            for _ in range(2):
                s.move_down()
                s.play_current()
            gate.set()
            for _ in range(2):
                s.resolver.join(3)
                s.poll_playlist()
        self.assertEqual(s.session.nav.starts, [s.get_current_station()["url"][:-4]+".mp3"])

    def test_old_favorite_and_duplicate_names(self):
        streams = [{"name": "Radio", "url": "https://r.test/?ch=" + ch} for ch in ("1", "2")]
        p.save_json_file(p.BASE_STATIONS_FILE, streams)
        p.save_favorites(["Radio"])
        s = e2.screen()
        self.assertEqual(len(s.filtered_stations), 2)
        s.toggle_favorite()
        self.assertFalse(s.is_favorite(s.base_stations[0]))
        self.assertTrue(s.is_favorite(s.base_stations[1]))
        self.assertNotIn("?ch=", Path(p.FAV_FILE).read_text())
        s.move_down()
        s.play_current()
        s.move_up()
        s.play_current()
        self.assertEqual(len(p.load_history()), 2)
        self.assertTrue(all(i["played_at"] for i in p.load_history()))

    def test_search_and_background_refresh(self):
        s = e2.screen()
        s.search_callback("lodz")
        selected = s.get_current_station()
        self.assertEqual(selected["name"], "Radio Łódź")
        s.finish_radio_browser_autoload("PL", [{"name": "Radio X", "url": "https://r.test/x"}])
        self.assertEqual(s.get_current_station()["url"], selected["url"])
        s.play_current()
        s.search_callback("no-such-name")
        self.assertIsNone(s.get_current_station())
        self.assertEqual(s.playing_station_data["url"], selected["url"])

    def test_user_source_precedes_directory(self):
        p.save_json_file(p.USER_STATIONS_FILE, [{"url": "https://radio.example/0", "name": "Moje radio"}])
        data = p.load_stations()
        names = [row["name"] for row in data]
        self.assertIn("Moje radio", names)
        self.assertNotIn("Antyradio", names)

    def test_metadata_ownership_expiry_and_station_change(self):
        s = e2.screen()
        s.session.nav.tags["title"] = "TV"
        s.on_timer()
        self.assertNotIn("TV", s["np_title"].text)
        s.session.nav.tags.clear()
        s.play_current()
        token = s.network_meta_worker_id
        s.network_result = token, p.now(), {"title": "Song", "artist": "Artist"}
        s.on_timer()
        self.assertEqual(s["np_title"].text, "Song")
        s.session.nav.tags["title"] = "New"
        s.on_timer()
        self.assertEqual(s["np_artist"].text, "")
        s.session.nav.tags.clear()
        with patch.object(p, "now", return_value=p.now()+200):
            s.on_timer()
            self.assertNotEqual(s["np_title"].text, "Song")
        s.move_down()
        s.play_current()
        s.network_result = token, p.now(), {"title": "Stale"}
        s.on_timer()
        self.assertNotEqual(s["np_title"].text, "Stale")

    def test_sleep_stop_and_cancel(self):
        s = e2.screen()
        s.play_current()
        s.set_sleep(("15", 15))
        s.set_sleep(("Off", 0))
        self.assertIsNone(s.sleep_deadline)
        s.set_sleep(("15", 15))
        s.show_screensaver_overlay()
        with patch.object(p, "now", return_value=s.sleep_deadline+1):
            s.on_timer()
        self.assertIsNone(s.session.nav.current)
        self.assertIsNone(s.playing_station_data)
        s.close_plugin()
        s.close_plugin()
        self.assertEqual(s.session.nav.current.url, "tv")

    def test_external_channel_is_not_interrupted(self):
        s = e2.screen()
        s.play_current()
        s.session.nav.current = e2.Reference(1, 0, "external")
        s.sleep_deadline = p.now()-2
        s.on_timer()
        s.close_plugin()
        self.assertEqual(s.session.nav.current.url, "external")

    def test_continue_and_reopen(self):
        cfg.keep_playing.value = True
        s = e2.screen()
        s.play_current()
        s.close_plugin()
        cfg.keep_playing.value = False
        reopened = e2.screen(session=s.session)
        self.assertTrue(reopened.owns_service())
        reopened.close_plugin()
        self.assertEqual(s.session.nav.current.url, "tv")
        self.assertEqual(len(s.session.nav.starts), 2)

    def test_one_point_steps_for_all_skins(self):
        for theme, width in itertools.product(("default", "future", "retro"), (1280, 1920)):
            with self.subTest(theme=theme, width=width):
                screen = e2.screen(theme, width)
                mixer = types.SimpleNamespace(level=38, muted=False)
                def write(left, right):
                    self.assertEqual(left, right)
                    mixer.level = left
                mixer.getVolume = lambda: mixer.level
                mixer.setVolume = write
                mixer.isMuted = lambda: mixer.muted
                mixer.volumeToggleMute = lambda: setattr(mixer, "muted", not mixer.muted)
                mixer.volumeUp = lambda: self.fail("Never use the image's default step")
                screen.get_audio_volume_controller = lambda: mixer
                status = screen["status_label"].text
                screen.show_screensaver_overlay()
                for key, expected in (("volumeUp", 39), ("volumeUpLong", 39), ("volumeUp", 40),
                                      ("volumeUpStop", 40), ("volumeDown", 39)):
                    screen["actions"][key]()
                    self.assertFalse(screen.saver_visible)
                    self.assertEqual(mixer.level, expected)
                    self.assertEqual(screen["volume_card"].value, expected)
                    self.assertIn("%s%%" % expected, screen["volume_label"].text)
                self.assertEqual(screen["status_label"].text, status)
                screen.volume_mute()
                self.assertIn(p.tr("volume_muted"), screen["volume_label"].text)
                self.assertEqual(screen["volume_card"].value, 0)
                screen.volume_mute()
                self.assertEqual(screen["volume_card"].value, 39)
                for value, key in [(0, "volumeDown"), (100, "volumeUp")]:
                    mixer.level = value
                    screen["actions"][key]()
                    self.assertEqual(mixer.level, value)
                    self.assertEqual(screen["volume_card"].value, value)
                mixer.level = 27
                screen.on_timer()
                self.assertEqual(screen["volume_card"].value, 27)
                screen.close_plugin()

    def test_stereo_and_unavailable_mixer(self):
        s = e2.screen()
        set_level = unittest.mock.Mock()
        mixer = types.SimpleNamespace(getVolume=lambda: (47, 42), setVolume=set_level)
        s.get_audio_volume_controller = lambda: mixer
        s.volume_down()
        set_level.assert_called_once_with(46, 41)
        set_level.reset_mock()
        for value in (None, (), "?", 302, -1):
            mixer.getVolume = lambda: value
            s.volume_up()
            self.assertEqual(s["volume_label"].text, "VOL --")
        set_level.assert_not_called()
        s.get_audio_volume_controller = lambda: None
        s.volume_down()
        self.assertEqual(s["status_label"].text, p.tr("volume_missing"))

    def test_explicit_step_and_legacy_mute(self):
        s = e2.screen()
        mixer = types.SimpleNamespace(getVolumeLeft=lambda: 25, getVolumeRight=lambda: 25,
                                     volumeUp=unittest.mock.Mock(), volumeDown=unittest.mock.Mock(),
                                     volumeUnMute=unittest.mock.Mock(), isMuted=lambda: True)
        s.get_audio_volume_controller = lambda: mixer
        s.volume_up()
        s.volume_down()
        mixer.volumeUp.assert_called_once_with(1, 1)
        mixer.volumeDown.assert_called_once_with(1, 1)
        s.volume_mute()
        mixer.volumeUnMute.assert_called_once_with()

    def test_search_words_in_any_order(self):
        s = e2.screen()
        s.search_callback("  lodz   radio  ")
        self.assertEqual([x["name"] for x in s.filtered_stations], ["Radio Łódź"])
        s.search_callback("radio lodz muzyka-xyz")
        self.assertFalse(s.filtered_stations)

    def test_volume_safety(self):
        s = e2.screen()
        controller = unittest.mock.Mock()
        with patch.object(s, "get_audio_volume_controller", return_value=controller):
            s.audio_balance_left()
        controller.setVolume.assert_not_called()
        self.assertEqual(s["audio_balance_card"].value, 45)
        cfg.audio_balance.value = "0"

    def test_updater_selection_and_digest(self):
        info = {"version": "3.3.0", "ipk": "https://r.test/file.ipk", "deb": "https://r.test/file.deb",
                "sha256": "a"*64, "sha256_deb": "b"*64}
        for binary, suffix in (("dpkg", "deb"), ("opkg", "ipk")):
            with patch.object(p.os, "access", side_effect=lambda path, _: path == "/usr/bin/"+binary):
                self.assertEqual(p.select_package(info)["suffix"], suffix)
                self.assertIsNone(p.select_package(dict(info, sha256="", sha256_deb="")))
        fake = Path(self.folder.name)/"fake.ipk"
        fake.write_bytes(b"x"*400)
        for digest in ("", "b"*64, hashlib.sha256(fake.read_bytes()).hexdigest()):
            with self.assertRaises(Exception):
                p.validate_update_ipk(str(fake), "3.3.0", digest)


if __name__ == "__main__":
    unittest.main()
