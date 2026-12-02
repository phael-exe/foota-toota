# shellcheck shell=bash
# O ambiente dos scripts de shell (source, não executa): o .env da raiz, que vale sobre o ambiente,
# como sempre valeu, e depois os nomes de config/gcp.env no que ainda faltar. Dentro das imagens dos
# jobs não há .env, e o deploy já passa as variáveis; config/gcp.env vai junto como padrão.
#
#   . "$root/scripts/ambiente.sh"

_raiz_do_ambiente="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ -f "$_raiz_do_ambiente/.env" ]; then
    set -a
    # shellcheck disable=SC1091
    . "$_raiz_do_ambiente/.env"
    set +a
fi

if [ -f "$_raiz_do_ambiente/config/gcp.env" ]; then
    while IFS='=' read -r _chave _valor; do
        case "$_chave" in '' | '#'*) continue ;; esac
        if [ -z "${!_chave:-}" ]; then
            export "$_chave=$_valor"
        fi
    done <"$_raiz_do_ambiente/config/gcp.env"
fi
unset _raiz_do_ambiente _chave _valor
