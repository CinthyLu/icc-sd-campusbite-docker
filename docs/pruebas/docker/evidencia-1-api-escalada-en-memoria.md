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

Como el repositorio ya tiene PostgreSQL desde la Fase 5, la API se levantó sin `DATABASE_URL` para volver a tenerla en memoria, como en esta fase:

```powershell
docker compose -f docker-compose.yml -f ..\sin-db.yml up -d --wait
docker compose restart proxy
```

Por eso `db` aparece en la lista de contenedores, aunque la API no la usa.

**Creación y consultas.** El `POST` y los diez `GET` llegaron a la misma réplica (`172.25.0.5`) y todos respondieron `200`.

![POST y GET por el proxy](../../evidencias/FASE%204/Fase4_01_get.png)

**Contenedores y registros.** `api-2` creó el pedido y publicó el evento en la partición 1 de Kafka. Esa partición la lee `api-1`, que no tiene el pedido y marcó los tres cambios de estado como `DESCONOCIDO`.

![docker compose ps y registros](../../evidencias/FASE%204/Fase4_02_ps_logs.png)

**Cada réplica por separado.** Al preguntar directamente a cada contenedor por el mismo pedido, `api-2` responde `200` y `api-1` responde `404`.

![api-2 responde 200](../../evidencias/FASE%204/Fase4_03_api2.png)

![api-1 responde 404](../../evidencias/FASE%204/Fase4_04_api1.png)

En resumen, el pedido existe solo en la memoria de `api-2`. Si Nginx manda un `GET` a `api-1`, el estudiante recibe `404`. Y como los eventos de Cocina y Caja los recibió `api-1`, para `api-2` el pedido se queda en `RECIBIDO` aunque Cocina ya lo terminó.

## Interpretación

Un cambio de `X-Upstream` confirma que Nginx alternó de réplica. Si el `GET` llega a una réplica sin el pedido, devuelve `404`; si llega a la réplica que sí lo tiene pero esta no procesó el evento correspondiente, el estado continúa en `RECIBIDO`. Cada proceso mantiene su propio repositorio y registro de idempotencia en memoria. Kafka conserva los eventos, pero no sincroniza esos repositorios; las réplicas comparten el grupo consumidor `api`, que distribuye las particiones entre ellas.

Al reiniciar las réplicas se pierde el estado local. Esta evidencia muestra por qué escalar una API con almacenamiento únicamente en memoria no ofrece estado compartido; no es una prueba de persistencia ni de disponibilidad ante reinicios.

## Validaciones complementarias del despliegue

> Hecho con IA, verificado y comprobado por Doménica Uyunkar.

### Validación de Docker Compose

Se comprobó la configuración mediante el comando `docker compose config --quiet` y se desplegó la infraestructura compuesta por nueve servicios, diez contenedores y dos redes denominadas `campusbite_interna` y `campusbite_publica`.

![Validación de Docker Compose](../../evidencias/FASE%204/fase4_01_validacion_compose.png)

### Pruebas automáticas

Después de integrar los servicios, se ejecutaron las pruebas automáticas para comprobar que las modificaciones no afectaron las funcionalidades existentes.

Se obtuvieron 62 pruebas aprobadas, siete subpruebas aprobadas y ninguna prueba fallida.

![Pruebas automáticas](../../evidencias/FASE%204/fase4_02_pytest.png)

### Acceso mediante el proxy Nginx

Se verificó el acceso a la página de CampusBite mediante el puerto 8080 publicado por Nginx, manteniendo los demás servicios sin puertos publicados directamente hacia el equipo anfitrión.

![Página de CampusBite](../../evidencias/FASE%204/fase4_06_pagina_campusbite.png)

### Comunicación interna mediante gRPC

Se comprobó la comunicación entre Facturación y Caja desde la red interna de Docker, utilizando el nombre del servicio como destino de la comunicación gRPC.

![Comunicación gRPC entre contenedores](../../evidencias/FASE%204/fase4_07_grpc_docker.png)

### Disponibilidad de los tópicos de Kafka

Se verificó la creación de los tópicos `pedido.creado`, `pedido.estado` y `pedido.dlq`, necesarios para la comunicación asíncrona entre los servicios.

![Tópicos de Kafka](../../evidencias/FASE%204/fase4_08_topics_kafka.png)

### Inconsistencia del almacenamiento en memoria

Durante la prueba funcional se creó un pedido por un valor de $3.50, obteniendo una respuesta HTTP 201. Posteriormente, se comprobó el procesamiento de la preparación, el pago y la publicación del evento de facturación.

Sin embargo, al consultar el identificador del pedido desde otra réplica de la API REST, se obtuvo una respuesta HTTP 404.

![Pedido no encontrado en una réplica](../../evidencias/FASE%204/fase4_09_pedido_memoria_404.png)

Este comportamiento complementa los resultados de la Evidencia 1 y demuestra la necesidad de incorporar un mecanismo de almacenamiento compartido mediante PostgreSQL para garantizar la consistencia entre las réplicas de la API REST.