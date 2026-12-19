# -*- coding: utf-8 -*-
"""NeoRadio skins. All dynamic content is drawn by native Enigma2 components."""
from __future__ import print_function
import os
from xml.sax.saxutils import quoteattr


WHITE = "F4F7FF"
MUTED = "A8BBD3"
MINT = "54E8C0"
GOLD = "FFCB79"
INK = "0B1322"
PANEL = "132239"


def create_theme_skin(theme, fhd, assets_path):
    size = (1680, 940) if fhd else (1180, 660)
    scale = size[0] / 1680.0
    lines = ['<screen name="NeoRadioMain" position="center,center" size="%d,%d" '
             'title="NeoRadio" flags="wfNoBorder" backgroundColor="#000B1322">' % size]

    def px(value):
        return int(round(value * scale))

    def element(kind, box, **attrs):
        x, y, w, h = box
        attrs["position"] = "%d,%d" % (px(x), px(y))
        attrs["size"] = "%d,%d" % (max(1, px(x+w)-px(x)), max(1, px(y+h)-px(y)))
        data = " ".join("%s=%s" % (k, quoteattr(str(v))) for k, v in sorted(attrs.items()))
        lines.append("    <%s %s />" % (kind, data))

    def block(box, color, z=1):
        element("eLabel", box, backgroundColor="#00"+color, zPosition=z)

    def label(name, x, y, w, h, font, color=WHITE, align="left", z=5):
        element("widget", (x, y, w, h), name=name, font="Regular;%d" % max(12, px(font)),
                foregroundColor="#00"+color, transparent=1, noWrap=1,
                valign="center", halign=align, zPosition=z)

    def art(name, box, z=4):
        element("widget", box, name=name, alphatest="blend", zPosition=z)

    def stations(box, rows, font, bg, fg, selection, selected_fg):
        x, y, w, h = box
        item = int((px(y+h)-px(y)) // rows)
        element("widget", box, name="station_list", font="Regular;%d" % px(font),
                itemHeight=item, scrollbarMode="showOnDemand", zPosition=3,
                backgroundColor="#00"+bg, foregroundColor="#00"+fg,
                backgroundColorSelected="#00"+selection, foregroundColorSelected="#00"+selected_fg)

    def equalizer(boxes, text, dim, accent, track):
        for tone, box in zip(("balance", "treble", "bass"), boxes):
            x, y, w, h = box
            name = "audio_" + tone
            if h >= 80:
                label(name+"_title", x, y, w-68, 33, 23, text)
                label(name, x+w-64, y, 64, 33, 24, accent, "right")
                label(name+"_help", x, y+53, w, 28, 19, dim)
                bar = (x, y+39, w, 7)
            else:
                label(name+"_title", x, y, w-64, 25, 19, text)
                label(name, x+w-60, y, 60, 25, 19, accent, "right")
                label(name+"_help", x, y+31, w, 22, 16, dim)
                bar = (x, y+25, w, 5)
            element("widget", bar, name=name+"_card", borderWidth=0, zPosition=5,
                    backgroundColor="#00"+track, foregroundColor="#00"+accent)

    def volume(x, y, w, accent, track):
        label("volume_label", x, y, 150, 36, 21, accent, "right")
        element("widget", (x+166, y+13, w-166, 10), name="volume_card",
                borderWidth=0, zPosition=5, backgroundColor="#00"+track, foregroundColor="#00"+accent)

    def keys(boxes, font, dark_yellow=True):
        for key, rect in zip(("red", "green", "yellow", "blue", "menu", "info"), boxes):
            color = "261A05" if dark_yellow and key == "yellow" else WHITE
            label("key_"+key, *(rect + (font, color, "center")))

    if theme == "default":
        block((0, 0, 1680, 100), "101C30")
        for i, height in enumerate((16, 32, 54, 28, 44, 20)):
            block((40+i*10, 50-height//2, 6, height), MINT if i < 4 else GOLD, 2)
        label("header_title", 121, 18, 245, 60, 44)
        label("credits_footer", 380, 28, 640, 44, 21, MUTED)
        label("hero_date", 1024, 29, 373, 42, 23, MUTED, "right")
        label("clock_label", 1410, 18, 228, 64, 42, WHITE, "right")

        block((28, 124, 515, 704), PANEL)
        label("list_title", 52, 140, 180, 44, 32)
        label("filter_label", 237, 144, 280, 36, 21, MINT, "right")
        block((51, 197, 465, 2), "293D56", 2)
        stations((46, 212, 479, 504), 12, 26, PANEL, WHITE, MINT, INK)
        block((51, 728, 465, 2), "293D56", 2)
        label("search_label", 53, 740, 466, 36, 23, WHITE)
        label("sleep_label", 53, 779, 466, 36, 23, GOLD)

        block((567, 124, 1085, 328), "132942")
        block((567, 124, 6, 328), MINT, 2)
        block((599, 157, 265, 261), "0B1C32", 2)
        art("picon", (610, 168, 243, 239))
        label("np_header", 900, 146, 424, 36, 21, MINT)
        label("spectrum_label", 1332, 143, 284, 42, 26, GOLD, "right")
        label("picon_large_title", 900, 193, 718, 57, 42)
        label("np_title", 900, 257, 718, 44, 33)
        label("np_artist", 900, 308, 718, 34, 25, MUTED)
        label("np_album", 900, 347, 718, 32, 22, MUTED)
        label("np_status", 900, 390, 718, 32, 20, MINT)

        block((567, 474, 1085, 179), PANEL)
        art("cover", (590, 492, 143, 143))
        label("station_desc_title", 760, 486, 250, 30, 19, GOLD)
        label("station_url", 1025, 486, 590, 30, 20, MUTED, "right")
        label("station_name", 760, 520, 858, 44, 33)
        label("station_meta", 760, 566, 858, 34, 24, WHITE)
        label("station_desc", 760, 604, 858, 32, 21, MUTED)

        block((567, 675, 1085, 153), PANEL)
        label("audio_title", 594, 685, 385, 32, 20, GOLD)
        label("audio_help", 1010, 685, 606, 32, 19, MUTED, "right")
        equalizer([(597, 728, 299, 81), (954, 728, 299, 81), (1311, 728, 299, 81)],
                  WHITE, MUTED, MINT, "354962")
        label("status_label", 40, 835, 1130, 36, 21, MUTED)
        volume(1184, 835, 442, MINT, "354962")
        boxes = []
        for i, color in enumerate(("FC5968", "4DD697", "FFCA64", "579EFF", "70849D", "70849D")):
            x = 28 + 273*i
            block((x, 882, 258, 46), "1B2B43")
            block((x, 882, 6, 46), color, 2)
            boxes.append((x+10, 883, 246, 44))
        keys(boxes, 23, False)
    elif theme in ("future", "retro"):
        filename = "skin_%s_%s.png" % (theme, "fhd" if fhd else "hd")
        element("ePixmap", (0, 0, 1680, 940), pixmap=os.path.join(assets_path, filename),
                alphatest="blend", zPosition=0)
        if theme == "future":
            cyan = "5CE4F4"
            label("list_title", 103, 113, 211, 37, 27)
            label("spectrum_label", 358, 114, 110, 35, 20, GOLD, "center")
            stations((78, 165, 388, 528), 15, 23, "061526", WHITE, cyan, INK)
            label("filter_label", 80, 703, 385, 24, 18, MUTED)
            label("search_label", 80, 728, 385, 24, 18, WHITE)
            label("sleep_label", 80, 753, 385, 24, 18, GOLD)
            label("clock_label", 1405, 21, 248, 56, 35, WHITE, "center")
            label("station_desc_title", 522, 133, 186, 30, 20, GOLD)
            label("station_url", 717, 133, 378, 30, 19, MUTED, "right")
            label("station_name", 522, 172, 570, 53, 37)
            label("station_meta", 522, 230, 571, 34, 23, cyan)
            label("station_desc", 522, 273, 571, 34, 21, WHITE)
            label("station_extra", 522, 311, 571, 32, 20, MUTED)
            art("cover", (1155, 181, 228, 228))
            for name, y in (("bitrate", 145), ("country", 247), ("favorite", 349)):
                label("detail_"+name, 1450, y, 187, 54, 21, WHITE, "center")
            equalizer([(521, 495, 301, 53), (877, 495, 302, 53), (1240, 495, 384, 53)],
                      WHITE, MUTED, MINT, "35536C")
            art("picon", (526, 587, 182, 152))
            label("picon_large_title", 758, 580, 510, 34, 25, GOLD)
            label("np_title", 758, 620, 510, 37, 27)
            label("np_artist", 758, 662, 510, 32, 22, MUTED)
            label("np_album", 758, 697, 510, 32, 20, MUTED)
            label("np_status", 1308, 710, 175, 30, 17, cyan, "center")
            keys([(39, 788, 248, 40), (316, 788, 231, 40), (588, 788, 220, 40),
                  (845, 788, 232, 40), (1110, 788, 257, 40), (1401, 788, 240, 40)], 21)
            label("status_label", 52, 864, 697, 38, 21, WHITE)
            label("credits_footer", 759, 864, 528, 38, 18, MUTED, "right")
            # Cover the lettering baked into the bottom right of the Future background.
            block((1294, 859, 353, 48), "061526", 1)
            block((1302, 867, 3, 32), cyan, 2)
            volume(1308, 864, 319, cyan, "35536C")
        else:
            ivory, warm, dark = "FFF2DD", "EBC58B", "3B210C"
            label("list_title", 161, 118, 205, 40, 27, dark, "center")
            label("clock_label", 1263, 32, 284, 49, 31, GOLD, "center")
            stations((63, 191, 342, 438), 12, 22, "211309", ivory, "E8BC72", dark)
            label("filter_label", 69, 643, 332, 28, 19, warm)
            label("search_label", 69, 678, 332, 28, 19, ivory)
            label("sleep_label", 69, 711, 332, 28, 19, GOLD)
            art("cover", (489, 268, 140, 148))
            label("station_desc_title", 661, 248, 190, 30, 19, GOLD)
            label("station_url", 855, 248, 266, 30, 17, warm, "right")
            label("station_name", 661, 282, 465, 47, 31, ivory)
            label("station_meta", 661, 334, 465, 32, 21, warm)
            label("station_desc", 661, 376, 465, 42, 20, ivory)
            label("spectrum_label", 1169, 252, 173, 34, 21, ivory, "center")
            label("picon_large_title", 507, 453, 649, 28, 21, "693608")
            label("np_title", 507, 482, 649, 30, 24, dark)
            label("np_artist", 507, 513, 649, 24, 18, dark)
            label("np_status", 1242, 450, 185, 27, 17, GOLD, "center")
            equalizer([(544, 573, 238, 53), (889, 573, 238, 53), (1230, 573, 238, 53)],
                      ivory, ivory, "FFE2A3", "593115")
            # Cover the original printed key captions and use a single clean rail.
            block((96, 765, 1490, 5), "AE7335")
            block((96, 770, 1490, 111), "28160E")
            label("status_label", 119, 775, 1000, 36, 21, ivory)
            volume(1130, 775, 390, warm, "714323")
            for x, w, fill in ((109, 238, "82291D"), (363, 204, "315B27"),
                               (586, 193, "8A5E19"), (798, 196, "1F4260"),
                               (1011, 264, "503420"), (1289, 252, "503420")):
                block((x, 819, w, 46), "BB874D", 2)
                block((x+2, 821, w-4, 42), fill, 3)
            keys([(118, 824, 218, 37), (372, 824, 186, 37), (594, 824, 175, 37),
                  (806, 824, 180, 37), (1020, 824, 243, 37), (1302, 824, 226, 37)], 19, False)
            block((370, 876, 940, 47), "28160E", 2)
            label("credits_footer", 452, 882, 776, 31, 18, warm, "center")
    else:
        raise ValueError("Unknown NeoRadio skin")

    element("widget", (0, 0, 1680, 940), name="saver_bg", font="Regular;12",
            backgroundColor="#00060911", transparent=0, zPosition=20)
    art("saver_picon", (560, 0, 248, 134), 22)
    label("saver_clock", 0, 0, 540, 90, 72, WHITE, "left", 22)
    label("saver_date", 0, 96, 540, 40, 28, MINT, "left", 22)
    label("saver_station", 0, 154, 810, 57, 42, WHITE, "left", 22)
    label("saver_hint", 0, 220, 810, 38, 26, MUTED, "left", 22)
    lines.append("</screen>")
    return "\n".join(lines)
