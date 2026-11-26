### Implementación y validación de PostgreSQL

Durante la fase 5 se incorporó PostgreSQL como mecanismo de almacenamiento compartido para las réplicas de la API REST del sistema CampusBite.

Se implementaron las clases `RepositorioPedidosPg` y `RegistroIdempotenciaPg`, utilizando la variable de entorno `DATABASE_URL` para seleccionar el mecanismo de persistencia. Adicionalmente, se configuraron los volúmenes `pg-datos` y `kafka-datos` para conservar los datos de PostgreSQL y los eventos de Kafka independientemente del ciclo de vida de los contenedores.

### Evidencia 1. Despliegue de los contenedores

Se realizó el despliegue de los servicios mediante Docker Compose, incorporando PostgreSQL a la infraestructura existente.

![Contenedores con PostgreSQL](../../evidencias/FASE%205/fase5_03_contenedores_postgresql.png)

### Evidencia 2. Tablas de PostgreSQL

Se realizó la consulta de las tablas correspondientes al almacenamiento de pedidos, claves de idempotencia y eventos procesados mediante el cliente `psql`.

![Tablas de PostgreSQL](../../evidencias/FASE%205/fase5_04_tablas_postgresql.png)

### Evidencia 3. Volúmenes persistentes

Se verificó la configuración de los volúmenes destinados al almacenamiento de los datos de PostgreSQL y Kafka.

![Volúmenes Docker](../../evidencias/FASE%205/fase5_05_volumenes.png)

### Evidencia 4. Idempotencia

Se ejecutaron solicitudes HTTP utilizando una misma clave de idempotencia, con la finalidad de comprobar que las solicitudes repetidas no generen pedidos duplicados.

![Prueba de idempotencia](../../evidencias/FASE%205/fase5_06_idempotencia.png)

### Evidencia 5. Consistencia entre réplicas

Se realizaron consultas mediante el proxy Nginx para evaluar la disponibilidad del pedido desde las dos réplicas de la API REST, utilizando PostgreSQL como almacenamiento compartido.

![Consistencia entre réplicas](../../evidencias/FASE%205/fase5_07_consistencia_replicas.png)

### Evidencia 6. Procesamiento del pago

Se ejecutó una solicitud al servicio de Caja para comprobar la integración del procesamiento de pagos con la nueva infraestructura.

![Procesamiento del pago](../../evidencias/FASE%205/fase5_08_pago.png)

### Conclusión

La incorporación de PostgreSQL permite centralizar el almacenamiento de pedidos y claves de idempotencia, solucionando a nivel de diseño la limitación del almacenamiento independiente en memoria de cada réplica.

La persistencia definitiva debe comprobarse mediante la consulta del mismo pedido después de eliminar y recrear los contenedores, conservando los volúmenes de Docker.

Se mantiene como limitación el almacenamiento en memoria del servicio de Caja, aspecto que será documentado en el ADR-006.


### Resultado final de la prueba de persistencia

Durante las pruebas de integración se realizaron cuatro solicitudes POST utilizando la misma clave de idempotencia. Se obtuvo una respuesta HTTP 201 y tres respuestas HTTP 200, todas asociadas al pedido `fa9f7aa3-5c37-48b6-aba2-23f6734ac5a3`.

Las solicitudes fueron distribuidas entre las réplicas de la API REST con direcciones internas 172.20.0.10 y 172.20.0.8. Ambas réplicas permitieron consultar el mismo pedido, obteniendo respuestas HTTP 200.

Posteriormente, se realizó el pago mediante tarjeta por un valor de $2.50, se verificó la facturación y se completó la entrega del pedido.

Se ejecutó el comando `docker compose down` para eliminar los contenedores sin eliminar los volúmenes persistentes. A continuación, se levantó nuevamente la infraestructura mediante `docker compose up -d`.

La consulta posterior devolvió el mismo identificador de pedido y los siguientes estados:

| Atributo | Antes | Después |
|---|---|---|
| Preparación | LISTO | LISTO |
| Pago | PAGADO | PAGADO |
| Facturación | FACTURADO | FACTURADO |
| Entregado | true | true |

Los resultados demuestran que la incorporación de PostgreSQL permite mantener la consistencia entre las réplicas de la API REST y conservar los pedidos independientemente del ciclo de vida de los contenedores.