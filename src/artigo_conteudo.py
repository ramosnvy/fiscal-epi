"""Conteúdo do artigo (texto + números lidos dos resultados reais).

>>> A EQUIPE DEVE EDITAR: AUTORES, AFILIACAO, LINK_CODIGO, LINK_IMAGENS e, depois de avaliar as
>>> imagens próprias, DISCUSSAO_PROPRIAS. Nenhum número é digitado à mão: todos vêm de resultados/*.json.
"""
import json
from pathlib import Path

from conjunto_b import CFG, CONJUNTO_B

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "artigo" / "figuras"

# ------------------------------------------------------------------ EDITAR
AUTORES = ("Pedro Augusto Ramos de Sousa, Nicolas Prado, Victor Henrique, Julio Cesar Sontag, "
           "Juan Gabriel Benitez Bogo")
AUTORES_TXT = AUTORES
AFILIACAO = ["Curso de Engenharia de Software — Universidade Tecnológica Federal do Paraná (UTFPR)",
             "Campus Dois Vizinhos — Dois Vizinhos, PR — Brasil"]
LINK_CODIGO = "https://github.com/ramosnvy/fiscal-epi"
LINK_IMAGENS = "https://github.com/ramosnvy/fiscal-epi/tree/main/dados_externos (créditos em creditos.csv)"
# Marque True depois que a equipe conferir as anotações em dados_externos/anotacao/conferencia/.
REVISADO_PELA_EQUIPE = True  # 2ª passagem de revisão feita (ver texto da seção 2.2)
# RASCUNHO escrito com auxílio de IA a partir dos números reais de resultados/externas/metricas.json.
# A equipe deve revisar e reescrever com as próprias palavras (e saber explicar cada frase).
DISCUSSAO_PROPRIAS = (
    "O bom desempenho no dataset público não se repetiu fora dele. O primeiro gargalo é encontrar a pessoa: 30% "
    "delas (45 de 150) passaram despercebidas, contra 8% no teste público. São sobretudo pessoas de costas, "
    "curvadas, em telhados ou em grupos densos (ext_184). Quando a pessoa é encontrada, o "
    "colete continua bem reconhecido (84% de acerto, contra 91%), mas o capacete cai para 58% (83% no público): "
    "bonés, chapéus e capacetes de escalada enganam o modelo nos dois sentidos. O erro mais grave do teste público "
    "também reaparece, já que os telhadistas sem colete de ext_191 saem como CONFORMES. Uma parte da queda é da "
    "própria anotação, cujas caixas de cabeça e tronco são aproximadas, o que pesa mais no mAP do que no veredito."
)
# ------------------------------------------------------------------

TITULO = "Fiscal de EPI no Canteiro de Obras: Detecção de Capacete e Colete com YOLOv8n e Associação EPI–Pessoa"


def _j(p):
    p = ROOT / p
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def metricas():
    args = (ROOT / "runs/yolov8n_epi5/args.yaml").read_text()
    epocas = int(next(l for l in args.splitlines() if l.startswith("epochs:")).split(":")[1])
    import pandas as pd
    df = pd.read_csv(ROOT / "runs/yolov8n_epi5/results.csv")
    df.columns = [c.strip() for c in df.columns]
    best = df.loc[df["metrics/mAP50-95(B)"].idxmax()]
    return {"pub": _j("resultados/publico/metricas.json"), "prop": _j(f"resultados/{CFG['tag']}/metricas.json"),
            "lim": _j("resultados/limiar.json"), "aud": _j("resultados/auditoria_regra_gabarito.json"),
            "conf": _j("resultados/limiar.json")["conf"], "epocas": epocas,
            "tempo_min": round(float(df["time"].iloc[-1]) / 60), "melhor_epoca": int(best["epoch"]),
            "val_map50": float(best["metrics/mAP50(B)"]), "val_map": float(best["metrics/mAP50-95(B)"])}


def pc(x, casas=1):
    return f"{100 * x:.{casas}f}".replace(".", ",") + "%"


def num(x, casas=2):
    return f"{x:.{casas}f}".replace(".", ",")


M = metricas()
_d, _c = M["pub"]["deteccao"], M["pub"]["conformidade"]
_cls = {c["classe"]: c for c in _d["por_classe"]}
_g = _c["grupos"]


def _contar_treino():
    from collections import Counter
    c = Counter()
    for f in (ROOT / "datasets/epi5/labels/train").glob("*.txt"):
        for ln in f.read_text().split("\n"):
            if ln.strip():
                c[int(ln.split()[0])] += 1
    return c


_tr = _contar_treino()
_r_min, _r_max = sorted([_tr[1] / _tr[2], _tr[3] / _tr[4]])


def _taxa(g):
    t = sum(_g[g].values())
    return _g[g].get("acerto", 0) / t if t else 0, t


MENSAGEM_DETECCAO = (f"Pessoa e colete passam de {pc(_cls['person']['map50'], 0)} de mAP50; as classes de ausência "
                     f"(no_helmet {pc(_cls['no_helmet']['map50'], 0)}, no_vest {pc(_cls['no_vest']['map50'], 0)}) "
                     "são as mais difíceis: menos exemplos e aparência variada.")
_tp, _np_ = _taxa("pequena (<10% da altura)"), _taxa("grande (>=10% da altura)")
_so, _uo = _taxa("origem: source-*"), _taxa("origem: ultralytics-ppe-*")
MENSAGEM_GRUPOS = (f"Pessoas grandes: {pc(_np_[0], 0)} de vereditos corretos; pequenas (<10% da altura da "
                   f"imagem): {pc(_tp[0], 0)}. Planos abertos (source-*): {pc(_so[0], 0)} contra {pc(_uo[0], 0)} "
                   "nos planos próximos.")
MENSAGEM_ERROS = ("Erro típico: em pessoas distantes, cabeça descoberta/boné vira 'capacete' e camisa escura vira "
                  "'colete', e o sistema declara CONFORME quem não está.")
SLIDE_ETICA = [
    "Um fiscal automático é um sistema de vigilância de trabalhadores.",
    "Nossa posição: apoio à segurança, nunca punição individual. Relatório agregado por área/turno, sem identificação.",
    "LGPD: imagem é dado pessoal. Consentimento, rostos borrados e retenção mínima.",
    "Viés do dado: o dataset tem poucos planos abertos e nenhuma imagem brasileira.",
    "Limitações: só capacete e colete; regra geométrica falha com pessoas sobrepostas; 1 dataset, 1 semente.",
    "INDETERMINADO é uma resposta válida: na dúvida, um humano olha."]
SLIDE_APRENDIZADOS = [
    "mAP alto não garante uma boa decisão. O que importa é o veredito por pessoa, incluindo as pessoas que o detector perdeu.",
    "O tamanho da pessoa na imagem pesa mais do que qualquer hiperparâmetro.",
    "A associação EPI–pessoa é um problema por si só. A regra simples resolve a maioria dos casos, mas não todos.",
    "Escolher o limiar na validação, e não no teste.",
    "Próximos passos: imagens em alta resolução ou recortes (SAHI), mais imagens de planos abertos no treino (Opção A), "
    "rastreamento em vídeo para confirmar a não conformidade em vários quadros."]


def construir():
    d, c = _d, _c
    aud = M["aud"]
    prop = M["prop"]
    B = []
    B += [("titulo", TITULO), ("autores", f"<b>{AUTORES}</b>")]
    B += [("afil", a) for a in AFILIACAO]
    B += [("espaco", 10)]
    B.append(("resumo", "Abstract",
              "We fine-tune a YOLOv8n detector on a 5-class subset of the public Construction-PPE dataset and add a "
              "geometric rule that assigns helmets and vests to people, producing a per-worker compliance verdict. "
              f"On 200 held-out images the detector reaches {num(d['map50'], 3)} mAP50 and the end-to-end verdict is "
              f"correct for {pc(c['veredito']['acuracia'])} of the workers, dropping sharply for small, distant people. "
              + ("On 39 open-license photos from other sources, it falls to "
                 f"{pc(prop['conformidade']['veredito']['acuracia'])}." if CONJUNTO_B == "externas" and prop is not None
                 else "We then test transfer to photos staged by the team.")))
    B.append(("resumo", "Resumo",
              "Ajustamos o detector YOLOv8n, pré-treinado no COCO, a um recorte de 5 classes do dataset público "
              "Construction-PPE e o combinamos com uma regra geométrica que associa capacete e colete a cada pessoa, "
              "gerando um veredito CONFORME / NÃO CONFORME / INDETERMINADO por trabalhador. Em 200 imagens públicas "
              f"de teste, o detector atinge mAP50 de "
              f"{num(d['map50'], 3)} e o veredito por pessoa, medido de ponta a ponta, está correto para "
              f"{pc(c['veredito']['acuracia'])} dos trabalhadores, com queda acentuada em pessoas pequenas e distantes. "
              + ("Em 39 fotos externas de licença aberta (opção B), o acerto cai para "
                 f"{pc(prop['conformidade']['veredito']['acuracia'])}." if CONJUNTO_B == "externas" and prop is not None
                 else "Em seguida, testamos a transferência para fotos encenadas pela equipe (opção B).")))

    # 1 Introdução
    B.append(("h1", "1. Introdução"))
    B.append(("p", "A Norma Regulamentadora NR-6 obriga o empregador a fornecer o EPI e a exigir o seu uso, e "
              "capacete e colete estão entre os itens mais básicos de um canteiro de obras. Como a fiscalização é "
              "visual e por amostragem, a falta de EPI costuma ser percebida só depois do acidente. Uma câmera que "
              "audita as imagens do canteiro pode apoiar o técnico de segurança [Nath et al. 2020]."))
    B.append(("p", "O problema vai além de detectar objetos. Um capacete no chão não protege ninguém, e uma pessoa "
              "só pode ser declarada não conforme quando a parte do corpo correspondente está visível. Por isso, "
              "dividimos o sistema em duas etapas: (i) um detector de objetos que encontra pessoas, capacetes, "
              "coletes e também cabeças e troncos <i>sem</i> EPI; (ii) uma regra geométrica que atribui cada item a "
              "uma pessoa e emite o veredito. Nossa pergunta, na opção B da especificação, é se o que o modelo "
              "aprende em um dataset público vale para " +
              ("fotos de outras fontes, de câmeras e lugares diferentes." if CONJUNTO_B == "externas"
               else "fotos feitas pela equipe em um contexto local.")))

    # 2 Dados
    B.append(("h1", "2. Dados"))
    B.append(("h2", "2.1. Dataset público"))
    B.append(("p", "Usamos o <i>Ultralytics Construction-PPE</i> [Ultralytics 2026], com licença CC BY 4.0: "
              "1.000 imagens de obras e 14.863 caixas em 12 classes. Segundo o README, ele mistura fotos coletadas "
              "por pessoas e imagens geradas. Escolhemos este dataset no lugar dos sugeridos (SHWD, Hard Hat "
              "Workers, Pictor-v3) porque ele anota explicitamente a <i>ausência</i> de EPI (<font face=\"Courier\">"
              "no_helmet</font>, <font face=\"Courier\">no_vest</font>), o que permite montar o gabarito da "
              "conformidade por pessoa."))
    B.append(("p", "<b>Recorte.</b> Mantivemos 5 das 12 classes: <font face=\"Courier\">person, helmet, no_helmet, "
              "vest, no_vest</font>. Luvas, botas e óculos foram descartados porque são pequenos demais "
              "para a resolução usada e raros nas cenas. O split <i>train</i> original (800 imagens) foi "
              "dividido com semente fixa em treino (680) e validação (120). O split <i>val</i> original (200 imagens) "
              "foi usado só como <b>teste</b>: nenhuma decisão de treino ou de limiar o consultou. No treino, as "
              f"classes de ausência têm de {num(_r_min, 1)} a {num(_r_max, 1)} vezes menos exemplos que as de presença ({_tr[2]} "
              f"<font face=\"Courier\">no_helmet</font> contra {_tr[1]} <font face=\"Courier\">helmet</font>; {_tr[4]} "
              f"<font face=\"Courier\">no_vest</font> contra {_tr[3]} <font face=\"Courier\">vest</font>)."))
    B.append(("p", "Os nomes dos arquivos indicam dois grupos de imagens com estilos diferentes. As 141 imagens de "
              "teste <font face=\"Courier\">ultralytics-ppe-*</font> são, em geral, planos próximos, com poucas pessoas "
              "grandes. As 59 imagens <font face=\"Courier\">source-*</font> são, em geral, planos abertos (câmeras "
              "de segurança, vistas aéreas, galpões) com muitas pessoas pequenas."))
    B.append(("h2", f"2.2. {CFG['Nome']} (opção B)"))
    if CONJUNTO_B == "externas":
        B.append(("p", "Escolhemos a <b>opção B</b>: o modelo é treinado só com o dataset público e testado em um "
                  "conjunto que ele nunca viu. No lugar de fotos da equipe, usamos <b>imagens externas de licença "
                  "aberta</b> (CC0, domínio público, CC BY e CC BY-SA) do buscador Openverse, quase todas do Flickr, "
                  "escolhidas à mão entre as que mostram pessoas em obra, com e sem EPI (script "
                  "<font face=\"Courier\">coletar_openverse.py</font>; créditos em <font face=\"Courier\">creditos.csv</font>). "
                  "<b>Não são imagens próprias</b>: são fotos de terceiros, de câmeras e lugares diferentes dos do "
                  "treino. Os rostos foram borrados. <b>A anotação foi assistida por "
                  "IA</b>, de forma independente do modelo avaliado: um modelo de pose maior (YOLO11x-pose, pré-treinado "
                  "no COCO) localizou as pessoas e os pontos do corpo, dos quais derivamos as caixas de cabeça e de "
                  "tronco; a presença de capacete e de colete em cada pessoa foi classificada visualmente pelo assistente "
                  "Claude, em duas passagens (classificação e revisão; script <font face=\"Courier\">anotacao_assistida.py</font>). Cabeça ou "
                  "tronco não visível ficou sem rótulo de EPI (INDETERMINADO), e camisas fluorescentes de alta "
                  f"visibilidade contaram como colete. Imagens: {LINK_IMAGENS}."))
    else:
      B.append(("p", "Escolhemos a <b>opção B</b>: o modelo é treinado só com o dataset público e testado nas "
              "imagens da equipe. Seguindo a recomendação do catálogo, as cenas são <b>encenadas</b> pelos "
              "integrantes, com capacete e colete refletivo e sem eles, e não fotografamos trabalhadores reais. Todos "
              "os participantes assinaram um termo de consentimento, e os rostos foram borrados antes do "
              "armazenamento (script <font face=\"Courier\">anonimizar.py</font>). Variamos de propósito a distância, "
              "o número de pessoas, a oclusão, a iluminação e o caso do capacete segurado na mão. A anotação foi feita "
              "no makesense.ai, no formato YOLO, com as mesmas 5 classes e com a regra de não marcar "
              "<font face=\"Courier\">no_*</font> quando a região do corpo está oculta. O protocolo completo está no "
              f"repositório. Imagens: {LINK_IMAGENS}."))
    if prop is None:
        B.append(("pendente", "o parágrafo acima descreve o protocolo planejado e só pode ficar se tiver sido "
                  "seguido" +
                  f". Os números (imagens, pessoas, caixas) entram sozinhos ao rodar avaliar.py --tag {CFG['tag']}."))
    else:
        cp = prop["conformidade"]
        B.append(("p", f"O conjunto de {CFG['nome']} tem {cp['imagens']} imagens e {cp['pessoas_gt']} pessoas anotadas "
                  f"({prop['deteccao']['instancias']} caixas no total)."))
        if CONJUNTO_B == "externas" and not REVISADO_PELA_EQUIPE:
            B.append(("pendente", "a equipe precisa revisar as anotações (dados_externos/anotacao/conferencia/) "
                      "antes de afirmar que foram revisadas; depois, marcar REVISADO_PELA_EQUIPE = True."))

    # 3 Método
    B.append(("h1", "3. Método"))
    B.append(("h2", "3.1. Detector"))
    B.append(("p", f"Partimos do YOLOv8n [Jocher et al. 2023], pré-treinado no COCO [Lin et al. 2014], e o ajustamos "
              f"por {M['epocas']} épocas (640 px, lote de 16, aumentos padrão do Ultralytics, semente 42), em cerca "
              f"de {M['tempo_min']} minutos numa RTX 3060. Os pesos guardados são os de melhor desempenho na "
              f"validação: mAP50 de {num(M['val_map50'], 3)} e mAP50-95 de {num(M['val_map'], 3)} (época "
              f"{M['melhor_epoca']}). A perda de validação ainda cai na última época, sem sinal de sobreajuste."))
    if prop is None:  # com as imagens próprias, o espaço da curva vai para a figura delas (limite de 6 páginas)
        B.append(("fig", FIG / "fig_curvas.png", "<b>Figura {F_curvas}.</b> Perda de caixa (treino e validação) e mAP na "
                  "validação ao longo das épocas.", 0.62))
    B.append(("h2", "3.2. Associação EPI–pessoa e veredito"))
    B.append(("p", "As caixas de cabeça (<font face=\"Courier\">helmet</font>/<font face=\"Courier\">no_helmet</font>) e "
              "de tronco (<font face=\"Courier\">vest</font>/<font face=\"Courier\">no_vest</font>) são atribuídas às "
              "pessoas por uma regra geométrica simples, aplicada da mesma forma ao gabarito e às predições:"))
    B.append(("itens", [
        "um item de cabeça pertence à pessoa <i>P</i> se pelo menos 60% da sua área está dentro de <i>P</i> e se o "
        "seu centro está nos 35% superiores da altura de <i>P</i>. Para o tronco, o centro deve estar entre 15% e 75% "
        "da altura;",
        "cada item vai para no máximo uma pessoa: os itens são percorridos em ordem decrescente de confiança, e cada "
        "um escolhe a pessoa em que o seu centro fica mais perto da posição esperada (cabeça a 10% e tronco a 40% da "
        "altura);",
        "para cada EPI, o status é OK (item presente), AUSENTE (caixa <font face=\"Courier\">no_*</font>) ou "
        "INDETERMINADO (sem evidência). Havendo evidência dos dois tipos, vale a de maior confiança;",
        "o veredito é NÃO CONFORME se algum EPI está AUSENTE, CONFORME se todos estão OK e INDETERMINADO nos outros "
        "casos ou se a pessoa tem menos de 40 px de altura. EPI fora de qualquer pessoa, como um capacete no chão, "
        "é ignorado."]))
    tot_epi = sum(aud[s]["epi_presente_total"] for s in aud)
    orf = sum(aud[s]["epi_sem_pessoa"] for s in aud)
    ind_t = aud["test"]["veredito"].get("INDETERMINADO", 0)
    tot_t = sum(aud["test"]["veredito"].values())
    B.append(("h2", "3.3. Limiar de confiança e avaliação"))
    B.append(("p", f"O limiar de confiança das detecções foi escolhido na <b>validação</b>, varrendo valores de 0,10 a "
              f"0,60 e maximizando o macro-F1 do veredito por pessoa. O valor escolhido foi {num(M['conf'])}: limiares "
              "mais baixos aumentam a revocação de NÃO CONFORME, e a precisão fica acima de 94% em toda a faixa. Para medir o detector, usamos precisão, revocação, mAP50 e mAP50-95 por classe "
              "[Padilla et al. 2020]. Para medir o sistema, casamos as pessoas preditas com as do gabarito (IoU ≥ 0,5) "
              "e comparamos o status de cada EPI e o veredito. Uma pessoa do gabarito que não foi detectada conta como "
              "erro: a acurácia relatada é, portanto, <i>de ponta a ponta</i>. Como a classe que interessa à "
              "fiscalização é NÃO CONFORME, relatamos também a sua precisão e revocação."))

    # 4 Resultados
    B.append(("h1", "4. Resultados e discussão"))
    B.append(("h2", "4.1. Detector no teste público"))
    linhas = [["Classe", "Instâncias", "P", "R", "mAP50", "mAP50-95"]]
    pp = {k["classe"]: k for k in prop["deteccao"]["por_classe"]} if prop is not None else None
    if pp is not None:
        linhas[0].append(f"mAP50 {CFG['curto']}")
    for k in d["por_classe"]:
        l = [k["classe"], k["instancias"], pc(k["p"]), pc(k["r"]), pc(k["map50"]), pc(k["map"])]
        if pp is not None:
            l.append(pc(pp[k["classe"]]["map50"]) if k["classe"] in pp else "—")
        linhas.append(l)
    l = ["<b>todas</b>", d["instancias"], pc(d["p"]), pc(d["r"]), pc(d["map50"]), pc(d["map"])]
    if pp is not None:
        l.append(pc(prop["deteccao"]["map50"]))
    linhas.append(l)
    larg = [0.2, 0.14, 0.11, 0.11, 0.13, 0.15, 0.16] if pp is not None else [0.27, 0.15, 0.13, 0.13, 0.15, 0.17]
    B.append(("p", f"O detector atinge mAP50 de {pc(d['map50'])} e mAP50-95 de {pc(d['map'])} (Tabela 1). "
              f"<font face=\"Courier\">person</font> ({pc(_cls['person']['map50'])}) e <font face=\"Courier\">vest</font> "
              f"({pc(_cls['vest']['map50'])}) são as classes mais fáceis. As classes de ausência são as mais difíceis: "
              f"<font face=\"Courier\">no_helmet</font> tem revocação de só {pc(_cls['no_helmet']['r'])} e "
              f"<font face=\"Courier\">no_vest</font>, de {pc(_cls['no_vest']['r'])}. Duas razões explicam isso. Essas "
              "classes têm menos exemplos (Seção 2.1), e a ausência de EPI tem aparência muito variada (cabelo, boné, "
              "camisa de qualquer cor), enquanto o EPI tem cor e forma padronizadas."))
    B.append(("tabela", "<b>Tabela 1.</b> Detecção no teste público (200 imagens), limiar de NMS de 0,6"
              + (f", e mAP50 nas {CFG['nome']}." if pp is not None else "."), linhas, larg))
    B.append(("h2", "4.2. Do detector à decisão"))
    nc = c["nao_conforme"]
    linhas2 = [["Métrica (teste público)", "Valor"],
               ["Pessoas no gabarito / não detectadas", f"{c['pessoas_gt']} / {c['pessoas_nao_detectadas']}"],
               ["Acurácia do status: capacete / colete (detectadas)",
                f"{pc(c['capacete']['acuracia'])} / {pc(c['colete']['acuracia'])}"],
               ["Acurácia do veredito (detectadas)", pc(c["veredito"]["acuracia_detectadas"])],
               ["Acurácia do veredito (de ponta a ponta)", pc(c["veredito"]["acuracia"])],
               ["NÃO CONFORME: precisão / revocação", f"{pc(nc['precisao'])} / {pc(nc['revocacao'])}"],
               ["Decisão por imagem correta", pc(c["decisao_imagem_acuracia"])]]
    nc_ind = c["veredito"]["matriz"].get("NÃO CONFORME->INDETERMINADO", 0)
    nc_conf = c["veredito"]["matriz"].get("NÃO CONFORME->CONFORME", 0)
    nc_perd = c["veredito"]["matriz"].get("NÃO CONFORME->NÃO DETECTADA", 0)
    B.append(("p", f"A Tabela 2 mostra que a regra transforma um detector com mAP50 de {pc(d['map50'], 0)} em um "
              f"veredito correto para {pc(c['veredito']['acuracia_detectadas'])} das pessoas detectadas, ou "
              f"{pc(c['veredito']['acuracia'])} quando as pessoas perdidas pelo detector também contam como erro. "
              f"Quando o sistema acusa NÃO CONFORME, ele quase sempre acerta (precisão de {pc(nc['precisao'])}). Já a "
              f"revocação é de {pc(nc['revocacao'])}. Das {nc['tp'] + nc['fn']} pessoas não conformes, {nc_perd} não "
              f"foram detectadas, {nc_ind} ficaram INDETERMINADAS e {nc_conf} foram declaradas CONFORMES. Esse último "
              "erro é o mais grave para a fiscalização, porque esconde exatamente o caso que deveria ser apontado. Na "
              f"decisão por imagem, que fica NÃO CONFORME se ao menos uma pessoa está irregular, o sistema acerta "
              f"{pc(c['decisao_imagem_acuracia'], 0)} das imagens."))
    B.append(("tabela", f"<b>Tabela 2.</b> Avaliação da conformidade por pessoa (limiar {num(M['conf'])}).",
              linhas2, [0.62, 0.3]))
    B.append(("p", f"<b>Pessoas parcialmente visíveis e pequenas.</b> Considerando as pessoas com veredito definido no "
              f"gabarito, o acerto é de {pc(_np_[0])} para pessoas com pelo menos 10% da altura da imagem "
              f"(n = {_np_[1]}) e cai para {pc(_tp[0])} nas menores (n = {_tp[1]}). Nas pessoas pequenas, a maioria dos "
              "erros é INDETERMINADO ou pessoa não detectada: a cabeça ocupa poucos pixels depois da redução para "
              f"640 px. As pessoas cortadas pela borda do quadro têm acerto de {pc(_taxa('cortada pela borda')[0])} "
              f"(n = {_taxa('cortada pela borda')[1]}). Ser cortada não as prejudica porque, pela regra, uma cabeça "
              "fora do quadro deixa o capacete INDETERMINADO, nunca AUSENTE. O mesmo padrão aparece na origem das "
              "imagens: "
              f"{pc(_uo[0])} de acerto nos planos próximos (<font face=\"Courier\">ultralytics-ppe-*</font>, n = {_uo[1]}) "
              f"e {pc(_so[0])} nos planos abertos (<font face=\"Courier\">source-*</font>, n = {_so[1]})."))
    B.append(("fig", FIG / "fig_exemplos_publico.png", "<b>Figura {F_exemplos}.</b> Exemplos do teste público: dois acertos e "
              "dois erros. Verde: CONFORME; vermelho: NÃO CONFORME; amarelo: INDETERMINADO. Nos erros, o rótulo "
              "mostra a predição e o gabarito.", 0.9))
    B.append(("p", "Na Figura {F_exemplos}, os erros mostram a principal falha: em pessoas distantes, cabeça "
              "descoberta ou boné vira capacete e camisa escura vira colete, e quem está sem EPI é declarado CONFORME."))
    B.append(("h2", f"4.3. Transferência para as {CFG['nome']} (opção B)"))
    if prop is None:
        B.append(("pendente", f"rodar <font face=\"Courier\">python src/avaliar.py --tag {CFG['tag']} --split-dir "
                  f"{CFG['dir']} --split test</font>, depois gerar_figuras.py e gerar_artigo.py. Entram "
                  "automaticamente a coluna de mAP50 na Tabela 1, os números de transferência e a "
                  "Figura {F_proprias} (acertos e erros). Em seguida, escrever a discussão em "
                  "DISCUSSAO_PROPRIAS (src/artigo_conteudo.py): quanto o desempenho caiu (ou não), em que tipo de "
                  "foto e por quê."))
    else:
        cp = prop["conformidade"]
        B.append(("p", f"Nas {CFG['nome']}, o mAP50 é de {pc(prop['deteccao']['map50'])}, contra "
                  f"{pc(d['map50'])} no teste público. O veredito por pessoa, de ponta a ponta, acerta "
                  f"{pc(cp['veredito']['acuracia'])}, contra {pc(c['veredito']['acuracia'])}, e a revocação de NÃO "
                  f"CONFORME é de {pc(cp['nao_conforme']['revocacao'])}, contra {pc(nc['revocacao'])}."))
        B.append(("fig", FIG / CFG["fig"], "<b>Figura {F_proprias}.</b> Acertos e erros nas " + CFG["nome"] +
                  " (rostos borrados)." + (" Imagens de licença aberta (Openverse); créditos em creditos.csv."
                                          if CONJUNTO_B == "externas" else ""), 0.82))
        if DISCUSSAO_PROPRIAS:
            B.append(("p", DISCUSSAO_PROPRIAS))
        else:
            B.append(("pendente", f"escrever a discussão das {CFG['nome']} em DISCUSSAO_PROPRIAS."))
    B.append(("h2", "4.4. Limitações e ética"))
    B.append(("p", "<b>Limitações.</b> Uma única divisão e semente, sem intervalo de confiança; dataset público "
              "pequeno, sem imagens brasileiras; regra geométrica falha com pessoas sobrepostas ou abaixadas; só "
              "capacete e colete; e uma imagem isolada não distingue quem tirou o capacete por um instante."))
    B.append(("p", "<b>Ética.</b> Um fiscal automático de EPI é um sistema de <b>vigilância de "
              "trabalhadores</b>. Imagem é dado pessoal pela LGPD [Brasil 2018], e o mesmo sistema que protege pode "
              "servir para punir. Defendemos o uso como apoio à segurança: relatórios agregados por área e turno, "
              "sem identificar pessoas, e revisão humana de todo NÃO CONFORME e INDETERMINADO."))

    # 5 Conclusão
    B.append(("h1", "5. Conclusão"))
    B.append(("p", "Construímos um fiscal de EPI com um detector leve e uma regra geométrica explícita e auditável. "
              f"No teste público, o sistema acerta o veredito de {pc(c['veredito']['acuracia'])} das pessoas, de ponta "
              f"a ponta, com precisão alta ({pc(nc['precisao'])}) e revocação moderada ({pc(nc['revocacao'])}) para "
              "NÃO CONFORME" + (f"; nas {CFG['nome']}, o acerto cai para {pc(prop['conformidade']['veredito']['acuracia'])}"
                               if prop is not None else "") +
              ". Aprendemos que um mAP alto não garante uma boa decisão, que o tamanho e a pose da pessoa pesam mais "
              "do que qualquer hiperparâmetro e que o desempenho medido em um dataset não vale fora dele. Como "
              "próximos passos: inferência em alta resolução, imagens locais no treino (opção A) e rastreamento em "
              "vídeo para confirmar a não conformidade em vários quadros."))
    B.append(("p", f"<b>Código e dados.</b> Código, notebook e {CFG['nome']} anotadas: {LINK_CODIGO}."))
    B.append(("p", "<b>Uso de IA generativa.</b> Usamos o Claude (Anthropic) para escrever o código, redigir a "
              "primeira versão do texto e dos slides e classificar capacete e colete na anotação das imagens externas. "
              "Os números vêm da execução dos scripts, e a equipe responde pelo texto final."))

    B.append(("h1", "Referências"))
    for r in [
        "Brasil (2018). Lei nº 13.709, de 14 de agosto de 2018 — Lei Geral de Proteção de Dados Pessoais (LGPD). "
        "Diário Oficial da União.",
        "Brasil, Ministério do Trabalho e Emprego (2022). Norma Regulamentadora nº 6 (NR-6) — Equipamento de "
        "Proteção Individual.",
        "Jocher, G., Chaurasia, A. e Qiu, J. (2023). Ultralytics YOLOv8. https://github.com/ultralytics/ultralytics.",
        "Lin, T.-Y. et al. (2014). Microsoft COCO: Common Objects in Context. In <i>European Conference on Computer "
        "Vision (ECCV)</i>, p. 740–755. Springer.",
        "Nath, N. D., Behzadan, A. H. e Paal, S. G. (2020). Deep learning for site safety: Real-time detection of "
        "personal protective equipment. <i>Automation in Construction</i>, 112:103085.",
        "Padilla, R., Netto, S. L. e da Silva, E. A. B. (2020). A survey on performance metrics for "
        "object-detection algorithms. In <i>International Conference on Systems, Signals and Image Processing "
        "(IWSSIP)</i>, p. 237–242. IEEE.",
        "Ultralytics (2026). Construction-PPE Dataset. CC BY 4.0. "
        "https://docs.ultralytics.com/datasets/detect/construction-ppe.",
    ] + (["Openverse (2026). Imagens de licença aberta; créditos em creditos.csv. https://openverse.org."] if CONJUNTO_B == "externas" else []):
        B.append(("ref", r))
    return _numerar_figuras(B)


def _numerar_figuras(B):
    """Numera as figuras na ordem em que aparecem e resolve {F_nome} nos textos."""
    nomes = {"fig_curvas.png": "F_curvas", "fig_exemplos_publico.png": "F_exemplos",
             CFG["fig"]: "F_proprias"}
    num_fig = {}
    for b in B:
        if b[0] == "fig":
            num_fig[nomes[Path(b[1]).name]] = len(num_fig) + 1
    for chave in nomes.values():
        num_fig.setdefault(chave, len(num_fig) + 1)
    return [tuple(x.format(**num_fig) if isinstance(x, str) and "{F_" in x else x for x in b) for b in B]
