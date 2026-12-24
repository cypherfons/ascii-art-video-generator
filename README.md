# ASCII Video

Videoları Python ile renkli ASCII sanatına çeviriyorum.

![önizleme](onizleme.gif)

## Nasıl çalışır?
1. Her kare küçük hücrelere bölünür.
2. Hücrenin parlaklığı bir karakter seçer: ` .:-=+*#%@`
3. Karakter, hücrenin rengiyle boyanır.
4. Alta, kodun kendisini yazan bir panel eklenir.

## Kurulum
[Python](https://python.org) (3.8+) ve [FFmpeg](https://ffmpeg.org) gerekir.

    pip install -r requirements.txt
    python ascii_video.py giris.mp4 cikis.mp4

## Daha güzel sonuç için
- Kontrastı yüksek, ışıkları canlı, öznesi büyük videolar seç.
- `CW, CH` küçüldükçe detay artar; büyüdükçe harfler belirginleşir.
- `BG_MIX` azaldıkça ASCII hissi, arttıkça görüntü netliği artar.
- Panel yazıları `sahneler.json` dosyasından gelir (`t` = saniye).

İlham aldıysan kendi versiyonunu yap!
