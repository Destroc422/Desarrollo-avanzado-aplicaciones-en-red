"""Contrato mínimo ilustrativo: no sustituye al servicio real de CitaSalud.

El enunciado no suministra su implementación. Este ejemplo explicita un
contrato para poder ejecutar las correcciones de la suite de forma autónoma.
"""

from collections.abc import Callable, MutableMapping
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import uuid4


class Notificador(Protocol):
    def enviar(self, telefono: str, mensaje: str) -> bool:
        """Devuelve True cuando el proveedor acepta el mensaje."""
        ...


@dataclass
class Cita:
    id: str
    documento: str
    inicio: datetime
    telefono: str
    cancelada: bool = False


class Agenda:
    def __init__(
        self,
        citas: MutableMapping[str, Cita],
        reloj: Callable[[], datetime],
        notificador: Notificador,
    ) -> None:
        self.citas = citas
        self.reloj = reloj
        self.notificador = notificador

    def agendar_cita(self, documento: str, inicio: datetime, telefono: str) -> str:
        if inicio.tzinfo is None or inicio.utcoffset() is None:
            raise ValueError("La fecha debe incluir zona horaria")
        if inicio <= self.reloj():
            raise ValueError("La cita debe ser futura")
        cita_id = uuid4().hex
        self.citas[cita_id] = Cita(cita_id, documento, inicio, telefono)
        return cita_id

    def cancelar_cita(self, cita_id: str) -> bool:
        cita = self.citas.get(cita_id)
        if cita is None or cita.cancelada:
            return False
        cita.cancelada = True
        return True

    def enviar_recordatorio(self, cita_id: str) -> bool:
        cita = self.citas[cita_id]
        if cita.cancelada:
            return False
        mensaje = f"Cita programada para {cita.inicio.isoformat()}"
        return self.notificador.enviar(cita.telefono, mensaje)
