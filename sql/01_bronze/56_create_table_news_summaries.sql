-- Os resumos de uma linha das notícias para o letreiro da plataforma, que o Job foota-toota-resumos
-- (scripts/resumir_noticias.py) grava depois de cada coleta. IF NOT EXISTS: a tabela só cresce, e
-- recriá-la apagaria resumos já pagos. Existir mesmo antes da primeira execução do job deixa o
-- silver.news_articles montar a coluna ticker_summary, vazia.
CREATE TABLE IF NOT EXISTS `PROJECT.bronze.news_summaries` (
    article_id INT64 NOT NULL,
    ticker_summary STRING NOT NULL,
    origem STRING NOT NULL,
    modelo STRING NOT NULL,
    criado_em TIMESTAMP NOT NULL
);
