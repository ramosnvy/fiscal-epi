"""Gera artigo/artigo.pdf (layout no padrão do modelo SBC) e artigo/artigo.tex (para o Overleaf,
classe oficial sbc-template) a partir de src/artigo_conteudo.py e dos resultados reais."""
import re
from pathlib import Path

from reportlab.lib.colors import HexColor, black
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

import artigo_conteudo as C

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artigo"
FONTES = Path("C:/Windows/Fonts")


def registrar_fontes():
    try:
        pdfmetrics.registerFont(TTFont("Times", str(FONTES / "times.ttf")))
        pdfmetrics.registerFont(TTFont("Times-B", str(FONTES / "timesbd.ttf")))
        pdfmetrics.registerFont(TTFont("Times-I", str(FONTES / "timesi.ttf")))
        pdfmetrics.registerFont(TTFont("Times-BI", str(FONTES / "timesbi.ttf")))
        from reportlab.pdfbase.pdfmetrics import registerFontFamily
        registerFontFamily("Times", normal="Times", bold="Times-B", italic="Times-I", boldItalic="Times-BI")
        return "Times"
    except Exception:
        return "Times-Roman"  # fonte base do PDF (fora do Windows)


# ---------------------------------------------------------------- PDF (padrão SBC)
def pdf(blocos):
    f = registrar_fontes()
    # modelo SBC: A4, margens sup. 3,5 cm, inf. 2,5 cm, laterais 3 cm, Times 12, recuo 1,27 cm, 6 pt após
    corpo = ParagraphStyle("corpo", fontName=f, fontSize=12, leading=14, alignment=TA_JUSTIFY,
                           firstLineIndent=1.27 * cm, spaceAfter=6)
    st = {
        "titulo": ParagraphStyle("t", fontName=f, fontSize=16, leading=19, alignment=TA_CENTER, spaceAfter=12,
                                 spaceBefore=0),
        "autores": ParagraphStyle("a", fontName=f, fontSize=12, leading=14, alignment=TA_CENTER, spaceAfter=4),
        "afil": ParagraphStyle("af", fontName=f, fontSize=12, leading=14, alignment=TA_CENTER, spaceAfter=2),
        "resumo": ParagraphStyle("r", fontName=f, fontSize=12, leading=14, alignment=TA_JUSTIFY,
                                 leftIndent=0.8 * cm, rightIndent=0.8 * cm, spaceAfter=6),
        "h1": ParagraphStyle("h1", fontName=f, fontSize=13, leading=15, spaceBefore=12, spaceAfter=6),
        "h2": ParagraphStyle("h2", fontName=f, fontSize=12, leading=14, spaceBefore=8, spaceAfter=4),
        "p": corpo,
        "item": ParagraphStyle("item", parent=corpo, firstLineIndent=0, leftIndent=0.9 * cm, bulletIndent=0.4 * cm,
                               spaceAfter=2),
        "legenda": ParagraphStyle("leg", fontName=f, fontSize=10, leading=12, alignment=TA_CENTER, spaceBefore=3,
                                  spaceAfter=8, leftIndent=0.8 * cm, rightIndent=0.8 * cm),
        "ref": ParagraphStyle("ref", fontName=f, fontSize=12, leading=14, alignment=TA_JUSTIFY, leftIndent=0.5 * cm,
                              firstLineIndent=-0.5 * cm, spaceAfter=6),
        "cel": ParagraphStyle("cel", fontName=f, fontSize=10, leading=11.5, alignment=TA_CENTER),
        "celE": ParagraphStyle("celE", fontName=f, fontSize=10, leading=11.5, alignment=TA_LEFT),
        "pend": ParagraphStyle("pend", fontName=f, fontSize=11, leading=13, alignment=TA_JUSTIFY,
                               backColor=HexColor("#fff3b0"), borderColor=HexColor("#d69e2e"), borderWidth=0.8,
                               borderPadding=5, spaceBefore=6, spaceAfter=10),
    }
    larg = A4[0] - 6 * cm
    hist = []
    anterior = None
    for b in blocos:
        t = b[0]
        if t in ("titulo", "autores", "afil", "p", "h1", "h2", "ref"):
            txt = b[1]
            if t in ("titulo", "h1", "h2"):
                txt = f"<b>{txt}</b>"
            # título nunca fica sozinho no fim da página (h1 seguido de h2 conta como um bloco só)
            if t == "h1":
                hist.append(CondPageBreak(3.0 * cm))
            elif t == "h2" and anterior != "h1":
                hist.append(CondPageBreak(2.0 * cm))
            hist.append(Paragraph(txt, st[t]))
        elif t == "resumo":
            hist.append(Paragraph(f"<b>{b[1]}.</b> <i>{b[2]}</i>", st["resumo"]))
        elif t == "itens":
            for it in b[1]:
                hist.append(Paragraph(it, st["item"], bulletText="•"))
        elif t == "espaco":
            hist.append(Spacer(1, b[1]))
        elif t == "pendente":
            hist.append(Paragraph("<b>PENDENTE (opção B):</b> " + b[1], st["pend"]))
        elif t == "fig":
            _, caminho, legenda, frac = b
            p = Path(caminho)
            if not p.exists():
                hist.append(Paragraph(f"<b>PENDENTE:</b> figura {p.name} ainda não gerada.", st["pend"]))
                continue
            from reportlab.lib.utils import ImageReader
            iw, ih = ImageReader(str(p)).getSize()
            w = larg * frac
            hist.append(KeepTogether([Image(str(p), width=w, height=w * ih / iw),
                                      Paragraph(legenda, st["legenda"])]))
        elif t == "tabela":
            _, legenda, linhas, larguras = b
            dados = [[Paragraph(str(c), st["celE"] if j == 0 else st["cel"]) for j, c in enumerate(l)] for l in linhas]
            tab = Table(dados, colWidths=[larg * x for x in larguras], hAlign="CENTER")
            tab.setStyle(TableStyle([
                ("LINEABOVE", (0, 0), (-1, 0), 0.8, black), ("LINEBELOW", (0, 0), (-1, 0), 0.5, black),
                ("LINEBELOW", (0, -1), (-1, -1), 0.8, black), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]))
            hist.append(KeepTogether([Paragraph(legenda, st["legenda"]), tab, Spacer(1, 8)]))
        anterior = t

    def rodape(canv, doc):
        canv.setFont(f, 9)
        canv.setFillColor(HexColor("#555555"))
        canv.drawCentredString(A4[0] / 2, 1.3 * cm, str(doc.page))

    doc = SimpleDocTemplate(str(OUT / "artigo.pdf"), pagesize=A4, leftMargin=3 * cm, rightMargin=3 * cm,
                            topMargin=3.5 * cm, bottomMargin=2.5 * cm, title=C.TITULO, author="Equipe Tema 11",
                            subject="Visão Computacional — UTFPR")
    doc.build(hist, onFirstPage=rodape, onLaterPages=rodape)
    return doc.page


# ---------------------------------------------------------------- LaTeX (classe SBC no Overleaf)
def tex_txt(s):
    s = s.replace("\\", r"\textbackslash{}")
    for a, b in [("&", r"\&"), ("%", r"\%"), ("#", r"\#"), ("_", r"\_"), ("$", r"\$")]:
        s = s.replace(a, b)
    s = re.sub(r"<b>(.*?)</b>", r"\\textbf{\1}", s)
    s = re.sub(r"<i>(.*?)</i>", r"\\textit{\1}", s)
    s = re.sub(r'<font face="Courier">(.*?)</font>', r"\\texttt{\1}", s)
    s = re.sub(r"<super>(.*?)</super>", r"\\textsuperscript{\1}", s)
    s = re.sub(r'<a href="(.*?)">(.*?)</a>', r"\\url{\1}", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("–", "--").replace("—", "---").replace("≥", r"$\geq$").replace("≤", r"$\leq$").replace("×", r"$\times$")
    return s


def tex(blocos):
    L = [r"\documentclass[12pt]{article}", r"\usepackage{sbc-template}", r"\usepackage{graphicx,url}",
         r"\usepackage[brazil]{babel}", r"\usepackage[utf8]{inputenc}", r"\usepackage[T1]{fontenc}",
         r"\usepackage{xcolor}", r"\newcommand{\pendente}[1]{\noindent\colorbox{yellow!40}{\parbox{\linewidth}{\textbf{PENDENTE (opção B):} #1}}\par}",
         "", r"\sloppy", ""]
    corpo, refs = [], []
    autores = afil = ""
    for b in blocos:
        t = b[0]
        if t == "titulo":
            L.append(r"\title{" + tex_txt(b[1]) + "}")
        elif t == "autores":
            autores = tex_txt(b[1]).replace("<super>", "")
        elif t == "afil":
            afil += tex_txt(b[1]) + r"\\" + "\n"
        elif t == "resumo":
            amb = "abstract" if b[1].lower().startswith("abstract") else "resumo"
            corpo.append(r"\begin{" + amb + "}\n" + tex_txt(b[2]) + "\n" + r"\end{" + amb + "}\n")
        elif t == "h1":
            corpo.append(r"\section{" + tex_txt(re.sub(r"^\d+\.\s*", "", b[1])) + "}")
        elif t == "h2":
            corpo.append(r"\subsection{" + tex_txt(re.sub(r"^[\d.]+\s*", "", b[1])) + "}")
        elif t == "p":
            corpo.append(tex_txt(b[1]) + "\n")
        elif t == "itens":
            corpo.append(r"\begin{itemize}" + "".join("\n  \\item " + tex_txt(i) for i in b[1]) + "\n" + r"\end{itemize}")
        elif t == "pendente":
            corpo.append(r"\pendente{" + tex_txt(b[1]) + "}\n")
        elif t == "fig":
            _, caminho, leg, frac = b
            rel = Path(caminho).relative_to(OUT).as_posix() if Path(caminho).is_relative_to(OUT) else caminho
            leg = re.sub(r"^<b>Figura \d+\.</b>\s*", "", leg)
            corpo.append(r"\begin{figure}[ht]\centering" + f"\n\\includegraphics[width={frac:.2f}\\textwidth]{{{rel}}}\n"
                         + r"\caption{" + tex_txt(leg) + "}\n" + r"\end{figure}" + "\n")
        elif t == "tabela":
            _, leg, linhas, larg = b
            leg = re.sub(r"^<b>Tabela \d+\.</b>\s*", "", leg)
            cols = "l" + "c" * (len(linhas[0]) - 1)
            s = [r"\begin{table}[ht]\centering", r"\caption{" + tex_txt(leg) + "}", r"\small",
                 r"\begin{tabular}{" + cols + "}", r"\hline"]
            for k, l in enumerate(linhas):
                s.append(" & ".join(tex_txt(str(c)) for c in l) + r" \\" + (r" \hline" if k == 0 else ""))
            s += [r"\hline", r"\end{tabular}", r"\end{table}", ""]
            corpo.append("\n".join(s))
        elif t == "ref":
            refs.append(tex_txt(b[1]))
    L += [r"\author{" + autores + "}", "", r"\address{" + afil.rstrip("\\\n") + "}", "",
          r"\begin{document}", r"\maketitle", ""] + corpo
    L += [r"\section*{Referências}", r"\begin{itemize}\setlength{\itemsep}{2pt}"] + [r"\item[] " + r for r in refs]
    L += [r"\end{itemize}", "", r"\end{document}"]
    (OUT / "artigo.tex").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    blocos = C.construir()
    paginas = pdf(blocos)
    tex(blocos)
    print(f"artigo.pdf: {paginas} páginas | artigo.tex gerado")
