#!/usr/bin/env bash
# A VM do Airflow (foota-toota-airflow). Rode orquestracao/infra.sh antes do primeiro `criar`.
#
#   orquestracao/vm.sh criar     # uma vez: VM com a service account airflow-orquestrador
#   orquestracao/vm.sh enviar    # copia os DAGs e o compose, sobe o Airflow e despausa os DAGs
#   orquestracao/vm.sh tunel     # interface em http://localhost:8080 (Ctrl+C fecha)
#   orquestracao/vm.sh senha     # senha do usuário admin
#   orquestracao/vm.sh ligar | parar | status
#
# A VM e2-standard-2 custa ~US$ 1,6 por dia ligada. Parada, o coletor ao vivo não roda: o plano
# B é retomar o Cloud Scheduler (streaming/deploy_coletor.sh retomar).
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
# shellcheck source=scripts/ambiente.sh
. "$root/scripts/ambiente.sh"

: "${GCP_PROJECT_ID:?defina GCP_PROJECT_ID em config/gcp.env}"
GCLOUD="${GCLOUD_BIN:-gcloud}"
VM=foota-toota-airflow
ZONA=us-central1-a
SA="airflow-orquestrador@$GCP_PROJECT_ID.iam.gserviceaccount.com"
DAGS=(coleta_ao_vivo coleta_noticias stats_diario disparar_eventos saude dataflow_liga_desliga
      streaming_janela batch_diario treino_semanal monitoramento_modelo)
project="--project=$GCP_PROJECT_ID"

na_vm() {
    "$GCLOUD" compute ssh "$VM" --zone="$ZONA" "$project" --tunnel-through-iap --quiet --command="$1"
}

# A pasta do compose na VM, em $d: a do Airflow que já roda, que pode estar na home de outro
# usuário (o ssh entra com o usuário de quem roda o script); numa VM nova, ~/orquestracao. Duas
# pastas com o mesmo projeto do compose dividem o volume do Postgres, e a da senha errada derruba
# o Airflow.
# shellcheck disable=SC2016  # o $ é da VM
PASTA='d=$(sudo docker inspect -f "{{.Config.Labels}}" orquestracao-postgres-1 2>/dev/null | grep -o "project.working_dir:[^] ]*" | cut -d: -f2); d=${d:-$HOME/orquestracao}; cd ~'

case "${1:-}" in
    criar)
        "$GCLOUD" compute instances create "$VM" --zone="$ZONA" "$project" \
            --machine-type=e2-standard-2 \
            --image-family=debian-12 --image-project=debian-cloud \
            --boot-disk-size=30GB \
            --service-account="$SA" --scopes=cloud-platform \
            --tags=airflow \
            --labels=projeto=foota-toota \
            --metadata-from-file=startup-script="$root/orquestracao/instalar_docker.sh"
        echo "a instalação do Docker leva ~2 min; depois: $0 enviar"
        ;;
    enviar)
        # Os segredos nascem na VM e não saem dela; aqui só vão os DAGs e o compose
        # O pacote vai como arquivo (scp), não pelo stdin do ssh: no Windows o plink corrompe o
        # binário no pipe. E os DAGs antigos só saem depois que o pacote inteiro chegou.
        pacote="$(mktemp)"
        trap 'rm -f "$pacote"' EXIT
        tar -czf "$pacote" -C "$root/orquestracao" --exclude=__pycache__ \
            docker-compose.yaml gerar_segredos.sh dags
        "$GCLOUD" compute scp "$pacote" "$VM:orquestracao.tgz" --zone="$ZONA" "$project" \
            --tunnel-through-iap --quiet
        na_vm "$PASTA"' && echo "pasta na VM: $d" && tar -tzf orquestracao.tgz >/dev/null && sudo mkdir -p "$d/dags" && sudo find "$d/dags" -mindepth 1 -delete && sudo tar --no-same-owner -xzf orquestracao.tgz -C "$d" && sudo chown -R --reference="$d" "$d/dags" "$d/docker-compose.yaml" "$d/gerar_segredos.sh" && rm orquestracao.tgz'
        na_vm "$PASTA"' && cd "$d" && ([ ! -d senhas ] || sudo chmod 755 senhas) && sudo ./gerar_segredos.sh 50000 && sudo chown -R 50000:0 senhas && sudo docker compose up -d --wait --remove-orphans --force-recreate'
        for dag in "${DAGS[@]}"; do
            # o dag-processor leva alguns segundos para registrar um DAG novo
            for _ in $(seq 12); do
                if na_vm "$PASTA"' && cd "$d" && sudo docker compose exec -T airflow-scheduler airflow dags unpause '"$dag" >/dev/null 2>&1; then
                    echo "despausado: $dag"
                    break
                fi
                sleep 10
            done
        done
        ;;
    tunel)
        echo "interface em http://localhost:8080 (usuário admin, senha: $0 senha)"
        "$GCLOUD" compute ssh "$VM" --zone="$ZONA" "$project" --tunnel-through-iap --quiet -- -N -L 8080:localhost:8080
        ;;
    senha)
        na_vm "$PASTA"' && sudo cat "$d/senhas/senhas.json"'
        ;;
    ligar)
        "$GCLOUD" compute instances start "$VM" --zone="$ZONA" "$project"
        ;;
    parar)
        "$GCLOUD" compute instances stop "$VM" --zone="$ZONA" "$project"
        ;;
    status)
        "$GCLOUD" compute instances describe "$VM" --zone="$ZONA" "$project" --format='value(status)'
        na_vm "$PASTA"' && cd "$d" && sudo docker compose ps --format "table {{.Service}}\t{{.Status}}"'
        ;;
    *)
        echo "uso: $0 criar|enviar|tunel|senha|ligar|parar|status" >&2
        exit 2
        ;;
esac
