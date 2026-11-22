# Roteiro da apresentação: 8 min + 2 min de perguntas

As notas de cada slide (no `.pptx`, em "Anotações") trazem o mesmo roteiro.
Todos os integrantes falam. Ajuste a divisão aos nomes da equipe.

| Slide | Conteúdo | Quem | Tempo |
|---|---|---|---|
| 1 | Título e equipe | Pedro | 0:20 |
| 2 | O problema: NR-6, fiscalização por amostragem, saída CONFORME/NÃO CONFORME/INDETERMINADO | Pedro | 0:50 |
| 3 | Dataset público: Construction-PPE, recorte de 5 classes, divisão treino/validação/teste | Nicolas | 0:50 |
| 4 | **Nossas imagens** (Opção B): mostrar as fotos, consentimento, anonimização, anotação | Nicolas | 0:50 |
| 5 | Método: YOLOv8n com transfer learning + regra EPI–pessoa + limiar escolhido na validação | Victor | 1:00 |
| 6 | Detecção: tabela de mAP por classe, por que as classes de ausência são difíceis | Victor | 0:50 |
| 7 | Conformidade por pessoa: de ponta a ponta, precisão/revocação de NÃO CONFORME, pessoas pequenas | Julio | 1:00 |
| 8 | Acertos e erros: o erro de declarar CONFORME quem está sem EPI | Julio | 0:40 |
| 9 | **Transferência**: público × próprias, e por que a diferença aparece | Juan | 1:00 |
| 10 | Ética e limitações: vigilância de trabalhadores, LGPD | Juan | 0:30 |
| 11 | O que aprendemos e próximos passos | Todos | 0:20 |

## Perguntas prováveis (prepare a resposta)
- **Por que esse dataset e não o SHWD/Hard Hat?** Ele anota a *ausência* (`no_helmet`, `no_vest`). Sem isso, não há
  gabarito de NÃO CONFORME por pessoa.
- **Por que o limiar é 0,15, tão baixo?** Ele foi escolhido na validação. Limiar baixo aumenta a revocação de
  NÃO CONFORME, e a precisão ficou acima de 94% em toda a faixa testada.
- **O que é "de ponta a ponta"?** A pessoa que o detector não encontra conta como erro. Por isso, 77% (ponta a
  ponta) é menor que 84% (só pessoas detectadas).
- **Por que as pessoas pequenas vão tão mal?** A imagem é reduzida para 640 px e a cabeça fica com poucos pixels.
  Solução: inferência em recortes (SAHI) ou imgsz maior.
- **A regra não poderia ser aprendida?** Poderia (por exemplo, um detector que já sai com "pessoa sem capacete").
  A regra explícita é auditável e funciona com qualquer detector.
- **Isso não é vigilância?** É. Por isso a proposta é usar relatórios agregados, sem identificar pessoas, e com
  revisão humana.
