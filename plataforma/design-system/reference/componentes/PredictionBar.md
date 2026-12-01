# PredictionBar

A predição com as **três probabilidades sempre juntas**, nas barras do insight de mercado: mandante em limão, empate em cinza e visitante no limão escuro, com o valor depois da ponta. O `compact` é a faixa única com legenda, para o card de partida.

**O consumidor fornece:** `home`, `draw`, `away` (somando 1), `homeLabel`, `awayLabel`, `title` (`false` tira o título) e `variant` (`bars` | `compact`).

- O empate nunca é o mais provável no modelo, mas fica entre 20% e 29%: nunca o esconda.
- A ordem é fixa (mandante, empate, visitante), não a do valor.
