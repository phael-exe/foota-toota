# ADR 0017: Todas as ligas do bucket, sem um dado ruim derrubar a plataforma

- **Status:** Proposto
- **Data:** 2026-11-29
- **Substitui em parte:** ADR 0009 (o `ligas.toml` como lista de ligas) e ADR 0010 (o recorte por
  liga e a memória de 1 GiB)

## Contexto

A plataforma mostrava as 4 ligas do `ligas.toml`, e o bucket já tinha 12. O time de dados vai
acrescentando ligas e modelos, como o da Serie A, e cada liga nova pedia um PR.

Com o triplo de jogos, a chance de um dado ruim cresce, e a carga era tudo ou nada:

- um jogo com um time desconhecido, uma liga sem jogos ou uma tabela sem uma coluna derrubava a
  carga inteira;
- a recarga mantinha a versão anterior, mas a subida não tinha uma: uma instância nova do Cloud Run
  (mínimo 0) não subia se o bucket falhasse.

## Decisão

1. **As ligas vêm do bucket.** Toda liga com jogos no `silver/matches` entra.
   - O `ligas.toml` vira complemento da apresentação (nome em português, país, formato da temporada,
     zonas e apelidos) e dá a ordem das telas.
   - Sem ele, a liga entra com o `competition_name` da classificação (ou o id legível), sem país, sem
     zonas e com o formato da temporada deduzido das datas. O `Liga.pais` passa a ser opcional.
   - `FUTEBOL_LIGAS_OCULTAS` tira uma liga do ar sem mudar o código da API: no ar, ela vem do
     `local.futebol_ligas_ocultas` do `infra/locals.tf`, com um `terraform apply`. A liga oculta sai
     já na leitura, no Arrow.
2. **Dado ruim não derruba a carga.**
   - A linha que não dá para ler sai sozinha.
   - A liga que não fecha sai com os jogos e os times dela.
   - A tabela opcional que falta, ou que vem sem uma coluna, chega vazia.
   - Só o `silver/matches` e o `silver/teams` são obrigatórios.
   - O que ficou de fora vai contado para o log (`dados de futebol descartados`).
3. **A recarga recusa a exportação pela metade:** sem ligas, ou com menos da metade dos jogos da
   versão atual. A versão recusada não é montada de novo.
4. **A subida tem reserva.** Se a `FUTEBOL_FONTE` falhar ou vier sem nenhuma liga, a API sobe com a
   `FUTEBOL_RESERVA` (a amostra da imagem) e diz `amostra: true`. Ela confere o bucket a cada
   minuto, dobrando a espera a cada falha até o intervalo normal. A mesma versão da amostra no bucket
   também tira da reserva, e na saída só o "sem ligas" recusa.
5. **A API sobe para 2 GiB.** Com as 12 ligas e os fatores das 9 com modelo, a carga tem pico de
   cerca de 710 MB. Depois de algumas recargas, o pico se estabiliza em cerca de 930 MB, perto de
   1 GiB.
6. **Os fatores e o id da predição acompanham o bucket.** Todo `gold/match_features_<liga>` que o
   manifesto listar entra nos fatores. O `Predicao.id` é o `prediction_id` do time de dados, o mesmo
   do log da API do modelo, e a página do jogo o mostra com um botão de copiar.
7. **A amostra congelada leva todas as ligas** (3,2 MB, exportação de 30/11/2026).

## Alternativas consideradas

- **Continuar com a lista no `ligas.toml`:** cada liga nova do time de dados esperaria um PR nosso.
- **Validar a exportação inteira e recusar ao primeiro erro:** um jogo ruim na liga belga tiraria a
  atualização do Brasileirão.
- **Recusar a recarga quando uma liga some:** o site ficaria preso na versão antiga se o time de
  dados tirasse uma liga de propósito.
- **Guardar a última versão boa num bucket nosso, como reserva:** é mais atual que a amostra, mas
  pede bucket, permissão e escrita. A amostra já está na imagem, e o site avisa a data dela.

## Consequências

- Liga nova no bucket aparece no site em até 30 minutos, sem PR. Ela chega crua (sem país e sem
  zonas) até entrar no `ligas.toml`.
- A predição de um modelo novo aparece sozinha quando chega ao `gold/predictions`. A Sobre o modelo
  continua escrita à mão.
- **Os ids dos times não mudam com uma liga nova.** No nome repetido, o slug puro fica com o time da
  liga que vem antes na ordem (a do `ligas.toml`, depois as outras), e só o outro ganha o sufixo da
  liga. O time do coração salvo continua valendo.
- O custo da API em memória dobra, nas horas em que ela roda.
