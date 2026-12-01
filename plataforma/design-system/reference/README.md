# Referência

O design system como saiu do Claude Design ([Smart Soccer Hub V2](https://claude.ai/artifact/N16s3TQF5VETSYcAXixZx6)),
para consulta. Não é código do projeto e não é importado por nada.

| Caminho | O que é |
| --- | --- |
| `previas/index.html` | todas as prévias, por grupo; abra direto no navegador (`?tema=light` para o claro) |
| `previas/<Nome>.html` | a prévia viva de cada componente, com o bundle, o React e os tokens locais |
| `previas/_lib/` | `bundle.js` e `bundle.css` (os componentes em React 18), `index.d.ts` (as props), React e `tokens.css` |
| `componentes/` | o guia de cada componente: o que é, o que recebe, quando usar (índice no `README.md`) |
| `guia-de-estilo.md` | o livro de marca completo: conteúdo, cor, tipografia, layout, ícones, estados, futebol e marca |
| `tokens.json` | os tokens no formato do Claude Design, como foram publicados |

Os tokens que valem para o código são os do `DESIGN.md` da raiz. Se este `tokens.json` e o
`DESIGN.md` divergirem, vale o `DESIGN.md`.
