"""Escolhe o limiar de confiança na VALIDAÇÃO (nunca no teste) e audita a regra no gabarito.

1) Varre conf em [0,10 .. 0,60] e mede o macro-F1 do veredito por pessoa na validação.
2) Aplica a regra de associação às caixas do gabarito de cada split e mede a cobertura:
   quantas pessoas recebem status definido para capacete/colete e quantos EPIs ficam sem dono.
"""
import json
from collections import Counter
from pathlib import Path

import cv2
from ultralytics import YOLO

from avaliar import avaliar_conformidade
from conformidade import avaliar, ler_rotulos_yolo, HELMET, VEST

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "datasets" / "epi5"


def auditar_regra(split):
    st = {"capacete": Counter(), "colete": Counter()}
    ver = Counter()
    itens_ok = orf = 0
    for p in sorted((D / "images" / split).iterdir()):
        h, w = cv2.imread(str(p)).shape[:2]
        cx = ler_rotulos_yolo(D / "labels" / split / (p.stem + ".txt"), w, h)
        pessoas, r = avaliar(cx)
        orf += r["epi_sem_pessoa"]
        itens_ok += sum(c.cls in (HELMET, VEST) for c in cx)
        for pe in pessoas:
            for e in st:
                st[e][pe.status[e]] += 1
            ver[pe.veredito] += 1
    return {"status": {e: dict(c) for e, c in st.items()}, "veredito": dict(ver),
            "epi_presente_total": itens_ok, "epi_sem_pessoa": orf}


def main():
    model = YOLO(str(ROOT / "runs/yolov8n_epi5/weights/best.pt"))
    varredura = []
    for conf in [0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50, 0.60]:
        r, _ = avaliar_conformidade(model, D / "images/val", D / "labels/val", conf)
        varredura.append({"conf": conf, "macro_f1_veredito": r["veredito"]["macro_f1"],
                          "acuracia_veredito": r["veredito"]["acuracia"],
                          "rev_nao_conforme": r["nao_conforme"]["revocacao"],
                          "prec_nao_conforme": r["nao_conforme"]["precisao"],
                          "pessoas_nao_detectadas": r["pessoas_nao_detectadas"]})
        print(varredura[-1])
    melhor = max(varredura, key=lambda x: x["macro_f1_veredito"])
    out = ROOT / "resultados"
    out.mkdir(exist_ok=True)
    (out / "limiar.json").write_text(json.dumps({"conf": melhor["conf"], "criterio": "max macro-F1 do veredito na validação",
                                                  "varredura": varredura}, indent=2), encoding="utf-8")
    aud = {s: auditar_regra(s) for s in ("train", "val", "test")}
    (out / "auditoria_regra_gabarito.json").write_text(json.dumps(aud, indent=2, ensure_ascii=False), encoding="utf-8")
    print("limiar escolhido:", melhor["conf"])
    print(json.dumps(aud, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
