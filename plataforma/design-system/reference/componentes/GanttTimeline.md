# GanttTimeline

A linha do tempo em gantt: **trilhas verticais cinza** arredondadas, uma por período, e os blocos **limão** que pousam sobre elas e se encaixam em escada.

**O consumidor fornece:** `periods` (rótulos), `tasks` (`{label, from, to, row}`; `from` e `to` em unidades de período, em que cada trilha ocupa meia unidade: 0 a 0,5 é a primeira trilha), `rows` e `rowHeight`.

- Um bloco começa onde o anterior termina, uma linha abaixo: é a escada que conta a sequência.
