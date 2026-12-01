"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { instalarErrosDaApi, naoEncontrado } from "@/lib/erros";

instalarErrosDaApi();

export function Providers({ children }: { children: ReactNode }) {
  // Um QueryClient por montagem, e não um global: no servidor, um global seria compartilhado
  // entre requisições de usuários diferentes.
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          // O 404 não melhora com outra tentativa: a tela de "não encontrado" aparece na hora.
          queries: {
            staleTime: 30_000,
            retry: (falhas, erro) => !naoEncontrado(erro) && falhas < 3,
          },
        },
      }),
  );
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
}
