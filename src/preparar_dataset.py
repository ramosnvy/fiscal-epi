"""Recorte do Ultralytics Construction-PPE para o Fiscal de EPI.

- Mantém 5 classes: person, helmet, no_helmet, vest, no_vest (EPIs que a equipe
  consegue encenar: capacete e colete refletivo).
- Divide o 'train' original (800) em treino (680) e validação (120) com semente fixa.
- Usa o 'val' original (200) como TESTE, nunca visto no treino nem na escolha do modelo.
"""
import random, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "datasets" / "construction-ppe"
DST = ROOT / "datasets" / "epi5"
# id original -> id novo
MAP = {5: 0, 0: 1, 6: 2, 2: 3, 11: 4}
NAMES = ["person", "helmet", "no_helmet", "vest", "no_vest"]
SEED = 42


def copiar(imgs, split_src, split_dst):
    (DST / "images" / split_dst).mkdir(parents=True, exist_ok=True)
    (DST / "labels" / split_dst).mkdir(parents=True, exist_ok=True)
    n_box = 0
    for img in imgs:
        shutil.copy2(img, DST / "images" / split_dst / img.name)
        lbl = SRC / "labels" / split_src / (img.stem + ".txt")
        linhas = []
        if lbl.exists():
            for ln in lbl.read_text().splitlines():
                p = ln.split()
                if p and int(p[0]) in MAP:
                    linhas.append(" ".join([str(MAP[int(p[0])])] + p[1:]))
        n_box += len(linhas)
        (DST / "labels" / split_dst / (img.stem + ".txt")).write_text("\n".join(linhas) + ("\n" if linhas else ""))
    return n_box


def main():
    if DST.exists():
        shutil.rmtree(DST)
    train = sorted((SRC / "images" / "train").glob("*.*"))
    random.Random(SEED).shuffle(train)
    val, tr = train[:120], train[120:]
    test = sorted((SRC / "images" / "val").glob("*.*"))
    for imgs, s, d in [(tr, "train", "train"), (val, "train", "val"), (test, "val", "test")]:
        n = copiar(imgs, s, d)
        print(f"{d}: {len(imgs)} imagens, {n} caixas")
    (DST / "data.yaml").write_text(
        f"path: {DST.as_posix()}\ntrain: images/train\nval: images/val\ntest: images/test\n"
        f"names:\n" + "".join(f"  {i}: {n}\n" for i, n in enumerate(NAMES)))


if __name__ == "__main__":
    main()
