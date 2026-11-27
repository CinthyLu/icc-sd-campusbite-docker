# Validación de la preparación y construcción de imágenes Docker

> Hecho con IA, verificado y comprobado por Doménica Uyunkar.

## Fase 2. Configuración de variables de entorno y comunicación gRPC

### Pruebas automáticas

Después de modificar los archivos `caja_server.py` y `caja_client.py`, se ejecutaron las pruebas automáticas mediante el comando `python -m pytest -q`, obteniendo 62 pruebas aprobadas, siete subpruebas aprobadas y ninguna prueba fallida.

![Pruebas automáticas](../../evidencias/FASE%202/fase2_01_pruebas_automaticas.png)

### Disponibilidad de Docker

Se verificó el funcionamiento de Docker Desktop y el despliegue de la infraestructura de Kafka necesaria para realizar las pruebas de integración del sistema CampusBite.

![Docker Desktop](../../evidencias/FASE%202/fase2_02_docker_desktop.png)

![Estado de los contenedores](../../evidencias/FASE%202/fase2_03_contenedores.png)

### Configuración dinámica del puerto gRPC

Se incorporaron las variables de entorno `CAJA_GRPC_PUERTO` y `CAJA_GRPC_DESTINO` para permitir la configuración dinámica de la comunicación entre los servicios.

Inicialmente, se comprobó la comunicación utilizando el puerto predeterminado 50051. Posteriormente, se utilizó el puerto 50052 sin realizar modificaciones adicionales en el código fuente.

![Cambio del puerto de Caja](../../evidencias/FASE%202/fase2_04_caja_cambio_puerto.png)

### Comunicación de Facturación con Kafka

Se comprobó la conexión del servicio de Facturación con Kafka como parte de las pruebas de integración del sistema.

![Facturación y Kafka](../../evidencias/FASE%202/fase2_05_facturacion_kafka.png)

### Validación de la comunicación gRPC

Se realizó una solicitud gRPC utilizando un identificador de pedido inexistente. La respuesta `NO_ENCONTRADO` permitió comprobar que la comunicación entre el cliente y el servidor se estableció correctamente.

![Comunicación gRPC](../../evidencias/FASE%202/fase2_06_comunicacion_grpc.png)

Adicionalmente, se ejecutó la prueba del flujo completo del sistema, obteniendo correctamente la preparación, pago, facturación y entrega del pedido. La consulta final se realizó a los 8.7 segundos.

## Fase 3. Construcción y optimización de imágenes Docker

Se construyeron las imágenes correspondientes a los servicios de Caja, Facturación y Cocina utilizando la imagen base `python:3.14.0-slim`.

| Servicio | Tiempo de construcción observado |
|---|---:|
| Caja | 43.2 segundos |
| Facturación | 1.8 segundos |
| Cocina | 1.4 segundos |

Mediante el comando `whoami`, se verificó que los tres servicios utilizan el usuario `app`, evitando la ejecución con privilegios root. Adicionalmente, se comprobó que el usuario del servicio de Caja posee el identificador UID 10001.

### Reutilización de capas

Para comprobar la optimización de las capas de Docker, se incorporó temporalmente una línea en blanco en el archivo `backend/caja/main.py` y se reconstruyó la imagen.

Las instrucciones `WORKDIR`, `COPY requirements.txt` y `RUN pip install` reutilizaron las capas almacenadas en caché, mientras que las capas correspondientes al código fuente y las instrucciones posteriores fueron reconstruidas.

El cambio temporal fue revertido después de finalizar la prueba.

[Registro de construcción y reutilización de caché](../../evidencias/FASE%203/fase3_cache_caja.txt)

## Conclusión

Las pruebas permitieron comprobar la configuración dinámica de gRPC, la construcción de las imágenes Docker, la ejecución mediante usuarios sin privilegios root y la reutilización de capas para optimizar los tiempos de construcción.