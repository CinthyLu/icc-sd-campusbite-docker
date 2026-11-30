# Evidencia 3: un servicio interno no responde desde fuera

> Redactado con IA, verificado y comprobado por Cinthya Catalina Ramón Morocho.

**Requisito de la guía:** "que un servicio interno no responde desde fuera" y "la base de datos y los servicios internos no son accesibles desde fuera".
**Escenarios de calidad relacionados:** 6 (interoperabilidad, porque el único contrato expuesto es el del proxy) y 1 (disponibilidad, porque el broker ya no queda al alcance de cualquiera).

## Situación

Solo el servicio `proxy` tiene `ports` en el compose. Todos los demás están en la red `interna`, marcada como `internal: true`. En la Práctica 02, Kafka publicaba el 9092 en la máquina y cada servicio se abría en su propio puerto.

## Qué se esperaba

Que desde la computadora solo respondiera el puerto del proxy, y que desde dentro de la red de Docker los servicios sí respondieran.

## Procedimiento

1. Con el sistema levantado, ver qué contenedores publican puertos:
   ```powershell
   docker compose ps
   ```
2. Desde la computadora, probar cada puerto:
   ```powershell
   foreach ($p in 5432, 8000, 8001, 8002, 8765, 9092, 50051, 8080) {
     $ok = (Test-NetConnection localhost -Port $p -WarningAction SilentlyContinue).TcpTestSucceeded
     "$p -> $ok"
   }
   ```
3. Desde dentro de la red, el mismo servicio sí responde:
   ```powershell
   docker compose exec proxy wget -qO- http://api:8000/menu
   docker compose exec api python -c "import socket; socket.create_connection(('db', 5432), 3); print('db alcanzable')"
   ```
4. Ver qué redes tiene cada contenedor:
   ```powershell
   docker network inspect campusbite_interna --format "{{range .Containers}}{{.Name}} {{end}}"
   docker network inspect campusbite_publica --format "{{range .Containers}}{{.Name}} {{end}}"
   ```

## Resultado obtenido

**Paso 1.** Solo el proxy tiene un puerto publicado (`0.0.0.0:8080->80/tcp`). Los demás muestran el puerto solo como `8000/tcp`, `5432/tcp`, etc., es decir, expuesto dentro de Docker pero no en la computadora.

![docker compose ps](../../evidencias/FASE%206/Fase6_01_docker_ps.png)

**Paso 2.** Desde la computadora, todos los puertos internos están cerrados y solo responde el 8080.

![Puertos desde la computadora](../../evidencias/FASE%206/Fase6_02_puertos.png)

**Paso 3.** Desde dentro de la red, el proxy obtiene el menú llamando a `api:8000`, y la API abre una conexión con `db:5432`.

![Pruebas desde la red interna](../../evidencias/FASE%206/Fase6_03_red.png)

**Paso 4.** Todos los contenedores están en la red `interna` y solo el proxy está también en `publica`.

![Contenedores en cada red](../../evidencias/FASE%206/Fase6_04_Contenedores_red.png)

## Explicación

- `ports` es lo único que abre un puerto en la computadora. `EXPOSE` en un Dockerfile solo lo documenta. Por eso `docker compose ps` muestra `8000/tcp` en la API (expuesto dentro de Docker) pero no `0.0.0.0:8000->8000/tcp` (publicado).
- La red `interna` tiene `internal: true`: Docker no le da salida al exterior ni la conecta con la computadora. El proxy está en las dos redes y es el único puente.
- Desde dentro, los servicios se encuentran por nombre (`api`, `db`) gracias al DNS interno de Docker. Por eso el paso 3 funciona aunque el paso 2 falle.
- Comparado con la Práctica 02, hay un cambio importante: antes cualquier persona en la misma red Wi-Fi podía conectarse a Kafka en el 9092 y publicar eventos falsos. Ahora no.

## Resultado de la prueba hecha al preparar la fase

Al preparar esta fase se hizo la misma prueba y salió así: desde fuera, los puertos 5432, 8000, 8001, 8002, 8765, 9092 y 50051 estaban cerrados, y solo el 8080 estaba abierto. Desde el proxy, `wget http://api:8000/menu` devolvió el menú, y desde la API se pudo abrir una conexión a `db:5432`. La evidencia que se entrega es la que obtengan en su computadora.
