# ADR 0010: A API lê o bucket do time de dados direto, com recorte e recarga

- **Status:** Proposto; substituído em parte por 0016 (as predições simuladas) e por 0017 (o recorte por liga e a memória)
- **Data:** 2026-10-25

## Contexto

O ADR 0009 pôs os dados de futebol atrás de uma porta (`RepositorioFutebol`) e começou por uma
amostra congelada, com o mesmo layout do bucket. Ficou em aberto como ler o bucket de verdade.

O bucket `foota-toota-505511` é público e é uma foto: o time de dados exporta à mão, a cada rodada,
e o `_manifest.json` diz a versão. Medido em 25/10/2026, sobre a exportação de 19/10:

- 12 ligas e 29.655 jogos (o Brasileirão desde 2003), e 9.020 notícias com o texto completo (33,6 MB
  de Parquet, o maior arquivo);
- com o código da amostra, carregar tudo passa de 800 MB de memória, porque toda linha vira objeto
  Python antes de a normalização descartar as ligas que a plataforma não mostra;
- a API roda no Cloud Run com instância mínima 0 e CPU só durante a requisição.

## Decisão

1. **A API lê o bucket por HTTPS**, com o mesmo `fonte.py` da amostra: `FUTEBOL_FONTE` é a URL do
   bucket em `qa` e `prod`. A amostra continua no `local`, nos testes e no E2E, que precisam de dados
   fixos e de funcionar sem rede.
2. **O recorte acontece no Arrow, antes de virar objeto Python:**
   - as ligas do `ligas.toml`;
   - as temporadas a partir de `FUTEBOL_TEMPORADA_MINIMA` (2024: o "últimos 5 confrontos" pede três
     temporadas);
   - as `FUTEBOL_NOTICIAS_POR_IDIOMA` notícias mais recentes de cada idioma, sem o texto completo;
   - as tabelas de detalhe, só para os jogos que ficaram.

   Os 12 arquivos são baixados em paralelo. A carga leva cerca de 4,5 s, com pico de cerca de
   350 MB.

3. **A recarga sem redeploy.** Vencidos `FUTEBOL_RECARGA_MINUTOS`, a próxima requisição dispara em
   segundo plano a leitura do manifesto. Se a versão mudou, o repositório novo é montado fora do
   laço e troca o antigo de uma vez. Enquanto isso, as requisições recebem o retrato antigo, e uma
   falha na recarga também o mantém. A amostra não recarrega. Uma instância nova sempre começa da
   versão mais recente.
4. **A API sobe para 1 GiB.** Na recarga, os dois retratos convivem por alguns segundos (cerca de
   460 MB medidos), e 512 MiB não deixa folga.
5. **As predições simuladas são calculadas na API** (`futebol/simulacao.py`), com a fórmula do
   protótipo, sobre os jogos a prever das features do gold. Elas saem marcadas como simuladas, e a
   predição de verdade, quando existir, vence a simulada do mesmo jogo. A amostra deixa de guardar
   uma tabela simulada.

## Alternativas consideradas

- **Importar para o Postgres com um job:** dá consultas indexadas e memória baixa. Mas cria uma cópia
  a sincronizar, um job a agendar e mais carga na VM `e2-micro` do banco, para um volume que cabe na
  memória. Fica como o próximo passo se a memória não bastar ou se o tempo real do Trabalho 2 exigir
  escrita contínua. Ele entra como outra implementação do `RepositorioFutebol` e passa na mesma
  suíte de contrato.
- **Ler pelo cliente GCS do pyarrow, com leitura parcial dos arquivos:** foi mais lento que o HTTPS
  na medição (4,6 s só para os jogos, contra cerca de 4,5 s para tudo em paralelo).
- **Ler o BigQuery do time de dados:** cobra por consulta, pede permissão cruzada entre projetos e
  não traz nada que o bucket não tenha.
- **Uma tarefa de fundo com relógio para a recarga:** com a CPU só durante a requisição, uma tarefa
  parada entre requisições não roda. A conferência disparada pela requisição roda quando há CPU.

## Consequências

- Uma exportação nova aparece no site sem deploy, em até `FUTEBOL_RECARGA_MINUTOS` mais alguns
  segundos, nas instâncias que estiverem de pé.
- O "agora" com o bucket é o relógio. Um jogo marcado depois da exportação, que já deveria ter
  acontecido, aparece como "a confirmar" até a próxima exportação.
- O primeiro acesso depois de a instância desligar espera a carga (alguns segundos a mais no
  _cold start_).
- **Risco:** a carga é de tudo ou nada. Um arquivo que o time de dados renomeie quebra a subida, e
  a instância não fica pronta. A recarga, por outro lado, mantém o retrato antigo. O teste de
  cobertura da amostra e a normalização explícita (com erro claro para liga sem jogos) reduzem a
  surpresa.
