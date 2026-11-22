# Conjunto externo (Opção B): imagens de licença aberta

Estas imagens **não são próprias**: são fotos de terceiros, de licença aberta (CC0, domínio público, CC BY e
CC BY-SA), obtidas pelo buscador Openverse. O artigo e os slides as descrevem como "imagens externas", sempre
com créditos. Para voltar às fotos da equipe, troque `CONJUNTO_B = "proprias"` em `src/conjunto_b.py` e siga
`dados_proprios/PROTOCOLO_COLETA.md`.

## Conteúdo
- `images/test/`: 39 imagens (pessoas em obra, com e sem capacete/colete), com rostos borrados.
- `labels/test/`: rótulos YOLO feitos por **anotação assistida por IA**, independente do modelo avaliado
  (`src/anotacao_assistida.py`):
  1. o YOLO11x-pose (COCO) acha as pessoas e os pontos do corpo; deles saem as caixas de cabeça e tronco;
  2. o Claude classificou visualmente capacete e colete de cada pessoa (`anotacao/classificacao.json`:
     `s` = presente, `n` = ausente, `?` = não visível, `x` = não é pessoa).
- `anotacao/conferencia/`: as 39 imagens com as anotações desenhadas.
- `creditos.csv`: autor, licença, link e atribuição de cada imagem.

## Revisão
Uma segunda passagem do Claude revisou as 153 propostas e corrigiu 7: duas não eram pessoas (18 e 57), e
cinco tiveram o status do capacete ajustado (36, 48, 71, 75 e 82). Para corrigir mais algum rótulo, editem
`anotacao/classificacao.json` (o número de cada pessoa aparece em `anotacao/recortes/`) e rodem
`python src/anotacao_assistida.py --gravar`; depois, rodem a avaliação e os geradores de novo.

## Limitações conhecidas da anotação
- Caixas de cabeça e tronco derivadas de pontos do corpo são aproximadas, piores em pessoas curvadas ou de
  perfil. Isso reduz o mAP de `helmet` e `no_helmet` mais do que o veredito por pessoa.
- Pessoas muito pequenas que o modelo de pose não encontrou ficaram fora do gabarito (planos abertos 048 e 184).
- Camisas fluorescentes de alta visibilidade contaram como `vest`.

## Licenças
CC BY e CC BY-SA **exigem atribuição**: o `creditos.csv` deve ir junto com as imagens publicadas. Imagens
CC BY-SA modificadas, como as de rostos borrados, devem ser redistribuídas sob a mesma licença.
