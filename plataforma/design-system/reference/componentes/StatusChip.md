# StatusChip

O chip de status compacto: na referência, todo estado é oliva com texto limão ("Compact lime indicators").

**O consumidor fornece:** `children`, `tone` (`accent` | `outline` | `solid` | `neutral` | `danger`) e `dot` (o ponto pulsante, para o que acontece agora).

- A palavra carrega o estado; o tom só diz a ênfase. Não invente cores de estado: o sistema é limão e cinza, e o vermelho só para erro.
- `neutral` serve a códigos e ao que saiu de cena ("Desligado").
- `danger` é só falha do sistema ("Falhou", "Sem dados"), nunca resultado de jogo.
