# Lista de control de la entrega

> Redactado con IA, verificado y comprobado por Cinthya Catalina Ramón Morocho.

Se revisa el día de la entrega, en el repositorio ya clonado en una carpeta nueva.

## Entregables de la guía

| Entregable | Dónde está | Listo |
|---|---|---|
| Un Dockerfile por servicio | `backend/<servicio>/Dockerfile` (seis) | [ ] |
| `.dockerignore` | Raíz | [ ] |
| `docker-compose.yml` | Raíz | [ ] |
| `.env.example` sin claves reales | Raíz | [ ] |
| README con el comando de arranque | `README.md`, sección "Cómo ejecutar" | [ ] |
| Diagrama de despliegue | `docs/despliegue/diagrama-despliegue.md` y `.png` | [ ] |
| Tres ADR nuevos en estado Aceptado | `docs/adr/ADR-006D`, `ADR-007D` y `ADR-008D` | [ ] |
| Evidencia 1: API escalada en memoria | `docs/pruebas/docker/evidencia-1-...` con capturas o salida real | [ ] |
| Evidencia 2: persistencia | `docs/pruebas/docker/evidencia-2-...` con capturas o salida real | [ ] |
| Evidencia 3: servicios internos | `docs/pruebas/docker/evidencia-3-...` con capturas o salida real | [ ] |
| Evidencia 4: caída durante la creación | `docs/pruebas/docker/evidencia-4-...` con capturas o salida real | [ ] |
| Capturas | `docs/evidencias/FASE N/` | [ ] |
| Bitácora de IA con las columnas de acción y validación revisadas | `docs/bitacora-ia-dockerizacion.md` | [ ] |
| Commits de las dos | `git shortlog -sn` | [ ] |

## Comprobaciones

```powershell
git ls-files | Select-String "\.env$"          # no debe salir nada
git ls-files | Select-String "__pycache__"     # no debe salir nada
git shortlog -sn                               # deben aparecer las dos
docker compose down -v
docker compose up -d --build --wait            # todo healthy
```

- [ ] Ningún archivo dice "Propuesto" en `docs/adr/ADR-00[6-8]D*.md`.
- [ ] Cada LEEME de fase tiene las dos casillas de verificación con fecha (estos archivos no van al repositorio).
- [ ] El enlace del repositorio está subido en AVAC antes del lunes 30 a las 12:00.
