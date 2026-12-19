#!/usr/bin/env python3
"""Render reproducible illustrative previews from real widget XML and example radio data.

Pillow and DejaVu Sans are only used by this development tool.
"""
from functools import lru_cache
from pathlib import Path
import tempfile
from PIL import Image, ImageDraw, ImageFont
import receiver_stub as e2


@lru_cache(maxsize=60)
def font(size):
    return ImageFont.truetype("DejaVuSans.ttf", size)


def color(element, name="foregroundColor"):
    return "#" + element.get(name, "FFFFFF")[-6:]


def render(screen):
    image = Image.new("RGB", e2.pair(screen.xml.get("size")), "#0b1322")
    draw = ImageDraw.Draw(image)

    def rect(x, y, w, h, fill):
        draw.rectangle((x, y, x+w-1, y+h-1), fill=fill)

    def draw_text(text, face, box, fill, align="left"):
        if not text:
            return
        x, y, w, h = box
        text = e2.plugin.radio.fit_text(text, w-2, face.getlength)
        direction = {"left": "l", "right": "r", "center": "m"}[align]
        anchor = {"l": x, "r": x+w, "m": x+w//2}[direction]
        draw.text((anchor, y+h//2), text, font=face, fill=fill, anchor=direction+"m")

    for tag in sorted(screen.xml, key=lambda elem: int(elem.get("zPosition", 0))):
        x, y = e2.pair(tag.get("position"))
        w, h = e2.pair(tag.get("size"))
        if tag.tag == "eLabel":
            rect(x, y, w, h, color(tag, "backgroundColor"))
        elif tag.tag == "ePixmap":
            image.paste(Image.open(tag.get("pixmap")).convert("RGB"), (x, y))
        else:
            widget = screen[tag.get("name")]
            if not widget.visible:
                continue
            x, y = widget.instance.pos.pair
            w, h = widget.instance.dim.pair
            if isinstance(widget, e2.ListWidget):
                item = int(tag.get("itemHeight"))
                rect(x, y, w, h, color(tag, "backgroundColor"))
                for i, text in enumerate(widget.entries[:h//item]):
                    suffix = "Selected" if i == widget.index else ""
                    rect(x, y+i*item, w, item, color(tag, "backgroundColor"+suffix))
                    draw_text(text, font(widget.font), (x+7, y+i*item, w-18, item),
                              color(tag, "foregroundColor"+suffix))
            elif tag.get("name").endswith("_card"):
                rect(x, y, w, h, color(tag, "backgroundColor"))
                rect(x, y, w*widget.value//100, h, color(tag))
            elif widget.path:
                logo = Image.open(widget.path).convert("RGBA").resize((w, h), Image.Resampling.LANCZOS)
                image.paste(logo, (x, y), logo)
            elif isinstance(widget, e2.Label):
                draw_text(widget.text, font(widget.font), (x, y, w, h), color(tag), tag.get("halign", "left"))
    return image


def sample(theme, width):
    s = e2.screen(theme, width)
    s["station_list"].moveToIndex(6)
    s.toggle_favorite()
    s.session.nav.tags = dict(title="Nocna linia", artist="Anna Maj", album="Miasto po zmroku")
    s.play_current()
    s["station_list"].moveToIndex(7)
    s.audio_bass_value = 4
    s.audio_treble_value = 2
    s.update_audio_controls_labels()
    s["clock_label"].setText("21:37:05")
    s.optional_label("hero_date", "19.12.2026  •  sobota")
    s["spectrum_label"].setText("26:34")
    s["sleep_label"].setText("Koniec za 18:26")
    s["volume_label"].setText("VOL  37%")
    s["volume_card"].setValue(37)
    return s


if __name__ == "__main__":
    e2.FONT = font
    target = e2.ROOT / "docs" / "previews"
    target.mkdir(exist_ok=True, parents=True)
    for name in ("default", "future", "retro"):
        for width, label in ((1280, "hd"), (1920, "fhd")):
            with tempfile.TemporaryDirectory() as folder:
                e2.setup(folder)
                player = sample(name, width)
                out = target / ("%s-%s.jpg" % ("studio" if name == "default" else name, label))
                render(player).save(out, quality=93, subsampling=0, optimize=True)
                player.close_plugin()
