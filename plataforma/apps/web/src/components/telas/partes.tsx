import { Alert, Button, cn, Notice } from "@soccer-hub/design-system";
import Link from "next/link";
import type { ReactNode } from "react";
import type { Partida } from "@soccer-hub/api-client";
import { naoEncontrado } from "@/lib/erros";
import { hrefPartida } from "@/lib/futebol";

export function Pagina({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <main
      className={cn("mx-auto flex w-full max-w-7xl flex-col gap-7 px-4 py-8 lg:px-10", className)}
    >
      {children}
    </main>
  );
}

/** Um bloco da tela: card com título e, à direita, uma ação. */
export function Secao({
  titulo,
  id,
  acao,
  children,
  className,
}: {
  titulo: string;
  id: string;
  acao?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      aria-labelledby={id}
      className={cn(
        "flex min-w-0 flex-col gap-3 rounded-xl border border-line bg-surface p-6",
        className,
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id={id} className="text-title">
          {titulo}
        </h2>
        {acao}
      </div>
      {children}
    </section>
  );
}

export function LinkDeTexto({
  href,
  children,
  className,
}: {
  href: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <Link
      href={href}
      className={cn(
        "self-start py-2.5 text-body font-semibold text-accent-ink hover:text-ink",
        className,
      )}
    >
      {children}
    </Link>
  );
}

export function Carregando({ o_que = "os dados" }: { o_que?: string }) {
  return (
    <p role="status" className="text-body-sm text-ink-muted">
      Carregando {o_que}…
    </p>
  );
}

export function Falha({ o_que, tentarDeNovo }: { o_que: string; tentarDeNovo: () => void }) {
  return (
    <Alert
      title={`Não deu para carregar ${o_que}`}
      action={
        <Button variant="secondary" size="sm" onClick={tentarDeNovo}>
          Tentar de novo
        </Button>
      }
    >
      A API não respondeu. Tente de novo em instantes.
    </Alert>
  );
}

export function Vazio({ children }: { children: ReactNode }) {
  return <p className="text-body-sm text-ink-muted">{children}</p>;
}

export function NaoEncontrado({ o_que }: { o_que: string }) {
  return (
    <Notice title={`Não encontramos ${o_que}`} icon="search">
      O endereço pode estar errado, ou o dado não está nesta fonte.{" "}
      <Link href="/" className="font-semibold text-accent-ink">
        Voltar ao início
      </Link>
    </Notice>
  );
}

type EstadoDaConsulta<T> = {
  data: T | undefined;
  isPending: boolean;
  isError: boolean;
  error: unknown;
  refetch: () => unknown;
};

/**
 * A consulta que só roda depois de outra (a da versão dos dados, que dá o "agora"). Sem isso, a
 * falha da primeira deixaria a segunda desligada, em "Carregando…" para sempre.
 */
export function depoisDe<T>(
  base: Omit<EstadoDaConsulta<unknown>, "data">,
  consulta: EstadoDaConsulta<T>,
): EstadoDaConsulta<T> {
  return base.isError ? { ...base, data: undefined, isPending: false } : consulta;
}

/** O card de partida com o link para a página do jogo logo abaixo. */
export function CardComLink({ partida, children }: { partida: Partida; children: ReactNode }) {
  return (
    <div className="flex min-w-0 flex-col gap-1">
      {children}
      <LinkDeTexto href={hrefPartida(partida.id)}>Ver partida</LinkDeTexto>
    </div>
  );
}

/** O estado de uma consulta: carregando, não encontrado (404), falha ou o conteúdo. */
export function Consulta<T>({
  consulta,
  o_que,
  children,
}: {
  consulta: EstadoDaConsulta<T>;
  o_que: string;
  children: (dados: T) => ReactNode;
}) {
  if (consulta.isPending) return <Carregando o_que={o_que} />;
  if (naoEncontrado(consulta.error)) return <NaoEncontrado o_que={o_que} />;
  if (consulta.isError || consulta.data === undefined)
    return <Falha o_que={o_que} tentarDeNovo={() => consulta.refetch()} />;
  return <>{children(consulta.data)}</>;
}
