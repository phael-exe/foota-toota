import pandas as pd


# Carrega as partidas do Brasileirão da silver, direto do bucket público (o
# bronze fica no bucket privado):
url = "https://storage.googleapis.com/foota-toota-505511/silver/matches_brasileirao.csv"
df_brasileirao = pd.read_csv(url)
print(df_brasileirao.head())
