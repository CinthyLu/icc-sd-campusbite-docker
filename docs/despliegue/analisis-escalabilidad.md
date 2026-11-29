# Análisis de escalabilidad por servicio

> Redactado con IA, verificado y comprobado por Cinthya Catalina Ramón Morocho.

La guía pide justificar qué servicios se pueden escalar y cuáles no. Para cada uno se revisaron tres cosas: si guarda estado en memoria, cómo lee de Kafka y cómo llega el tráfico desde el proxy.

## Resumen

| Servicio | ¿Escala? | Réplicas razonables | Motivo principal |
|---|---|---|---|
| API REST | Sí | 2 o más | El estado está en PostgreSQL |
| Cocina | Sí | Hasta 3 | No guarda estado. El tope son las 3 particiones de `pedido.creado` |
| Notificaciones | No, sin cambios | 1 | Cada réplica recibe solo parte de los eventos |
| Estadísticas | No, sin cambios | 1 | Cada réplica cuenta solo una parte de los pedidos |
| Caja | No, sin cambios | 1 | Los cobros están en memoria y Facturación la llama por gRPC |
| Facturación | No hace falta | 1 | Su trabajo es corto y depende de Caja |
| Kafka, PostgreSQL | Fuera del alcance | 1 | Escalarlos es montar un clúster, que la guía no pide |

## Cómo reparte Kafka el trabajo

Todas las réplicas de un servicio comparten el mismo `group.id` (está fijo en `backend/kafka/config.py`). Kafka le da a cada réplica una parte de las particiones del tópico y cada evento lo lee **una sola réplica**. Los tópicos `pedido.creado` y `pedido.estado` tienen 3 particiones y la clave es el `idPedido`, así que todos los eventos de un pedido caen en la misma partición.

Esto sirve para repartir trabajo, pero no para servicios que necesitan ver todos los eventos.

## Servicio por servicio

### API REST
Desde la Fase 5 los pedidos, las claves de idempotencia y los eventos aplicados están en PostgreSQL. Cualquier réplica puede atender cualquier petición y el proxy las reparte con `upstream`. Las réplicas también comparten el grupo `api` en `pedido.estado`: cada una aplica una parte de los cambios de estado, pero como escriben en la misma base, todas ven el resultado. La Evidencia 1 muestra lo que pasaba antes de esto.

### Notificaciones
Cada réplica tiene sus propias conexiones WebSocket y solo recibe los eventos de sus particiones. Si la página de un estudiante está conectada a la réplica 1 y su pedido cae en una partición de la réplica 2, nunca le llega el aviso. Para escalarla habría que darle a cada réplica su propio grupo (todas leen todo y cada una avisa a sus clientes) o pasar los avisos por algo compartido como Redis. Las dos cosas son código nuevo.

### Estadísticas
Los totales están en memoria y cada réplica cuenta solo los pedidos de sus particiones. El proxy le pregunta a una u otra y el número cambia según a cuál llegue.

### Caja
Los cobros están en un diccionario en memoria. Si un pago lo registra la réplica 1, la réplica 2 responde `404` al consultarlo. Además Facturación llama a Caja por gRPC para confirmar el pago, y esa llamada puede llegar a la réplica que no tiene el cobro.

### Facturación
No guarda nada que se comparta y solo factura los pedidos pagados, así que técnicamente podría tener varias réplicas. No tiene sentido mientras Caja tenga una sola, porque todas terminarían esperando al mismo servidor gRPC.

### Cocina
No guarda estado y cada pedido tarda `COCINA_DEMORA_S` segundos (10 por defecto) en una sola réplica, uno detrás de otro. Es el cuello de botella cuando llegan muchos pedidos juntos y el que más gana al escalar. El límite son 3 réplicas porque `pedido.creado` tiene 3 particiones: una cuarta réplica se quedaría sin partición y sin trabajo. Si hiciera falta más, primero habría que aumentar las particiones.

## Pruebas hechas al preparar la fase

```powershell
docker compose up -d --scale cocina=3 --wait
docker compose exec kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group cocina
```

- **Cocina ×3:** con una cola de unos 70 pedidos, cada réplica quedó con una partición y pasaron a salir 3 pedidos cada 10 segundos en lugar de 1. El reparto de particiones tardó cerca de un minuto, porque Kafka espera a que la réplica que ya estaba trabajando termine el pedido que tenía.
- **Notificaciones ×2:** se abrieron 6 páginas y cada una creó un pedido. 3 recibieron todos los avisos (`PENDIENTE`, `EN_PREPARACION`, `LISTO`) y 3 no recibieron ninguno.
- **Estadísticas ×2:** con 6 pedidos creados, `GET /estadisticas` respondió unas veces `pedidosRecibidos: 2` y otras `6`.

Un detalle del proxy: Nginx busca las IP de `notificaciones`, `caja` y `estadisticas` al arrancar. Si se escalan después, hay que reiniciar el proxy (`docker compose restart proxy`) para que vea las réplicas nuevas.
