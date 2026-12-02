import { createCn } from "cn/config";
import { RADII, TEXT_STYLES } from "./escalas";

/**
 * Junta classes e resolve conflitos (o tailwind-merge), conhecendo os nomes do sistema: sem eles,
 * `text-title` passaria por cor e sumiria ao lado de `text-ink`. O estilo de texto não apaga o
 * `leading-*` nem o `font-*` ao lado: ele é um tamanho, e só briga com outro tamanho.
 */
export const cn = createCn({
  extend: { theme: { text: [...TEXT_STYLES], radius: [...RADII] } },
  override: { conflictingClassGroups: { "font-size": [] } },
});
