# Retreino dos modelos (modelo/treinar.py) como Cloud Run Job: treina as ligas de
# modelo/api/config.py sobre a gold pública, promove só quem bate o campeão no
# Vertex AI Model Registry e grava cada execução no Vertex AI Experiments.
FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1

COPY requirements.txt requirements-treino.txt ./
RUN pip install --no-cache-dir -r requirements-treino.txt

COPY api/ ./api/
COPY treinar.py .

# Liga reprovada é um resultado esperado (fica no Experiments), não falha do Job
ENTRYPOINT ["python", "treinar.py", "--reprovacao-nao-falha"]
