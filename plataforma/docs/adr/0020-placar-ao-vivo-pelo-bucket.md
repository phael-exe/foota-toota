# ADR 0020: O placar ao vivo por um arquivo pequeno no mesmo bucket

- **Status:** Proposto
- **Data:** 2026-12-02

## Contexto

A API lê o bucket do time de dados (ADR 0010) e só troca o retrato quando o `_manifest.json` muda
de versão, o que acontece uma vez por dia. Placar e status dos jogos ficam presos à exportação do
dia: o jogo de hoje aparece "agendado" e depois "a confirmar" até a exportação seguinte.

O time de dados passou a acompanhar os jogos em andamento por um stream e publica, a cada cerca de 5
minutos, um JSON pequeno no mesmo bucket público, ao lado do manifesto:
`ao_vivo/partidas.json`, com `Cache-Control: no-cache`. Cada partida traz o `match_id` do
`silver/matches`, o status no vocabulário do silver (`scheduled`, `in_play`, `finished`,
`postponed`, `cancelled`) e o placar (nulo antes do jogo). Só entram os jogos que o stream viu nos
últimos 2 dias. O arquivo é regravado mesmo sem mudança, e pode faltar.

## Decisão

1. **A API lê o arquivo ao vivo do bucket público**, pela mesma `FUTEBOL_FONTE`, a cada
   `FUTEBOL_AO_VIVO_SEGUNDOS` (padrão 60; 0 desliga). Como a recarga do ADR 0010, a conferência é
   disparada pela requisição, em segundo plano. A amostra congelada (local, testes, E2E) e a reserva
   não leem o arquivo.
2. **O arquivo entra por cima da exportação.** O repositório guarda as linhas cruas da versão atual;
   quando a lista de partidas do arquivo muda (o hash do conteúdo, não o `gerado_em`), as linhas do
   `silver/matches` são corrigidas pelo `match_id` (status, placar e `outcome`) e normalizadas de
   novo, sem baixar os parquets. Uma versão nova do bucket aplica o arquivo de novo.
3. **Um status novo no domínio, `ao_vivo`**, com o placar parcial. Só `encerrada` conta como
   resultado: a classificação calculada, a forma, o desempenho e o confronto ignoram o jogo em
   andamento. O `ao_vivo` que passar de 3 horas do início vira "a confirmar", como o agendado.
4. **O arquivo nunca derruba nem troca o retrato por um pior:** o arquivo que falta, o JSON quebrado
   ou a remontagem que falha deixam o repositório como está, com um aviso no log (uma vez por erro).
   A linha com status desconhecido, placar fora do formato ou `match_id` fora do recorte fica de
   fora sozinha.
5. A versão dos dados (`GET /api/futebol/versao`) continua a do manifesto: o arquivo ao vivo não é
   uma versão nova.

## Alternativas consideradas

- **Ler o BigQuery do stream:** daria o dado mais fresco, mas cobra por consulta, pede permissão
  cruzada entre projetos e uma credencial na API. O arquivo no bucket público não pede nada disso.
- **Uma exportação completa a cada poucos minutos:** baixar e normalizar os parquets inteiros a cada
  rodada do stream custa segundos de CPU e centenas de MB por recarga, para mudar algumas linhas.
- **Aplicar o ao vivo na resposta, sem remontar o repositório:** evitaria a normalização de novo,
  mas cada consulta (cartões, detalhe, time) teria de saber do ao vivo, e o `match_id` muda no fim
  do jogo; corrigir a linha crua passa pelo mesmo caminho do resto dos dados.

## Consequências

- O placar de um jogo em andamento aparece no site em até 5 minutos do stream mais
  `FUTEBOL_AO_VIVO_SEGUNDOS`, sem deploy e sem exportação nova.
- O repositório guarda as linhas cruas recortadas da versão atual, além do retrato normalizado: a
  memória da API cresce nessa medida.
- Cada lista nova do arquivo custa uma normalização inteira (alguns segundos de CPU) fora do laço;
  o arquivo igual não custa nada além do download.
- Quem lê `status` no cliente gerado precisa tratar `ao_vivo`; quem conta resultados olha o status,
  não a presença do placar.
