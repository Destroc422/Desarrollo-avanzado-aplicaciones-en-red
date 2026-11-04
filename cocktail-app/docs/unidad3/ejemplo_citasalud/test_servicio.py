"""Pruebas independientes del contrato pedagógico descrito en README.md."""

from datetime import datetime, timedelta, timezone
from unittest.mock import create_autospec

import pytest

from .servicio import Agenda, Notificador


@pytest.fixture
def ahora():
    """Reloj fijo: la suite no depende de la fecha del equipo."""
    return datetime(2026, 11, 4, 15, 0, tzinfo=timezone.utc)


@pytest.fixture
def datos_cita(ahora):
    return {
        "documento": "1098765432",
        "inicio": ahora + timedelta(days=1),
        "telefono": "3001234567",
    }


@pytest.fixture
def notificador():
    doble = create_autospec(Notificador, instance=True, spec_set=True)
    doble.enviar.return_value = True
    return doble


@pytest.fixture
def agenda(ahora, notificador):
    """Almacén nuevo por prueba, eliminado aunque falle una aserción."""
    almacen = {}
    servicio = Agenda(almacen, reloj=lambda: ahora, notificador=notificador)
    try:
        yield servicio
    finally:
        almacen.clear()


def test_agendar_guarda_los_datos_de_la_cita(agenda, datos_cita, notificador):
    cita_id = agenda.agendar_cita(**datos_cita)

    assert cita_id
    assert set(agenda.citas) == {cita_id}
    cita = agenda.citas[cita_id]
    assert cita.documento == datos_cita["documento"]
    assert cita.inicio == datos_cita["inicio"]
    assert cita.telefono == datos_cita["telefono"]
    assert cita.cancelada is False
    notificador.enviar.assert_not_called()


def test_cancelar_modifica_solo_la_cita_indicada(agenda, datos_cita, notificador):
    objetivo = agenda.agendar_cita(**datos_cita)
    otra = agenda.agendar_cita(**{**datos_cita, "documento": "1000000001"})

    assert agenda.cancelar_cita(objetivo) is True
    assert agenda.citas[objetivo].cancelada is True
    assert agenda.citas[otra].cancelada is False
    assert agenda.cancelar_cita(objetivo) is False
    notificador.enviar.assert_not_called()


def test_recordatorio_envia_al_telefono_de_su_cita(agenda, datos_cita, notificador):
    cita_id = agenda.agendar_cita(**datos_cita)

    resultado = agenda.enviar_recordatorio(cita_id)

    assert resultado is True
    notificador.enviar.assert_called_once_with(
        datos_cita["telefono"],
        f"Cita programada para {datos_cita['inicio'].isoformat()}",
    )
    assert agenda.citas[cita_id].cancelada is False


def test_cita_cancelada_no_envia_recordatorio(agenda, datos_cita, notificador):
    cita_id = agenda.agendar_cita(**datos_cita)
    agenda.cancelar_cita(cita_id)

    assert agenda.enviar_recordatorio(cita_id) is False
    notificador.enviar.assert_not_called()


def test_recordatorio_propaga_rechazo_del_proveedor(agenda, datos_cita, notificador):
    notificador.enviar.return_value = False
    cita_id = agenda.agendar_cita(**datos_cita)

    assert agenda.enviar_recordatorio(cita_id) is False
    notificador.enviar.assert_called_once_with(
        datos_cita["telefono"],
        f"Cita programada para {datos_cita['inicio'].isoformat()}",
    )


@pytest.mark.parametrize("desfase", [timedelta(seconds=-1), timedelta(0)])
def test_rechaza_citas_que_no_son_futuras(agenda, datos_cita, ahora, desfase):
    with pytest.raises(ValueError, match="La cita debe ser futura"):
        agenda.agendar_cita(**{**datos_cita, "inicio": ahora + desfase})

    assert agenda.citas == {}
