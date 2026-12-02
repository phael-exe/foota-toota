# ADR 0016: Só as predições do modelo, com a prova de que vieram antes do jogo

- **Status:** Aceito
- **Data:** 2026-11-29
- **Substitui em parte:** ADR 0009 e ADR 0010 (as predições simuladas)

## Contexto

Os ADRs 0009 e 0010 previam predições simuladas. A API as calculava com uma fórmula sobre os
atributos do gold, porque a tabela de predições do bucket estava vazia, e a predição do modelo
venceria a simulada quando existisse.

A tabela agora chega cheia. O `gold/predictions.parquet` é a view `gold.predicoes_publicas` do time
de dados: um modelo por liga (Brasileirão e Premier League quando este ADR foi escrito; 9 ligas na
exportação de 30/11/2026, ver o ADR 0017), com uma predição por jogo, renovada todo dia pela
exportação das 09:00 UTC. Duas colunas novas dizem se a predição é anterior ao jogo:

- `prevista_antes_do_jogo`: a predição foi feita antes do início;
- `features_antes_do_jogo`: os atributos param antes do início.

O replay da demonstração do time de dados prevê jogos que já aconteceram. Essas predições vêm com as
duas colunas falsas ou vazias.

## Decisão

1. **Nada de simulação.** O `simulacao.py`, a variável `FUTEBOL_PREDICOES_SIMULADAS` e o campo
   `simulada` do domínio saem. Jogo sem predição do modelo fica sem o bloco de predição, e a tela
   Predições só lista as ligas que têm modelo.
2. **Só entra a predição com a prova:** `prevista_antes_do_jogo` ou `features_antes_do_jogo`
   verdadeiro. A regra fica no `normalizar.py`. Sem a prova, a predição pode ter visto o resultado.
3. **A amostra congelada passa a ter as predições reais.** Ela vem da exportação de 28/11/2026, para
   o local, os testes e o E2E mostrarem o mesmo que a produção.
4. **A plataforma acompanha só o bucket.** A recarga de 30 minutos continua, e o `batch_diario` do
   time de dados confere a versão nova em `GET /api/futebol/versao`. O BigQuery deles não entra.

## Alternativas consideradas

- **Manter a simulada onde não há modelo** (La Liga, Escócia): é um número que parece do modelo sem
  ser. Fica de fora.
- **Mostrar toda predição que o bucket traz:** inclui a do replay, feita depois do resultado. Isso
  infla o acerto aparente.
- **Ler o BigQuery do time de dados a cada minuto:** dá o estado ao vivo, mas pede acesso ao projeto
  deles, uma dependência nova e custo por consulta. O bucket diário basta para o que a plataforma
  mostra.

## Consequências

- As predições mudam uma vez por dia, com a exportação.
- **Os jogos encerrados da Premier League ficam sem predição.** A silver troca o id do jogo depois do
  resultado, e a predição feita com o id antigo não acha mais o jogo. A correção é do lado do time de
  dados (a chave estável na view).
- A amostra nova não tem mais jogo adiado nem cancelado, porque o bucket não tem nenhum. A tradução
  desses status continua testada no `normalizar`.
