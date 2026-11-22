"""Gera as figuras do artigo e dos slides a partir dos resultados reais em resultados/ e runs/."""
import json
from collections import Counter
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from conjunto_b import CFG

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "artigo" / "figuras"
FIG.mkdir(parents=True, exist_ok=True)
NOMES = ["person", "helmet", "no_helmet", "vest", "no_vest"]
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 220})
AZUL, LARANJA, CINZA = "#2b6cb0", "#dd6b20", "#718096"


def fig_distribuicao():
    d = ROOT / "datasets/epi5/labels"
    cont = {s: Counter() for s in ("train", "val", "test")}
    for s in cont:
        for f in (d / s).glob("*.txt"):
            for ln in f.read_text().split("\n"):
                if ln.strip():
                    cont[s][int(ln.split()[0])] += 1
    prop = ROOT / CFG["dir"] / "labels/test"
    if prop.exists() and any(prop.glob("*.txt")):
        cont[CFG["curto"]] = Counter()
        for f in prop.glob("*.txt"):
            for ln in f.read_text().split("\n"):
                if ln.strip():
                    cont[CFG["curto"]][int(ln.split()[0])] += 1
    fig, ax = plt.subplots(figsize=(6, 2.4))
    x = np.arange(len(NOMES)); w = 0.8 / len(cont)
    cores = [AZUL, "#63b3ed", CINZA, LARANJA]
    for k, (s, c) in enumerate(cont.items()):
        ax.bar(x + k * w - 0.4 + w / 2, [c[i] for i in range(5)], w, label=s, color=cores[k % 4])
    ax.set_xticks(x, NOMES); ax.set_ylabel("instâncias"); ax.legend(frameon=False, ncol=4, fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "fig_distribuicao.png"); plt.close(fig)


def fig_curvas():
    df = pd.read_csv(ROOT / "runs/yolov8n_epi5/results.csv")
    df.columns = [c.strip() for c in df.columns]
    fig, ax = plt.subplots(1, 2, figsize=(6.2, 2.3))
    ax[0].plot(df["epoch"], df["train/box_loss"], color=AZUL, label="treino (box)")
    ax[0].plot(df["epoch"], df["val/box_loss"], color=LARANJA, label="validação (box)")
    ax[0].set_xlabel("época"); ax[0].set_ylabel("perda"); ax[0].legend(frameon=False, fontsize=8)
    ax[1].plot(df["epoch"], df["metrics/mAP50(B)"], color=AZUL, label="mAP50")
    ax[1].plot(df["epoch"], df["metrics/mAP50-95(B)"], color=LARANJA, label="mAP50-95")
    ax[1].set_xlabel("época"); ax[1].set_ylabel("validação"); ax[1].legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "fig_curvas.png"); plt.close(fig)


def fig_limiar():
    j = json.loads((ROOT / "resultados/limiar.json").read_text())
    v = pd.DataFrame(j["varredura"])
    fig, ax = plt.subplots(figsize=(4.2, 2.4))
    ax.plot(v["conf"], v["macro_f1_veredito"], "o-", color=AZUL, label="macro-F1 do veredito")
    ax.plot(v["conf"], v["rev_nao_conforme"], "s--", color=LARANJA, label="revocação NÃO CONFORME")
    ax.plot(v["conf"], v["prec_nao_conforme"], "^:", color=CINZA, label="precisão NÃO CONFORME")
    ax.axvline(j["conf"], color="k", lw=0.8, ls="--")
    ax.set_xlabel("limiar de confiança"); ax.set_ylim(0, 1); ax.legend(frameon=False, fontsize=7)
    fig.tight_layout(); fig.savefig(FIG / "fig_limiar.png"); plt.close(fig)


def mosaico(tag, nome):
    ex = ROOT / "resultados" / tag / "exemplos"
    if not ex.exists():
        return False
    ims = [ex / f"acerto_{k}.jpg" for k in range(2)] + [ex / f"erro_{k}.jpg" for k in range(2)]
    ims = [p for p in ims if p.exists()]
    if not ims:
        return False
    arr = [cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB) for p in ims]
    ratios = [a.shape[1] / a.shape[0] for a in arr]
    fig, axs = plt.subplots(1, len(ims), figsize=(6.4, 6.4 / sum(ratios) + 0.25), gridspec_kw={"width_ratios": ratios})
    axs = np.atleast_1d(axs)
    for a, p, im in zip(axs, ims, arr):
        a.imshow(im); a.axis("off")
        a.set_title(("acerto" if "acerto" in p.name else "erro"), fontsize=8,
                    color=("#2f855a" if "acerto" in p.name else "#c53030"))
    fig.tight_layout(pad=0.2); fig.savefig(FIG / nome); plt.close(fig)
    return True


def fig_comparacao():
    pub = ROOT / "resultados/publico/metricas.json"
    pro = ROOT / "resultados" / CFG["tag"] / "metricas.json"
    if not (pub.exists() and pro.exists()):
        return False
    a, b = json.loads(pub.read_text()), json.loads(pro.read_text())
    ma = {c["classe"]: c["map50"] for c in a["deteccao"]["por_classe"]}
    mb = {c["classe"]: c["map50"] for c in b["deteccao"]["por_classe"]}
    fig, ax = plt.subplots(figsize=(6, 2.4))
    x = np.arange(len(NOMES))
    ax.bar(x - 0.2, [ma.get(n, 0) for n in NOMES], 0.4, color=AZUL, label="teste público")
    ax.bar(x + 0.2, [mb.get(n, 0) for n in NOMES], 0.4, color=LARANJA, label=CFG["nome"])
    ax.set_xticks(x, NOMES); ax.set_ylabel("mAP50"); ax.set_ylim(0, 1); ax.legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "fig_comparacao.png"); plt.close(fig)
    return True


def fig_amostra_b(n=6):
    """Amostra das imagens do conjunto da opção B (para o slide 4), independente de anotação."""
    fs = sorted((ROOT / CFG["dir"] / "images/test").glob("*.jpg"))
    if not fs:
        return False
    import random
    fs = random.Random(1).sample(fs, min(n, len(fs)))
    fig, axs = plt.subplots(2, 3, figsize=(6.6, 4.2))
    for a, f in zip(axs.flat, fs):
        im = cv2.cvtColor(cv2.imread(str(f)), cv2.COLOR_BGR2RGB)
        h, w = im.shape[:2]
        c = min(h, int(w * 0.75)); x0 = (w - int(c / 0.75)) // 2 if w > c / 0.75 else 0
        a.imshow(im[(h - c) // 2:(h - c) // 2 + c, max(0, x0):max(0, x0) + int(c / 0.75)]); a.axis("off")
        a.set_title(f.name, fontsize=7)
    for a in list(axs.flat)[len(fs):]:
        a.axis("off")
    fig.tight_layout(pad=0.3); fig.savefig(FIG / "fig_amostra_b.png"); plt.close(fig)
    return True


if __name__ == "__main__":
    print("amostra opção B:", fig_amostra_b())
    fig_distribuicao(); fig_curvas(); fig_limiar()
    print("mosaico público:", mosaico("publico", "fig_exemplos_publico.png"))
    print("mosaico " + CFG["tag"] + ":", mosaico(CFG["tag"], CFG["fig"]))
    print("comparação:", fig_comparacao())
