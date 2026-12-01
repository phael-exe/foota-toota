import "@testing-library/jest-dom/vitest";
import { client } from "@soccer-hub/api-client";
import { cleanup, configure } from "@testing-library/react";
import { afterAll, afterEach, beforeAll } from "vitest";
import { instalarErrosDaApi } from "@/lib/erros";
import { server } from "./server";

instalarErrosDaApi();

// O jsdom não mede layout: o chat (assistant-ui) observa o tamanho e rola a conversa.
globalThis.ResizeObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
};
Element.prototype.scrollTo ??= () => {};

// O padrão de 1 s falha à toa com a máquina carregada (o CI roda os pacotes em paralelo).
configure({ asyncUtilTimeout: 3000 });

// No navegador as chamadas saem relativas (/api/...); no jsdom o fetch precisa de uma origem.
client.setConfig({ baseUrl: "http://localhost" });

// Requisição sem handler falha o teste: nenhuma chamada escapa para uma API de verdade.
beforeAll(() => server.listen({ onUnhandledFrame: "error" }));
afterEach(() => {
  cleanup();
  server.resetHandlers();
});
afterAll(() => server.close());
