"""Coleta imagens de LICENÇA ABERTA (CC0, PDM, CC BY, CC BY-SA) pelo Openverse para o teste de
transferência (Opção B, conjunto externo). NÃO são imagens próprias: são fotos de terceiros.

    python src/coletar_openverse.py --max 90

Grava em dados_externos/candidatas/ e registra autor, licença, link e o texto de atribuição de cada
arquivo em dados_externos/creditos.csv (citar no artigo e publicar junto com as imagens).
A execução é retomável: o que já tem crédito registrado não é baixado de novo.
"""
import argparse, csv, json, time, urllib.error, urllib.parse, urllib.request
from io import BytesIO
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dados_externos"
API = "https://api.openverse.org/v1/images/"
UA = "fiscal-epi-trabalho-academico/1.0 (projeto educacional de visao computacional)"
BUSCAS_PADRAO = ["construction workers", "construction site workers", "construction workers helmet",
          "construction workers safety vest", "building site workers", "road works workers",
          "obra construção trabalhadores", "canteiro de obras", "operários obra", "construction worker Brazil",
          "scaffolding workers", "bricklayer construction site"]
BUSCAS_EXTRA = ["hard hat worker", "construction worker hi-vis", "construction crew", "ironworkers",
                "construction laborer", "roofers working", "builders building site", "site safety hard hat",
                "trabalhador capacete obra", "pedreiro", "construction workers lunch", "concrete workers",
                "construction workers street", "workers hard hats vests", "construction worker portrait"]
CAMPOS = ["arquivo", "titulo", "autor", "licenca", "url_licenca", "pagina", "fonte", "atribuicao", "busca"]


def http(url, binario=False):
    for espera in (5, 20, 60):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                dado = r.read()
            return dado if binario else json.loads(dado.decode())
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
            print(f"  HTTP {e.code}, aguardando {espera}s", flush=True)
            time.sleep(espera)
    raise RuntimeError("limite de requisições")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=90)
    ap.add_argument("--paginas", type=int, default=2)
    ap.add_argument("--extra", action="store_true", help="usa a segunda lista de buscas")
    a = ap.parse_args()
    dest = OUT / "candidatas"
    dest.mkdir(parents=True, exist_ok=True)
    cred = OUT / "creditos.csv"
    linhas = list(csv.DictReader(open(cred, encoding="utf-8"))) if cred.exists() else []
    vistos = {l["pagina"] for l in linhas}
    com_credito = {l["arquivo"] for l in linhas}
    for f in dest.glob("*.jpg"):  # sobras de execuções interrompidas
        if f.name not in com_credito:
            f.unlink()
    for q in (BUSCAS_EXTRA if a.extra else BUSCAS_PADRAO):
        for pag in range(1, a.paginas + 1):
            if len(linhas) >= a.max:
                break
            try:
                r = http(API + "?" + urllib.parse.urlencode({
                "q": q, "license": "cc0,pdm,by,by-sa", "category": "photograph", "page_size": 20, "page": pag,
                    "mature": "false"}))
            except Exception as e:
                print("  busca falhou:", q, str(e)[:60], flush=True)
                continue
            for it in r.get("results", []):
                if len(linhas) >= a.max:
                    break
                pagina = it.get("foreign_landing_url") or it["url"]
                if pagina in vistos or (it.get("source") or "").startswith("wikimedia"):
                    continue  # o Wikimedia bloqueia downloads em série (HTTP 429)
                try:
                    im = Image.open(BytesIO(http(it["url"], binario=True))).convert("RGB")
                except Exception as e:
                    print("  falhou:", str(e)[:60], flush=True)
                    continue
                if min(im.size) < 400:
                    continue
                im.thumbnail((1280, 1280))
                nome = f"ext_{len(linhas) + 1:03d}.jpg"
                im.save(dest / nome, quality=92)
                vistos.add(pagina)
                lic = f"{it.get('license', '').upper()} {it.get('license_version') or ''}".strip()
                linhas.append({"arquivo": nome, "titulo": it.get("title") or "", "autor": it.get("creator") or "",
                               "licenca": lic, "url_licenca": it.get("license_url") or "", "pagina": pagina,
                               "fonte": it.get("source") or "", "atribuicao": it.get("attribution") or "",
                               "busca": q})
                novo = not cred.exists()
                with open(cred, "a", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=CAMPOS)
                    if novo:
                        w.writeheader()
                    w.writerow(linhas[-1])
                print(nome, "|", lic, "|", (it.get("title") or "")[:60], flush=True)
                time.sleep(1)
    print(len(linhas), "imagens em", dest, flush=True)


if __name__ == "__main__":
    main()
