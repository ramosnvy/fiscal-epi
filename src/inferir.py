"""Demonstração: imagem(ns) do canteiro -> veredito de conformidade por pessoa.

    python src/inferir.py caminho/da/imagem.jpg [outra.jpg ...] --saida saidas/

Para cada imagem imprime CONFORME / NÃO CONFORME / INDETERMINADO, a contagem de
pessoas verificadas e grava a imagem anotada na pasta de saída.
"""
import argparse, json
from pathlib import Path

from ultralytics import YOLO

from avaliar import desenhar

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("imagens", nargs="+")
    ap.add_argument("--pesos", default=str(ROOT / "modelo/best.pt"))
    ap.add_argument("--conf", type=float, default=None)
    ap.add_argument("--saida", default="saidas")
    a = ap.parse_args()
    if a.conf is None:
        lim = ROOT / "resultados/limiar.json"
        a.conf = json.loads(lim.read_text())["conf"] if lim.exists() else 0.25
    Path(a.saida).mkdir(parents=True, exist_ok=True)
    model = YOLO(a.pesos)
    for img in a.imagens:
        destino = Path(a.saida) / (Path(img).stem + "_fiscal.jpg")
        r = desenhar(model, img, a.conf, 640, destino)
        print(f"{Path(img).name}: {r['decisao']} | pessoas verificadas: {r['pessoas_verificadas']} "
              f"(conformes {r['conformes']}, não conformes {r['nao_conformes']}, indeterminadas {r['indeterminados']}) "
              f"| EPI sem pessoa: {r['epi_sem_pessoa']} -> {destino}")
