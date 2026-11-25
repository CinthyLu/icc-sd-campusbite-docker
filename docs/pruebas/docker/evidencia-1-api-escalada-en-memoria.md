# Evidencia 1: API escalada con estado en memoria

> Redactado con IA, verificado y comprobado por Cinthya Catalina Ramón Morocho.

## Objetivo

Observar que las dos réplicas de la API tienen repositorios de pedidos independientes. Nginx reparte las solicitudes y añade `X-Upstream` para identificar la IP que respondió. Al crear un pedido en una réplica, otra puede no encontrarlo; además, el consumidor de Kafka que recibe los cambios de estado puede ser distinto de la réplica que conserva ese pedido.

Por eso el estado puede quedarse en `RECIBIDO`: la réplica que guardó el pedido no recibe el evento de cocina, mientras que la réplica consumidora no tiene ese pedido en su memoria y descarta el evento como desconocido. Una consulta enviada a la otra réplica incluso puede responder `404`. Este es el comportamiento que se busca hacer visible antes de incorporar persistencia compartida.

## Preparación

Desde la raíz del repositorio, con Docker Desktop en ejecución:

```powershell
Copy-Item .env.example .env
docker compose up -d --build
docker compose ps -a
```

Comprueba que aparecen `campusbite-api-1` y `campusbite-api-2`, y que `kafka-init` terminó con código `0`. En `.env`, `API_REPLICAS` debe valer `2`.

## Procedimiento

1. Crea un pedido con una clave nueva. Guarda la respuesta, el `idPedido` y el encabezado `X-Upstream`:

   ```powershell
   $clave = "evidencia-1-$(Get-Date -Format yyyyMMddHHmmss)"
   $cuerpo = '{"idEstudiante":"0102030405","items":[{"idProducto":"SAN-01","cantidad":1}]}'
   $creacion = Invoke-WebRequest -Method Post `
     -Uri "http://localhost:8080/api/pedidos" `
     -Headers @{ "Idempotency-Key" = $clave } `
     -ContentType "application/json" `
     -Body $cuerpo
   $creacion.StatusCode
   $creacion.Headers["X-Upstream"]
   $creacion.Content
   $idPedido = ($creacion.Content | ConvertFrom-Json).idPedido
   ```

2. Consulta ese pedido varias veces. Las respuestas incluyen el código HTTP, `X-Upstream` y el cuerpo:

   ```powershell
   1..20 | ForEach-Object {
     curl.exe -sS -i "http://localhost:8080/api/pedidos/$idPedido"
   }
   ```

   Compara `X-Upstream` entre el `POST` y los `GET`. Si todas las solicitudes llegan a la misma IP, reinicia Nginx y repite con otro pedido:

   ```powershell
   docker compose restart proxy
   ```

3. Conserva también el estado de los servicios y los registros relevantes para relacionar la creación y los eventos:

   ```powershell
   docker compose ps -a
   docker compose logs --since 5m api cocina
   ```

4. Pega en la sección siguiente la salida obtenida en tu ejecución. No uses resultados de ejemplo: el balanceo y el orden de los eventos pueden variar entre ejecuciones.

## Salida real

Ejecutado el 29 de noviembre de 2026 a las 21:40, después de `docker compose restart proxy`.

```
Fecha: 11/29/2026 21:40:21
POST /api/pedidos -> 201  X-Upstream: 172.25.0.8:8000  idPedido: 5dc39f3d-0fc7-450e-9338-31d4ab1171f4

GET 1 -> 200  X-Upstream: 172.25.0.8:8000
GET 2 -> 200  X-Upstream: 172.25.0.8:8000
GET 3 -> 200  X-Upstream: 172.25.0.8:8000
GET 4 -> 200  X-Upstream: 172.25.0.8:8000
GET 5 -> 200  X-Upstream: 172.25.0.8:8000
GET 6 -> 200  X-Upstream: 172.25.0.8:8000
GET 7 -> 200  X-Upstream: 172.25.0.8:8000
GET 8 -> 200  X-Upstream: 172.25.0.8:8000
GET 9 -> 200  X-Upstream: 172.25.0.8:8000
GET 10 -> 200  X-Upstream: 172.25.0.8:8000

NAME                          IMAGE                       COMMAND                  SERVICE          CREATED         STATUS                     PORTS
campusbite-api-1              campusbite-api              "python -m backend.a…"   api              7 minutes ago   Up 6 minutes               8000/tcp
campusbite-api-2              campusbite-api              "python -m backend.a…"   api              7 minutes ago   Up 6 minutes               8000/tcp
campusbite-caja-1             campusbite-caja             "python -m uvicorn b…"   caja             7 minutes ago   Up 6 minutes               8001/tcp, 50051/tcp
campusbite-cocina-1           campusbite-cocina           "python -m backend.c…"   cocina           7 minutes ago   Up 6 minutes               
campusbite-estadisticas-1     campusbite-estadisticas     "python -m backend.e…"   estadisticas     7 minutes ago   Up 6 minutes               8002/tcp
campusbite-facturacion-1      campusbite-facturacion      "python -m backend.f…"   facturacion      7 minutes ago   Up 6 minutes               
campusbite-kafka-1            apache/kafka:3.8.1          "/__cacert_entrypoin…"   kafka            7 minutes ago   Up 7 minutes (healthy)     9092/tcp
campusbite-kafka-init-1       apache/kafka:3.8.1          "/bin/bash -c 'set -…"   kafka-init       7 minutes ago   Exited (0) 6 minutes ago   
campusbite-notificaciones-1   campusbite-notificaciones   "python -m backend.w…"   notificaciones   7 minutes ago   Up 6 minutes               8765/tcp
campusbite-proxy-1            nginx:1.27.3-alpine         "/docker-entrypoint.…"   proxy            7 minutes ago   Up 28 seconds              0.0.0.0:8080->80/tcp, [::]:8080->80/tcp

api-2  | 2026-11-30 02:40:21,722 kafka.api      PAGO/PENDIENTE del pedido 5dc39f3d-0fc7-450e-9338-31d4ab1171f4: DESCONOCIDO
api-2  | 2026-11-30 02:40:21,731 kafka.api      PREPARACION/EN_PREPARACION del pedido 5dc39f3d-0fc7-450e-9338-31d4ab1171f4: DESCONOCIDO
api-2  | 2026-11-30 02:40:31,728 kafka.api      PREPARACION/LISTO del pedido 5dc39f3d-0fc7-450e-9338-31d4ab1171f4: DESCONOCIDO
api-1  | 2026-11-30 02:40:21,714 kafka.producer publicado en pedido.creado [p2 o0] key=5dc39f3d-0fc7-450e-9338-31d4ab1171f4
api-1  | 2026-11-30 02:40:21,715 api.servicio   Pedido 5dc39f3d-0fc7-450e-9338-31d4ab1171f4 creado con clave evidencia-1-20261129214021
api-1  | INFO:     172.25.0.10:60756 - "GET /pedidos/5dc39f3d-0fc7-450e-9338-31d4ab1171f4 HTTP/1.0" 200 OK
api-1  | INFO:     172.25.0.10:60760 - "GET /pedidos/5dc39f3d-0fc7-450e-9338-31d4ab1171f4 HTTP/1.0" 200 OK
api-1  | INFO:     172.25.0.10:60762 - "GET /pedidos/5dc39f3d-0fc7-450e-9338-31d4ab1171f4 HTTP/1.0" 200 OK
api-1  | INFO:     172.25.0.10:60772 - "GET /pedidos/5dc39f3d-0fc7-450e-9338-31d4ab1171f4 HTTP/1.0" 200 OK
api-1  | INFO:     172.25.0.10:60776 - "GET /pedidos/5dc39f3d-0fc7-450e-9338-31d4ab1171f4 HTTP/1.0" 200 OK
api-1  | INFO:     172.25.0.10:60788 - "GET /pedidos/5dc39f3d-0fc7-450e-9338-31d4ab1171f4 HTTP/1.0" 200 OK
api-1  | INFO:     172.25.0.10:60796 - "GET /pedidos/5dc39f3d-0fc7-450e-9338-31d4ab1171f4 HTTP/1.0" 200 OK
api-1  | INFO:     172.25.0.10:60800 - "GET /pedidos/5dc39f3d-0fc7-450e-9338-31d4ab1171f4 HTTP/1.0" 200 OK
api-1  | INFO:     172.25.0.10:60808 - "GET /pedidos/5dc39f3d-0fc7-450e-9338-31d4ab1171f4 HTTP/1.0" 200 OK
api-1  | INFO:     172.25.0.10:60814 - "GET /pedidos/5dc39f3d-0fc7-450e-9338-31d4ab1171f4 HTTP/1.0" 200 OK
```

En esta ejecución Nginx mandó el `POST` y los diez `GET` a la misma réplica (`172.25.0.8`, `api-1`), por eso todos respondieron `200`. El problema aparece en los registros: el evento del pedido cayó en la partición 2 de Kafka, que la tiene `api-2`. `api-2` no tiene el pedido en su memoria y marcó los tres cambios de estado (`PAGO/PENDIENTE`, `PREPARACION/EN_PREPARACION` y `PREPARACION/LISTO`) como `DESCONOCIDO`. `api-1`, que sí tiene el pedido, nunca recibió esos eventos, así que para ella el pedido sigue en `RECIBIDO` aunque Cocina ya lo terminó.

## Interpretación

Un cambio de `X-Upstream` confirma que Nginx alternó de réplica. Si el `GET` llega a una réplica sin el pedido, devuelve `404`; si llega a la réplica que sí lo tiene pero esta no procesó el evento correspondiente, el estado continúa en `RECIBIDO`. Cada proceso mantiene su propio repositorio y registro de idempotencia en memoria. Kafka conserva los eventos, pero no sincroniza esos repositorios; las réplicas comparten el grupo consumidor `api`, que distribuye las particiones entre ellas.

Al reiniciar las réplicas se pierde el estado local. Esta evidencia muestra por qué escalar una API con almacenamiento únicamente en memoria no ofrece estado compartido; no es una prueba de persistencia ni de disponibilidad ante reinicios.