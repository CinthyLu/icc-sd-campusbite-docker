# Diagrama de despliegue

> Redactado con IA, verificado y comprobado por Cinthya Catalina Ramón Morocho.

El diagrama se hizo en draw.io y la imagen está en `diagrama-despliegue.png`. 


## Cómo leerlo

- Solo el proxy publica un puerto en la computadora (`8080`). Los números con `:` dentro de la red interna son puertos que solo existen entre contenedores.
- El proxy está en las dos redes. Los demás solo en `interna`, que no tiene salida.
- Las flechas hacia y desde Kafka son asíncronas. REST, WebSocket, SQL y gRPC son síncronas.
- Los dos volúmenes son lo único que sobrevive a `docker compose down`. Se borran con `down -v`.
- `kafka-init` no aparece porque solo crea los tópicos al arrancar y termina.

## Réplicas

| Servicio | Réplicas | Dónde se cambia |
|---|---|---|
| api | 2 | `API_REPLICAS` en `.env` |
| cocina | 3 | `COCINA_REPLICAS` en `.env` |
| Los demás | 1 | — |

El porqué está en el ADR-008D.
