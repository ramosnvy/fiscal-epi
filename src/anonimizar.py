"""Borra rostos das imagens ANTES de guardar/publicar (exigência da especificação).

    python src/anonimizar.py pasta_entrada/ pasta_saida/ [--manual]

Duas fontes de rostos, somadas:
  1. detector de rostos YuNet do OpenCV (modelo/face_detection_yunet_2023mar.onnx);
  2. as caixas de CABEÇA do nosso detector (helmet / no_helmet): borra a parte de baixo da cabeça
     (rosto), preservando o topo, onde fica o capacete. Cobre rostos de perfil e pequenos que o YuNet perde.
Nenhum detector é perfeito: CONFIRA cada imagem e use --manual para marcar à mão o que escapar.
"""
import argparse
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EXT = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
YUNET = ROOT / "modelo" / "face_detection_yunet_2023mar.onnx"
# https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet


def borrar(im, x, y, w, h, margem=0.15):
    m = int(margem * max(w, h))
    x1, y1 = max(0, int(x - m)), max(0, int(y - m))
    x2, y2 = min(im.shape[1], int(x + w + m)), min(im.shape[0], int(y + h + m))
    roi = im[y1:y2, x1:x2]
    if roi.size == 0:
        return
    k = max(15, (max(roi.shape[:2]) // 2) | 1)
    borr = cv2.GaussianBlur(roi, (k, k), 0)
    mask = np.zeros(roi.shape[:2], np.uint8)
    cv2.ellipse(mask, ((x2 - x1) // 2, (y2 - y1) // 2), ((x2 - x1) // 2, (y2 - y1) // 2), 0, 0, 360, 255, -1)
    roi[mask > 0] = borr[mask > 0]


def rostos_yunet(im, det):
    h, w = im.shape[:2]
    det.setInputSize((w, h))
    _, faces = det.detect(im)
    return [] if faces is None else [tuple(f[:4]) for f in faces]


def rostos_por_cabeca(im, modelo):
    """Parte de baixo das caixas de cabeça (60 % inferiores) = região do rosto."""
    r = modelo.predict(im, conf=0.15, imgsz=960, verbose=False)[0]
    out = []
    for (x1, y1, x2, y2), c in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.cls.cpu().numpy()):
        if int(c) in (1, 2):  # helmet, no_helmet
            hh = y2 - y1
            out.append((x1, y1 + 0.4 * hh, x2 - x1, 0.75 * hh))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada")
    ap.add_argument("saida")
    ap.add_argument("--manual", action="store_true", help="abre cada imagem para marcar rostos extras com o mouse")
    ap.add_argument("--sem-cabecas", action="store_true", help="não usa as caixas de cabeça do nosso detector")
    a = ap.parse_args()
    det = cv2.FaceDetectorYN.create(str(YUNET), "", (320, 320), 0.6) if YUNET.exists() else None
    if det is None:
        print("AVISO: modelo YuNet não encontrado em", YUNET)
    modelo = None
    if not a.sem_cabecas:
        from ultralytics import YOLO
        modelo = YOLO(str(ROOT / "modelo/best.pt"))
    Path(a.saida).mkdir(parents=True, exist_ok=True)
    for p in sorted(Path(a.entrada).iterdir()):
        if p.suffix.lower() not in EXT:
            continue
        im = cv2.imread(str(p))
        rf = rostos_yunet(im, det) if det is not None else []
        rc = rostos_por_cabeca(im, modelo) if modelo is not None else []
        for (x, y, w, h) in rf:
            borrar(im, x, y, w, h)
        for (x, y, w, h) in rc:
            borrar(im, x, y, w, h, margem=0.05)
        if a.manual:
            while True:
                r = cv2.selectROI(f"{p.name}: arraste sobre rostos restantes (ENTER), ESC para seguir", im, False)
                if r[2] == 0 or r[3] == 0:
                    break
                borrar(im, *map(int, r))
            cv2.destroyAllWindows()
        cv2.imwrite(str(Path(a.saida) / p.name), im, [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(f"{p.name}: {len(rf)} rosto(s) pelo YuNet, {len(rc)} cabeça(s) pelo detector")


if __name__ == "__main__":
    main()
