// O nome de cada ferramenta do MCP (apps/mcp) no que a tela diz enquanto o assistente consulta.
const ROTULOS: Record<string, string> = {
  buscar_time: "Buscando o time",
  ligas: "Consultando as ligas",
  classificacao: "Consultando a classificação",
  jogos: "Consultando os jogos",
  jogo: "Lendo o detalhe do jogo",
  time: "Consultando o time",
  confronto: "Consultando o confronto",
  noticias: "Lendo as notícias",
  buscar_video: "Buscando o vídeo",
  versao_dos_dados: "Conferindo a data dos dados",
};

export function rotuloDaFerramenta(nome: string): string {
  return ROTULOS[nome] ?? "Consultando os dados";
}
