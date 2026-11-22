# Database Schema Changes

Registra todas las modificaciones en la estructura de la base de datos. Las nuevas entradas se agregan siempre al principio del archivo.

---

**2026-06-03**

```sql
sqlite3 numo.db "
BEGIN;
CREATE TABLE debits_new (
    id INTEGER PRIMARY KEY,
    category_id INTEGER NOT NULL REFERENCES categories(id),
    place_id INTEGER NULL REFERENCES places(id),
    concept TEXT,
    amount REAL NOT NULL,
    method VARCHAR(6) NOT NULL,
    observations TEXT,
    expensed_at DATE NOT NULL,
    created_at TIMESTAMP NOT NULL
);
INSERT INTO debits_new SELECT * FROM debits;
DROP TABLE debits;
ALTER TABLE debits_new RENAME TO debits;
COMMIT;
"
```

> **Corrección (2026-11-21):** la versión original de esta migración definía `method TEXT NOT NULL DEFAULT 'debit'`. Era incorrecto: el valor por defecto se aplica en el lado de Python (`default=DebitMethod.DEBIT`, no hay `server_default`), y SQLAlchemy guarda el **nombre** del enum en mayúsculas (`DEBIT`, `CREDIT`, `CASH`), por lo que una fila con `'debit'` en minúscula no se podría leer. La columna queda como `VARCHAR(6) NOT NULL` sin default, igual que la crea `Base.metadata.create_all`.
