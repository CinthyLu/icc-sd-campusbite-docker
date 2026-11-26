-- Hecho con IA, verificado y comprobado por Doménica Uyunkar
CREATE TABLE IF NOT EXISTS pedidos (
    id_pedido TEXT PRIMARY KEY,
    datos     JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS claves_idempotencia (
    clave     TEXT PRIMARY KEY,
    estado    TEXT NOT NULL,
    huella    TEXT NOT NULL,
    token     TEXT NOT NULL,
    id_pedido TEXT NOT NULL,
    respuesta JSONB,
    creada    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS eventos_procesados (
    id_evento TEXT PRIMARY KEY
);
