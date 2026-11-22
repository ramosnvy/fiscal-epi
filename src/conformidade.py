"""Regra de associação EPI–pessoa e decisão de conformidade.

Entrada: caixas (x1, y1, x2, y2, classe, confiança) em pixels.
Classes: 0 person, 1 helmet, 2 no_helmet, 3 vest, 4 no_vest.

Regra (descrita no artigo, Seção 3.3):
  * Um item de cabeça (helmet / no_helmet) pertence à pessoa P se
      - pelo menos 60 % da área do item está dentro de P, e
      - o centro do item está no terço superior de P (0 a 35 % da altura).
  * Um item de tronco (vest / no_vest) pertence a P se
      - pelo menos 60 % da área do item está dentro de P, e
      - o centro do item está entre 15 % e 75 % da altura de P.
  * Cada item é atribuído a no máximo uma pessoa (guloso, por confiança,
    escolhendo a pessoa em que o centro do item fica mais perto da posição esperada).
  * Por pessoa e por EPI: OK (item presente), AUSENTE (caixa no_*) ou
    INDETERMINADO (nenhuma evidência: cabeça/tronco ocluídos ou pequenos demais).
    Se houver evidência dos dois tipos, vence a de maior confiança.
  * Veredito da pessoa: NÃO CONFORME se algum EPI está AUSENTE; CONFORME se
    todos os EPIs exigidos estão OK; INDETERMINADO caso contrário, ou se a
    pessoa tem menos de MIN_ALTURA_PX pixels de altura.
  * Capacete/colete sem pessoa (ex.: capacete no chão) é ignorado e contado à parte.
"""
from dataclasses import dataclass, field

PERSON, HELMET, NO_HELMET, VEST, NO_VEST = range(5)
NOMES = ["person", "helmet", "no_helmet", "vest", "no_vest"]
EPIS = {  # epi -> (classe presente, classe ausente, faixa vertical relativa do centro, posição esperada)
    "capacete": (HELMET, NO_HELMET, (0.0, 0.35), 0.10),
    "colete": (VEST, NO_VEST, (0.15, 0.75), 0.40),
}
MIN_CONTIDO = 0.60
MIN_ALTURA_PX = 40


@dataclass
class Caixa:
    x1: float
    y1: float
    x2: float
    y2: float
    cls: int
    conf: float = 1.0

    @property
    def area(self):
        return max(0.0, self.x2 - self.x1) * max(0.0, self.y2 - self.y1)

    @property
    def centro(self):
        return (self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2


@dataclass
class Pessoa:
    caixa: Caixa
    itens: dict = field(default_factory=dict)    # epi -> Caixa atribuída (ou None)
    status: dict = field(default_factory=dict)   # epi -> OK / AUSENTE / INDETERMINADO
    veredito: str = "INDETERMINADO"


def fracao_contida(item: Caixa, p: Caixa) -> float:
    ix = max(0.0, min(item.x2, p.x2) - max(item.x1, p.x1))
    iy = max(0.0, min(item.y2, p.y2) - max(item.y1, p.y1))
    return (ix * iy) / item.area if item.area > 0 else 0.0


def _custo(item: Caixa, p: Caixa, faixa, esperado):
    """Retorna None se o item não pode pertencer à pessoa; senão, a distância à posição esperada."""
    if fracao_contida(item, p) < MIN_CONTIDO:
        return None
    cx, cy = item.centro
    h = p.y2 - p.y1
    if h <= 0:
        return None
    rel = (cy - p.y1) / h
    if not (faixa[0] <= rel <= faixa[1]):
        return None
    w = p.x2 - p.x1
    dx = abs(cx - (p.x1 + p.x2) / 2) / max(w, 1e-6)
    return abs(rel - esperado) + dx


def avaliar(caixas, epis=("capacete", "colete")):
    """Associa EPIs às pessoas e decide a conformidade de cada uma.

    Retorna (lista de Pessoa, dict de resumo).
    """
    pessoas = [Pessoa(c) for c in caixas if c.cls == PERSON]
    orfaos = 0
    for epi in epis:
        c_ok, c_aus, faixa, esperado = EPIS[epi]
        itens = sorted([c for c in caixas if c.cls in (c_ok, c_aus)], key=lambda c: -c.conf)
        candidatos = {i: [] for i in range(len(pessoas))}
        for it in itens:
            melhor, melhor_custo = None, None
            for i, p in enumerate(pessoas):
                custo = _custo(it, p.caixa, faixa, esperado)
                if custo is not None and (melhor_custo is None or custo < melhor_custo):
                    melhor, melhor_custo = i, custo
            if melhor is None:
                if it.cls == c_ok:
                    orfaos += 1
            else:
                candidatos[melhor].append(it)
        for i, p in enumerate(pessoas):
            cands = candidatos[i]
            if not cands:
                p.itens[epi], p.status[epi] = None, "INDETERMINADO"
            else:
                top = max(cands, key=lambda c: c.conf)
                p.itens[epi] = top
                p.status[epi] = "OK" if top.cls == c_ok else "AUSENTE"
    for p in pessoas:
        if (p.caixa.y2 - p.caixa.y1) < MIN_ALTURA_PX:
            p.veredito = "INDETERMINADO"
        elif any(p.status[e] == "AUSENTE" for e in epis):
            p.veredito = "NÃO CONFORME"
        elif all(p.status[e] == "OK" for e in epis):
            p.veredito = "CONFORME"
        else:
            p.veredito = "INDETERMINADO"
    resumo = {
        "pessoas_verificadas": len(pessoas),
        "conformes": sum(p.veredito == "CONFORME" for p in pessoas),
        "nao_conformes": sum(p.veredito == "NÃO CONFORME" for p in pessoas),
        "indeterminados": sum(p.veredito == "INDETERMINADO" for p in pessoas),
        "epi_sem_pessoa": orfaos,
    }
    if resumo["nao_conformes"] > 0:
        resumo["decisao"] = "NÃO CONFORME"
    elif resumo["pessoas_verificadas"] == 0 or (resumo["indeterminados"] > 0 and resumo["conformes"] == 0):
        resumo["decisao"] = "INDETERMINADO"
    elif resumo["indeterminados"] > 0:
        resumo["decisao"] = "CONFORME (com pessoas não verificadas)"
    else:
        resumo["decisao"] = "CONFORME"
    return pessoas, resumo


def ler_rotulos_yolo(caminho, w, h):
    """Lê um .txt YOLO (cls cx cy bw bh normalizados) e devolve lista de Caixa em pixels."""
    caixas = []
    try:
        linhas = open(caminho, encoding="utf-8").read().split("\n")
    except FileNotFoundError:
        return caixas
    for ln in linhas:
        p = ln.split()
        if len(p) < 5:
            continue
        c, cx, cy, bw, bh = int(p[0]), *map(float, p[1:5])
        caixas.append(Caixa((cx - bw / 2) * w, (cy - bh / 2) * h, (cx + bw / 2) * w, (cy + bh / 2) * h, c, 1.0))
    return caixas


def caixas_de_resultado(res):
    """Converte um resultado do Ultralytics em lista de Caixa."""
    b = res.boxes
    return [Caixa(*map(float, xyxy), int(c), float(s))
            for xyxy, c, s in zip(b.xyxy.cpu().numpy(), b.cls.cpu().numpy(), b.conf.cpu().numpy())]
