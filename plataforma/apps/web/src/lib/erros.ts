import { client } from "@soccer-hub/api-client";

/** O erro de uma chamada à API, com o status HTTP (sem ele, a rede falhou) e o corpo da resposta. */
export class ErroDaApi extends Error {
  readonly status: number | undefined;
  readonly corpo: unknown;

  constructor(status: number | undefined, corpo: unknown) {
    super(`a API respondeu ${status ?? "sem status"}`);
    this.status = status;
    this.corpo = corpo;
  }
}

let instalado = false;

/**
 * Faz o cliente gerado lançar um `ErroDaApi` em vez do corpo cru: com o status, a tela distingue o
 * 404 ("não encontrado") de uma falha. Chamar de novo não instala outro interceptor.
 */
export function instalarErrosDaApi() {
  if (instalado) return;
  instalado = true;
  client.interceptors.error.use((corpo, resposta) => new ErroDaApi(resposta?.status, corpo));
}

/** Se o erro é um 404 da API: o dado não existe, e tentar de novo não adianta. */
export function naoEncontrado(erro: unknown): boolean {
  return erro instanceof ErroDaApi && erro.status === 404;
}
