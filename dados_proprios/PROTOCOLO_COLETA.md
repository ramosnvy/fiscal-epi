# Protocolo de coleta e anotação das imagens próprias (Opção B)

O modelo é treinado **só com o dataset público**. As imagens próprias servem
**apenas como teste de transferência**: nunca entram no treino nem na escolha do limiar.

## 1. Antes de fotografar
- Cada pessoa que aparecer assina o `TERMO_CONSENTIMENTO.md` (guardar a via assinada fora do repositório).
- **Não fotografar trabalhadores reais** sem autorização formal. Usar só integrantes da equipe/voluntários.
- EPI encenado: capacete (de obra, de bicicleta ou de skate) e colete refletivo.

## 2. O que fotografar (meta: 40 a 60 imagens, ver especificação: 30–50 bastam)
Variar de propósito — poucas imagens variadas valem mais que muitas iguais:

| Fator | Variações |
|---|---|
| Conformidade | com capacete+colete; sem capacete; sem colete; sem nenhum |
| Pessoas por foto | 1, 2 e 3 ou mais |
| Distância | perto (pessoa ocupa >50 % da altura), média, longe (pessoa pequena) |
| Visibilidade | corpo inteiro; cortado pela borda; parcialmente oculto atrás de objeto |
| Ambiente | campus, estacionamento, obra/reforma vista de fora (sem trabalhadores), interior |
| Iluminação | sol, sombra, contraluz, fim de tarde |
| Armadilha | capacete na mão ou no chão (não deve contar como "usado") |

Registrar em `metadados.csv` (nome do arquivo, cenário, n.º de pessoas, condição de luz, observações).

## 3. Anonimização (obrigatória, antes de guardar ou publicar)
Borrar os rostos de todas as pessoas antes de salvar as imagens em `dados_proprios/images/test/`.
Conferir **todas** as imagens. Apagar as originais não borradas depois da anotação.

## 4. Anotação (makesense.ai ou Roboflow, exportar em YOLO)
Usar exatamente estas classes, nesta ordem (`classes.txt`):
```
0 person      caixa do corpo inteiro visível
1 helmet      caixa da cabeça COM capacete
2 no_helmet   caixa da cabeça SEM capacete (só se a cabeça estiver visível)
3 vest        caixa do tronco COM colete
4 no_vest     caixa do tronco SEM colete (só se o tronco estiver visível)
```
Regras:
- Cabeça ou tronco ocluídos: **não** marcar `no_*` (oclusão não é ausência).
- Capacete no chão/na mão: marcar `helmet`, mas ele não fica dentro do terço superior de nenhuma pessoa.
- Duas pessoas da equipe revisam a anotação uma da outra.

Estrutura final:
```
dados_proprios/
  images/test/*.jpg
  labels/test/*.txt
  metadados.csv
```

## 5. Avaliação
```
python src/avaliar.py --tag proprias --split-dir dados_proprios --split test
python src/gerar_figuras.py
```
Depois recompilar o artigo (`artigo/`) e regenerar os slides (`python src/gerar_slides.py`).
