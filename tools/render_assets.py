"""Render ChronoRange hero, animated GIF and MP4 locally with Pillow+ffmpeg."""
import math
import pathlib
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "assets"
W, H = 1920, 1080
BG, ACCENT, DANGER, TEXT, MUTED = "#05070D", "#3D8BFF", "#FF3B30", "#F4F7FF", "#9FB2CC"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def ease(x):
    return 1 - (1 - max(0, min(1, x))) ** 3


def frame(t):
    """t in [0,1]: one continuous timeline world, panels grow in place."""
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img, "RGBA")
    # timeline grid + moving scan line
    for x in range(120, W - 100, 120):
        d.line((x, 180, x, 900), fill=(61, 139, 255, 28), width=2)
    scan = 120 + (W - 240) * t
    d.line((scan, 150, scan, 930), fill=ACCENT, width=4)
    d.ellipse((scan - 10, 530, scan + 10, 550), fill=ACCENT)
    d.text((120, 70), "CHRONORANGE", font=font(SANS, 92), fill=TEXT)
    d.text((124, 176), "A date-range parser that refuses to guess",
           font=font(SANS_R, 42), fill=MUTED)
    panels = [
        ("01  AMBIGUITY", "03/04/2026", "E_AMBIGUOUS  —  DMY or MDY? Say so.", DANGER),
        ("02  IMPOSSIBLE TIME", "2026-03-29T01:30[Europe/London]",
         "E_DST_GAP  —  that hour never happened.", DANGER),
        ("03  AUDITABLE TRACE", "19 Dec 2026 to 21 Dec 2026",
         "3 inclusive days  +  every decision explained.", ACCENT),
    ]
    for i, (title, code, note, color) in enumerate(panels):
        p = ease((t - i * 0.22) / 0.34)
        if p <= 0:
            continue
        x = 120 + i * 580
        y = 300 + int((1 - p) * 90)
        d.rounded_rectangle((x, y, x + 540, y + 330), 28,
                            fill=(10, 18, 34, int(235 * p)),
                            outline=color, width=3)
        d.text((x + 34, y + 30), title, font=font(SANS, 34), fill=color)
        # shrink mono until it fits the panel
        size = 34
        while d.textlength(code, font=font(MONO, size)) > 472 and size > 18:
            size -= 2
        d.text((x + 34, y + 112), code, font=font(MONO, size), fill=TEXT)
        words, lines, line = note.split(), [], ""
        for word in words:
            if d.textlength(line + " " + word, font=font(SANS_R, 30)) > 460:
                lines.append(line); line = word
            else:
                line = (line + " " + word).strip()
        lines.append(line)
        for j, text in enumerate(lines):
            d.text((x + 34, y + 190 + j * 42), text,
                   font=font(SANS_R, 30), fill=MUTED)
    # proof numbers rise at the end
    p = ease((t - 0.62) / 0.3)
    stats = [("49", "tests"), ("45", "pairwise cells"),
             ("2,000", "fuzz strings"), ("16", "error codes")]
    for i, (number, label) in enumerate(stats):
        x = 120 + i * 440
        y = 760 + int((1 - p) * 70)
        d.text((x, y), number, font=font(SANS, 76), fill=ACCENT)
        d.text((x + 4, y + 92), label, font=font(SANS_R, 30), fill=MUTED)
    d.text((120, 1010), "python3 -m unittest discover -s tests -v",
           font=font(MONO, 30), fill=TEXT)
    # subtle pulse ring around scan point
    r = 26 + 10 * math.sin(t * math.pi * 8)
    d.ellipse((scan - r, 540 - r, scan + r, 540 + r), outline=ACCENT, width=3)
    return img


def main():
    OUT.mkdir(exist_ok=True)
    frame(1.0).save(OUT / "hero.png")
    frames = [frame(i / 59).resize((960, 540)) for i in range(60)]
    frames[0].save(OUT / "demo.gif", save_all=True, append_images=frames[1:],
                   duration=80, loop=0, optimize=True)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", "30", "-i", "-",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
         "-movflags", "+faststart", str(OUT / "demo.mp4")],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for i in range(240):  # 8 seconds, hold the final proof frame
        proc.stdin.write(frame(min(1.0, i / 180)).tobytes())
    proc.stdin.close(); proc.wait()
    for name in ("hero.png", "demo.gif", "demo.mp4"):
        path = OUT / name
        print(name, path.stat().st_size)


if __name__ == "__main__":
    main()
