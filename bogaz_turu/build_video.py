# -*- coding: utf-8 -*-
"""İstanbul Boğaz Turu - 60 sn tanıtım videosu (1920x1080, 30 fps, H.264 + AAC).

Kaynak klipler: Mixkit (ücretsiz stok video lisansı) - kadın/insan görünmeyen,
yüz ve kişi taramasından geçmiş 9 doğal klip.
Müzik: Mixkit "Valley Sunset" (Alejandro Magaña) - ücretsiz stok müzik lisansı.
"""
import os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = r'C:\Users\AhmetBozdemir\AppData\Local\Temp\opencode\bosphorus'
ASSETS = os.path.join(TMP, 'assets')
MUSIC = os.path.join(TMP, 'music', '127.mp3')
OUT = os.path.join(os.path.dirname(HERE), 'istanbul_bogaz_turu.mp4')

W, H, FPS = 1920, 1080, 30
XF = 0.7  # geçiş (crossfade) süresi

# (klip dosyası, kaynak başlangıç sn, süre sn, açıklama)
CLIPS = [
    ('11307-720.mp4', 4.70, 5.2, 'Vapur güvertesinden Boğaz ve kıyı'),
    ('44906-720.mp4', 2.60, 6.0, 'Boğaz sularında tekneler (hızlandırılmış)'),
    ('39193-720.mp4', 2.00, 7.4, 'Boğaz köprüsü'),
    ('29009-720.mp4', 6.00, 7.2, 'İstanbul’a ilerleyen tekneler'),
    ('15709-720.mp4', 6.10, 7.5, 'Kız Kulesi'),
    ('35390-720.mp4', 7.00, 7.9, 'Yolcu vapuru'),
    ('15639-720.mp4', 11.00, 7.2, 'Kıyıdan geçen tekneler'),
    ('39192-720.mp4', 6.60, 7.6, 'Kruvaziyer gemisi'),
    ('15575-720.mp4', 6.00, 9.6, 'İstanbul üzerinde gün batımı'),
]

# toplam = 60.0 sn olacak şekilde başlangıç (offset) hesabı
starts = [0.0]
for _, _, dur, _ in CLIPS[:-1]:
    starts.append(starts[-1] + dur - XF)
total = starts[-1] + CLIPS[-1][2]
print('kurgu:', ' | '.join(f'{s:.2f}+{d}' for s, (_, _, d, _) in zip(starts, CLIPS)), '=> toplam', round(total, 3), 'sn')
assert abs(total - 60.0) < 1e-6, total

TITLE_IN = 0.9
LABEL_IN = 24.4
FADE_OUT = 58.5

inputs, fc = [], []
for i, (fn, t0, dur, _) in enumerate(CLIPS):
    inputs += ['-i', os.path.join(ASSETS, fn)]
    fc.append(
        f'[{i}:v]trim=start={t0:.2f}:end={t0 + dur:.2f},setpts=PTS-STARTPTS,fps={FPS},'
        f'scale={W}:{H}:flags=lanczos,unsharp=5:5:0.35:5:5:0.0,setsar=1,format=yuv420p,settb=AVTB[v{i}]'
    )

# açılış başlığı katmanı: 0.9-1.7 fade-in, 3.9-4.7 fade-out (ana zaman çizelgesiyle aynı PTS)
inputs += ['-loop', '1', '-framerate', str(FPS), '-t', '6', '-i', os.path.join(HERE, 'title.png')]
TITLE_IDX = len(CLIPS)
fc.append(f'[{TITLE_IDX}:v]format=rgba,fade=t=in:st={TITLE_IN}:d=0.8:alpha=1,fade=t=out:st={TITLE_IN + 3.0}:d=0.8:alpha=1[t0]')

# Kız Kulesi etiketi: akış 24.4 sn ileri kaydırılır; 24.4-25.0 fade-in, 28.4-29.0 fade-out
LABEL_LEN = 5.0
inputs += ['-loop', '1', '-framerate', str(FPS), '-t', str(LABEL_LEN), '-i', os.path.join(HERE, 'label_kizkulesi.png')]
LABEL_IDX = len(CLIPS) + 1
fc.append(
    f'[{LABEL_IDX}:v]format=rgba,fade=t=in:st=0:d=0.6:alpha=1,fade=t=out:st={LABEL_LEN - 1.0}:d=0.6:alpha=1,'
    f'setpts=PTS+{LABEL_IN}/TB[t1]'
)

# xfade zinciri
cur = 'v0'
for i in range(1, len(CLIPS)):
    nxt = f'x{i}'
    fc.append(f'[{cur}][v{i}]xfade=transition=fade:duration={XF}:offset={starts[i]:.3f}[{nxt}]')
    cur = nxt

# katmanlar + giriş/çıkış karartmaları
fc.append(f"[{cur}][t0]overlay=x=0:y=0:enable='between(t,{TITLE_IN},{TITLE_IN + 3.8})':format=auto:eof_action=pass[ov1]")
fc.append(f"[ov1][t1]overlay=x=0:y=0:enable='between(t,{LABEL_IN},{LABEL_IN + LABEL_LEN - 0.4})':format=auto:eof_action=pass[ov2]")
fc.append(f'[ov2]fade=t=in:st=0:d=0.6,fade=t=out:st={FADE_OUT}:d={total - FADE_OUT},format=yuv420p[vout]')

# ---------------- ses: müzik + doğal ortam katmanı (dalga, vapur motoru, martı) ----------------
def add_input(path, extra=()):
    """Yeni bir ffmpeg girdisi ekler ve dizinini döndürür (başlık/etiket girdileri ekstra seçenekli olduğundan sayaç elle tutulur)."""
    idx = add_input.next
    add_input.next += 1
    inputs.extend(list(extra) + ['-i', path])
    return idx
add_input.next = len(CLIPS) + 2  # 9 klip + başlık + etiket = 11; sıradaki girdi (müzik) 11. dizin


MUSIC_DB = -4.5     # müzik seviyesi (ortamı öne çıkarmak için kısıldı)
MASTER_DB = 5.4     # son master kazancı (LUFS ayarı; stem ölçümüne göre kalibre edildi, hedef ~-15 LUFS)
WAVES_DB = -12.0    # deniz dalgası yatağı (ortam müziğin ~2,5 dB altında, martı olaylarında öne geçer)
ENGINE1_DB = -9.0   # açılıştaki vapur güvertesi (motor + su)
ENGINE2_DB = -17.5  # yolcu vapuru / kruvaziyer altındaki alçak motor uğultusu
SFX = os.path.join(TMP, 'sfx')

MUSIC_IDX = add_input(MUSIC)
amb_labels = []
fc.append(
    f'[{MUSIC_IDX}:a]atrim=start=0.6:end={0.6 + total},asetpts=PTS-STARTPTS,'
    f'afade=t=in:st=0:d=1.2,afade=t=out:st={total - 3.5}:d=3.5,volume={MUSIC_DB}dB,aresample=48000[a_music]'
)
amb_labels.append('a_music')

# 1) deniz dalgası yatağı: 60 sn boyunca kesintisiz, yumuşak giriş/çıkış
i_waves = add_input(os.path.join(SFX, '1189-preview.mp3'))
fc.append(
    f'[{i_waves}:a]atrim=start=8:end={8 + total},asetpts=PTS-STARTPTS,volume={WAVES_DB}dB,'
    f'afade=t=in:st=0:d=1.4,afade=t=out:st={total - 3.0}:d=3.0,aresample=48000[a_waves]'
)
amb_labels.append('a_waves')

# 2) vapur güvertesi: motor + su sesi (1.0 - 11.0 sn)
i_eng1 = add_input(os.path.join(SFX, '1183-preview.mp3'))
fc.append(
    f'[{i_eng1}:a]atrim=start=6:end=16.6,asetpts=PTS-STARTPTS,volume={ENGINE1_DB}dB,'
    f'afade=t=in:st=0:d=1.6,afade=t=out:st=8.0:d=2.0,adelay=1000|1000,aresample=48000[a_eng1]'
)
amb_labels.append('a_eng1')

# 3) yolcu vapuru / kruvaziyer: alçak motor uğultusu (29.9 - 51.2 sn), "Ship engine loop" döngüsü
i_eng2 = add_input(os.path.join(SFX, '3077-preview.mp3'), extra=['-stream_loop', '-1'])
fc.append(
    f'[{i_eng2}:a]atrim=start=0:end=21.3,asetpts=PTS-STARTPTS,lowpass=f=420,volume={ENGINE2_DB}dB,'
    f'afade=t=in:st=0:d=1.8,afade=t=out:st=19.0:d=2.3,adelay=29900|29900,aresample=48000[a_eng2]'
)
amb_labels.append('a_eng2')

# 4) martı sesleri: (başlangıç sn, dosya, kaynak başlangıç sn, süre sn, kazanç dB, sol, sağ)
# Yalnızca martıların GERÇEKTEN GÖRÜNDÜĞÜ anlar (COCO 'bird' tespitiyle doğrulandı):
#   - Kız Kulesi (15709): tek martı 23,2-30,4 sn'de ekranın alt-ortasından sağa süzülüyor
#     (kutu merkezi x: 611 -> 810 px), sesler de soldan sağa panlanıyor.
#   - Gün batımı (15575): martılar 53,8-56,6 sn ve 58,1-59,5 sn'de gökyüzünde (x: 698 -> 1235).
# Diğer sahnelerde (güverte, köprü, tekneler, vapur, kruvaziyer) kuş yok -> martı sesi yok.
GULLS = [
    (23.45, 'gull1.ogg',        6.4,  2.9, -12.0, 0.82, 0.50),   # Kız Kulesi: martı sol-orta
    (25.35, 'gull2.ogg',        0.0,  2.0, -12.0, 0.65, 0.65),   # Kız Kulesi: martı ortada
    (26.75, 'gull1.ogg',        0.1,  3.0, -13.0, 0.60, 0.65),   # Kız Kulesi: martı orta-sağ
    (28.55, 'gull2.ogg',        0.0,  2.2, -12.5, 0.50, 0.75),   # Kız Kulesi: martı sağa yaklaşıyor
    (29.35, 'gull1.ogg',        6.4,  1.3, -14.0, 0.42, 0.82),   # Kız Kulesi: martı sağda
    (53.60, 'gulls_dawn.ogg',  31.0,  4.9,  9.0,  0.60, 0.75),   # gün batımı: ilk martı görününce uzaktan sürü
    (54.95, 'gull2.ogg',        0.0,  2.0, -12.5, 0.50, 0.70),   # gün batımı: yakın çığlık (ilk martı sağa geçerken)
    (56.20, 'gull1.ogg',        6.4,  1.4, -13.5, 0.42, 0.85),   # gün batımı: ilk martı sağ kenarda
    (58.35, 'gull2.ogg',        0.3,  2.0, -13.0, 0.55, 0.70),   # gün batımı: ikinci martı görününce
]
for n, (t_in, fn, s0, dur, gain, gl, gr) in enumerate(GULLS):
    idx = add_input(os.path.join(SFX, fn))
    p = os.path.join(SFX, fn)
    probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=channels', '-of', 'csv=p=0', p],
                           capture_output=True, text=True).stdout.strip()
    ch = int(probe[:1]) if probe[:1].isdigit() else 2
    pan = f'pan=stereo|c0={gl}*c0|c1={gr}*c{0 if ch == 1 else 1}'
    ms = int(round(t_in * 1000))
    fc.append(
        f'[{idx}:a]atrim=start={s0}:end={s0 + dur},asetpts=PTS-STARTPTS,{pan},volume={gain}dB,'
        f'afade=t=in:st=0:d=0.06,afade=t=out:st={dur - 0.3:.2f}:d=0.3,adelay={ms}|{ms},aresample=48000[a_gull{n}]'
    )
    amb_labels.append(f'a_gull{n}')

# ortam katmanları tek bir ara mikste toplanır (normalize=0: kazançlar korunur), sonra müzikle birleştirilir
amb_only = [l for l in amb_labels if l != 'a_music']
STEMS = '--stem' in sys.argv
if STEMS:
    # seviye ölçümü için müzik ve ortam ayrı ayrı da çıkarılır
    fc.append(f'[a_music]asplit=2[a_music_mix][a_music_stem0]')
    fc.append(
        ''.join(f'[{l}]' for l in amb_only) +
        f'amix=inputs={len(amb_only)}:duration=longest:normalize=0:dropout_transition=0,asplit=2[a_amb_mix][a_amb_stem0]'
    )
    fc.append(f'[a_music_stem0]volume={MASTER_DB}dB[a_music_stem]')
    fc.append(f'[a_amb_stem0]volume={MASTER_DB}dB[a_amb_stem]')
    mix_in = ['a_music_mix', 'a_amb_mix']
else:
    fc.append(
        ''.join(f'[{l}]' for l in amb_only) +
        f'amix=inputs={len(amb_only)}:duration=longest:normalize=0:dropout_transition=0[a_amb]'
    )
    mix_in = ['a_music', 'a_amb']

# müzik + ortam -> master kazancı, limiter (-1 dBFS), yumuşak çıkış
fc.append(
    ''.join(f'[{l}]' for l in mix_in) +
    f'amix=inputs=2:duration=longest:normalize=0,volume={MASTER_DB}dB,'
    f'alimiter=limit=0.891:level=false:attack=5:release=80,afade=t=out:st={total - 1.2}:d=1.2,aresample=48000[aout]'
)

if '--dump' in sys.argv:
    print('girdi sayısı:', len(inputs))
    for s in fc[-16:]:
        print('  ', s[:240])
    sys.exit(0)

if '--stem' in sys.argv:
    # miks + ayrı müzik/ortam stem'leri (seviye ölçümü için hızlı ses-only render)
    OUT_FINAL = os.path.join(TMP, 'mix_test.wav')
    cmd = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'warning'] + inputs + [
        '-filter_complex', ';'.join(fc),
        '-map', '[aout]', '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2', '-t', f'{total:.3f}', OUT_FINAL,
        '-map', '[a_music_stem]', '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2', '-t', f'{total:.3f}', os.path.join(TMP, 'stem_music.wav'),
        '-map', '[a_amb_stem]', '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2', '-t', f'{total:.3f}', os.path.join(TMP, 'stem_amb.wav'),
        '-map', '[vout]', '-c:v', 'wrapped_avframe', '-f', 'null', '-',
    ]
elif '--ses-only' in sys.argv:
    # yalnızca ses miksini hızlıca üret (seviye ayarı için)
    OUT_FINAL = os.path.join(TMP, 'mix_test.wav')
    cmd = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'warning'] + inputs + [
        '-filter_complex', ';'.join(fc),
        '-map', '[aout]', '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2', '-t', f'{total:.3f}', OUT_FINAL,
        '-map', '[vout]', '-c:v', 'wrapped_avframe', '-f', 'null', '-',   # kullanılmayan video çıkışını hızlıca tüket
    ]
else:
    OUT_FINAL = OUT
    cmd = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'warning', '-stats'] + inputs + [
        '-filter_complex', ';'.join(fc),
        '-map', '[vout]', '-map', '[aout]',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-profile:v', 'high', '-level', '4.2',
        '-pix_fmt', 'yuv420p', '-r', str(FPS), '-g', '60', '-keyint_min', '30', '-bf', '2',
        '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
        '-c:a', 'aac', '-b:a', '192k', '-ac', '2', '-ar', '48000',
        '-t', f'{total:.3f}', '-movflags', '+faststart',
        '-metadata', 'title=İstanbul Boğaz Turu', '-metadata', 'comment=60 saniyelik Boğaz turu videosu',
        OUT_FINAL,
    ]
print('çıktı:', OUT_FINAL)
t = time.time()
r = subprocess.run(cmd, stdout=sys.stdout, stderr=sys.stderr)
print('ffmpeg çıkış kodu:', r.returncode, 'süre: %.1f sn' % (time.time() - t))
sys.exit(r.returncode)
