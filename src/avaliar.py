"""Avaliação completa: mAP do detector + regra de conformidade + exemplos visuais.

Uso (dataset público, split de teste):
    python src/avaliar.py --tag publico --split-dir datasets/epi5 --split test

Uso (imagens próprias, Opção B):
    python src/avaliar.py --tag proprias --split-dir dados_proprios --split test

A pasta indicada deve ter images/<split> e labels/<split> no formato YOLO com as
mesmas 5 classes (0 person, 1 helmet, 2 no_helmet, 3 vest, 4 no_vest).
Saídas: resultados/<tag>/metricas.json, tabelas .tex para o artigo e figuras.
"""
import argparse, json, random
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

from conformidade import NOMES, Caixa, avaliar, caixas_de_resultado, ler_rotulos_yolo

ROOT = Path(__file__).resolve().parents[1]
STATUS = ["OK", "AUSENTE", "INDETERMINADO"]
VEREDITOS = ["CONFORME", "NÃO CONFORME", "INDETERMINADO"]


def iou(a: Caixa, b: Caixa):
    ix = max(0, min(a.x2, b.x2) - max(a.x1, b.x1))
    iy = max(0, min(a.y2, b.y2) - max(a.y1, b.y1))
    inter = ix * iy
    u = a.area + b.area - inter
    return inter / u if u > 0 else 0


def casar_pessoas(gt, pr, limiar=0.5):
    """Casamento guloso por IoU entre pessoas GT e preditas. Retorna lista (i_gt, i_pr|None)."""
    pares = sorted(((iou(g.caixa, p.caixa), i, j) for i, g in enumerate(gt) for j, p in enumerate(pr)), reverse=True)
    usados_g, usados_p, casam = set(), set(), {}
    for v, i, j in pares:
        if v < limiar:
            break
        if i in usados_g or j in usados_p:
            continue
        usados_g.add(i); usados_p.add(j); casam[i] = j
    return [(i, casam.get(i)) for i in range(len(gt))], len(pr) - len(usados_p)


def macro_f1(conf_mat, labels):
    f1s = []
    for l in labels:
        tp = conf_mat[(l, l)]
        fp = sum(conf_mat[(g, l)] for g in labels if g != l)
        fn = sum(v for (g, p), v in conf_mat.items() if g == l and p != l)
        f1s.append(2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0)
    return float(np.mean(f1s)), f1s


def avaliar_conformidade(model, img_dir, lbl_dir, conf, imgsz=640, guardar=False):
    """Compara a regra aplicada ao gabarito com a regra aplicada às predições."""
    imgs = sorted(p for p in Path(img_dir).iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp", ".webp"))
    cm = {e: Counter() for e in ("capacete", "colete")}
    cm_ver = Counter()
    grupos = defaultdict(Counter)       # grupo -> Counter(acerto/erro/ind)
    n_gt_pessoas = n_perdidas = n_fp_pessoas = 0
    por_imagem = []
    for p in imgs:
        im = cv2.imread(str(p))
        h, w = im.shape[:2]
        gt_cx = ler_rotulos_yolo(Path(lbl_dir) / (p.stem + ".txt"), w, h)
        res = model.predict(str(p), conf=conf, imgsz=imgsz, verbose=False)[0]
        pr_cx = caixas_de_resultado(res)
        gt_p, gt_r = avaliar(gt_cx)
        pr_p, pr_r = avaliar(pr_cx)
        pares, fp = casar_pessoas(gt_p, pr_p)
        n_fp_pessoas += fp
        erros = 0
        for i, j in pares:
            g = gt_p[i]
            n_gt_pessoas += 1
            hp = g.caixa.y2 - g.caixa.y1
            truncada = g.caixa.x1 <= 2 or g.caixa.y1 <= 2 or g.caixa.x2 >= w - 2 or g.caixa.y2 >= h - 2
            pequena = hp < 0.10 * h
            grupo_tam = "pequena (<10% da altura)" if pequena else "grande (>=10% da altura)"
            grupo_vis = "cortada pela borda" if truncada else "inteira no quadro"
            if j is None:
                n_perdidas += 1
                ver_pr = "NÃO DETECTADA"
                cm_ver[(g.veredito, ver_pr)] += 1  # pessoa perdida conta como erro fim a fim
            else:
                pp = pr_p[j]
                for e in cm:
                    cm[e][(g.status[e], pp.status[e])] += 1
                ver_pr = pp.veredito
                cm_ver[(g.veredito, ver_pr)] += 1
            # só pessoas com veredito definido no gabarito contam para acerto por grupo
            if g.veredito != "INDETERMINADO":
                r = "acerto" if ver_pr == g.veredito else ("indeterminado/perdida" if ver_pr in ("INDETERMINADO", "NÃO DETECTADA") else "erro")
                grupos[grupo_tam][r] += 1
                grupos[grupo_vis][r] += 1
                # no Construction-PPE o prefixo do arquivo indica a origem da imagem
                origem = ("origem: source-*" if p.name.startswith("source") else
                          "origem: ultralytics-ppe-*" if p.name.startswith("ultralytics") else "origem: outra")
                grupos[origem][r] += 1
                if r != "acerto":
                    erros += 1
        por_imagem.append({"img": str(p), "erros": erros, "n": len(gt_p), "gt": gt_r, "pred": pr_r,
                           "decisao_ok": gt_r["decisao"].split(" (")[0] == pr_r["decisao"].split(" (")[0]})
    out = {"conf": conf, "pessoas_gt": n_gt_pessoas, "pessoas_nao_detectadas": n_perdidas,
           "pessoas_fp": n_fp_pessoas, "imagens": len(imgs)}
    for e in cm:
        mf, f1s = macro_f1(cm[e], STATUS)
        tot = sum(cm[e].values())
        out[e] = {"matriz": {f"{a}->{b}": v for (a, b), v in cm[e].items()}, "macro_f1": mf,
                  "f1_por_status": dict(zip(STATUS, f1s)),
                  "acuracia": sum(cm[e][(s, s)] for s in STATUS) / tot if tot else 0}
    tot = sum(cm_ver.values())
    tot_det = sum(v for (a, b), v in cm_ver.items() if b != "NÃO DETECTADA")
    out["veredito"] = {"matriz": {f"{a}->{b}": v for (a, b), v in cm_ver.items()},
                       "acuracia": sum(cm_ver[(s, s)] for s in VEREDITOS) / tot if tot else 0,
                       "acuracia_detectadas": sum(cm_ver[(s, s)] for s in VEREDITOS) / tot_det if tot_det else 0,
                       "macro_f1": macro_f1(cm_ver, VEREDITOS)[0]}
    # NÃO CONFORME é a classe que importa para a fiscalização
    tp = cm_ver[("NÃO CONFORME", "NÃO CONFORME")]
    fn = sum(v for (a, b), v in cm_ver.items() if a == "NÃO CONFORME" and b != "NÃO CONFORME")
    fp = sum(cm_ver[(a, "NÃO CONFORME")] for a in VEREDITOS if a != "NÃO CONFORME")
    out["nao_conforme"] = {"precisao": tp / (tp + fp) if tp + fp else 0, "revocacao": tp / (tp + fn) if tp + fn else 0,
                           "tp": tp, "fp": fp, "fn": fn}
    out["grupos"] = {g: dict(c) for g, c in grupos.items()}
    out["decisao_imagem_acuracia"] = float(np.mean([r["decisao_ok"] for r in por_imagem])) if por_imagem else 0
    return out, por_imagem


CORES = {"CONFORME": (60, 180, 60), "NÃO CONFORME": (40, 40, 230), "INDETERMINADO": (0, 190, 255)}
ROT = {"CONFORME": "CONF.", "NÃO CONFORME": "NAO CONF.", "INDETERMINADO": "INDET."}


def desenhar(model, caminho, conf, imgsz, destino, largura=900, rotulos=None, recortar=True):
    """Desenha o veredito de cada pessoa. A imagem é reduzida antes de desenhar para o texto ficar legível.
    Se `rotulos` (gabarito YOLO) for dado, as divergências aparecem como 'pred | gab: X' e as pessoas
    não detectadas como caixas brancas 'PERDIDA'."""
    im0 = cv2.imread(str(caminho))
    res = model.predict(str(caminho), conf=conf, imgsz=imgsz, verbose=False)[0]
    pessoas, resumo = avaliar(caixas_de_resultado(res))
    h0, w0 = im0.shape[:2]
    gt_p = avaliar(ler_rotulos_yolo(rotulos, w0, h0))[0] if rotulos is not None else []
    ox = oy = 0
    todas = [p.caixa for p in pessoas] + [g.caixa for g in gt_p]
    if recortar and todas:
        # recorta na região das pessoas (com margem) para os rótulos ficarem legíveis na figura
        x1 = min(c.x1 for c in todas); y1 = min(c.y1 for c in todas)
        x2 = max(c.x2 for c in todas); y2 = max(c.y2 for c in todas)
        mw, mh = max(0.35 * (x2 - x1), 0.12 * w0), max(0.35 * (y2 - y1), 0.12 * h0)
        x1, y1 = max(0, int(x1 - mw)), max(0, int(y1 - mh))
        x2, y2 = min(w0, int(x2 + mw)), min(h0, int(y2 + mh))
        # garante proporção entre 4:3 deitado e 3:4 em pé
        while (x2 - x1) < 0.75 * (y2 - y1) and (x1 > 0 or x2 < w0):
            x1, x2 = max(0, x1 - 10), min(w0, x2 + 10)
        while (y2 - y1) < 0.75 * (x2 - x1) and (y1 > 0 or y2 < h0):
            y1, y2 = max(0, y1 - 10), min(h0, y2 + 10)
        im0, ox, oy = im0[y1:y2, x1:x2], x1, y1
        h0, w0 = im0.shape[:2]
    k = largura / w0
    im = cv2.resize(im0, (largura, int(h0 * k)))
    T = lambda c: (int((c.x1 - ox) * k), int((c.y1 - oy) * k), int((c.x2 - ox) * k), int((c.y2 - oy) * k))
    gab = {}
    if rotulos is not None:
        pares, _ = casar_pessoas(gt_p, pessoas)
        for i, j in pares:
            if j is None:
                a1, b1, a2, b2 = T(gt_p[i].caixa)
                cv2.rectangle(im, (a1, b1), (a2, b2), (255, 255, 255), 2)
                cv2.putText(im, "PERDIDA", (a1, b2 + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                            (255, 255, 255), 1, cv2.LINE_AA)
            else:
                gab[j] = gt_p[i].veredito
    for jj, p in enumerate(pessoas):
        c = p.caixa
        x1, y1, x2, y2 = T(c)
        cor = CORES[p.veredito]
        cv2.rectangle(im, (x1, y1), (x2, y2), cor, 2)
        for e, it in p.itens.items():
            if it is not None:
                ci = (230, 160, 0) if it.cls in (1, 3) else (180, 0, 200)
                a1, b1, a2, b2 = T(it)
                cv2.rectangle(im, (a1, b1), (a2, b2), ci, 1)
        txt = ROT[p.veredito]
        if jj in gab and gab[jj] != p.veredito:
            txt += " | gab: " + ROT[gab[jj]]
        fs = min(0.9, max(0.5, (y2 - y1) / 260))
        (tw, th), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, fs, 1)
        ty = y1 if y1 - th - 4 > 0 else y2 + th + 4
        cv2.rectangle(im, (x1, ty - th - 4), (x1 + tw + 4, ty), cor, -1)
        cv2.putText(im, txt, (x1 + 2, ty - 3), cv2.FONT_HERSHEY_SIMPLEX, fs, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(str(destino), im, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return resumo


def tabela_tex(m, caminho, tag):
    f = lambda x: f"{100 * x:.1f}".replace(".", ",")
    linhas = [r"\begin{tabular}{lccccc}", r"\hline",
              r"Classe & Inst. & P (\%) & R (\%) & mAP50 (\%) & mAP50-95 (\%) \\ \hline"]
    for c in m["deteccao"]["por_classe"]:
        linhas.append(f"{c['classe'].replace('_', chr(92) + '_')} & {c['instancias']} & {f(c['p'])} & {f(c['r'])} & {f(c['map50'])} & {f(c['map'])} \\\\")
    d = m["deteccao"]
    linhas += [r"\hline", f"Todas & {d['instancias']} & {f(d['p'])} & {f(d['r'])} & {f(d['map50'])} & {f(d['map'])} \\\\", r"\hline", r"\end{tabular}"]
    Path(caminho).write_text("\n".join(linhas) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--split-dir", required=True)
    ap.add_argument("--split", default="test")
    ap.add_argument("--pesos", default=str(ROOT / "runs/yolov8n_epi5/weights/best.pt"))
    ap.add_argument("--conf", type=float, default=None, help="limiar; se omitido, lê resultados/limiar.json")
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--n-exemplos", type=int, default=3)
    a = ap.parse_args()

    base = Path(a.split_dir) if Path(a.split_dir).is_absolute() else ROOT / a.split_dir
    out_dir = ROOT / "resultados" / a.tag
    (out_dir / "exemplos").mkdir(parents=True, exist_ok=True)
    model = YOLO(a.pesos)
    if a.conf is None:
        lim = ROOT / "resultados" / "limiar.json"
        a.conf = json.loads(lim.read_text())["conf"] if lim.exists() else 0.25

    # 1) detecção: mAP com o validador do Ultralytics
    yaml = out_dir / "data_eval.yaml"
    yaml.write_text(f"path: {base.as_posix()}\ntrain: images/{a.split}\nval: images/{a.split}\ntest: images/{a.split}\n"
                    "names:\n" + "".join(f"  {i}: {n}\n" for i, n in enumerate(NOMES)), encoding="utf-8")
    v = model.val(data=str(yaml), split="test", imgsz=a.imgsz, conf=0.001, iou=0.6, plots=True,
                  project=str(out_dir), name="val", exist_ok=True, verbose=False)
    por_classe = []
    nt = v.nt_per_class if hasattr(v, "nt_per_class") else None
    for k, ci in enumerate(v.box.ap_class_index):
        p, r, ap50, ap = v.box.class_result(k)
        por_classe.append({"classe": NOMES[int(ci)], "instancias": int(nt[int(ci)]) if nt is not None else -1,
                           "p": float(p), "r": float(r), "map50": float(ap50), "map": float(ap)})
    m = {"tag": a.tag, "pesos": a.pesos,
         "deteccao": {"map50": float(v.box.map50), "map": float(v.box.map), "p": float(v.box.mp), "r": float(v.box.mr),
                      "instancias": int(sum(c["instancias"] for c in por_classe)), "por_classe": por_classe}}

    # 2) conformidade
    conf_res, por_img = avaliar_conformidade(model, base / "images" / a.split, base / "labels" / a.split, a.conf, a.imgsz)
    m["conformidade"] = conf_res
    (out_dir / "metricas.json").write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")
    tabela_tex(m, out_dir / "tabela_deteccao.tex", a.tag)

    # 3) exemplos visuais de acerto e de erro
    rnd = random.Random(0)
    # exemplos legíveis: de 1 a 4 pessoas no gabarito; acertos com pessoas conformes e não conformes primeiro
    legivel = [r for r in por_img if 1 <= r["n"] <= 4]
    acertos = [r for r in legivel if r["erros"] == 0 and r["gt"]["nao_conformes"] + r["gt"]["conformes"] >= 1]
    erros = [r for r in legivel if r["erros"] > 0] or [r for r in por_img if r["erros"] > 0]
    rnd.shuffle(acertos); rnd.shuffle(erros)
    acertos.sort(key=lambda r: -(r["gt"]["nao_conformes"] > 0 and r["gt"]["conformes"] > 0))
    for k, r in enumerate(acertos[:a.n_exemplos]):
        desenhar(model, r["img"], a.conf, a.imgsz, out_dir / "exemplos" / f"acerto_{k}.jpg")
    for k, r in enumerate(erros[:a.n_exemplos]):
        desenhar(model, r["img"], a.conf, a.imgsz, out_dir / "exemplos" / f"erro_{k}.jpg",
                 rotulos=base / "labels" / a.split / (Path(r["img"]).stem + ".txt"))
    (out_dir / "exemplos" / "lista.json").write_text(json.dumps(
        {"acertos": [r["img"] for r in acertos[:a.n_exemplos]], "erros": [r["img"] for r in erros[:a.n_exemplos]]}, indent=2), encoding="utf-8")
    print(json.dumps(m, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
