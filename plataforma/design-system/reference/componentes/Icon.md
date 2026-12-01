# Icon

Os ícones do sistema em duas famílias, as duas na grade de 24px: o **traço** de 1.5px das telas (navegação, KPIs, selos) e a **Baseline**, formas cheias da prancha de iconografia (os nomes terminados em `Fill`).

**O consumidor fornece:** `name`, `size` (padrão 18), `strokeWidth` e, quando o ícone carrega sentido sozinho, `label`.

- O ícone herda `color`. Em selo, use `IconTile`; em fila de apresentação, `IconStrip`.
- Não misture as duas famílias num mesmo grupo de controles.
