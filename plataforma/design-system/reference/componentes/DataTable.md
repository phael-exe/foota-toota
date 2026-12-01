# DataTable

A tabela do produto: cabeçalho em caixa alta pequena, linhas separadas por réguas, células de duas linhas (`Cell`), **chips oliva** de status e o "Ver" no fim. Paginação embaixo à direita.

**O consumidor fornece:** `columns` (`{key, label, align, width}`), `rows` (objetos com as chaves das colunas; o valor pode ser texto ou nó; `_highlight` marca a linha) e `pagination` (`{page, total, perPage}`).
