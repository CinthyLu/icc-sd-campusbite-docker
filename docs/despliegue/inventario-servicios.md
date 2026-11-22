# Inventario de servicios de CampusBite

> Redactado con IA, verificado y comprobado por Cinthya Catalina Ramón Morocho.

Punto de partida de la dockerización. Los datos salen del código de la rama `main` de la Práctica 02 (último commit `cc49bb8`, 16 de noviembre de 2026).

## Servicios

| Servicio | Cómo se arranca hoy | Puerto | Mecanismos | Lee de Kafka (topic / grupo) | Publica en Kafka |
|---|---|---|---|---|---|
| API de Pedidos | `python -m backend.api_rest.main` | 8000 | REST, Kafka | `pedido.estado` / `api` | `pedido.creado` y `ENTREGA` en `pedido.estado` |
| Cocina | `python -m backend.cocina.main --demora 15` | — | Kafka | `pedido.creado` / `cocina` | `PREPARACION` en `pedido.estado` |
| Estadísticas | `python -m backend.estadisticas.main` | 8002 | REST, Kafka | `pedido.creado` y `pedido.estado` / `estadisticas` | — |
| Caja | `python -m uvicorn backend.caja.main:app --port 8001` | 8001 (REST) y 50051 (gRPC) | REST, gRPC (servidor), Kafka | `pedido.creado` / `caja` | `PAGO` en `pedido.estado` |
| Facturación | `python -m backend.facturacion.main` | — | gRPC (cliente), Kafka | `pedido.estado` / `facturacion` | `FACTURACION` en `pedido.estado` |
| Notificaciones | `python -m backend.websockets.servidor` | 8765 | WebSocket, Kafka | `pedido.estado` / `notificaciones` | — |
| Kafka | `docker compose -f infra/docker-compose.yml up -d` | 9092 publicado en la máquina | Broker | — | — |
| Página del estudiante | doble clic en `backend/websockets/cliente/index.html` | — | REST y WebSocket desde el navegador | — | — |

## Dónde guarda su estado cada servicio

| Servicio | Qué guarda | Dónde | Archivo |
|---|---|---|---|
| API | Pedidos | Diccionario en memoria `_pedidos` | `backend/api_rest/repositorio.py` |
| API | Claves de idempotencia | Diccionario en memoria `_claves` | `backend/api_rest/idempotencia.py` |
| API | Eventos ya aplicados | Conjunto en memoria `_eventos_procesados` | `backend/api_rest/repositorio.py` |
| Caja | Cobros y pagos | Diccionario en memoria `_pagos` | `backend/caja/almacen_pagos.py` |
| Estadísticas | Totales, pagados, entregados y productos | Memoria | `backend/estadisticas/servicio.py` |
| Facturación | Facturas emitidas | Diccionario en memoria `facturas_emitidas` | `backend/facturacion/main.py` |
| Notificaciones | Conexiones suscritas a cada pedido | Memoria | `backend/websockets/servidor.py` |
| Todos los consumidores | Eventos ya procesados (deduplicación) | Memoria | `backend/kafka/idempotencia.py` |
| Kafka | Eventos y offsets de los grupos | Dentro del contenedor, **sin volumen** | `infra/docker-compose.yml` |

Conclusión: hoy no hay ninguna base de datos. Si se reinicia cualquier proceso, pierde lo que tenía. Si se borra el contenedor de Kafka, se pierden también los eventos.

## Configuración que ya se lee de variables de entorno

| Variable | Valor por defecto | Archivo |
|---|---|---|
| `KAFKA_BOOTSTRAP_SERVERS` | `localhost:9092` | `backend/kafka/config.py` |
| `API_HOST` / `API_PUERTO` | `0.0.0.0` / `8000` | `backend/api_rest/config.py` |
| `KAFKA_GRUPO_API` | `api` | `backend/api_rest/config.py` |
| `VENCIMIENTO_CLAVE_S` | `30` | `backend/api_rest/config.py` |
| `PUERTO_ESTADISTICAS` | `8002` | `backend/kafka/config.py` |
| `COCINA_DEMORA_S` | `10` | `backend/kafka/config.py` |
| `PUERTO_NOTIFICACIONES` | `8765` | `backend/websockets/servidor.py` |

## Lo que está escrito de forma fija y hay que cambiar

| Qué | Dónde | Problema dentro de Docker | Fase |
|---|---|---|---|
| Puerto gRPC `[::]:50051` | `backend/grpc/caja_server.py` | No se puede cambiar, y `[::]` depende de IPv6 | 2 |
| Destino gRPC `localhost:50051` | `backend/grpc/caja_client.py` | Facturación se buscaría a sí misma | 2 |
| Caja escucha en `127.0.0.1` (valor por defecto de uvicorn) | comando de arranque | El proxy no podría entrar | 3 |
| API en `http://127.0.0.1:8000` y WebSocket en `ws://127.0.0.1:8765` | `backend/websockets/cliente/index.html` | Detrás del proxy las direcciones cambian | 2 |
| Kafka anuncia `localhost:9092` y publica el puerto | `infra/docker-compose.yml` | Los demás contenedores no lo encontrarían, y el broker queda expuesto | 4 |

Estadísticas escucha en `0.0.0.0` y Notificaciones en todas las interfaces (`serve(..., None, PUERTO)`), así que esos dos no necesitan cambios.

## Versiones

- Python: la Práctica 02 se probó con Python 3.14 (bitácora de la Práctica 02, entrada de David del 12 de noviembre).
- Dependencias: fijadas en `requirements.txt`.
- Kafka: imagen `apache/kafka:3.8.1`.
