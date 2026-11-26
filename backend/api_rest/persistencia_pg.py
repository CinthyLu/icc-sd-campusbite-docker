# Hecho con IA, verificado y comprobado por Doménica Uyunkar
import uuid

import psycopg
from psycopg.types.json import Jsonb

from .idempotencia import EN_CURSO, EN_PROCESO, LIBERADA, NUEVA, REPETIDA, REUTILIZADA, Reserva
from .repositorio import (
    APLICADO, COMBINACIONES_VALIDAS, DESCONOCIDO, DUPLICADO, INVALIDO, ORDEN, SIN_CAMBIO,
)


class RepositorioPedidosPg:
    def __init__(self, url):
        self._url = url

    def _guardar(self, con, pedido):
        con.execute(
            "INSERT INTO pedidos (id_pedido, datos) VALUES (%s, %s) "
            "ON CONFLICT (id_pedido) DO UPDATE SET datos = EXCLUDED.datos",
            (pedido["idPedido"], Jsonb(pedido)),
        )

    def guardar(self, pedido):
        with psycopg.connect(self._url) as con:
            self._guardar(con, pedido)

    def eliminar(self, id_pedido):
        with psycopg.connect(self._url) as con:
            con.execute("DELETE FROM pedidos WHERE id_pedido = %s", (id_pedido,))

    def obtener(self, id_pedido):
        with psycopg.connect(self._url) as con:
            fila = con.execute("SELECT datos FROM pedidos WHERE id_pedido = %s", (id_pedido,)).fetchone()
        return fila[0] if fila else None

    def marcar_entregado(self, id_pedido):
        with psycopg.connect(self._url) as con:
            fila = con.execute(
                "UPDATE pedidos SET datos = jsonb_set(datos, '{entregado}', 'true') "
                "WHERE id_pedido = %s RETURNING datos",
                (id_pedido,),
            ).fetchone()
        return fila[0] if fila else None

    def aplicar_evento(self, evento):
        if not isinstance(evento, dict):
            return INVALIDO
        id_evento = evento.get("idEvento")
        id_pedido = evento.get("idPedido")
        combinacion = (evento.get("tipo"), evento.get("estado"), evento.get("origen"))
        if not id_evento or not id_pedido or combinacion not in COMBINACIONES_VALIDAS:
            return INVALIDO
        with psycopg.connect(self._url) as con:
            nuevo = con.execute(
                "INSERT INTO eventos_procesados (id_evento) VALUES (%s) "
                "ON CONFLICT DO NOTHING RETURNING id_evento",
                (id_evento,),
            ).fetchone()
            if nuevo is None:
                return DUPLICADO
            fila = con.execute(
                "SELECT datos FROM pedidos WHERE id_pedido = %s FOR UPDATE", (id_pedido,)
            ).fetchone()
            if fila is None:
                return DESCONOCIDO
            pedido = fila[0]
            tipo, estado, _ = combinacion
            if tipo == "ENTREGA":
                if pedido["entregado"]:
                    return SIN_CAMBIO
                pedido["entregado"] = True
            else:
                campo, orden = ORDEN[tipo]
                if orden[estado] <= orden[pedido[campo]]:
                    return SIN_CAMBIO
                pedido[campo] = estado
            self._guardar(con, pedido)
            return APLICADO


class RegistroIdempotenciaPg:
    def __init__(self, url, vencimiento_s):
        self._url = url
        self._vencimiento_s = vencimiento_s

    def reservar(self, clave, huella):
        token = str(uuid.uuid4())
        id_nuevo = str(uuid.uuid4())
        with psycopg.connect(self._url) as con:
            creada = con.execute(
                "INSERT INTO claves_idempotencia (clave, estado, huella, token, id_pedido) "
                "VALUES (%s, %s, %s, %s, %s) ON CONFLICT DO NOTHING RETURNING clave",
                (clave, EN_PROCESO, huella, token, id_nuevo),
            ).fetchone()
            if creada:
                return Reserva(NUEVA, token=token, id_pedido=id_nuevo)

            estado, huella_guardada, id_pedido, respuesta, vencida = con.execute(
                "SELECT estado, huella, id_pedido, respuesta, now() - creada > make_interval(secs => %s) "
                "FROM claves_idempotencia WHERE clave = %s FOR UPDATE",
                (self._vencimiento_s, clave),
            ).fetchone()
            if estado == EN_PROCESO and vencida:
                estado = LIBERADA
            if estado == LIBERADA:
                if huella_guardada != huella:
                    id_pedido = id_nuevo
                con.execute(
                    "UPDATE claves_idempotencia SET estado = %s, huella = %s, token = %s, "
                    "id_pedido = %s, respuesta = NULL, creada = now() WHERE clave = %s",
                    (EN_PROCESO, huella, token, id_pedido, clave),
                )
                return Reserva(NUEVA, token=token, id_pedido=id_pedido)
            if huella_guardada != huella:
                return Reserva(REUTILIZADA)
            if estado == EN_PROCESO:
                return Reserva(EN_CURSO)
            return Reserva(REPETIDA, respuesta=respuesta)

    def completar(self, clave, token, respuesta):
        with psycopg.connect(self._url) as con:
            con.execute(
                "UPDATE claves_idempotencia SET estado = 'COMPLETADA', respuesta = %s "
                "WHERE clave = %s AND token = %s",
                (Jsonb(respuesta), clave, token),
            )

    def liberar(self, clave, token):
        with psycopg.connect(self._url) as con:
            con.execute(
                "UPDATE claves_idempotencia SET estado = %s "
                "WHERE clave = %s AND token = %s AND estado = %s",
                (LIBERADA, clave, token, EN_PROCESO),
            )

    def estado(self, clave):
        with psycopg.connect(self._url) as con:
            fila = con.execute("SELECT estado FROM claves_idempotencia WHERE clave = %s", (clave,)).fetchone()
        return fila[0] if fila else None
