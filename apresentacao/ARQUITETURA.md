# Arquitetura e implementação: material de apoio

Este texto é para estudar antes da apresentação. Ele explica como o sistema foi montado, o que cada script faz e
por que as decisões foram tomadas. Quem for responder perguntas técnicas deve conhecer principalmente as seções
3 (a regra) e 4 (a avaliação). Todos os números vêm de `resultados/` e `runs/`.

## 1. Visão geral

O sistema recebe uma foto de obra e devolve, **para cada pessoa**, um veredito: `CONFORME`, `NÃO CONFORME` ou
`INDETERMINADO`. Ele tem duas peças, e é importante saber separar as duas:

1. **Detector (aprendido):** um YOLOv8n treinado para achar 5 classes de caixa: `person`, `helmet`,
   `no_helmet`, `vest` e `no_vest`. Ele não sabe de quem é cada capacete; só devolve caixas soltas, cada uma
   com uma confiança.
2. **Regra de associação (escrita à mão):** um código Python curto que decide a qual pessoa pertence cada
   capacete ou colete e, a partir disso, dá o veredito. Ela não tem nada de aprendizado; é geometria.

```mermaid
flowchart LR
    A[Foto do canteiro] --> B[YOLOv8n<br/>5 classes]
    B -->|caixas + confiança ≥ 0,15| C[Regra EPI–pessoa<br/>conformidade.py]
    C --> D[Status por EPI<br/>OK / AUSENTE / INDETERMINADO]
    D --> E[Veredito por pessoa]
    E --> F[Decisão da imagem]
```

Por que separar em duas peças? Porque a regra é **auditável**: dá para explicar exatamente por que uma pessoa foi
marcada como NÃO CONFORME, e a mesma regra funciona com qualquer detector. Um modelo que já saísse com "pessoa
sem capacete" teria de ser retreinado e seria uma caixa-preta.

## 2. Fluxo de trabalho e scripts

Os scripts estão em `src/` e rodam nesta ordem:

| Passo | Script | Entrada | Saída |
|---|---|---|---|
| 1 | `preparar_dataset.py` | `datasets/construction-ppe/` (download) | `datasets/epi5/` com 5 classes e 3 divisões |
| 2 | `treinar.py` | `datasets/epi5/data.yaml` | `runs/yolov8n_epi5/` e `modelo/best.pt` |
| 3 | `escolher_limiar.py` | modelo + validação | `resultados/limiar.json` e `auditoria_regra_gabarito.json` |
| 4 | `avaliar.py` | modelo + um conjunto rotulado | `resultados/<tag>/metricas.json` e exemplos |
| — | `inferir.py` | modelo + qualquer foto | veredito no terminal e imagem anotada |
| — | `conformidade.py` | (módulo) | a regra; usada pelos passos 3, 4 e pela inferência |

### 2.1 `preparar_dataset.py`: recorte do dataset

- O Construction-PPE (Ultralytics, CC BY 4.0) tem 1.000 imagens e 12 classes. Ficamos com 5 e renumeramos os
  ids: `person` (5→0), `helmet` (0→1), `no_helmet` (6→2), `vest` (2→3) e `no_vest` (11→4). As outras classes
  (luvas, botas, óculos etc.) são descartadas das anotações.
- Divisão com semente fixa (42): o `train` original (800 imagens) vira **treino 680 + validação 120**. O `val`
  original (200) vira o **teste**, que não é usado em nenhuma decisão.
- Por que esse dataset? Ele é um dos poucos que anotam a **ausência** do EPI (`no_helmet`, `no_vest`). Sem isso
  não dá para ter gabarito de NÃO CONFORME.

### 2.2 `treinar.py`: o detector

- **Modelo:** YOLOv8n ("nano"), o menor da família, com 3,1 milhões de parâmetros. Começa dos pesos treinados no
  COCO (**transfer learning**): o modelo já sabe achar pessoas e bordas, e só ajustamos para as nossas classes.
- **Hiperparâmetros:** 60 épocas, imagens de 640 px, batch 16, semente 42, `deterministic=True`, paciência de
  20 épocas. O otimizador e a taxa de aprendizado ficaram no automático do Ultralytics (lr0 = 0,01).
- **Aumento de dados** (padrão do Ultralytics): mosaico (desligado nas 10 últimas épocas), espelhamento
  horizontal, translação e escala. Não usamos rotação nem mixup.
- **Tempo:** cerca de 6 min numa RTX 3060 (354 s). Na validação, o mAP50 termina em 82,6%.
- No fim, os melhores pesos são copiados para `modelo/best.pt`, que é o arquivo usado por todos os outros scripts.

Por que o nano? Ele treina em minutos, roda em tempo real até em CPU e basta para comparar o público com as imagens
externas, que é a pergunta do trabalho. Um modelo maior provavelmente ganharia alguns pontos de mAP, mas não
resolveria o problema das pessoas pequenas (ver seção 6).

### 2.3 `escolher_limiar.py`: limiar de confiança

O detector devolve caixas com uma confiança entre 0 e 1, e precisamos de um corte. O script testa 9 valores
(0,10 a 0,60) **na validação** e escolhe o que dá o maior macro-F1 do veredito por pessoa:

| Limiar | Macro-F1 | Precisão NÃO CONF. | Revocação NÃO CONF. | Pessoas perdidas |
|---|---|---|---|---|
| 0,10 | 0,632 | 94,7% | 75,6% | 18 |
| **0,15** | **0,636** | **96,6%** | **72,3%** | **20** |
| 0,25 | 0,607 | 96,5% | 69,7% | 21 |
| 0,40 | 0,624 | 98,8% | 68,1% | 22 |
| 0,60 | 0,585 | 98,6% | 61,3% | 30 |

O limiar baixo (0,15) faz sentido para um fiscal: deixa passar mais caixas, então a revocação de NÃO CONFORME
sobe, e a precisão continua acima de 94% em toda a faixa. Escolher no teste seria trapaça, porque o número
reportado ficaria otimista.

O mesmo script também faz uma **auditoria da regra**: aplica a regra às caixas do gabarito e conta quantos EPIs
ficam sem dono. No teste, 17 de 634 EPIs presentes (2,7%) não são atribuídos a ninguém, o que mostra que a regra
cobre quase todos os casos anotados.

### 2.4 `inferir.py`: demonstração

```powershell
python src/inferir.py minha_foto.jpg --saida saidas/
```

Para cada foto, o script imprime a decisão e a contagem de pessoas e grava a imagem com as caixas coloridas
(verde CONFORME, vermelho NÃO CONFORME, amarelo INDETERMINADO). Se perguntarem "funciona de verdade?", essa é a
forma de mostrar.

## 3. A regra de associação (`conformidade.py`)

### 3.1 Parâmetros

| Parâmetro | Valor | Significado |
|---|---|---|
| `MIN_CONTIDO` | 0,60 | fração mínima da caixa do EPI que precisa estar dentro da caixa da pessoa |
| Faixa do capacete | 0% a 35% da altura | onde o **centro** da caixa de capacete pode estar, medindo de cima |
| Faixa do colete | 15% a 75% da altura | onde o centro da caixa de colete pode estar |
| Posição esperada | 10% (capacete), 40% (colete) | usada para desempatar entre pessoas |
| `MIN_ALTURA_PX` | 40 px | pessoa menor que isso fica INDETERMINADO, porque não dá para ver nada |

### 3.2 Algoritmo

Para cada tipo de EPI (capacete, depois colete):

1. Pega todas as caixas desse EPI, presentes e ausentes (`helmet` e `no_helmet`, por exemplo), e ordena pela
   confiança, da maior para a menor.
2. Para cada caixa, testa cada pessoa. A pessoa só é candidata se pelo menos 60% da caixa do EPI está dentro
   dela **e** o centro do EPI cai na faixa de altura certa.
3. Entre as candidatas, escolhe a de menor **custo**: a distância vertical do centro do EPI até a posição
   esperada, mais o deslocamento horizontal em relação ao meio da pessoa (os dois relativos ao tamanho da pessoa).
4. Uma caixa sem nenhuma candidata é ignorada (capacete no chão ou na mão) e contada como "EPI sem pessoa".

Depois, para cada pessoa e cada EPI:

- **nenhuma caixa atribuída** → `INDETERMINADO` (cabeça ou tronco tampados, cortados ou pequenos demais);
- **caixas atribuídas** → vale a de maior confiança: `helmet`/`vest` dá `OK`, e `no_helmet`/`no_vest` dá
  `AUSENTE`.

E o veredito da pessoa:

- algum EPI `AUSENTE` → **NÃO CONFORME** (basta uma evidência de falta);
- todos os EPIs `OK` → **CONFORME**;
- qualquer outro caso, ou pessoa com menos de 40 px de altura → **INDETERMINADO**.

A **decisão da imagem** é NÃO CONFORME se houver pelo menos uma pessoa não conforme. Se não houver, e houver
pessoas não verificadas, a imagem sai como "CONFORME (com pessoas não verificadas)" ou como INDETERMINADO.

### 3.3 Exemplo com números

Pessoa com caixa de (100, 50) a (200, 450), em pixels: tem 400 px de altura. Capacete de (130, 60) a (170, 100):

- A caixa do capacete está inteira dentro da pessoa: 100% ≥ 60%. ✔
- Centro do capacete em y = 80, ou seja, (80 − 50) / 400 = **7,5% da altura**, dentro da faixa de 0% a 35%. ✔
- Custo = |7,5% − 10%| + 0 (centralizado na horizontal) = 0,025. Se outra pessoa também fosse candidata, ganharia
  a de menor custo.

Se esse capacete estivesse na mão, com o centro a 50% da altura, ele cairia fora da faixa e não seria de ninguém.

### 3.4 Limitações conhecidas da regra

- **Pessoas sobrepostas:** o capacete de quem está atrás pode cair dentro da caixa de quem está na frente.
- A regra supõe que a pessoa está **em pé**. Gente curvada ou deitada tem a cabeça fora da faixa esperada.
- Ela depende do detector: se o `no_helmet` não for detectado, a pessoa vira INDETERMINADO em vez de NÃO
  CONFORME.

## 4. Como avaliamos (`avaliar.py`)

Esta é a parte que mais gera perguntas.

### 4.1 Dois níveis de avaliação

1. **Detecção (mAP):** usa o validador do próprio Ultralytics, comparando as caixas preditas com as do gabarito,
   classe por classe.
2. **Conformidade (veredito por pessoa):** é o que importa para o fiscal, e funciona assim:
   - aplicamos **a mesma regra** às caixas do gabarito, e isso dá o **veredito verdadeiro** de cada pessoa;
   - aplicamos a regra às caixas preditas pelo modelo, e isso dá o **veredito predito**;
   - casamos as pessoas do gabarito com as preditas pela maior sobreposição (IoU ≥ 0,5, guloso);
   - pessoa do gabarito sem par conta como **NÃO DETECTADA**, ou seja, erro. É isso que significa "de ponta a
     ponta".

Assim, a avaliação mede o **sistema inteiro** (detector + regra), e não só as caixas. A desvantagem é que, se a
regra errar no gabarito, o erro aparece dos dois lados. A auditoria da seção 2.3 mostra que isso é raro.

### 4.2 Métricas e como ler cada uma

| Métrica | O que mede | Público | Externas |
|---|---|---|---|
| mAP50 | qualidade das caixas, contando acerto com IoU ≥ 0,5 | 83,3% | 28,8% |
| mAP50-95 | o mesmo, mas exigindo caixas mais justas (IoU de 0,5 a 0,95) | 61,4% | 12,0% |
| Veredito por pessoa | fração de pessoas com o veredito certo, contando as perdidas | 77,1% | 41,3% |
| Veredito (só detectadas) | o mesmo, sem contar quem o detector perdeu | 83,7% | 59,0% |
| Precisão NÃO CONF. | quando acusa, quantas vezes acerta | 92,4% | 48,3% |
| Revocação NÃO CONF. | dos não conformes de verdade, quantos ele pega | 72,3% | 31,1% |
| Pessoas não detectadas | quem o detector nem achou | 7,9% (38/481) | 30,0% (45/150) |
| Decisão por imagem | a imagem inteira classificada certo | 93,0% | 64,1% |

No teste público, o gabarito tem 481 pessoas: 228 CONFORME, 220 NÃO CONFORME e 33 INDETERMINADO.

### 4.3 Análise por grupo

O `avaliar.py` também separa o acerto por tamanho da pessoa. Pessoa **grande** (≥ 10% da altura da imagem):
89,8% de acerto. Pessoa **pequena**: 32,5%. A explicação é que a imagem é reduzida para 640 px, e uma cabeça
pequena vira poucos pixels, então o detector não distingue capacete de boné.

## 5. Conjunto externo (Opção B)

- 39 imagens de licença aberta (CC0, domínio público, CC BY, CC BY-SA), buscadas no Openverse, com 150 pessoas
  anotadas. **Não são fotos da equipe.** Os créditos estão em `dados_externos/creditos.csv`.
- Rostos borrados antes de publicar.
- **Anotação assistida por IA, independente do modelo avaliado:** um modelo de pose (YOLO11x-pose, treinado no
  COCO) achou as pessoas e os pontos do corpo. Deles saíram as caixas de cabeça e tronco, e cada pessoa foi
  classificada visualmente (com capacete, sem ou não visível) numa primeira passagem e revisada numa segunda
  (7 correções em 153 propostas).
- Essas imagens **não entram no treino**: servem só para medir a transferência.
- Limitação: as caixas derivadas da pose são aproximadas, o que derruba o mAP de capacete mais do que o veredito
  por pessoa. Por isso o veredito é a métrica mais confiável para comparar os dois conjuntos.

## 6. Por que a transferência é ruim

- **Mudança de domínio (domain shift):** o dataset público tem muitas imagens parecidas entre si, algumas geradas
  por computador, com gente de frente e perto da câmera. As externas têm gente de costas, curvada, em telhado,
  em grupo, fotos antigas e câmeras diferentes.
- **30% das pessoas nem são detectadas** (no público, 8%). Sem detectar a pessoa, a regra não tem o que fazer.
- **O capacete sofre mais que o colete** (58% contra 84% de acerto no status), porque é pequeno e parecido com
  boné, enquanto o colete é grande e de cor forte.
- **O que ajudaria:** inferência em recortes da imagem (SAHI) ou imagens maiores para pessoas pequenas, mais
  planos abertos e mais variedade no treino e, em vídeo, confirmar a não conformidade em vários quadros antes de
  acusar.

## 7. Glossário rápido

- **Transfer learning:** começar de um modelo já treinado em outra tarefa (aqui, o COCO, com 80 classes de objetos
  do dia a dia) e ajustar para a nossa.
- **IoU (interseção sobre união):** quanto duas caixas se sobrepõem, de 0 (nada) a 1 (idênticas).
- **mAP50:** média, entre as classes, da área sob a curva precisão × revocação, contando acerto quando IoU ≥ 0,5.
- **mAP50-95:** a média do mAP com o corte de IoU indo de 0,5 a 0,95; é mais exigente.
- **Precisão:** dos que o sistema marcou como X, quantos eram X.
- **Revocação:** dos que eram X, quantos o sistema marcou como X.
- **Macro-F1:** média simples do F1 de cada classe; dá o mesmo peso a CONFORME, NÃO CONFORME e INDETERMINADO.
- **Limiar de confiança:** abaixo dele, a caixa é descartada.
- **Domain shift:** a diferença entre os dados de treino e os de uso real.

## 8. Perguntas técnicas prováveis

- **"De onde vem o veredito verdadeiro?"** Da mesma regra aplicada às caixas anotadas à mão (ou, nas externas,
  assistidas por IA e revisadas). Assim, medimos o sistema inteiro.
- **"Por que 60% e 35%?"** São valores escolhidos para uma pessoa em pé: o capacete fica no topo e o colete no
  meio. As faixas se sobrepõem (15% a 35%) para tolerar caixas de pessoa imprecisas. A auditoria no gabarito mostra
  que só 2,7% dos EPIs ficam sem dono.
- **"O que acontece com duas pessoas e um capacete no meio?"** O capacete vai para a pessoa em que ele fica mais
  perto da posição esperada (centro da cabeça). Cada EPI vai para uma pessoa só.
- **"E se o modelo detectar `helmet` e `no_helmet` na mesma cabeça?"** Vale a caixa de maior confiança.
- **"Por que não usar um modelo maior?"** O objetivo era a comparação público × externas, e o problema principal
  (pessoas pequenas e poses raras) não se resolve só com um modelo maior. O nano treina em 6 minutos.
- **"O resultado é estável?"** Usamos uma única semente; não medimos a variância entre treinos. Isso está nas
  limitações.
- **"Funciona em vídeo?"** Funciona quadro a quadro. Rastrear a pessoa entre quadros é um próximo passo, e
  ajudaria a evitar falsos alarmes.
