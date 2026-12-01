-- Início dos jogos ainda não encerrados das ligas com modelo, perto de agora: a janela do
-- streaming (foota/janela.py) decide a partir daqui. gold.partidas_atual junta a agenda do batch
-- com o estado ao vivo do stream, então um jogo que o stream já viu terminar sai da conta.
SELECT kickoff_utc
FROM `PROJECT.gold.partidas_atual`
WHERE league_id IN UNNEST(@ligas)
    AND status IN ('scheduled', 'in_play')
    AND kickoff_utc BETWEEN TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 6 HOUR)
        AND TIMESTAMP_ADD(CURRENT_TIMESTAMP(), INTERVAL 6 HOUR)
