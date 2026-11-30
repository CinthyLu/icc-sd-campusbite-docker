# ADR-007D: Un solo punto de entrada con Nginx y una red interna

> Redactado con IA, verificado y comprobado por Cinthya Catalina Ramón Morocho.

- **Estado:** Propuesto
- **Fecha:** 2026-11-29
- **Responsable:** Cinthya Catalina Ramón Morocho
- **Escenarios de calidad relacionados:** 6 (interoperabilidad) y 1 (disponibilidad)

## Contexto

En la Práctica 02 cada servicio se abría en su propio puerto de la computadora (8000, 8001, 8002, 8765) y Kafka publicaba el 9092. La página tenía las direcciones escritas en el código. Esto traía tres problemas:

- Cualquier persona en la misma red Wi-Fi podía conectarse a Kafka y publicar eventos falsos.
- Con dos réplicas de la API no se puede publicar el mismo puerto dos veces.
- El cliente tenía que saber en qué puerto estaba cada servicio.

La guía pide que la base de datos y los servicios internos no sean accesibles desde fuera.

## Decisión

Se agregó un servicio `proxy` con `nginx:1.27.3-alpine`. Es el único que tiene `ports` en el compose, y publica `${PROXY_PUERTO}` (8080).

| Ruta | Va a |
|---|---|
| `/` | La página del estudiante (archivos estáticos) |
| `/api/` | Las réplicas de la API, con un `upstream` |
| `/ws` | Notificaciones, con las cabeceras `Upgrade` y `Connection` para WebSocket |
| `/caja/` | Caja |
| `/estadisticas` | Estadísticas |

gRPC no pasa por el proxy: solo Facturación lo usa, dentro de la red interna.

Hay dos redes. `interna` tiene `internal: true` y en ella están todos los servicios. `publica` solo tiene al proxy, que está en las dos y hace de puente.

La configuración de Nginx es una plantilla (`proxy/default.conf.template`). La imagen oficial reemplaza las variables al arrancar, así que los puertos salen del `.env` y no están escritos en el archivo. La página calcula las direcciones a partir de la URL con la que se abrió, así que funciona con cualquier puerto.

## Alternativas consideradas

| Alternativa | Motivo por el que no fue seleccionada |
|---|---|
| **Publicar el puerto de cada servicio**, como en la Práctica 02 | Deja expuestos los servicios internos y no permite dos réplicas en el mismo puerto |
| **Traefik** | Descubre los contenedores solo, pero necesita acceso al socket de Docker y etiquetas en cada servicio. Para cinco rutas, Nginx es más simple de explicar |
| **Que la API haga de puerta de entrada** | Mezcla la lógica de pedidos con el enrutamiento, y la API no sabe manejar WebSocket hacia otro servicio |
| **Una sola red sin `internal`** | Los servicios igual quedarían cerrados por no tener `ports`, pero tendrían salida a Internet sin necesitarla |

## Justificación

- Con un solo puerto abierto, la superficie de ataque es la del proxy. Kafka y PostgreSQL dejan de estar al alcance de la red.
- El `upstream` reparte entre las réplicas de la API, y si una no acepta la conexión prueba con la otra.
- El cliente usa una sola dirección. Cambiar un puerto interno no lo afecta.
- La cabecera `X-Upstream` muestra qué réplica respondió, lo que sirve para la Evidencia 1.

## Consecuencias

### Positivas

- Desde fuera solo responde el 8080 (Evidencia 3).
- Las réplicas de la API se reparten sin tocar el cliente.
- El proxy espera a que los servicios estén sanos antes de arrancar (Fase 6).

### Negativas y riesgos

- **El proxy es un punto único de falla.** Si se cae, nada responde desde fuera. Tiene `restart: unless-stopped`, pero hay unos segundos sin servicio.
- **Nginx busca las IP de los servicios al arrancar.** Si se escalan después, hay que reiniciarlo para que vea las réplicas nuevas.
- **Las conexiones WebSocket se cortan si se reinicia el proxy.** La página se reconecta sola a los 3 segundos (escenario 5).
- **No hay HTTPS.** Para la práctica no hace falta, pero en un despliegue real el proxy es donde iría el certificado.

## Validación

- Evidencia 3 (`docs/pruebas/docker/evidencia-3-servicios-internos.md`): los puertos 5432, 8000, 8001, 8002, 8765, 9092 y 50051 están cerrados desde la computadora y abiertos desde dentro de la red.
- Evidencia 1: la cabecera `X-Upstream` alterna entre las dos réplicas.
- Evidencia 4, experimento A: con una réplica caída, 20 de 20 pedidos respondieron `201`.
