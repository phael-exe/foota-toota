"use client";

import type { TimeResumo } from "@soccer-hub/api-client";
import { Button, StatusChip } from "@soccer-hub/design-system";
import { LOGIN_URL, useConta, useEscolherTime } from "@/lib/meu-time";

/** Na página do time: torná-lo o time do coração, ou mostrar que já é. */
export function BotaoMeuTime({ time }: { time: Pick<TimeResumo, "id" | "nome_curto"> }) {
  const { carregando, usuario, meuTime } = useConta();
  const { escolher, limpar, salvando } = useEscolherTime();
  if (carregando) return null;
  if (!usuario) {
    return (
      <Button href={LOGIN_URL} variant="secondary" icon="heart">
        Entre para escolher seu time
      </Button>
    );
  }
  if (meuTime?.id === time.id) {
    return (
      <span className="flex items-center gap-3">
        <StatusChip tone="solid">Seu time</StatusChip>
        <Button variant="ghost" size="sm" onClick={limpar} disabled={salvando}>
          Deixar de ser meu time
        </Button>
      </span>
    );
  }
  return (
    <Button
      variant="secondary"
      icon="heart"
      onClick={() => escolher(time.id).catch(() => undefined)}
      disabled={salvando}
    >
      Definir como meu time
    </Button>
  );
}
