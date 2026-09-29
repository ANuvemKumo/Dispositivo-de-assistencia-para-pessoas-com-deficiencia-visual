# SQLite

Banco embutido para histórico local, sem servidor separado. `sqlite3.connect`, `execute` e transações com context manager criam e gravam análises; imagens ficam em arquivos, nunca como BLOB. Inicialização automática na API. Limitação: escrita concorrente intensa exige outro banco. Referência: https://docs.python.org/3/library/sqlite3.html.
