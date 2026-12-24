"""Videoyu renkli ASCII'ye çevirir ve altına canlı kod paneli ekler.
Kullanım: python ascii_video.py giris.mp4 cikis.mp4
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# --- AYARLAR ---
W, H, VH, FPS = 1080, 1920, 1434, 24   # tuval, video alanı yüksekliği, kare hızı
CW, CH = 6, 10                          # bir karakter hücresi (küçük = daha net)
CHARS = " .:-=+*#%@"                    # koyudan açığa
BG_MIX = 0.45                           # harflerin arkasındaki renk (0 = siyah zemin)
GAIN = 1.35                             # harf parlaklığı

def font(size):
    for f in ("DejaVuSansMono.ttf", "consola.ttf", "Menlo.ttc"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default(size)

# Her karakteri bir kez çiz, sonra dizi olarak kullan (çok hızlı)
def make_atlas():
    f, out = font(CH), []
    for ch in CHARS:
        im = Image.new("L", (CW, CH), 0)
        ImageDraw.Draw(im).text((0, -1), ch, font=f, fill=255)
        out.append(np.array(im, np.float32) / 255)
    return np.stack(out)

ATLAS = make_atlas()
COLS, ROWS = W // CW, VH // CH

def to_ascii(frame):
    small = np.array(Image.fromarray(frame).resize((COLS, ROWS), Image.BOX), np.float32)
    lum = small @ np.array([0.299, 0.587, 0.114], np.float32) / 255
    idx = np.clip((lum ** 0.8 * (len(CHARS) - 1)).round().astype(int), 0, len(CHARS) - 1)
    mask = ATLAS[idx].transpose(0, 2, 1, 3).reshape(ROWS * CH, COLS * CW)[..., None]
    color = small.repeat(CH, 0).repeat(CW, 1)
    out = color * BG_MIX + mask * np.clip(color * GAIN, 0, 255) * (1 - BG_MIX)
    canvas = np.zeros((VH, W, 3), np.uint8)
    canvas[:ROWS * CH, :COLS * CW] = np.clip(out, 0, 255)
    return canvas

# Panelde akan kod: bu dosyanın kendisi
with open(__file__, encoding="utf-8") as fh:
    CODE = [l.rstrip() for l in fh if l.strip()]
F = font(19)

def panel(frame, t, scenes):
    im = Image.new("RGB", (W, H - VH), (5, 5, 5))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((15, 10, W - 15, H - VH - 10), 14, fill=(20, 22, 26))
    for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        d.ellipse((32 + i * 28, 26, 48 + i * 28, 42), fill=c)
    d.text((125, 23), "ascii.py", font=F, fill="#8b949e")
    typed = int(t * 42)                  # saniyede 42 karakter yazılır
    n = 0
    while n < len(CODE) - 1 and typed > len(CODE[n]) + 4:
        typed -= len(CODE[n]) + 4
        n += 1
    for row, j in enumerate(range(max(0, n - 6), n + 1)):
        y = 65 + row * 28
        text = CODE[j] if j < n else CODE[j][:typed] + "█"
        d.text((30, y), f"{j + 1:>3}", font=F, fill="#4b5563")
        d.text((90, y), text[:82], font=F, fill="#c9d1d9")
    d.line((30, 275, W - 30, 275), fill="#30363d")
    scene = next((s for s in reversed(scenes) if s["t"] <= t), {})
    mean = frame.reshape(-1, 3).mean(0)
    color = "#%02x%02x%02x" % tuple(int(v) for v in mean)
    lines = [f">>> görüntü okunuyor  {int(t)//60:02}:{int(t)%60:02}",
             f"sahne     = \"{scene.get('sahne', '')}\"",
             f"eylem     = \"{scene.get('eylem', '')}\"",
             f"parlaklik = {mean.mean() / 255:.2f}   baskin_renk = {color}"]
    for i, s in enumerate(lines):
        d.text((30, 290 + i * 35), s, font=F, fill="#3fb950" if i == 0 else "#a5d6ff")
    d.rectangle((600, 395, 630, 415), fill=color)
    return np.array(im)

def main(src, dst):
    scenes = []
    if os.path.exists("sahneler.json"):
        with open("sahneler.json", encoding="utf-8") as fh:
            scenes = json.load(fh)
    reader = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", src, "-vf",
         f"fps={FPS},scale={W}:{VH}:force_original_aspect_ratio=increase,crop={W}:{VH}",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    writer = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", src,
         "-map", "0:v", "-map", "1:a?", "-map_metadata", "-1",
         "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-shortest", dst], stdin=subprocess.PIPE)
    i = 0
    while len(raw := reader.stdout.read(W * VH * 3)) == W * VH * 3:
        frame = np.frombuffer(raw, np.uint8).reshape(VH, W, 3)
        out = np.vstack([to_ascii(frame), panel(frame, i / FPS, scenes)])
        writer.stdin.write(out.tobytes())
        i += 1
    writer.stdin.close()
    if writer.wait() or reader.wait() or i == 0:
        sys.exit("Hata: video işlenemedi.")
    print(f"Bitti: {dst} ({i} kare)")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
