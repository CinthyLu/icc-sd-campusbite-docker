# Diagrama de despliegue

> Redactado con IA, verificado y comprobado por Cinthya Catalina Ramón Morocho.

El diagrama está en Mermaid. GitHub y VS Code (con la extensión *Markdown Preview Mermaid Support*) lo dibujan solos. La misma imagen está en `diagrama-despliegue.png` para el informe.

```mermaid
flowchart LR
    usuario["Navegador del estudiante<br/>o del cajero"]

    subgraph maquina["Computadora con Docker Desktop"]
        direction LR
        puerto(["localhost:8080"])

        subgraph publica["Red publica"]
            proxy["proxy<br/>nginx:1.27.3-alpine"]
        end

        subgraph interna["Red interna (internal: true)"]
            direction TB
            api1["api-1<br/>:8000"]
            api2["api-2<br/>:8000"]
            notif["notificaciones<br/>:8765"]
            caja["caja<br/>:8001 REST · :50051 gRPC"]
            estad["estadisticas<br/>:8002"]
            fact["facturacion"]
            coc["cocina ×3"]
            kafka[("kafka :9092<br/>3 particiones")]
            db[("db<br/>postgres:16.4 :5432")]
        end

        vpg[["volumen pg-datos"]]
        vkafka[["volumen kafka-datos"]]
    end

    usuario -- "HTTP y WebSocket" --> puerto --> proxy
    proxy -- "/api/" --> api1 & api2
    proxy -- "/ws" --> notif
    proxy -- "/caja/" --> caja
    proxy -- "/estadisticas" --> estad

    api1 & api2 -- SQL --> db
    api1 & api2 -- "pedido.creado" --> kafka
    kafka -- "pedido.creado" --> coc & caja & estad
    coc & caja & fact -- "pedido.estado" --> kafka
    kafka -- "pedido.estado" --> api1 & api2 & notif & estad & fact
    fact -- "gRPC ConfirmarPago" --> caja

    db --- vpg
    kafka --- vkafka
```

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
