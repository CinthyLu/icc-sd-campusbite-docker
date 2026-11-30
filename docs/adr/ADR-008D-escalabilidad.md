# ADR-008D: Qué servicios se replican

> Redactado con IA, verificado y comprobado por Cinthya Catalina Ramón Morocho.

- **Estado:** Propuesto
- **Fecha:** 2026-11-29
- **Responsable:** Cinthya Catalina Ramón Morocho
- **Escenarios de calidad relacionados:** 4 (rendimiento) y 1 (disponibilidad)

## Contexto

La guía pide escalar al menos un servicio y justificar por qué los demás sí o no se pueden escalar. Con Compose basta con `deploy.replicas` o `--scale`, pero que un contenedor arranque varias veces no significa que el servicio funcione bien con varias copias.

Dos cosas deciden si un servicio se puede replicar:

- **Estado en memoria.** Si cada copia guarda sus propios datos, cada una responde algo distinto.
- **Cómo lee de Kafka.** Las réplicas de un servicio comparten el `group.id`, así que Kafka reparte las 3 particiones entre ellas y cada evento lo lee una sola. Eso reparte trabajo, pero no sirve si cada réplica necesita ver todos los eventos.

## Decisión

| Servicio | Réplicas | Variable |
|---|---|---|
| API REST | 2 | `API_REPLICAS` |
| Cocina | 3 | `COCINA_REPLICAS` |
| Notificaciones, Estadísticas, Caja, Facturación | 1 | — |
| Kafka, PostgreSQL | 1 | — |

## Alternativas consideradas

| Alternativa | Motivo por el que no fue seleccionada |
|---|---|
| **Escalar solo la API** | Cumple la guía, pero el cuello de botella real es Cocina: 10 segundos por pedido, uno detrás de otro |
| **Cocina con más de 3 réplicas** | `pedido.creado` tiene 3 particiones. La cuarta réplica se queda sin partición y no hace nada |
| **Escalar Notificaciones con el mismo grupo** | Cada réplica recibe solo parte de los eventos y la mitad de las páginas se quedan sin avisos. Se probó |
| **Darle a cada réplica de Notificaciones su propio grupo** | Funcionaría, pero cambia cómo se arma el `group.id`, que es código nuevo |
| **Escalar Caja** | Los cobros están en memoria y Facturación la llama por gRPC. Una réplica respondería `404` a un pago que registró la otra |
| **Kubernetes o Docker Swarm** | La guía pide Docker Compose |

## Justificación

- **API:** desde el ADR-006D su estado está en PostgreSQL, así que cualquier réplica atiende cualquier petición. Dos réplicas además dan disponibilidad: si se cae una, el proxy usa la otra.
- **Cocina:** no guarda estado, y cada réplica toma una partición. Como la clave del evento es el `idPedido`, todos los eventos de un pedido los procesa la misma réplica y el orden se mantiene.
- **Los demás:** guardan estado en memoria o necesitan ver todos los eventos. Replicarlos da respuestas distintas según qué copia conteste.

## Consecuencias

### Positivas

- Con 3 cocinas, 9 pedidos quedaron `LISTO` en unos 35 segundos en lugar de 90.
- Si se cae una réplica de la API, los pedidos siguen entrando.
- El número de réplicas se cambia en el `.env`, sin tocar el compose.

### Negativas y riesgos

- **Cuando cambia el número de cocinas, Kafka reparte de nuevo las particiones.** Durante ese reparto, que en la prueba tardó cerca de un minuto, una réplica puede quedarse sin trabajo.
- **Notificaciones, Estadísticas y Caja siguen siendo puntos únicos.** Si se caen, `restart` las levanta, pero mientras tanto no atienden.
- **Escalar Cocina más allá de 3** exige aumentar particiones, y eso cambia qué partición le toca a cada `idPedido`.

## Validación

- `docs/despliegue/analisis-escalabilidad.md`, con las pruebas de Cocina ×3, Notificaciones ×2 y Estadísticas ×2.
- Evidencia 1 (API escalada sin base de datos) y Evidencia 2 (con base de datos).
- Evidencia 4, experimento A.
