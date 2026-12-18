# -*- coding: utf-8 -*-
"""Nihai videonun tamamını yüz ve insan tespitiyle tarar."""
import os, sys, json
TMP = r'C:\Users\AhmetBozdemir\AppData\Local\Temp\opencode\bosphorus'
sys.path.insert(0, os.path.join(TMP, 'pylibs4'))
import cv2

VIDEO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'istanbul_bogaz_turu.mp4')
MODEL = os.path.join(TMP, 'face_detection_yunet_2023mar.onnx')
hog = cv2.HOGDescriptor()
hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

cap = cv2.VideoCapture(VIDEO)
fps = cap.get(cv2.CAP_PROP_FPS)
fstep = max(1, int(round(fps * 0.2)))
hstep = max(1, int(round(fps * 0.5)))
det = None
faces, people, idx = [], [], 0
diag = []
while True:
    ok = cap.grab()
    if not ok:
        break
    if idx % fstep == 0 or idx % hstep == 0:
        ok, f = cap.retrieve()
        if not ok:
            break
        t = idx / fps
        if idx % fstep == 0:
            h, w = f.shape[:2]
            small = cv2.resize(f, (1280, 720))
            if det is None:
                det = cv2.FaceDetectorYN_create(MODEL, '', (1280, 720), 0.45, 0.3, 5000)
            _, res = det.detect(small)
            if res is not None:
                for r in res:
                    faces.append((round(t, 2), round(float(r[-1]), 2), int(r[2] * 1.5), int(r[3] * 1.5)))
            diag.append((round(t, 2), round(float(f.mean()), 1)))
        if idx % hstep == 0:
            small = cv2.resize(f, (640, 360))
            rects, weights = hog.detectMultiScale(small, winStride=(8, 8), padding=(8, 8), scale=1.05)
            for r, wgt in zip(rects, weights):
                if float(wgt) > 0.5:
                    people.append((round(t, 2), round(float(wgt), 2)))
    idx += 1
cap.release()
print('taranan kare:', idx, 'süre: %.2f' % (idx / fps))
print('YÜZ tespitleri (t, skor, w, h):', faces if faces else 'YOK')
print('İNSAN (HOG) tespitleri (t, ağırlık):', people if people else 'YOK')
# parlaklık: siyah kare / bozuk bölüm var mı
low = [t for t, b in diag if b < 15]
print('koyu kareler (ort<15):', low[:12], ('toplam %d' % len(low)) if low else '')
print('parlaklık ilk/orta/son:', diag[:3], diag[len(diag) // 2:len(diag) // 2 + 3], diag[-4:])
json.dump({'faces': faces, 'people': people}, open(os.path.join(TMP, 'output_scan.json'), 'w'), indent=1)
