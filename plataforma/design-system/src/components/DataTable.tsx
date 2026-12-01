import type { ReactNode } from "react";
import { cn } from "../lib/cn";
import { MOLDURA, TD, TH } from "./tabela";

export interface DataTableColumn {
  key: string;
  label: string;
  align?: "left" | "right" | "center";
}

export type DataTableRow = Record<string, ReactNode> & { _highlight?: boolean };

export interface DataTableProps {
  columns: readonly DataTableColumn[];
  rows: readonly DataTableRow[];
  /** Nome da tabela para o leitor de tela. */
  caption: string;
  className?: string;
}

const ALINHAMENTO = { left: "text-left", right: "text-right", center: "text-center" };

/** A tabela do produto: cabeçalho em caixa alta pequena e linhas entre réguas. */
export function DataTable({ columns, rows, caption, className }: DataTableProps) {
  return (
    <div role="region" aria-label={caption} tabIndex={0} className={cn(MOLDURA, className)}>
      <table className="w-full border-collapse text-ink-soft">
        <caption className="sr-only">{caption}</caption>
        <thead className="text-ink-faint">
          <tr>
            {columns.map((c) => (
              <th key={c.key} scope="col" className={cn(TH, ALINHAMENTO[c.align ?? "left"])}>
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((linha, i) => (
            <tr
              key={i}
              className={cn(
                "[&:last-child>td]:border-b-0",
                linha._highlight && "[&>td]:bg-accent-wash",
              )}
            >
              {columns.map((c) => (
                <td key={c.key} className={cn(TD, ALINHAMENTO[c.align ?? "left"])}>
                  {linha[c.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
