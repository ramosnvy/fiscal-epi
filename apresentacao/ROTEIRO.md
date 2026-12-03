# Roteiro da apresentação (8 min + 2 min de perguntas)

O tempo total previsto é de 7 min 35 s, o que deixa uma folga de cerca de 25 s. As mesmas falas estão nas
anotações de cada slide do `apresentacao.pptx`. Todos os integrantes falam. A coluna "Quem" é
provisória: a equipe ainda vai dividir as partes (incluindo o Luiz Eduardo).

| # | Slide | Quem | Tempo | Acumulado |
|---|---|---|---|---|
| 1 | Fiscal de EPI no canteiro de obras | Pedro | 0:20 | 0:20 |
| 2 | Uma foto entra, um veredito por pessoa sai | Pedro | 0:40 | 1:00 |
| 3 | Dataset público: Construction-PPE | Nicolas | 0:45 | 1:45 |
| 4 | Opção B: 39 imagens de outras obras | Nicolas | 0:45 | 2:30 |
| 5 | Método: detectar, associar, decidir | Victor | 1:00 | 3:30 |
| 6 | Detecção: a ausência é o ponto fraco | Victor | 0:45 | 4:15 |
| 7 | Da caixa ao veredito: 77% das pessoas corretas | Julio | 0:50 | 5:05 |
| 8 | Acertos e erros no teste público | Julio | 0:40 | 5:45 |
| 9 | Transferência: o desempenho cai pela metade | Juan | 1:00 | 6:45 |
| 10 | Ética e limitações | Juan | 0:30 | 7:15 |
| 11 | O que aprendemos + perguntas | Todos | 0:20 | 7:35 |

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

**3. Dataset público (Nicolas).** *Ideia central: escolhemos um dataset que anota a ausência do EPI.*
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

**5. Método (Victor).** *Ideia central: o detector acha as caixas e a regra decide de quem é cada EPI.*
- YOLOv8n partindo dos pesos do COCO: 60 épocas, 640 px, cerca de 6 min numa RTX 3060.
- A regra é a parte nossa. O capacete só conta se estiver dentro da caixa da pessoa e na altura da cabeça; o
  colete, na altura do tronco. Capacete na mão ou no chão não vira CONFORME.
- O limiar de 0,15 foi escolhido na validação, nunca no teste.

**6. Detecção (Victor).** *Ideia central: o detector vai bem, exceto onde mais importa.*
- O mAP50 geral é 83,3%. Pessoa e colete passam de 94%.
- `no_helmet` fica em 67%: poucos exemplos e aparência muito variada (cabeça descoberta, boné, capuz). E são
  justamente essas classes que geram o NÃO CONFORME.
- *Transição:* "Mas o que interessa ao fiscal é o veredito, não a caixa."

**7. Conformidade (Julio).** *Ideia central: 77% das pessoas recebem o veredito certo, e o tamanho decide.*
- "De ponta a ponta" quer dizer que a pessoa que o detector perdeu conta como erro.
- Quando acusa NÃO CONFORME, o sistema acerta 92% das vezes, mas deixa passar cerca de 28% dos casos.
- Pessoa grande: 90% de acerto. Pessoa pequena, ao fundo: 32%.

**8. Acertos e erros (Julio).** *Ideia central: o erro grave é declarar CONFORME quem não está.*
- Legenda: verde é CONFORME, vermelho é NÃO CONFORME e amarelo é INDETERMINADO. Nos erros aparece
  "predição | gabarito".
- Longe da câmera, boné vira capacete e camisa escura vira colete.
- *Transição:* "E fora do dataset público?"

**9. Transferência (Juan).** *Ideia central: este é o resultado principal da Opção B.*
- O mAP50 cai de 83% para 29%, e o veredito correto cai de 77% para 41%.
- 30% das pessoas nem são detectadas (no público, 8%): são ângulos e poses raros no treino.
- O colete transfere melhor que o capacete (84% contra 58%) porque é grande e de cor forte.
- Na foto, telhadistas sem colete aparecem como CONFORMES: o mesmo erro grave do teste público, só que mais
  frequente.

**10. Ética e limitações (Juan).** *Ideia central: isso é vigilância, e o desenho precisa assumir isso.*
- O uso proposto é de apoio à segurança, com relatórios agregados por área e turno e sem punição individual.
- Pela LGPD, imagem de trabalhador é dado pessoal: precisa de consentimento, rostos borrados e retenção mínima.
- Limitações: só dois EPIs, regra simples, um dataset e uma semente.

**11. O que aprendemos (todos).** Retomar as quatro lições do slide em uma frase cada e abrir para perguntas.

## Perguntas prováveis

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
- **O que é "de ponta a ponta"?** A pessoa que o detector não encontra conta como erro. Por isso, 77% (ponta a
  ponta) é menor que 84% (só pessoas detectadas).
- **Por que as pessoas pequenas vão tão mal?** A imagem é reduzida para 640 px e a cabeça fica com poucos pixels.
  A solução seria fazer inferência em recortes (SAHI) ou usar uma imagem maior.
- **A regra não poderia ser aprendida?** Poderia, por exemplo com um detector que já saia com "pessoa sem
  capacete". A regra explícita, porém, é auditável e funciona com qualquer detector.
- **Isso não é vigilância?** É. Por isso a proposta é usar relatórios agregados, sem identificar pessoas, e com
  revisão humana.
