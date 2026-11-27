# Bitácora de uso de IA: Práctica de Dockerización

Los archivos hechos con apoyo de IA llevan al inicio la marca `Hecho con IA, verificado y comprobado por` y el nombre de quien lo revisó.

| # | Integrante y fecha | Herramienta | Consulta | Respuesta (resumen) | Acción del equipo | Validación |
|---|---|---|---|---|---|---|
| 1 | Cinthya Catalina Ramón Morocho / 28-nov-2026 | Claude (Anthropic) | Con base en la guía de la práctica, el material de clase y la documentación de la Práctica 02, elaborar un plan que divida la práctica en fases y reparta las responsabilidades entre las dos integrantes (texto de la consulta redactado en formato formal a partir de la conversación original) | Propuso nueve fases, el reparto de tareas según lo que cada una hizo en la Práctica 02, un cronograma y la lista de entregables | | |

## Fase 5 — Base de datos y persistencia

- **Responsable:** Doménica Uyunkar.
- **Herramienta utilizada:** ChatGPT.
- **Propósito:** Apoyo en la implementación y validación de PostgreSQL, configuración de volúmenes persistentes y ejecución de pruebas de integración.
- **Asistencia recibida:** Explicación de las clases de persistencia, comandos de Docker Compose, consultas SQL y solicitudes HTTP para evaluar la idempotencia y consistencia entre réplicas.
- **Validación:** Ejecución de los comandos en el entorno local y recopilación de capturas de pantalla como evidencia.
- **Incidencias:** Se presentó un error de sintaxis en PowerShell al introducir un resultado JSON como comando. Se identificó que no correspondía a un fallo de la aplicación ni de PostgreSQL.
## Fase 6 — Healthchecks y recuperación automática

- **Responsable:** Doménica Uyunkar.
- **Herramienta utilizada:** ChatGPT.
- **Propósito:** Apoyo en la configuración y validación de los mecanismos de disponibilidad y recuperación automática.
- **Asistencia recibida:** Explicación de las políticas de reinicio, configuración del healthcheck de Caja y comandos para simular la finalización de los procesos de Cocina y API REST.
- **Validación:** Se comprobó que los contadores de reinicio de Cocina y API aumentaron de 0 a 1 y que los servicios se recuperaron correctamente.
- **Incidencias:** Inicialmente, Cocina no tenía una política de reinicio configurada. Se incorporó `restart: unless-stopped` y se verificó su funcionamiento mediante pruebas locales.