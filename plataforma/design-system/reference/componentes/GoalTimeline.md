# GoalTimeline

A partida em duas trilhas, uma por time, como as trilhas do gantt deitadas: o gol é o **bloco limão** com o minuto, e o autor vem embaixo. O tracejado marca o intervalo.

**O consumidor fornece:** `goals` (`{minute, side: 'home' | 'away', player}`), `homeLabel`, `awayLabel`, `duration` (padrão 90) e `title`.

- O gol é o único evento que os dados trazem: nada de cartão, substituição ou escanteio.
