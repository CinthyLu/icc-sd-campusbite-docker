# Guía de ensayo para la defensa

> Redactado con IA, verificado y comprobado por Cinthya Catalina Ramón Morocho.

## 1. Levantar en una computadora limpia

Se hace en la computadora que **no** se usó para desarrollar. Solo con lo que dice el README:

```powershell
git clone <url del repositorio> campusbite
cd campusbite
Copy-Item .env.example .env
docker compose up -d --build --wait
docker compose ps
```

Si hace falta algo que no está en el README, se agrega al README. Ese es el objetivo del ensayo.

## 2. Cambios en vivo que puede pedir el docente

Se probaron al preparar la fase; los de puerto y réplicas se vuelven a probar en el ensayo.

| Pedido | Qué se hace | Qué se muestra |
|---|---|---|
| Cambiar el puerto | En `.env`, `PROXY_PUERTO=9090`, y `docker compose up -d` | `http://localhost:9090` responde y el 8080 ya no |
| Más réplicas de la API | En `.env`, `API_REPLICAS=3`, y `docker compose up -d` | `docker compose ps api` muestra tres. Con `curl.exe -I http://localhost:8080/api/menu` varias veces, la cabecera `X-Upstream` muestra tres IP |
| Escalar sin tocar el `.env` | `docker compose up -d --scale cocina=2` | `docker compose ps cocina` |
| Ver logs | `docker compose logs -f api` | Cada petición aparece en una de las réplicas |
| Tumbar un servicio | `docker exec campusbite-api-1 python -c "import os, signal; os.kill(1, signal.SIGINT)"` | `docker compose ps api` muestra que vuelve. `docker inspect -f "{{.RestartCount}}" campusbite-api-1` sube en 1 |
| Reiniciar el proxy | `docker compose restart proxy` | La página se reconecta sola al WebSocket |
| Mostrar que la base persiste | `docker compose down` y `docker compose up -d --wait` | El pedido sigue con `GET /api/pedidos/{id}` |
| Entrar a la base | `docker compose exec db psql -U campusbite -d campusbite -c "select count(*) from pedidos;"` | El número de pedidos |

Después de cada cambio en `.env` hay que devolverlo como estaba y volver a ejecutar `docker compose up -d`.

Si se escala Notificaciones, Caja o Estadísticas después de que el proxy arrancó, hay que hacer `docker compose restart proxy` para que las vea. Y conviene explicar por qué no deberían escalarse (ADR-008D).

## 3. Preguntas probables

Las dos preparan todas las respuestas, porque el docente pregunta de forma individual.

- *¿Por qué PostgreSQL y no SQLite?* SQLite es un archivo. Dos réplicas en contenedores distintos se bloquearían al escribir. PostgreSQL atiende varias conexiones y la clave primaria impide que dos réplicas registren la misma `Idempotency-Key`.
- *¿Por qué Caja pierde sus cobros después de `down` y Estadísticas no?* Las dos guardan en memoria. Estadísticas vuelve a leer todos los eventos de Kafka al arrancar y rehace sus totales. Caja no, porque su grupo ya tenía confirmado hasta dónde leyó.
- *¿Por qué Cocina tiene 3 réplicas y no 5?* El tópico tiene 3 particiones y cada una la lee una sola réplica del grupo. La cuarta no tendría nada que hacer.
- *¿Por qué `docker kill` no reinició el contenedor?* Con `unless-stopped`, Docker respeta que una persona lo detuvo. Solo reinicia cuando el proceso termina por su cuenta.
- *¿Qué diferencia hay entre `down` y `down -v`?* `down` borra contenedores y redes. `-v` también borra los volúmenes, es decir, los pedidos y los eventos.
- *¿Por qué solo el proxy tiene `ports`?* Es lo único que abre un puerto en la computadora. Los demás solo se alcanzan dentro de la red `interna`, que además tiene `internal: true`.
- *¿Qué diferencia hay entre `EXPOSE` y `ports`?* `EXPOSE` solo documenta en qué puerto escucha la imagen. `ports` publica el puerto en la computadora.
- *¿Por qué el healthcheck usa Python y no `curl`?* La imagen `slim` no trae `curl`. Python ya está y tiene `urllib`.
- *¿Por qué `depends_on` solo no basta?* Sin condición, espera a que el contenedor arranque, no a que el programa esté listo. Con `service_healthy` espera al healthcheck.
- *¿Por qué Notificaciones no se puede escalar?* Las réplicas comparten el grupo de Kafka, así que cada una recibe solo parte de los eventos. Un estudiante conectado a la réplica equivocada no recibe avisos. Se probó: 3 de 6 páginas se quedaron sin avisos.
- *¿Qué pasaba con dos réplicas de la API sin base de datos?* Cada una tenía su diccionario. Un `GET` daba `200` o `404` según a cuál llegaba (Evidencia 1).
- *¿Qué cambió del código de la Práctica 02?* La página calcula las direcciones desde la URL, gRPC lee su puerto y destino de variables de entorno, y la API usa PostgreSQL si existe `DATABASE_URL`. Nada más.
- *¿Dónde se usó IA y cómo la verificaron?* Está en `docs/bitacora-ia-dockerizacion.md`. Cada archivo dice quién lo revisó, y cada fase se probó levantando el sistema.

## 4. Si algo falla en la defensa

| Síntoma | Primer comando |
|---|---|
| Un servicio no queda `healthy` | `docker compose logs <servicio>` |
| `port is already allocated` | Otro programa usa el 8080. Cambiar `PROXY_PUERTO` |
| `relation "pedidos" does not exist` | `docker compose down -v` y volver a levantar |
| La página no se conecta al WebSocket | `docker compose restart proxy` y recargar |
| Docker Desktop no responde | Reiniciar Docker Desktop y `docker compose up -d --wait` |
