"""Gera apresentacao/apresentacao.pptx (16:9, ~8 min) a partir dos resultados reais."""
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

import artigo_conteudo as C
from conjunto_b import CFG, CONJUNTO_B

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "artigo/figuras"
OUT = ROOT / "apresentacao"
AZUL = RGBColor(0x1E, 0x3A, 0x5F)
LAR = RGBColor(0xDD, 0x6B, 0x20)
CINZA = RGBColor(0x4A, 0x55, 0x68)
AMARELO = RGBColor(0xFF, 0xF3, 0xB0)
BRANCO = RGBColor(0xFF, 0xFF, 0xFF)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
VAZIO = prs.slide_layouts[6]


def caixa_txt(s, x, y, w, h, linhas, tam=20, cor=CINZA, negrito=False, alinh=PP_ALIGN.LEFT):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for k, l in enumerate(linhas if isinstance(linhas, list) else [linhas]):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        bold = negrito
        if isinstance(l, tuple):
            l, bold = l
        p.text = l
        p.alignment = alinh
        p.space_after = Pt(8)
        for r in p.runs:
            r.font.size, r.font.color.rgb, r.font.bold, r.font.name = Pt(tam), cor, bold, "Calibri"
    return tb


def novo(titulo, n, notas=""):
    s = prs.slides.add_slide(VAZIO)
    barra = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1.05))
    barra.fill.solid(); barra.fill.fore_color.rgb = AZUL; barra.line.fill.background()
    caixa_txt(s, 0.5, 0.18, 11.5, 0.8, titulo, 30, BRANCO, True)
    caixa_txt(s, 12.2, 7.0, 1.0, 0.4, str(n), 12, CINZA, alinh=PP_ALIGN.RIGHT)
    caixa_txt(s, 0.5, 7.0, 8, 0.4, "Fiscal de EPI no canteiro de obras · Visão Computacional · UTFPR", 11, CINZA)
    if notas:
        s.notes_slide.notes_text_frame.text = notas
    return s


def img(s, nome, x, y, w=None, h=None):
    p = FIG / nome
    if p.exists():
        return s.shapes.add_picture(str(p), Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)
    pend(s, x, y, w or 5, h or 3, f"Figura {nome} pendente")


def img_abs(s, p, x, y, w=None, h=None):
    p = Path(p)
    if p.exists():
        return s.shapes.add_picture(str(p), Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)
    pend(s, x, y, w or 5, h or 3, f"{p.name} pendente")


def ajustar(s, p, x, y, wmax, hmax):
    """Insere a imagem cabendo na caixa (wmax x hmax), centralizada."""
    from PIL import Image as PI
    p = Path(p)
    if not p.exists():
        return pend(s, x, y, wmax, hmax, f"{p.name} pendente")
    iw, ih = PI.open(p).size
    k = min(wmax / iw, hmax / ih)
    w, h = iw * k, ih * k
    return s.shapes.add_picture(str(p), Inches(x + (wmax - w) / 2), Inches(y + (hmax - h) / 2), Inches(w), Inches(h))


def pend(s, x, y, w, h, txt):
    r = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    r.fill.solid(); r.fill.fore_color.rgb = AMARELO; r.line.color.rgb = LAR
    tf = r.text_frame; tf.word_wrap = True
    tf.text = "PENDENTE — " + txt
    for p in tf.paragraphs:
        p.alignment = PP_ALIGN.CENTER
        for run in p.runs:
            run.font.size, run.font.color.rgb, run.font.bold = Pt(16), CINZA, True


def tabela(s, linhas, x, y, w, tam=14, primeira=None):
    t = s.shapes.add_table(len(linhas), len(linhas[0]), Inches(x), Inches(y), Inches(w), Inches(0.4 * len(linhas))).table
    if primeira:
        resto = (w - primeira) / (len(linhas[0]) - 1)
        t.columns[0].width = Inches(primeira)
        for j in range(1, len(linhas[0])):
            t.columns[j].width = Inches(resto)
    for i, l in enumerate(linhas):
        for j, v in enumerate(l):
            c = t.cell(i, j); c.text = str(v)
            for p in c.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER if j else PP_ALIGN.LEFT
                for r in p.runs:
                    r.font.size, r.font.bold = Pt(tam), i == 0
                    r.font.color.rgb = BRANCO if i == 0 else CINZA
            c.fill.solid(); c.fill.fore_color.rgb = AZUL if i == 0 else (RGBColor(0xED, 0xF2, 0xF7) if i % 2 else BRANCO)


def main():
    M = C.metricas()
    pc = lambda x: f"{100 * x:.1f}%".replace(".", ",")
    pub = M["pub"]
    d, cf = pub["deteccao"], pub["conformidade"]
    tem_prop = M["prop"] is not None

    # 1 título
    s = prs.slides.add_slide(VAZIO)
    fundo = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    fundo.fill.solid(); fundo.fill.fore_color.rgb = AZUL; fundo.line.fill.background()
    caixa_txt(s, 0.8, 1.6, 11.7, 1.2, "Fiscal de EPI no canteiro de obras", 48, BRANCO, True)
    caixa_txt(s, 0.8, 2.9, 11.7, 1.0, "Detecção de capacete e colete com YOLOv8n e associação EPI–pessoa", 26, RGBColor(0xBE, 0xE3, 0xF8))
    caixa_txt(s, 0.8, 4.4, 11.7, 1.5, [C.AUTORES_TXT, "Visão Computacional · Engenharia de Software · UTFPR · 26/11/2026"], 20, BRANCO)
    s.notes_slide.notes_text_frame.text = "(Pedro, ~20 s) Apresentar a equipe e o tema 11."

    # 2 problema
    s = novo("O problema", 2, "(Pedro, ~50 s) Por que importa e o que o sistema entrega.")
    caixa_txt(s, 0.6, 1.4, 7.2, 5.3, [
        "EPI é obrigatório (NR-6), mas o uso é negligenciado: a fiscalização é manual e por amostragem.",
        "Objetivo: a partir de uma foto do canteiro, decidir por pessoa:",
        ("CONFORME · NÃO CONFORME (item ausente) · INDETERMINADO", True),
        "Dois passos: (1) detectar pessoa, capacete, colete e a ausência deles; (2) associar cada EPI à pessoa certa.",
        "Pergunta do trabalho (Opção B): o que o modelo aprendeu no dataset público vale para as nossas imagens?"], 20)
    ajustar(s, ROOT / "resultados/publico/exemplos/acerto_1.jpg", 7.9, 1.4, 5.1, 5.4)

    # 3 dados públicos
    s = novo("Dataset público: Ultralytics Construction-PPE", 3, "(Nicolas, ~50 s) De onde vêm os dados e o recorte.")
    caixa_txt(s, 0.6, 1.4, 6.0, 5.3, [
        "1.000 imagens de obra, 12 classes, CC BY 4.0 (Ultralytics, 2026).",
        "Mistura fotos reais e imagens geradas: atenção ao domain shift.",
        "Recorte: 5 classes (person, helmet, no_helmet, vest, no_vest). Ficamos com os EPIs que conseguimos encenar.",
        "Divisão: treino 680 · validação 120 (do train original) · teste 200 (val original, nunca usado para ajustar nada)."], 19)
    img(s, "fig_distribuicao.png", 6.8, 1.8, w=6.2)

    # 4 imagens próprias
    if CONJUNTO_B == "externas":
        s = novo("Imagens externas (Opção B: teste de transferência)", 4,
                 "(Nicolas, ~50 s) MOSTRAR AS IMAGENS. Deixar claro: não são próprias; licença aberta e "
                 "créditos.")
        caixa_txt(s, 0.6, 1.4, 5.6, 5.3, [
            "No lugar de fotos da equipe: imagens de licença aberta (CC0 / CC BY / CC BY-SA), "
            "buscadas no Openverse (Flickr e outras fontes).",
            "NÃO são imagens próprias: são fotos de terceiros, com autor e licença em creditos.csv.",
            "Escolhidas à mão: obras reais, com e sem EPI, câmeras e lugares diferentes do treino.",
            "Rostos borrados. Anotação assistida por IA (pose YOLO11x + classificação visual pelo Claude), "
            "revisada em segunda passagem.",
            "Não entram no treino: só medem a transferência."], 18)
    else:
      s = novo("Nossas imagens (Opção B: teste de transferência)", 4,
             "(Nicolas, ~50 s) MOSTRAR AS FOTOS. Como foram feitas, consentimento, anonimização, anotação.")
      caixa_txt(s, 0.6, 1.4, 5.6, 5.3, [
        "Cenas encenadas pela equipe: capacete e colete refletivo, com e sem EPI.",
        "Variação: distância, nº de pessoas, oclusão, luz, capacete na mão/chão.",
        "Termo de consentimento + rostos borrados antes de guardar.",
        "Anotação em YOLO (makesense.ai), mesmas 5 classes.",
        "Não entram no treino: só medem a transferência."], 19)
    if tem_prop and (FIG / CFG["fig"]).exists():
        img(s, CFG["fig"], 6.4, 1.8, w=6.6)
    else:
        if (FIG / "fig_amostra_b.png").exists():
            ajustar(s, FIG / "fig_amostra_b.png", 6.4, 1.3, 6.6, 5.5)
        else:
            pend(s, 6.4, 1.6, 6.5, 5.0, f"inserir 4–6 {CFG['nome']} anonimizadas (com e sem EPI)")

    # 5 método
    s = novo("Método", 5, "(Victor, ~60 s) Transfer learning + regra geométrica + limiar escolhido na validação.")
    etapas = ["Foto do canteiro", "YOLOv8n\n(COCO → EPI)", "Caixas:\npessoa, cabeça, tronco", "Regra EPI–pessoa", "Veredito\npor pessoa"]
    for k, e in enumerate(etapas):
        r = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.5 + k * 2.55), Inches(1.5), Inches(2.2), Inches(1.2))
        r.fill.solid(); r.fill.fore_color.rgb = AZUL if k not in (3,) else LAR; r.line.fill.background()
        r.text_frame.text = e
        for p in r.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
            for run in p.runs:
                run.font.size, run.font.color.rgb, run.font.bold = Pt(16), BRANCO, True
    caixa_txt(s, 0.6, 3.1, 6.3, 3.8, [
        f"YOLOv8n pré-treinado no COCO, {M['epocas']} épocas, 640 px, batch 16, RTX 3060 (~{M['tempo_min']} min).",
        f"Limiar de confiança = {M['conf']:.2f}, escolhido na validação (máx. macro-F1 do veredito).",
        "Métricas: mAP50 e mAP50-95 por classe, matriz do status de cada EPI e P/R de NÃO CONFORME."], 18)
    caixa_txt(s, 7.1, 3.1, 5.8, 3.8, [
        ("Regra de associação", True),
        "Cabeça: ≥60% da caixa dentro da pessoa e centro no terço superior.",
        "Tronco: ≥60% dentro e centro entre 15% e 75% da altura.",
        "no_* → AUSENTE; sem evidência → INDETERMINADO.",
        "EPI fora de qualquer pessoa (capacete no chão) é ignorado."], 17)

    # 6 resultados detecção
    s = novo("Resultados: detecção no teste público (200 imagens)", 6,
             "(Victor, ~50 s) Ler a tabela: o que vai bem e o que vai mal, e por quê.")
    linhas = [["Classe", "Inst.", "P", "R", "mAP50", "mAP50-95"]]
    for c in d["por_classe"]:
        linhas.append([c["classe"], c["instancias"], pc(c["p"]), pc(c["r"]), pc(c["map50"]), pc(c["map"])])
    linhas.append(["todas", d["instancias"], pc(d["p"]), pc(d["r"]), pc(d["map50"]), pc(d["map"])])
    tabela(s, linhas, 0.5, 1.5, 6.8, 15, primeira=1.6)
    img(s, "fig_curvas.png", 7.4, 1.6, w=5.6)
    caixa_txt(s, 7.4, 4.0, 5.6, 2.8, C.MENSAGEM_DETECCAO, 16)

    # 7 conformidade
    s = novo("Resultados: conformidade por pessoa", 7, "(Julio, ~60 s) Do detector à decisão.")
    nc = cf["nao_conforme"]
    tabela(s, [["Métrica (teste público)", "Valor"],
               ["Pessoas no gabarito", cf["pessoas_gt"]],
               ["Pessoas não detectadas", cf["pessoas_nao_detectadas"]],
               ["Acurácia do status do capacete", pc(cf["capacete"]["acuracia"])],
               ["Acurácia do status do colete", pc(cf["colete"]["acuracia"])],
               ["Veredito por pessoa (ponta a ponta)", pc(cf["veredito"]["acuracia"])],
               ["NÃO CONFORME: precisão / revocação", f"{pc(nc['precisao'])} / {pc(nc['revocacao'])}"],
               ["Decisão por imagem correta", pc(cf["decisao_imagem_acuracia"])]], 0.6, 1.5, 6.6, 15)
    img(s, "fig_limiar.png", 7.5, 1.5, w=5.3)
    caixa_txt(s, 7.5, 4.7, 5.5, 2.2, C.MENSAGEM_GRUPOS, 16)

    # 8 exemplos
    s = novo("Acertos e erros (teste público)", 8, "(Julio, ~40 s) Comentar cada erro: qual a causa provável.")
    ex = ROOT / "resultados/publico/exemplos"
    for k, (nome, rot, cor) in enumerate([("acerto_0.jpg", "acerto", RGBColor(0x2F, 0x85, 0x5A)),
                                          ("acerto_1.jpg", "acerto", RGBColor(0x2F, 0x85, 0x5A)),
                                          ("erro_0.jpg", "erro", RGBColor(0xC5, 0x30, 0x30)),
                                          ("erro_1.jpg", "erro", RGBColor(0xC5, 0x30, 0x30))]):
        x = 0.35 + k * 3.18
        caixa_txt(s, x, 1.2, 3.0, 0.4, rot, 16, cor, True, PP_ALIGN.CENTER)
        ajustar(s, ex / nome, x, 1.65, 3.05, 3.9)
    caixa_txt(s, 0.6, 5.7, 12.2, 1.2, "Verde = CONFORME · vermelho = NÃO CONFORME · amarelo = INDETERMINADO · "
              "nos erros: predição | gabarito. " + C.MENSAGEM_ERROS, 16)

    # 9 transferência
    s = novo(f"Transferência: dataset público × {CFG['nome']}", 9,
             "(Juan, ~60 s) O resultado principal da Opção B: explicar a diferença.")
    if tem_prop:
        img(s, "fig_comparacao.png", 0.5, 1.5, w=6.8)
        p2 = M["prop"]
        tabela(s, [["", "Público", CFG["curto"].capitalize()],
                   ["mAP50", pc(d["map50"]), pc(p2["deteccao"]["map50"])],
                   ["Veredito por pessoa", pc(cf["veredito"]["acuracia"]), pc(p2["conformidade"]["veredito"]["acuracia"])],
                   ["Revocação NÃO CONF.", pc(nc["revocacao"]), pc(p2["conformidade"]["nao_conforme"]["revocacao"])]],
               7.6, 1.6, 5.3, 15)
        cp2 = p2["conformidade"]
        caixa_txt(s, 7.6, 3.5, 5.3, 3.4, [
            f"Pessoas não detectadas: {pc(cp2['pessoas_nao_detectadas'] / cp2['pessoas_gt'])} "
            f"(público: {pc(cf['pessoas_nao_detectadas'] / cf['pessoas_gt'])}).",
            f"Status do capacete: {pc(cp2['capacete']['acuracia'])} (público: {pc(cf['capacete']['acuracia'])}); "
            f"colete: {pc(cp2['colete']['acuracia'])} (público: {pc(cf['colete']['acuracia'])}).",
            "Pessoas de costas, curvadas, em telhados e em grupos densos são perdidas.",
            "Mesmo erro grave: telhadistas sem colete declarados CONFORMES."], 15)
    else:
        pend(s, 0.6, 1.5, 12.1, 5.2, f"rodar src/avaliar.py --tag {CFG['tag']} e regenerar os slides: "
             f"gráfico mAP50 por classe (público × {CFG['curto']}) e tabela de veredito")

    # 10 ética e limitações
    s = novo("Ética e limitações", 10, "(Juan, ~40 s) Encarar a questão da vigilância.")
    caixa_txt(s, 0.6, 1.5, 12.0, 5.4, C.SLIDE_ETICA, 22)

    # 11 aprendizados
    s = novo("O que aprendemos e próximos passos", 11, "(Todos, ~30 s) Fechamento e perguntas.")
    caixa_txt(s, 0.6, 1.5, 12.0, 5.4, C.SLIDE_APRENDIZADOS, 22)

    OUT.mkdir(exist_ok=True)
    prs.save(OUT / "apresentacao.pptx")
    print("apresentacao.pptx:", len(prs.slides), "slides")


if __name__ == "__main__":
    main()
