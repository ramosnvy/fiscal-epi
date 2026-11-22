# Fiscal de EPI no canteiro de obras — Tema 11

Trabalho final de Visão Computacional (UTFPR Campus Dois Vizinhos, Engenharia de Software, 2026/2).
Equipe: Pedro Augusto Ramos de Sousa, Nicolas Prado, Victor Henrique, Julio Cesar Sontag, Juan Gabriel Benitez Bogo.
Detecção de pessoas, capacete e colete com **YOLOv8n** (transfer learning a partir do COCO) e uma
**regra geométrica de associação EPI–pessoa**. A regra transforma as detecções em
`CONFORME / NÃO CONFORME / INDETERMINADO` por pessoa e por imagem.

- **Dataset público:** Ultralytics Construction-PPE (CC BY 4.0). Recorte com 5 classes:
  `person, helmet, no_helmet, vest, no_vest`.
- **Imagens próprias:** **Opção B** (teste de transferência). O modelo é treinado só com o público
  e testado em 39 imagens externas de licença aberta.

## Estrutura

```
artigo/            artigo.pdf (formato SBC), artigo.tex (Overleaf), figuras/, tabelas
apresentacao/      apresentacao.pptx (8 min) + roteiro de fala
src/               código (preparar, treinar, limiar, avaliar, inferir, anonimizar, figuras, artigo, slides)
modelo/best.pt     pesos treinados (YOLOv8n, 5 classes)
resultados/        métricas JSON reais, exemplos de acerto/erro
runs/              curvas e matrizes de confusão do treino
dados_proprios/    protocolo de coleta, termo de consentimento, pasta para as imagens anotadas
notebook/          fiscal_epi_colab.ipynb (pipeline completo no Google Colab)
```

## Reproduzir

```bash
python -m venv .venv && .venv/Scripts/activate      # (Linux/Colab: source .venv/bin/activate)
pip install -r requirements.txt
# baixar o dataset (650 MB) em datasets/construction-ppe:
#   https://github.com/ultralytics/assets/releases/download/v0.0.0/construction-ppe.zip
python src/preparar_dataset.py        # recorte 5 classes; treino 680 / validação 120 / teste 200
python src/treinar.py                 # YOLOv8n, 60 épocas, 640 px
python src/escolher_limiar.py         # limiar escolhido NA VALIDAÇÃO + auditoria da regra
python src/avaliar.py --tag publico --split-dir datasets/epi5 --split test
python src/gerar_figuras.py
python src/gerar_artigo.py            # gera artigo/artigo.pdf e artigo/artigo.tex
python src/gerar_slides.py            # gera apresentacao/apresentacao.pptx
```

Demonstração em qualquer foto:
```bash
python src/inferir.py minha_foto.jpg --saida saidas/
```

## Resultados no teste público (200 imagens, nunca usadas no treino nem na escolha do limiar)

| | Valor |
|---|---|
| mAP50 / mAP50-95 (5 classes) | 0,833 / 0,614 |
| Veredito por pessoa correto (de ponta a ponta) | 77,1% |
| NÃO CONFORME: precisão / revocação | 92,4% / 72,3% |
| Pessoas grandes × pequenas (<10% da altura) | 89,8% × 32,5% |

Os detalhes estão em `resultados/publico/metricas.json`.

## Sobre o artigo
- `artigo/artigo.pdf` foi gerado por `src/gerar_artigo.py`, com as medidas do modelo SBC (A4, Times 12,
  margens 3,5/2,5/3/3 cm).
- `artigo/artigo.tex` traz o mesmo conteúdo para compilar no Overleaf com o **template oficial da SBC**:
  crie o projeto a partir do template "SBC Conferences", que já traz o `sbc-template.sty`, e envie o `.tex`
  e a pasta `figuras/`.

## O que falta a equipe fazer (Opção B)

O conjunto escolhido (`src/conjunto_b.py`) é o **externo**: 39 imagens de licença aberta (CC0, PDM,
CC BY e CC BY-SA), obtidas pelo Openverse, a maioria do Flickr. Elas estão em
`dados_externos/images/test/`, já com os rostos borrados, e os créditos de cada uma estão em
`dados_externos/creditos.csv`. O artigo as descreve como imagens externas, **não** como imagens próprias.
Atenção: a especificação pede fotos dos integrantes, então esse conjunto pode não ser aceito nesse critério.

As imagens foram anotadas com **anotação assistida por IA**, independente do modelo avaliado (pose
YOLO11x + classificação visual pelo Claude, em duas passagens: classificação e revisão), conforme declarado no
artigo. Resultado real: mAP50 de 0,29 nas imagens externas (0,83 no público) e veredito por pessoa correto em
41% dos casos (77% no público).

O que ainda cabe à equipe:
1. Ler o artigo inteiro e saber explicar cada frase (a discussão foi redigida com auxílio de IA).
2. Se quiserem, conferir as anotações em `dados_externos/anotacao/conferencia/`; se mudar algo, rodar de
   novo `anotacao_assistida.py --gravar`, `avaliar.py` e os geradores.
3. Enviar `artigo/artigo.pdf` até 26/11, 19h, e ensaiar a apresentação (`apresentacao/ROTEIRO.md`).

Para coletar outras imagens: `python src/coletar_openverse.py --max 200` (a coleta é retomável).

## Uso de IA generativa
O código, o texto-base do artigo e os slides foram produzidos com auxílio do Claude (Anthropic),
conforme declarado no artigo. Os números reportados vêm da execução real dos scripts deste repositório.
