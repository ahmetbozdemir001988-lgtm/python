# -*- coding: utf-8 -*-
"""Render edilen videoyu teknik olarak doğrular."""
import os, sys, json, subprocess
TMP = r'C:\Users\AhmetBozdemir\AppData\Local\Temp\opencode\bosphorus'
sys.path.insert(0, os.path.join(TMP, 'pylibs4'))
import cv2
import numpy as np

VIDEO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'istanbul_bogaz_turu.mp4')

r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                    'format=duration,size,bit_rate,format_name:stream=index,codec_type,codec_name,profile,width,height,r_frame_rate,avg_frame_rate,pix_fmt,nb_frames,sample_rate,channels,bit_rate,color_space',
                    '-of', 'json', VIDEO], capture_output=True, text=True)
j = json.loads(r.stdout)
print('DOSYA:', VIDEO, '| boyut: %.2f MB' % (os.path.getsize(VIDEO) / 1e6))
print('format:', {k: j['format'].get(k) for k in ('format_name', 'duration', 'bit_rate')})
for s in j['streams']:
    print(' stream', s)

# kare sayısı / süre
cap = cv2.VideoCapture(VIDEO)
fps = cap.get(cv2.CAP_PROP_FPS)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
print('cv2: fps=%.3f frames=%d süre=%.3f sn' % (fps, n, n / fps if fps else 0))
w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
print('çözünürlük:', w, 'x', h)

# katman kontrolü: başlık ve etiket bölgelerinde parlak piksel sayısı
def region_bright(t, x0, y0, x1, y1):
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, f = cap.read()
    if not ok:
        return None
    g = cv2.cvtColor(f[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    return int((g > 235).sum()), round(float(g.mean()), 1)

# başlık: x 130-970, y 735-1010 ; etiket: x 155-470, y 890-1020
for t in (0.2, 0.95, 1.4, 2.5, 3.9, 4.3, 4.65, 6.0, 24.3, 24.6, 25.2, 27.0, 28.4, 28.8, 29.3, 40.0):
    tb = region_bright(t, 130, 735, 990, 1015)
    lb = region_bright(t, 155, 890, 470, 1020)
    print(f't={t:5.1f}  başlık_bölgesi parlak_piksel={tb[0]:6d} ort={tb[1]:5.1f} | etiket_bölgesi parlak_piksel={lb[0]:5d} ort={lb[1]:5.1f}')

# sahne değişimi (kesme) analizi: ardışık kare farkı
cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
prev = None
diffs = []
i = 0
while True:
    ok, f = cap.read()
    if not ok:
        break
    sm = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (160, 90)).astype(np.float32)
    if prev is not None:
        diffs.append((i / fps, float(np.mean(np.abs(sm - prev)))))
    prev = sm
    i += 1
cap.release()
d = np.array([x[1] for x in diffs])
print('kare farkı: ort=%.2f medyan=%.2f max=%.2f' % (d.mean(), np.median(d), d.max()))
# büyük sıçramalar (sert kesme olsaydı > 25 olurdu)
big = [(round(t, 2), round(v, 1)) for t, v in diffs if v > 18]
print('fark>18 olan kareler (ilk 20):', big[:20])
# tam siyah kareler
black = [round(t, 2) for t, v in diffs if v < 0.05]
print('donmuş (fark<0.05) kare sayısı:', len(black), '| ilk/son:', black[:6], black[-6:])

# ses yüksekliği
r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', VIDEO, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True)
tail = r.stderr[-900:]
print('--- EBU R128 ---')
print('\n'.join(l for l in tail.splitlines() if any(k in l for k in ('I:', 'LRA:', 'Peak:'))))
