import { z } from "zod";

/** O vídeo que o chat mostra no cartão (ADR 0014). */
export type VideoDoChat = { videoId: string; titulo: string; canal: string };

// O resultado da ferramenta buscar_video vem do agente: só passa o que tem forma de vídeo do
// YouTube. O id vai para a URL do player; fora do padrão de 11 caracteres, nada é mostrado.
const resultado = z.object({
  video: z.object({
    video_id: z.string().regex(/^[A-Za-z0-9_-]{11}$/),
    titulo: z.string().trim().min(1).max(200),
    canal: z.string().trim().min(1).max(100),
  }),
});

/** O vídeo do resultado (objeto ou o JSON dele), ou `null` se não for um vídeo válido. */
export function lerVideo(bruto: unknown): VideoDoChat | null {
  let valor = bruto;
  if (typeof bruto === "string") {
    try {
      valor = JSON.parse(bruto);
    } catch {
      return null;
    }
  }
  const lido = resultado.safeParse(valor);
  if (!lido.success) return null;
  const { video_id, titulo, canal } = lido.data.video;
  return { videoId: video_id, titulo, canal };
}
