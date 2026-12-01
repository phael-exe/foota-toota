import { Icon } from "./Icon";
import { StatusChip } from "./StatusChip";

export type ToolActivityStatus = "running" | "done" | "failed";

export interface ToolActivityProps {
  /** O que o assistente está consultando, em português ("Consultando a classificação"). */
  label: string;
  status?: ToolActivityStatus;
  className?: string;
}

/**
 * A consulta que o assistente faz aos dados: o ponto ao vivo enquanto roda, o check quando termina e
 * o vermelho só quando a consulta falha (falha do sistema, nunca resultado).
 */
export function ToolActivity({ label, status = "running", className }: ToolActivityProps) {
  if (status === "running") {
    return (
      <StatusChip tone="outline" dot className={className}>
        {label}
      </StatusChip>
    );
  }
  const falhou = status === "failed";
  return (
    <StatusChip tone={falhou ? "danger" : "neutral"} className={className}>
      <Icon name={falhou ? "alert" : "check"} size={12} />
      {label}
    </StatusChip>
  );
}
