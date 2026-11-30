# Evidencia 4: qué pasa si un contenedor se cae mientras se crean pedidos

> Redactado con IA, verificado y comprobado por Cinthya Catalina Ramón Morocho (experimentos A a E) y Doménica Uyunkar (healthchecks y reinicio automático de la Fase 6).

**Requisito de la guía:** "qué pasa si un contenedor se cae durante la creación de pedidos".
**Escenarios de calidad relacionados:** 1 (disponibilidad con Kafka caído), 2 (idempotencia) y 5 (recuperación del cliente WebSocket).

## Situación

Desde la Fase 6 todos los servicios tienen `restart: unless-stopped` y los que tienen puerto tienen `healthcheck`. La API corre con dos réplicas detrás del proxy y guarda los pedidos en PostgreSQL.

## Qué se esperaba

| Experimento | Qué se cae | Qué se esperaba |
|---|---|---|
| A | Una réplica de la API | Que el proxy mande los pedidos a la otra réplica y que la caída vuelva sola |
| B | La base de datos | Que fallen los pedidos mientras no está y que se recupere sin reiniciar la API |
| C | Kafka | Que la API responda `503` (escenario 1) y libere la clave para reintentar |
| D | Cocina | Que vuelva sola y siga con los pedidos que quedaron en el tópico |
| E | Notificaciones | Que la página se reconecte sola (escenario 5) |

## Cómo se simula la caída

`docker kill` y `docker stop` no sirven: Docker los toma como una decisión de la persona y `unless-stopped` no reinicia. Se manda una señal al proceso desde dentro del contenedor:

```powershell
docker exec campusbite-api-1 python -c "import os, signal; os.kill(1, signal.SIGINT)"
```

Se usa `SIGINT` y no `SIGTERM` porque el programa es el proceso 1 del contenedor, y Linux no le entrega al proceso 1 las señales que este no atiende. Python siempre atiende `SIGINT`. Uvicorn y Cocina también atienden `SIGTERM`, pero Notificaciones no, y con `SIGTERM` el contenedor seguía como si nada.

Para la base de datos y Kafka se usa `docker compose stop` y `start`, porque lo que interesa es ver qué hacen los demás mientras falta uno.

## Antes de los experimentos: healthchecks y reinicio automático

**Responsable:** Doménica Uyunkar.

### Healthcheck del servicio de Caja

Se incorporó una comprobación de disponibilidad mediante una solicitud HTTP al endpoint `/openapi.json`, configurando un intervalo de 10 segundos, un tiempo máximo de espera de 5 segundos y cinco reintentos.

Mediante el comando `docker inspect` se verificó que el servicio de Caja alcanzó el estado `healthy`. Asimismo, se configuraron las dependencias de Facturación y del proxy Nginx para esperar a que Caja se encuentre saludable antes de iniciar.

![Validación de healthchecks](../../evidencias/FASE%206/fase6_05_healthchecks.png)

### Recuperación automática del servicio de Cocina

Se configuró la política `restart: unless-stopped` y se simuló la finalización del proceso principal del contenedor mediante el comando:

```bash
docker exec campusbite-cocina-1 python -c "import os, signal; os.kill(1, signal.SIGINT)"
```

Antes de ejecutar la prueba, el contador de reinicios era 0. Posteriormente, se comprobó que el contenedor regresó al estado `Up` y que el contador aumentó a 1, demostrando su recuperación automática.

![Reinicio automático de Cocina](../../evidencias/FASE%206/fase6_06_reinicio_cocina.png)

### Recuperación automática de una réplica de la API REST

Se simuló la finalización del proceso principal de la primera réplica de la API REST mediante el envío de la señal SIGINT.

El contador de reinicios aumentó de 0 a 1. Después de la recuperación, ambas réplicas presentaron el estado `healthy`, comprobando la capacidad de recuperación del servicio.

![Reinicio automático de la API](../../evidencias/FASE%206/fase6_07_reinicio_api.png)

### Detención manual del servicio de Cocina

Se ejecutó el comando `docker kill campusbite-cocina-1`, obteniendo inicialmente el estado `Exited (137)`.

Esta prueba permitió diferenciar la finalización del proceso interno de una detención solicitada explícitamente mediante Docker.

Posteriormente, se restauró el servicio de Cocina mediante el comando `docker compose up -d cocina`.

Al consultar nuevamente el estado de los contenedores mediante `docker compose ps -a`, se verificó que Cocina regresó al estado `Up`, mientras que los demás servicios permanecieron en funcionamiento.

![Restauración del servicio de Cocina](../../evidencias/FASE%206/fase6_09_cocina_restaurada.png)

### Conclusión de la recuperación

Los resultados obtenidos permiten comprobar el funcionamiento de los mecanismos de disponibilidad y recuperación automática incorporados en Docker Compose. Las políticas de reinicio contribuyen a mejorar la tolerancia a fallos, mientras que los healthchecks permiten comprobar la disponibilidad de los servicios antes de iniciar sus dependientes.

Durante estas pruebas no se eliminaron los volúmenes persistentes de PostgreSQL ni de Kafka.

## Procedimiento

Con el sistema levantado (`docker compose up -d --build --wait`), abrir dos ventanas de PowerShell en la carpeta del proyecto. En la primera se lanza la carga y en la segunda se provoca la caída unos segundos después.

**A. Réplica de la API**
```powershell
# ventana 1
.\docs\pruebas\docker\crear_pedidos.ps1 -Cantidad 20 -Etiqueta expA
# ventana 2, a los 3 segundos
docker exec campusbite-api-1 python -c "import os, signal; os.kill(1, signal.SIGINT)"
docker inspect -f "{{.RestartCount}} {{.State.Health.Status}}" campusbite-api-1
```

**B. Base de datos**
```powershell
# ventana 1
.\docs\pruebas\docker\crear_pedidos.ps1 -Cantidad 30 -Etiqueta expB
# ventana 2
docker compose stop db
Start-Sleep 5
docker compose start db
```

**C. Kafka**
```powershell
# ventana 1
.\docs\pruebas\docker\crear_pedidos.ps1 -Cantidad 40 -Etiqueta expC
# ventana 2
docker compose stop kafka
Start-Sleep 8
docker compose start kafka
# al terminar, ver qué quedó con las claves que fallaron
docker compose exec db psql -U campusbite -d campusbite -c "select clave, estado from claves_idempotencia where clave like 'expC-%' order by creada;"
```

**D. Cocina**
```powershell
docker compose logs -f cocina        # ventana 1
docker exec campusbite-cocina-1 python -c "import os, signal; os.kill(1, signal.SIGINT)"   # ventana 2
docker inspect -f "{{.RestartCount}}" campusbite-cocina-1
```

**E. Notificaciones**
1. Abrir `http://localhost:8080`, crear un pedido y ver que arriba dice "WebSocket: conectado".
2. En PowerShell:
   ```powershell
   docker exec campusbite-notificaciones-1 python -c "import os, signal; os.kill(1, signal.SIGINT)"
   ```
3. Mirar la página: pasa a "desconectado" y a los pocos segundos vuelve a "conectado" sin recargar.

## Resultado obtenido

Los cinco experimentos se hicieron con tres réplicas de Cocina, además de las dos de la API ([Captura complementaria de tres Cocinas](../../evidencias/FASE%207/fase7_01_tres_replicas_cocina.png)).

**A. Réplica de la API**

Los 20 pedidos respondieron `201`, aunque una réplica se cayó durante la carga. La réplica volvió sola y quedó `healthy`.

```
201: 20

> docker inspect -f "{{.RestartCount}} {{.State.Health.Status}}" campusbite-api-1
1 healthy
```

Salida completa: [Fase7_02_expA.txt](../../evidencias/FASE%207/Fase7_02_expA.txt)

**B. Base de datos**

De los 30 pedidos, 18 respondieron `201` y 12 respondieron `500` (del 6 al 17). Después de iniciar `db` otra vez, los pedidos del 18 al 30 respondieron `201`.

```
10:41:06    6  500
10:41:07    7  500
10:41:07    8  500
10:41:08    9  500
10:41:08   10  500
10:41:09   11  500
10:41:09   12  500
10:41:10   13  500
10:41:10   14  500
10:41:11   15  500
10:41:11   16  500
10:41:12   17  500

201: 18
500: 12
```

Salida completa: [Fase7_03_expB.txt](../../evidencias/FASE%207/Fase7_03_expB.txt)

**C. Kafka**

De los 40 pedidos, 37 respondieron `201` y 3 respondieron `503` (del 6 al 8). En la base de datos, las claves de esos tres pedidos quedaron `LIBERADA` y las otras 37 quedaron `COMPLETADA`. Kafka volvió a estar `healthy`.

```
201: 37
503: 3

  clave  |   estado   
---------+------------
 expC-6  | LIBERADA
 expC-7  | LIBERADA
 expC-8  | LIBERADA
(40 rows)
```

Aquí solo se muestran las filas `LIBERADA`; `(40 rows)` es el total de la consulta.

Salida completa: [Fase7_04_expC.txt](../../evidencias/FASE%207/Fase7_04_expC.txt)

**D. Cocina**

La réplica `campusbite-cocina-1` volvió sola con un reinicio, y las otras dos siguieron activas. Esta salida no muestra los pedidos que procesó cada réplica.

```
> docker inspect -f "{{.RestartCount}}" campusbite-cocina-1
1
> docker compose ps cocina
NAME                  IMAGE               COMMAND                  SERVICE   CREATED         STATUS         PORTS
campusbite-cocina-1   campusbite-cocina   "python -m backend.c…"   cocina    3 minutes ago   Up 8 seconds   
campusbite-cocina-2   campusbite-cocina   "python -m backend.c…"   cocina    3 minutes ago   Up 2 minutes   
campusbite-cocina-3   campusbite-cocina   "python -m backend.c…"   cocina    3 minutes ago   Up 2 minutes   
```

Captura complementaria de Domenica: [Reinicio de Cocina](../../evidencias/FASE%207/fase7_09_experimento_D_reinicio.png)

**E. Notificaciones**

El servidor se detuvo, volvió solo y quedó `healthy`, como muestra esta salida. La prueba se repitió para tomar las capturas de la página, que se reconectó sola sin recargar.

```
> docker inspect -f "{{.RestartCount}} {{.State.Health.Status}}" campusbite-notificaciones-1
1 healthy

notificaciones-1  | 2026-11-30 15:42:50,732 notificaciones         servidor detenido
notificaciones-1  | 2026-11-30 15:42:51,687 notificaciones         servidor WebSocket en ws://localhost:8765 (consumiendo pedido.estado de Kafka)
```

Salida completa: [Fase7_06_expE.txt](../../evidencias/FASE%207/Fase7_06_expE.txt)

Las tres capturas son de la repetición de la prueba, con el mismo pedido.

Antes de la caída, la página está conectada:

![Página conectada antes de la caída](../../evidencias/FASE%207/Fase7_07_conectado.png)

Al detenerse el servidor, la página pasa a "desconectado" y programa un reintento:

![Página desconectada](../../evidencias/FASE%207/Fase7_08_desconectado.png)

La página vuelve a "conectado" con el mismo pedido, y el registro conserva las líneas anteriores a la caída:

![Página reconectada](../../evidencias/FASE%207/Fase7_09_reconectado.png)

**Resumen**

| Experimento | Resultado |
|---|---|
| A | 20 de 20 pedidos con `201`. La réplica volvió con `RestartCount` 1 y `healthy` |
| B | 5 × `201`, 12 × `500` y luego 13 × `201` |
| C | 37 × `201` y 3 × `503`. Claves: 37 `COMPLETADA` y 3 `LIBERADA`. Kafka volvió a `healthy` |
| D | `campusbite-cocina-1` volvió con `RestartCount` 1. Las tres réplicas quedaron activas |
| E | El servidor volvió con `RestartCount` 1 y `healthy`. Al repetir la prueba para las capturas, la página pasó a "desconectado" y volvió a "conectado" sin recargar |

## Explicación

- **A.** Nginx reparte entre las dos réplicas. Si una no acepta la conexión, Nginx prueba con la otra antes de mandar el pedido, así que el cliente no se entera. Como el pedido está en PostgreSQL, la réplica que vuelve ve los mismos datos que la otra.
- **B.** Sin base de datos, la API no puede guardar y responde `500`. No queda nada a medias porque la clave y el pedido no llegan a escribirse. Cada operación abre su propia conexión, y los pedidos volvieron a responder `201` apenas la base de datos estuvo disponible otra vez. Lo correcto sería un `503`, como con Kafka, pero cambiarlo es funcionalidad nueva y la guía no lo permite. Queda anotado como mejora en el ADR-006D.
- **C.** Es el escenario 1 de la Práctica 02 y se cumple igual dentro de Docker: la API espera hasta 5 segundos la confirmación de Kafka, responde `503` y deja la clave como `LIBERADA`. El cliente puede reintentar con la misma `Idempotency-Key` sin duplicar el pedido. Por eso hay pocos `503`: cada uno tarda 5 segundos.
- **D.** Cocina vuelve sola. Por diseño, Kafka recuerda hasta dónde confirmó el grupo `cocina` (el offset). Cocina lo confirma después de procesar cada pedido, así que uno sin confirmar se vuelve a leer.
- **E.** La página ya tenía en la Práctica 02 un reintento cada pocos segundos al cerrarse la conexión, y al reconectarse vuelve a suscribirse y pide el estado con un `GET`. Lo nuevo es que ahora el servidor también vuelve solo, como muestra la salida. La reconexión de la página se comprueba mirándola (paso 3 del procedimiento).

## Validación experimental complementaria

**Responsable:** Doménica Uyunkar.

Se repitieron los experimentos de disponibilidad y recuperación
en un segundo entorno de ejecución, obteniendo las siguientes
evidencias complementarias.

### Configuración de tres réplicas de Cocina

![Tres réplicas de Cocina](../../evidencias/FASE%207/fase7_01_tres_replicas_cocina.png)

![Validación del script de carga](../../evidencias/FASE%207/fase7_02_script_carga.png)

### Experimento A. API REST

Se obtuvieron 20 respuestas HTTP 201 y se comprobó que el
contador de reinicios de la primera réplica aumentó de 0 a 1.
No se registró la hora exacta de la caída para acreditar
su coincidencia temporal con la carga.

![Creación de pedidos](../../evidencias/FASE%207/fase7_03_experimento_A_pedidos.png)

![Recuperación de API](../../evidencias/FASE%207/fase7_04_experimento_A_recuperacion.png)

### Experimento B. PostgreSQL

Se obtuvieron 5 respuestas HTTP 201 y 25 respuestas HTTP 500.
Después de recuperar PostgreSQL, cinco solicitudes adicionales
devolvieron HTTP 201.

![Caída de PostgreSQL](../../evidencias/FASE%207/fase7_05_experimento_B_postgresql.png)

![Recuperación de PostgreSQL](../../evidencias/FASE%207/fase7_06_experimento_B_recuperacion.png)

### Experimento C. Kafka

Se ejecutaron 30 solicitudes, obteniendo 26 respuestas HTTP 201
y cuatro respuestas HTTP 503.

Las cuatro claves de idempotencia correspondientes a las
solicitudes fallidas quedaron en estado LIBERADA y las 26
restantes en estado COMPLETADA.

Después de recuperar Kafka se crearon cinco pedidos adicionales
correctamente. No se realizó un reintento con la misma clave liberada.

![Caída de Kafka](../../evidencias/FASE%207/fase7_07_experimento_C_kafka.png)

![Recuperación de Kafka](../../evidencias/FASE%207/fase7_07b_kafka_recuperado.png)

![Pedidos posteriores a la recuperación](../../evidencias/FASE%207/fase7_07c_pedidos_recuperados.png)

![Claves de idempotencia](../../evidencias/FASE%207/fase7_08_claves_idempotencia.png)

### Experimento D. Cocina

Se provocó la caída de la primera réplica mientras se
creaban 20 pedidos. El contador de reinicios aumentó de 0 a 1
y los 20 pedidos alcanzaron el estado LISTO.

![Reinicio automático de Cocina](../../evidencias/FASE%207/fase7_09_experimento_D_reinicio.png)

![Validación del estado de los pedidos](../../evidencias/FASE%207/fase7_10b_estados_preparacion.png)

### Experimento E. Notificaciones

Se comprobó la conexión, desconexión y posterior reconexión
del cliente WebSocket. Esta ejecución complementa la prueba
de reinicio automático realizada por Cinthya.

![WebSocket conectado](../../evidencias/FASE%207/fase7_11_websocket_conectado.png)

![WebSocket desconectado](../../evidencias/FASE%207/fase7_12_websocket_desconectado.png)

![WebSocket reconectado](../../evidencias/FASE%207/fase7_13_websocket_reconectado.png)

### Validación final

Se ejecutaron las pruebas automáticas del proyecto,
obteniendo 62 pruebas aprobadas, siete subpruebas aprobadas
y una advertencia en 5.63 segundos.

![Pruebas automáticas](../../evidencias/FASE%207/fase7_21_pruebas_automaticas.png)