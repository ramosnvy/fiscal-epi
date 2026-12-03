# Roteiro da apresentação (8 min + 2 min de perguntas)

São 13 slides: a capa e mais 2 slides para cada um dos 6 integrantes. O tempo previsto é de 7 min 40 s, o que
deixa uma folga de cerca de 20 s. As mesmas falas estão nas anotações de cada slide do `apresentacao.pptx`.
A coluna "Quem" é provisória: a equipe ainda vai dividir as partes. Os pares de slides foram pensados para
serem trocados inteiros entre as pessoas. Para as perguntas técnicas, estudem o
[ARQUITETURA.md](ARQUITETURA.md), que explica o código, a regra e a avaliação em detalhe.

| # | Slide | Quem | Tempo | Acumulado |
|---|---|---|---|---|
| 1 | Fiscal de EPI no canteiro de obras (capa) | Pedro | 0:15 | 0:15 |
| 2 | Uma foto entra, um veredito por pessoa sai | Pedro | 0:35 | 0:50 |
| 3 | Dataset público: Construction-PPE | Pedro | 0:35 | 1:25 |
| 4 | Opção B: 39 imagens de outras obras | Nicolas | 0:40 | 2:05 |
| 5 | Método: detectar, associar, decidir | Nicolas | 0:35 | 2:40 |
| 6 | A regra que liga o EPI à pessoa | Victor | 0:45 | 3:25 |
| 7 | Detecção: a ausência é o ponto fraco | Victor | 0:35 | 4:00 |
| 8 | Da caixa ao veredito: 77% das pessoas corretas | Julio | 0:45 | 4:45 |
| 9 | Acertos e erros no teste público | Julio | 0:35 | 5:20 |
| 10 | Transferência: o desempenho cai pela metade | Juan | 0:45 | 6:05 |
| 11 | Onde o modelo erra fora do dataset | Juan | 0:35 | 6:40 |
| 12 | Ética e limitações | Luiz Eduardo | 0:35 | 7:15 |
| 13 | O que aprendemos + perguntas | Luiz Eduardo | 0:25 | 7:40 |

## Falas por slide

Cada slide traz a ideia central e os pontos que não podem faltar. Não é para ler: falem com as próprias palavras.

**1. Capa (Pedro).** Apresentar a equipe e o tema 11: um fiscal automático de EPI que trabalha a partir de fotos
do canteiro.

**2. O problema (Pedro).** *Ideia central: o sistema devolve um veredito por pessoa, não por imagem.*
- A NR-6 obriga o uso de EPI, mas a fiscalização é manual e por amostragem.
- São três saídas possíveis. INDETERMINADO existe de propósito: quando a cabeça ou o tronco não aparecem, o
  sistema não chuta.
- A pergunta da Opção B: o modelo treinado no dataset público funciona em fotos de outras obras?
- *Transição:* "Para responder, primeiro os dados."

**3. Dataset público (Pedro).** *Ideia central: escolhemos um dataset que anota a ausência do EPI.*
- Construction-PPE, da Ultralytics: 1.000 imagens com licença CC BY 4.0, recortadas para 5 classes.
- `no_helmet` e `no_vest` são o gabarito de NÃO CONFORME. No gráfico, elas têm bem menos exemplos.
- A divisão usou semente fixa, e o teste de 200 imagens não foi usado para ajustar nada.

**4. Imagens externas (Nicolas).** *Ideia central: imagens diferentes do treino, só para teste.*
- Mostrar as imagens. Não são fotos da equipe: são fotos de terceiros com licença aberta, com os créditos em
  `dados_externos/creditos.csv`.
- Outros países, câmeras e ângulos; gente de costas, em telhados, em grupo. São 39 imagens e 150 pessoas.
- Os rostos foram borrados. A anotação foi assistida por IA com um modelo de pose diferente do nosso, e depois
  revisada.
- *Transição:* "Com os dados prontos, como o sistema decide?"

**5. Método e detector (Nicolas).** *Ideia central: são dois passos, e o primeiro é um detector pequeno e rápido.*
- O fluxo: foto → YOLOv8n acha as caixas → regra liga EPI à pessoa → veredito.
- O detector só devolve caixas soltas, com uma confiança; ele não sabe de quem é cada capacete.
- YOLOv8n partindo dos pesos do COCO (transfer learning): 3,1 milhões de parâmetros, 60 épocas, 640 px, cerca de
  6 min numa RTX 3060.
- No gráfico, a validação sobe rápido e estabiliza antes da época 60.
- *Transição:* "O segundo passo é a parte nossa: a regra."

**6. A regra EPI–pessoa (Victor).** *Ideia central: o detector dá caixas soltas; a regra decide de quem é cada EPI.*
- O capacete precisa ter pelo menos 60% da caixa dentro da pessoa e o centro na faixa da cabeça (até 35% da
  altura). O colete, na faixa do tronco (15% a 75%).
- Cada EPI vai para uma pessoa só: a que deixa o EPI mais perto da posição esperada. Capacete na mão ou no chão
  não deixa ninguém CONFORME.
- Pessoa com menos de 40 px de altura fica INDETERMINADO: não dá para ver nada.
- Caixa `no_*` → AUSENTE; nenhuma caixa → INDETERMINADO.
- O limiar de confiança (0,15) foi escolhido na validação, nunca no teste.

**7. Detecção (Victor).** *Ideia central: o detector vai bem, exceto onde mais importa.*
- O mAP50 geral é 83,3%. Pessoa e colete passam de 94%.
- `no_helmet` fica em 67%: poucos exemplos e aparência muito variada (cabeça descoberta, boné, capuz). E são
  justamente essas classes que geram o NÃO CONFORME.
- *Transição:* "Mas o que interessa ao fiscal é o veredito, não a caixa."

**8. Conformidade (Julio).** *Ideia central: 77% das pessoas recebem o veredito certo, e o tamanho decide.*
- O veredito certo vem da mesma regra aplicada às caixas do gabarito; comparamos com a regra aplicada às caixas
  do modelo.
- "De ponta a ponta" quer dizer que a pessoa que o detector perdeu conta como erro.
- Quando acusa NÃO CONFORME, o sistema acerta 92% das vezes, mas deixa passar cerca de 28% dos casos.
- Pessoa grande: 90% de acerto. Pessoa pequena, ao fundo: 32%.

**9. Acertos e erros (Julio).** *Ideia central: o erro grave é declarar CONFORME quem não está.*
- Legenda: verde é CONFORME, vermelho é NÃO CONFORME e amarelo é INDETERMINADO. Nos erros aparece
  "predição | gabarito".
- Longe da câmera, boné vira capacete e camisa escura vira colete.
- *Transição:* "E fora do dataset público?"

**10. Transferência (Juan).** *Ideia central: este é o resultado principal da Opção B.*
- O mAP50 cai de 83% para 29%, e o veredito correto cai de 77% para 41%.
- 30% das pessoas nem são detectadas (no público, 8%).
- O colete transfere melhor que o capacete (84% contra 58%) porque é grande e de cor forte.

**11. Onde o modelo erra (Juan).** *Ideia central: o modelo aprendeu o dataset, não a obra em geral.*
- Perto da câmera e de frente, ele acerta.
- Gente de costas, curvada ou em grupo some; ângulos e câmeras que o treino não tinha.
- No telhado, trabalhadores sem colete saem como CONFORMES: o mesmo erro grave do teste público, só que mais
  frequente.

**12. Ética e limitações (Luiz Eduardo).** *Ideia central: isso é vigilância, e o desenho precisa assumir isso.*
- O uso proposto é de apoio à segurança, com relatórios agregados por área e turno e sem punição individual.
- Pela LGPD, imagem de trabalhador é dado pessoal: precisa de consentimento, rostos borrados e retenção mínima.
- Limitações: só dois EPIs, regra simples, um dataset e uma semente.

**13. O que aprendemos (Luiz Eduardo).** Retomar as quatro lições do slide em uma frase cada e abrir para
perguntas. Todos ajudam a responder.

## Perguntas prováveis

As perguntas mais técnicas (parâmetros da regra, métricas, treino) estão respondidas no
[ARQUITETURA.md](ARQUITETURA.md), seção 8.

- **Por que esse dataset, e não o SHWD ou o Hard Hat?** Porque ele anota a *ausência* (`no_helmet`,
  `no_vest`). Sem isso, não há gabarito de NÃO CONFORME por pessoa.
- **Por que as imagens não são da equipe?** Escolhemos imagens externas de licença aberta para testar a
  transferência em obras reais, com variedade de câmera e de cenário. O artigo deixa claro que não são imagens
  próprias.
- **A anotação por IA não contamina o resultado?** A anotação usou outro modelo (pose YOLO11x, treinado no COCO)
  e não o detector avaliado. Ela também passou por uma segunda revisão. Mesmo assim, as caixas são aproximadas,
  e isso pesa mais no mAP do que no veredito por pessoa.
- **Por que o limiar é 0,15, tão baixo?** Ele foi escolhido na validação, pelo maior macro-F1 do veredito.
  Limiar baixo aumenta a revocação de NÃO CONFORME, e a precisão ficou acima de 94% em toda a faixa testada.
- **De onde vem o veredito verdadeiro?** Da mesma regra aplicada às caixas anotadas do gabarito. Assim medimos o
  sistema inteiro (detector + regra), e não só as caixas.
- **O que é "de ponta a ponta"?** A pessoa que o detector não encontra conta como erro. Por isso, 77% (ponta a
  ponta) é menor que 84% (só pessoas detectadas).
- **Por que as pessoas pequenas vão tão mal?** A imagem é reduzida para 640 px e a cabeça fica com poucos pixels.
  A solução seria fazer inferência em recortes (SAHI) ou usar uma imagem maior.
- **A regra não poderia ser aprendida?** Poderia, por exemplo com um detector que já saia com "pessoa sem
  capacete". A regra explícita, porém, é auditável e funciona com qualquer detector.
- **Isso não é vigilância?** É. Por isso a proposta é usar relatórios agregados, sem identificar pessoas, e com
  revisão humana.
