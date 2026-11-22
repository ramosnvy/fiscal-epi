"""Anotação assistida do conjunto externo, INDEPENDENTE do modelo avaliado.

Etapa 1 (este script, --propor): um modelo de POSE grande e pré-treinado no COCO (YOLO11x-pose, não o nosso
YOLOv8n de EPI) acha as pessoas e os pontos do corpo. Deles saem:
  * caixa da pessoa;
  * caixa da CABEÇA: em volta de nariz/olhos/orelhas, estendida para cima (onde fica o capacete);
  * caixa do TRONCO: de ombros a quadris.
Grava dados_externos/anotacao/propostas.json e recortes numerados para a classificação visual.

Etapa 2 (--gravar): lê dados_externos/anotacao/classificacao.json, com o rótulo de cada recorte
(capacete: s/n/?; colete: s/n/?), e grava os rótulos YOLO em dados_externos/labels/test/ e as imagens de
conferência em dados_externos/anotacao/conferencia/.
  s -> helmet / vest;  n -> no_helmet / no_vest;  ? -> nada (região não visível = INDETERMINADO)
  pessoa marcada como "x" na classificação é descartada (falso positivo do detector de pose).
"""
import argparse, json
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "dados_externos"
AN = D / "anotacao"
KP_CONF = 0.35


def caixa_cabeca(kp, pb):
    """kp: (17,3) COCO. Cabeça = pontos 0-4; tamanho pela largura dos ombros ou da própria cabeça."""
    x1, y1, x2, y2 = pb
    cab = kp[:5][kp[:5, 2] > KP_CONF]
    ombros = kp[5:7][kp[5:7, 2] > KP_CONF]
    if len(cab) == 0:
        return None
    cx, cy = cab[:, 0].mean(), cab[:, 1].mean()
    larg = None
    if len(ombros) == 2:
        larg = 0.55 * abs(ombros[0, 0] - ombros[1, 0])
    if len(cab) >= 2:
        larg = max(larg or 0, 1.6 * (cab[:, 0].max() - cab[:, 0].min()))
    if not larg or larg < 4:
        larg = 0.18 * (y2 - y1)
    larg = max(larg, 0.12 * (y2 - y1))
    w = larg * 1.25
    h = larg * 1.45
    hx1, hx2 = cx - w / 2, cx + w / 2
    hy1, hy2 = cy - 0.68 * h, cy + 0.32 * h  # estende para cima: capacete
    return [float(v) for v in (max(hx1, x1), max(hy1, y1 - 0.02 * (y2 - y1)), min(hx2, x2), min(hy2, y2))]


def caixa_tronco(kp, pb):
    x1, y1, x2, y2 = pb
    om = kp[5:7][kp[5:7, 2] > KP_CONF]
    qu = kp[11:13][kp[11:13, 2] > KP_CONF]
    if len(om) == 0:
        return None
    topo = om[:, 1].min()
    base = qu[:, 1].max() if len(qu) else topo + 1.6 * max(10, abs(om[:, 0].max() - om[:, 0].min()))
    xs = np.concatenate([om[:, 0], qu[:, 0]]) if len(qu) else om[:, 0]
    w = max(xs.max() - xs.min(), 0.25 * (x2 - x1))
    cx = xs.mean()
    tx1, tx2 = cx - 0.65 * w, cx + 0.65 * w
    ty1, ty2 = topo - 0.05 * (base - topo), base + 0.05 * (base - topo)
    if ty2 - ty1 < 6:
        return None
    return [float(v) for v in (max(tx1, x1), max(ty1, y1), min(tx2, x2), min(ty2, y2))]


def propor(pesos):
    from ultralytics import YOLO
    m = YOLO(pesos)
    (AN / "recortes").mkdir(parents=True, exist_ok=True)
    props, idx = {}, 0
    for p in sorted((D / "images/test").glob("*.jpg")):
        im = cv2.imread(str(p))
        r = m.predict(im, conf=0.25, imgsz=1280, verbose=False)[0]
        pessoas = []
        for b, k, c in zip(r.boxes.xyxy.cpu().numpy(), r.keypoints.data.cpu().numpy(), r.boxes.conf.cpu().numpy()):
            pb = [float(v) for v in b]
            hb, tb = caixa_cabeca(k, pb), caixa_tronco(k, pb)
            idx += 1
            pessoas.append({"id": idx, "pessoa": pb, "conf": float(c), "cabeca": hb, "tronco": tb})
            # recorte de conferência: pessoa inteira com cabeça e tronco desenhados
            x1, y1, x2, y2 = map(int, pb)
            mx, my = int(0.15 * (x2 - x1)) + 4, int(0.08 * (y2 - y1)) + 4
            cr = im[max(0, y1 - my):y2 + my, max(0, x1 - mx):x2 + mx].copy()
            ox, oy = max(0, x1 - mx), max(0, y1 - my)
            for bb, cor in ((hb, (0, 0, 255)), (tb, (255, 0, 0))):
                if bb:
                    cv2.rectangle(cr, (int(bb[0] - ox), int(bb[1] - oy)), (int(bb[2] - ox), int(bb[3] - oy)), cor, 1)
            s = 220 / max(cr.shape[:2])
            cr = cv2.resize(cr, (max(1, int(cr.shape[1] * s)), max(1, int(cr.shape[0] * s))))
            cv2.imwrite(str(AN / "recortes" / f"{idx:04d}.jpg"), cr)
        props[p.name] = pessoas
        print(p.name, len(pessoas), "pessoas", flush=True)
    (AN / "propostas.json").write_text(json.dumps(props, indent=1), encoding="utf-8")
    print("total de pessoas:", idx)


def gravar():
    props = json.loads((AN / "propostas.json").read_text(encoding="utf-8"))
    cl = json.loads((AN / "classificacao.json").read_text(encoding="utf-8"))
    (D / "labels/test").mkdir(parents=True, exist_ok=True)
    (AN / "conferencia").mkdir(parents=True, exist_ok=True)
    tot = {"person": 0, "helmet": 0, "no_helmet": 0, "vest": 0, "no_vest": 0, "descartadas": 0}
    for nome, pessoas in props.items():
        im = cv2.imread(str(D / "images/test" / nome))
        h, w = im.shape[:2]
        linhas = []

        def yolo(c, b):
            x1, y1, x2, y2 = b
            return f"{c} {(x1 + x2) / 2 / w:.6f} {(y1 + y2) / 2 / h:.6f} {(x2 - x1) / w:.6f} {(y2 - y1) / h:.6f}"

        for ps in pessoas:
            r = cl.get(str(ps["id"]), "??")
            if r == "x":
                tot["descartadas"] += 1
                continue
            linhas.append(yolo(0, ps["pessoa"])); tot["person"] += 1
            cor = (0, 200, 0)
            cv2.rectangle(im, tuple(map(int, ps["pessoa"][:2])), tuple(map(int, ps["pessoa"][2:])), cor, 2)
            for letra, chave, c_s, c_n, nome_s, nome_n in ((r[0], "cabeca", 1, 2, "helmet", "no_helmet"),
                                                          (r[1], "tronco", 3, 4, "vest", "no_vest")):
                bb = ps[chave]
                if bb is None or letra == "?":
                    continue
                c = c_s if letra == "s" else c_n
                if chave == "cabeca" and letra == "s":
                    # convenção do Construction-PPE: a caixa "helmet" cobre o capacete (acima dos olhos)
                    x1b, y1b, x2b, y2b = bb
                    hh, ww = y2b - y1b, x2b - x1b
                    py1 = ps["pessoa"][1]
                    bb = [x1b - 0.05 * ww, max(py1, y1b - 0.15 * hh), x2b + 0.05 * ww, y1b + 0.6 * hh]
                linhas.append(yolo(c, bb)); tot[nome_s if letra == "s" else nome_n] += 1
                cc = (255, 160, 0) if letra == "s" else (0, 0, 255)
                cv2.rectangle(im, tuple(map(int, bb[:2])), tuple(map(int, bb[2:])), cc, 2)
                cv2.putText(im, (nome_s if letra == "s" else nome_n), (int(bb[0]), int(bb[1]) - 3),
                            cv2.FONT_HERSHEY_SIMPLEX, max(0.4, (bb[3] - bb[1]) / 120), cc, 1, cv2.LINE_AA)
        (D / "labels/test" / (Path(nome).stem + ".txt")).write_text("\n".join(linhas) + ("\n" if linhas else ""))
        s = 1280 / max(h, w)
        cv2.imwrite(str(AN / "conferencia" / nome), cv2.resize(im, (int(w * s), int(h * s))) if s < 1 else im)
    print(tot)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--propor", action="store_true")
    ap.add_argument("--gravar", action="store_true")
    ap.add_argument("--pesos", default="yolo11x-pose.pt")
    a = ap.parse_args()
    if a.propor:
        propor(a.pesos)
    if a.gravar:
        gravar()
