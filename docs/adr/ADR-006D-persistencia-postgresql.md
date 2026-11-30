# ADR-006D: Guardar los pedidos en PostgreSQL

> Redactado con IA, verificado y comprobado por Doménica Uyunkar.

- **Estado:** Propuesto
- **Fecha:** 2026-11-29
- **Responsable:** Doménica Uyunkar
- **Escenarios de calidad relacionados:** 2 (idempotencia) y 4 (rendimiento, porque permite tener varias réplicas de la API)

## Contexto

En la Práctica 02 la API guardaba los pedidos, las claves de idempotencia y los eventos ya aplicados en diccionarios de Python. Funcionaba con un solo proceso, pero al dockerizar aparecieron dos problemas:

- Al borrar el contenedor se perdían todos los pedidos. La guía pide que sobrevivan a `docker compose down` y `up`.
- Con dos réplicas, cada una tenía sus propios diccionarios. La Evidencia 1 lo muestra: el mismo `GET` respondía `200` o `404` según la réplica, y una réplica marcaba como `DESCONOCIDO` los eventos de pedidos que había creado la otra.

La guía permite un solo cambio de funcionalidad, que es justamente este.

## Decisión

Se agregó un servicio `db` con `postgres:16.4-alpine` y un volumen con nombre, `pg-datos`. Las tablas se crean con `db/init.sql` la primera vez que arranca el contenedor.

| Tabla | Qué guarda |
|---|---|
| `pedidos` | El pedido completo como `JSONB`, con el mismo formato del contrato |
| `claves_idempotencia` | Cada `Idempotency-Key`, su estado y la respuesta que se dio |
| `eventos_procesados` | El `idEvento` de cada cambio de estado ya aplicado |

En la API se escribieron dos clases nuevas, `RepositorioPedidosPg` y `RegistroIdempotenciaPg`, con los mismos métodos que las de memoria. `main.py` usa unas u otras según exista o no la variable `DATABASE_URL`. `ServicioPedidos` no cambió.

Las carreras entre réplicas se resuelven en la base: `INSERT ... ON CONFLICT DO NOTHING RETURNING` para saber en una sola operación si una clave o un evento es nuevo, y `SELECT ... FOR UPDATE` para que dos cambios de estado del mismo pedido no se pisen.

Kafka también recibió un volumen (`kafka-datos`) para que los eventos y los offsets no se pierdan con `down`.

## Alternativas consideradas

| Alternativa | Motivo por el que no fue seleccionada |
|---|---|
| **SQLite** | Es un archivo. Dos contenedores escribiendo en el mismo archivo por un volumen compartido se bloquean entre sí |
| **MongoDB** | Serviría para guardar el pedido como documento, pero no es lo que se vio en clase y las restricciones de unicidad con varias réplicas son más fáciles de explicar en SQL |
| **Redis** | Rápido, pero por defecto guarda en memoria. Habría que configurar la persistencia aparte |
| **Una columna por campo del pedido** | Más código para el mismo resultado. Para este alcance no hace falta consultar por campos |
| **Carpeta de la computadora como volumen** (como en el demo del docente) | La ruta no existe en otra computadora y la defensa se hace en una máquina distinta |

## Justificación

- PostgreSQL acepta muchas conexiones a la vez y garantiza la unicidad con claves primarias, que es lo que necesitan dos réplicas atendiendo la misma `Idempotency-Key`.
- Guardar las claves en la base mantiene el escenario 2 aunque el reintento llegue a otra réplica.
- Al mantener los mismos métodos, el cambio quedó en dos archivos nuevos y unas líneas de `main.py`. Las 62 pruebas de la Práctica 02 siguen pasando sin base de datos.

## Consecuencias

### Positivas

- Los pedidos sobreviven a `down` y `up` (Evidencia 2).
- Cuatro `POST` con la misma clave dejan una sola fila, aunque los atiendan réplicas distintas.
- La API se puede escalar (ADR-008D).

### Negativas y riesgos

- **Caja, Estadísticas y Facturación siguen en memoria.** Después de `down` y `up`, Caja responde `404` a un pago que sí se hizo. Estadísticas se recupera porque vuelve a leer los eventos desde Kafka. Pasarlos a la base es funcionalidad nueva.
- **Sin base de datos la API responde `500`.** Con Kafka caído responde `503`, que es lo correcto. Con la base caída, el error de psycopg no se captura. Queda como mejora: atrapar `psycopg.OperationalError` y responder `503`.
- **`init.sql` corre solo con el volumen vacío.** Si se cambia el esquema hay que hacer `down -v`, que borra los datos.
- **La clave de la base está en `.env`.** Sirve para la práctica, pero en producción iría en un gestor de secretos.

## Validación

- Evidencia 2 (`docs/pruebas/docker/evidencia-2-persistencia.md`): el pedido siguió con `LISTO PAGADO FACTURADO` y entregado después de `down` y `up`.
- Evidencia 4, experimento B: con `db` detenida la API respondió `500` y volvió a `201` sola cuando `db` regresó, sin pedidos a medias.
