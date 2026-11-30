# CampusBite, sistema distribuido para la cafetería universitaria

Práctica 02 · Mecanismos de comunicación en Sistemas Distribuidos (UPS), dockerizada en la Práctica de la Unidad 3.

Con CampusBite los estudiantes hacen sus pedidos desde la web o el celular. Cada pedido llega a cocina, caja y facturación, el estudiante recibe un aviso cuando su pedido está listo y la administración puede ver las estadísticas de ventas.

## Enlace de Vídeo Explicativo

Haga click aquí: [https://youtu.be/20ZF09-7JhA](https://youtu.be/20ZF09-7JhA).

## Mecanismos de comunicación

| Mecanismo | Tipo | Dónde se usa | Decisión |
|---|---|---|---|
| REST | Síncrono | Cliente → API de Pedidos, cajero → API y Caja, administración → Estadísticas | `docs/adr/ADR-001-rest.md` |
| Kafka | Asíncrono | API → cocina, caja y estadísticas con `pedido.creado`. Los cambios de estado viajan entre servicios por `pedido.estado`, que también activa a facturación | `docs/adr/ADR-002-kafka.md` |
| gRPC | Síncrono | Facturación → Caja (`ConfirmarPago`) cuando recibe `PAGO/PAGADO`, antes de emitir la factura | `docs/adr/ADR-003-grpc.md` |
| WebSocket | Asíncrono, con conexión persistente | Notificaciones → cliente, para los cambios de estado y el aviso de pedido listo | `docs/adr/ADR-004-websockets.md` |

La consigna pide REST y dos mecanismos más, y nosotros implementamos cuatro. Por qué elegimos estos se explica en `docs/adr/ADR-005-seleccion.md`.

Además preparamos un informe general del proyecto, con la arquitectura, los mecanismos y los resultados de las pruebas, en `docs/informe/informe-campusbite.pdf`.

## Estructura

| Carpeta | Contenido |
|---|---|
| `backend/api_rest/` | API de Pedidos (REST, puerto 8000) |
| `backend/kafka/` | Capa Kafka común: productor, consumidor base, eventos y simuladores |
| `backend/cocina/` | Cocina, que consume `pedido.creado` y publica la preparación |
| `backend/caja/` | Caja, con REST en el 8001 y servidor gRPC en el 50051 |
| `backend/facturacion/` | Facturación, que es el cliente gRPC |
| `backend/grpc/` | Cliente y servidor gRPC de Caja |
| `backend/websockets/` | Servidor de notificaciones por WebSocket en el 8765 |
| `backend/estadisticas/` | Estadísticas de ventas por REST en el 8002 |
| `contracts/` | `pedido.schema.json` y `grpc/caja.proto` |
| `docker-compose.yml` | Todo el sistema: Kafka, PostgreSQL, los seis servicios y el proxy |
| `proxy/` | Plantilla de configuración de Nginx |
| `db/` | `init.sql` con las tablas de pedidos |
| `docs/despliegue/` | Inventario de servicios, diagrama de despliegue y análisis de escalabilidad |
| `docs/pruebas/docker/` | Evidencias de la dockerización |
| `docs/contratos.md` | Contrato de comunicación entre servicios |
| `docs/arquitectura/` | C4 nivel 1, escenarios de calidad y mapa de microservicios |
| `docs/adr/` | Decisiones de arquitectura |
| `docs/pruebas/` | Pruebas de comportamiento con resultados reales y sus evidencias |
| `docs/bitacora-ia.md` | Bitácora de uso de IA de la Práctica 02 |
| `docs/bitacora-ia-dockerizacion.md` | Bitácora de uso de IA de la dockerización |
| `docs/informe/` | Informe general en PDF y su código LaTeX |

## Requisitos

- Docker Desktop con Docker Compose v2
- Para correr las pruebas automáticas sin Docker: Python 3.12 o superior y las dependencias de `requirements.txt`

## Cómo ejecutar

Desde la raíz del repositorio, en PowerShell:

```powershell
Copy-Item .env.example .env
docker compose up -d --build --wait
```

`--wait` termina cuando todos los servicios están sanos. La primera vez tarda unos minutos porque descarga las imágenes.

| Qué | Dirección |
|---|---|
| Página del estudiante | `http://localhost:8080` |
| API de Pedidos | `http://localhost:8080/api/menu`, con Swagger en `/api/docs` |
| Caja | `http://localhost:8080/caja/pagos/{idPedido}` |
| Estadísticas | `http://localhost:8080/estadisticas` |

Es el único puerto abierto. Kafka, PostgreSQL y los servicios solo se alcanzan dentro de la red de Docker (ADR-007D).

Comandos útiles:

```powershell
docker compose ps                         # estado y salud de cada contenedor
docker compose logs -f cocina             # logs de un servicio
docker compose down                       # apaga, pero conserva pedidos y eventos
docker compose down -v                    # apaga y borra los volúmenes
```

Los puertos, la clave de la base y el número de réplicas de la API y de Cocina se cambian en `.env`. Después de cambiar algo, se vuelve a ejecutar `docker compose up -d`.

Ejecutar los servicios uno por uno sin Docker corresponde a la configuración de la Práctica 02.

## Cómo probar

### Instalación para las pruebas (una sola vez)

Desde la raíz del repositorio.

macOS / Linux:
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Windows (PowerShell):
```powershell
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

### Pruebas

Pruebas de la Práctica 02 (se corren sin Docker, con los servicios en `localhost`):

| Mecanismo | Prueba | Cómo ejecutarla |
|---|---|---|
| REST | Pedido duplicado y Kafka caído (`docs/pruebas/prueba-rest.md`) | `.venv/bin/python -m backend.api_rest.pruebas.prueba_idempotencia` |
| Kafka | Consumidor de Cocina detenido (`docs/pruebas/prueba-kafka.md`) | Se detiene Cocina, se crea un pedido y se vuelve a levantar |
| gRPC | Caja no disponible y pago repetido (`docs/pruebas/prueba-grpc.md`) | Los pasos están en el documento de la prueba |
| WebSocket | Cliente desconectado y reconectado (`docs/pruebas/prueba-websockets.md`) | `.venv/bin/python -m backend.websockets.prueba_reconexion --espera 15` |
| Integración | Flujo completo con los cuatro mecanismos (`docs/pruebas/integracion.md`) | Con Kafka y los seis servicios en marcha: `.venv/bin/python -m backend.api_rest.pruebas.prueba_flujo_completo` |

Pruebas de la dockerización:

| Evidencia | Qué muestra |
|---|---|
| [Evidencia 1](docs/pruebas/docker/evidencia-1-api-escalada-en-memoria.md) | Dos réplicas de la API sin base de datos dan respuestas distintas |
| [Evidencia 2](docs/pruebas/docker/evidencia-2-persistencia.md) | Los pedidos sobreviven a `down` y `up` |
| [Evidencia 3](docs/pruebas/docker/evidencia-3-servicios-internos.md) | Desde fuera solo responde el 8080 |
| [Evidencia 4](docs/pruebas/docker/evidencia-4-caida-durante-creacion.md) | Qué pasa si se cae un contenedor mientras se crean pedidos |

Las capturas y salidas están en `docs/evidencias/FASE N/`, donde `N` es el número de la fase. También están la [validación de la dockerización](docs/pruebas/docker/validacion-dockerizacion.md) y el [análisis de escalabilidad](docs/despliegue/analisis-escalabilidad.md).

Las pruebas automatizadas de todo el repositorio no necesitan Kafka ni los servicios en marcha.
```bash
.venv/bin/python -m pytest -q
```

## Equipo

| Integrante | Responsabilidad | Servicios |
|---|---|---|
| 1 · David | REST y contrato del pedido | API de Pedidos, contrato, arquitectura |
| 2 · Caro | Kafka y mensajería asíncrona | Kafka, Cocina, Estadísticas |
| 3 · Dome | gRPC y comunicación interna | Caja, Facturación |
| 4 · Cinthy | WebSockets y notificaciones | Notificaciones, cliente web |
