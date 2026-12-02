# shellcheck shell=bash
# As chaves de API de um Cloud Run Job, para os deploy_*.sh (source, não executa). Cada chave vem do
# Secret Manager quando o segredo tem versão ativa (scripts/infra_segredos.sh os cria); senão, do
# .env como variável literal, o caminho antigo; senão o job mantém a que já tem (o CD, que nunca vê
# a chave). Só um job novo, sem segredo, exige a chave no .env.
#
# Antes: GCLOUD, JOB e project definidos pelo deploy. Depois de `chave_do_job REGIAO VAR segredo`
# para cada chave, o deploy passa
#   --update-env-vars="...$CHAVES_LITERAIS"  e  ${CHAVES_SEGREDOS[@]+"${CHAVES_SEGREDOS[@]}"}
# shellcheck disable=SC2034,SC2154  # as saídas são lidas e as entradas definidas por quem dá source

CHAVES_LITERAIS=""
CHAVES_SEGREDOS=()
_chaves_segredos=""

# Lê só os nomes das variáveis do job e de que segredo vêm, nunca os valores: "NOME,segredo" ou "NOME,"
_ambiente_do_job() {
    local regiao="$1" env="spec.template.spec.template.spec.containers[0].env"
    "$GCLOUD" run jobs describe "$JOB" --region="$regiao" "$project" \
        --flatten="$env" --format="csv[no-heading]($env.name,$env.valueFrom.secretKeyRef.name)" \
        2>/dev/null || true
}

_job_existe() {
    "$GCLOUD" run jobs describe "$JOB" --region="$1" "$project" >/dev/null 2>&1
}

chave_do_job() {
    local regiao="$1" var="$2" segredo="$3" estado
    estado="$("$GCLOUD" secrets versions describe latest --secret="$segredo" "$project" \
        --format='value(state)' 2>/dev/null || true)"
    if [ "$estado" = ENABLED ]; then
        # O Cloud Run não troca uma variável literal por um segredo de mesmo nome num passo só
        if _ambiente_do_job "$regiao" | grep -qx "$var,"; then
            echo "=== $var de $JOB passa da variável literal para o segredo $segredo"
            "$GCLOUD" run jobs update "$JOB" --region="$regiao" "$project" \
                --remove-env-vars="$var" >/dev/null
        fi
        _chaves_segredos="${_chaves_segredos:+$_chaves_segredos,}$var=$segredo:latest"
        CHAVES_SEGREDOS=("--update-secrets=$_chaves_segredos")
    elif [ -n "${!var:-}" ]; then
        if _ambiente_do_job "$regiao" | grep -q "^$var,."; then
            echo "aviso: $var de $JOB já vem de um segredo; o valor do .env fica de fora" >&2
            return
        fi
        echo "aviso: o segredo $segredo não tem versão ativa (scripts/infra_segredos.sh);" \
            "$var vai como variável literal" >&2
        CHAVES_LITERAIS="$CHAVES_LITERAIS,$var=${!var}"
    elif ! _job_existe "$regiao"; then
        echo "o primeiro deploy de $JOB precisa do segredo $segredo (scripts/infra_segredos.sh)" \
            "ou de $var no .env" >&2
        exit 1
    fi
}
