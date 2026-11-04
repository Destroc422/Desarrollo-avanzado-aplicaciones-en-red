# Automatización de pruebas en el proyecto El Grillo

Taller práctico de la Unidad 3

Proyecto integrador Estanco y Coctelería El Grillo

Informe del taller práctico · 4 de noviembre de 2026

Este trabajo aplica la automatización al flujo de pedidos de El Grillo para comprobar sus validaciones, el acceso y el cálculo del total. Se implementaron seis casos que generan doce ejecuciones nuevas. La suite reúne 32 pruebas del proyecto y siete del ejemplo de CitaSalud; las 39 aprobaron en tres ciclos consecutivos.

El informe justifica la selección de casos y herramientas, estima el retorno de la inversión y presenta los resultados. El código y las salidas de consola del repositorio permiten comprobar el desarrollo de las siete actividades.

## Actividad 1 Ficha tecnológica de automatización

| Campo | Datos del proyecto |
| --- | --- |
| Tipo de aplicación | Aplicación web con interfaz React y API REST FastAPI bajo /api/v1. |
| Lenguajes y frameworks de prueba | Python 3.14.7, con unittest y pytest 8.4.2; JavaScript y Jest para componentes React. |
| Versiones observadas | FastAPI 0.142.0, SQLAlchemy 2.1.1, Pydantic 2.13.5, requests 2.34.2 y Uvicorn 0.54.0. Son versiones instaladas; las dependencias conservan rangos. |
| Interfaces automatizables | Validadores Pydantic, servicios y repositorios Python; endpoints HTTP de catálogo, sesión y pedidos; componentes y navegación web. |
| Dependencias externas | TheCocktailDB y Wompi requieren dobles al probar sus integraciones de forma aislada. El flujo verificado usa pago contra entrega y no contacta proveedores. |
| Entorno de prueba | Windows, backend/venv, SQLite temporal y Uvicorn local con puerto de prueba. GitHub Actions está configurado; las mediciones son locales. |
| Pruebas previas medidas | 14 de backend y 6 de React. Todas aprobadas. Tiempo de proceso: 3,437 s + 6,188 s = 9,625 s. Tiempo interno informado por unittest: 0,468 s; por Jest: 3,171 s. |

La línea base consta en evidencias/baseline-1.txt y baseline-summary.json. El tiempo de proceso incluye arranque y carga de módulos; por eso supera el tiempo interno de cada framework.

Supuesto S1. Los casos CP01 a CP08 se reconstruyeron a partir del proyecto. Sus identificadores y prioridades deberán contrastarse con el inventario del taller anterior.

Supuesto S2. Las calificaciones de frecuencia, riesgo, estabilidad y costo son valoraciones de este taller. Los tiempos del análisis económico son estimaciones de planificación.

<!-- pagebreak -->

## Actividad 2 Relación de conceptos

| Concepto | Letra | Correspondencia |
| --- | --- | --- |
| 1 JUnit | c | Framework de pruebas para Java; utiliza anotaciones como @Test y @BeforeEach. |
| 2 pytest | d | Framework de Python con fixtures y parametrización mediante @pytest.mark.parametrize. |
| 3 Selenium | a | Automatización del navegador mediante WebDriver en varios lenguajes y navegadores. |
| 4 Postman y Newman | e | Diseño de pruebas de API y ejecución de colecciones desde consola e integración continua. |
| 5 Cypress | b | Pruebas web de extremo a extremo con ejecución y depuración visual en el navegador. |
| 6 Pirámide de automatización | f | Muchas pruebas unitarias, menos de integración y pocas de interfaz. |

Las correspondencias se contrastaron con la documentación oficial [1 a 5]. Cypress también permite probar componentes y API, además de los recorridos de extremo a extremo.

## Actividad 3 Selección de los casos de prueba

La selección utiliza el índice de automatización IA = F + R + E − C, con valores de 1 a 5. F representa la frecuencia; R, el riesgo; E, la estabilidad, y C, el costo de automatizar y mantener. La prioridad alta equivale a R = 5; la media, a 3, y la baja, a 1.

La regla recomienda automatizar con IA ≥ 8, evaluar entre 4 y 7 y mantener manual con IA ≤ 3. La exploración y la usabilidad se conservan manuales.

| ID y caso | F | R | E | C | IA | Decisión |
| --- | --- | --- | --- | --- | --- | --- |
| CP01 Cantidades de 0, 1, 30 y 31 unidades | 5 | 5 | 5 | 1 | 14 | Automatizar |
| CP02 Carrito vacío | 5 | 5 | 5 | 1 | 14 | Automatizar |
| CP03 Dirección de 4, 5, 250 y 251 caracteres | 5 | 3 | 5 | 1 | 12 | Automatizar |
| CP04 Servicios adicionales duplicados | 4 | 3 | 5 | 1 | 11 | Automatizar |
| CP05 Crear pedido y calcular total en servidor | 5 | 5 | 5 | 3 | 12 | Automatizar |
| CP06 Crear pedido sin sesión | 5 | 5 | 5 | 2 | 13 | Automatizar |
| CP07 Usabilidad del carrito en móvil | 3 | 3 | 2 | 5 | 3 | Manual |
| CP08 Exploración de catálogo y recuperación | 2 | 3 | 1 | 5 | 1 | Manual |

Procedimiento. CP01: 5 + 5 + 5 − 1 = 14; CP02: 5 + 5 + 5 − 1 = 14; CP03: 5 + 3 + 5 − 1 = 12; CP04: 4 + 3 + 5 − 1 = 11. CP05: 5 + 5 + 5 − 3 = 12; CP06: 5 + 5 + 5 − 2 = 13; CP07: 3 + 3 + 2 − 5 = 3; CP08: 2 + 3 + 1 − 5 = 1.

<!-- pagebreak -->

### Razones para automatizar o mantener la prueba manual

**CP01.** Los valores 0, 1, 30 y 31 cubren los límites permitidos de 1 a 30 y sus vecinos exteriores. La regla es estable y se verifica sin dependencias externas, por lo que conviene repetirla en cada regresión.

**CP02.** Un carrito vacío no debe convertirse en pedido. Pydantic debe rechazar items vacío y señalar ese campo como origen del error. La comprobación es estable y no requiere base de datos.

**CP03.** Las cuatro longitudes comprueban el rango de 5 a 250 caracteres. El riesgo es medio porque validar el formato evita entradas inválidas, aunque una entrega también exige revisar el contenido de la dirección.

**CP04.** Un adicional repetido vuelve ambigua la solicitud y podría causar un cobro duplicado. El validador unique_addons expresa una regla estable, comprobable con una lista repetida y de bajo costo.

**CP05.** La prueba envía dos unidades de 25.000 COP, un adicional de 5.000 COP y un total alterado de 1 COP. Exige respuesta 201, desglose de 55.000 COP y persistencia del cálculo del servidor. El riesgo económico justifica preparar autenticación y base temporal.

**CP06.** Una solicitud sin sesión debe devolver 401 y dejar vacía la tabla de pedidos. La base nueva por prueba permite comprobar de forma independiente esta restricción de acceso de riesgo alto.

**CP07.** La usabilidad del carrito móvil requiere observar si una persona comprende los productos, los costos y la entrega. Se mantiene manual porque depende de la experiencia de uso, de acuerdo con el índice y el taller.

**CP08.** La exploración busca problemas todavía sin un resultado esperado definido mediante búsquedas, filtros y recuperación ante situaciones inesperadas. Se mantiene manual; los defectos reproducibles podrán convertirse después en pruebas automatizadas.

## Actividad 4 Pirámide y selección de herramientas

### Distribución de los casos seleccionados

| Nivel | Casos | Número | Porcentaje |
| --- | --- | --- | --- |
| Unitarias | CP01 CP02 CP03 CP04 | 4 | 66,67 % |
| Integración y API | CP05 CP06 | 2 | 33,33 % |
| Interfaz y E2E | Ninguno en esta implementación | 0 | 0,00 % |
| Total automatizado | CP01 a CP06 | 6 | 100,00 % |

Porcentaje = casos del nivel ÷ 6 × 100. La distribución sigue la base amplia de la pirámide; para completarla faltan pocos recorridos E2E de compra. La API satisface el nivel superior del taller. Por ejecuciones, hay 10 unitarias de 12 = 83,33 % y 2 API de 12 = 16,67 %. Las seis pruebas React previas son de componentes con API simulada.

<!-- pagebreak -->

### Matriz de decisión ponderada

La matriz compara cuatro herramientas para los validadores Python y la API de pedidos. Las notas, de 1 a 5, expresan una conveniencia estimada para este proyecto. Los pesos priorizan compatibilidad e integración continua.

| Criterio | Peso | pytest | Newman | Cypress | Selenium |
| --- | --- | --- | --- | --- | --- |
| Compatibilidad con las tecnologías del proyecto | 25 % | 5 | 4 | 5 | 4 |
| Integración con CI | 20 % | 5 | 5 | 5 | 5 |
| Facilidad de aprendizaje estimada | 15 % | 4 | 4 | 3 | 3 |
| Cobertura de las pruebas unitarias y API | 15 % | 5 | 2 | 3 | 3 |
| Mantenibilidad para este equipo | 15 % | 5 | 3 | 3 | 3 |
| Costo de ejecución local sin servicio alojado | 10 % | 5 | 5 | 5 | 5 |
| Total de pesos | 100 % | | | | |
| Puntaje ponderado sobre 5 | | 4,85 | 3,85 | 4,10 | 3,85 |

Se calcula S = Σ(peso × nota) ÷ 100, usando pesos expresados como enteros porcentuales.

pytest: (25×5 + 20×5 + 15×4 + 15×5 + 15×5 + 10×5) ÷ 100 = (125+100+60+75+75+50) ÷ 100 = 4,85.

Newman: (25×4 + 20×5 + 15×4 + 15×2 + 15×3 + 10×5) ÷ 100 = 385 ÷ 100 = 3,85.

Cypress: (25×5 + 20×5 + 15×3 + 15×3 + 15×3 + 10×5) ÷ 100 = 410 ÷ 100 = 4,10.

Selenium: (25×4 + 20×5 + 15×3 + 15×3 + 15×3 + 10×5) ÷ 100 = 385 ÷ 100 = 3,85.

pytest ejecuta Python y admite unittest; Cypress encaja con JavaScript y React; Newman ejecuta colecciones HTTP desde Node, y Selenium controla navegadores desde Python. Aprendizaje y mantenimiento presuponen familiaridad con las tecnologías del proyecto. El costo se refiere al ejecutor local, sin servicios alojados ni funciones comerciales adicionales [1 a 5].

### Herramienta elegida por nivel

Pruebas unitarias. Se elige pytest por sus parámetros, fixtures y compatibilidad con unittest. JUnit se descarta porque el backend no usa Java. Las otras candidatas se orientan a HTTP o al navegador y son menos directas para verificar validadores Python.

Integración y API. pytest con requests permite comprobar HTTP real, JSON y persistencia. Newman facilitaría compartir colecciones, pero exigiría otro formato y preparación de datos. Selenium y Cypress añaden preparación de navegador que el contrato HTTP de esta entrega no requiere.

Interfaz. Los componentes conservan Jest. Se propone Cypress para futuros recorridos E2E por su afinidad con React y su depuración visual. Selenium sería una alternativa para ampliar navegadores o escribir las pruebas en Python [2, 4].

<!-- pagebreak -->

## Actividad 5 Pruebas manuales y retorno de inversión

| Escenario | Tipo | Decisión | Justificación |
| --- | --- | --- | --- |
| CP01 Cantidades en los límites | Unitaria de contrato | Automatizada | Cuatro entradas deterministas cubren la regla de 1 a 30. |
| CP04 Adicional repetido | Unitaria de validación | Automatizada | Evita solicitudes ambiguas con una aserción estable. |
| CP05 Pedido con total confiable | Integración API | Automatizada | Verifica cálculo de 55.000 COP y persistencia ante total falso. |
| CP06 Pedido sin sesión | Integración de acceso | Automatizada | Exige 401 y ausencia de escritura en cada regresión. |
| CP07 Comprensión del carrito móvil | Usabilidad | Manual | Requiere observar a personas y valorar claridad y facilidad. |
| CP08 Navegación y recuperación no guionada | Exploratoria | Manual | Busca comportamientos todavía no convertidos en casos repetibles. |

### Punto de equilibrio del flujo de creación de pedido

El cálculo de CP05 comprende preparar datos, crear el pedido y verificarlo. Los valores son minutos de trabajo estimados como supuesto S3, pendientes de contrastar con tiempos reales.

| Variable | Valor | Procedencia y composición |
| --- | --- | --- |
| C_auto | 180 min | Estimación inicial: diseño 60 + fixture HTTP y datos 75 + aserciones 30 + documentación 15. |
| C_man | 8 min por ciclo | Estimación: preparar 3 + ejecutar 2 + verificar 2 + registrar 1. |
| C_aut | 1 min por ciclo | Estimación amortizada: ejecución 0,1 + revisión y mantenimiento 0,9. Incluye trabajo humano; no equivale al tiempo del runner. |
| Ciclos previstos | 60 | Supuesto S4: tres regresiones semanales durante veinte semanas. |

N* = C_auto ÷ (C_man − C_aut) = 180 ÷ (8 − 1) = 25,714 ciclos. La inversión se recuperaría desde el ciclo 26. Este ahorro requiere que C_aut sea menor que C_man; con costos iguales o mayores, la repetición no compensaría la inversión inicial.

Para los 60 ciclos previstos, la ejecución manual costaría 60 × 8 = 480 min. La alternativa automatizada costaría 180 + 60 × 1 = 240 min. La diferencia sería de 240 min, equivalentes a cuatro horas. Calculado sobre el costo automatizado total, el retorno estimado es 240 ÷ 240 × 100 = 100 %.

Con 60 ciclos se supera el equilibrio de 26 y conviene automatizar este flujo de riesgo alto. En solo 10 ciclos, el costo manual sería 80 min y el automatizado 190 min. Si C_aut subiera a 3 min, N* = 180 ÷ (8 − 3) = 36 y el ahorro en 60 ciclos sería 120 min.

<!-- pagebreak -->

## Actividad 6 Implementación de la suite

### Trazabilidad entre selección y código

Los seis casos implementados obtuvieron IA ≥ 8. Las cuatro funciones unitarias verifican el esquema de entrada sin usar red ni base de datos. Las dos pruebas API recorren la solicitud HTTP, la autenticación, el servicio y el repositorio hasta SQLite temporal.

| Caso | Archivo dentro de backend/tests/unit3 | Comportamiento y ejecuciones |
| --- | --- | --- |
| CP01 | test_order_validation.py | test_cp01_quantity_boundaries; 0 y 31 rechazados, 1 y 30 admitidos; 4 ejecuciones. |
| CP02 | test_order_validation.py | test_cp02_empty_cart_is_rejected; error items y tipo too_short; 1 ejecución. |
| CP03 | test_order_validation.py | test_cp03_address_boundaries; 4 y 251 rechazados, 5 y 250 admitidos; 4 ejecuciones. |
| CP04 | test_order_validation.py | test_cp04_duplicate_addons_are_rejected; error de addon_ids; 1 ejecución. |
| CP05 | test_orders_http.py | test_cp05_create_order_uses_catalog_prices; 201, desglose, 55.000 COP y fila persistida; 1 ejecución. |
| CP06 | test_orders_http.py | test_cp06_order_requires_session_and_does_not_write; 401, detalle de sesión y tabla vacía; 1 ejecución. |

order_payload entrega datos nuevos por caso y parámetro. order_http crea SQLite independiente, prepara cliente, producto y adicional, sustituye get_db e inicia Uvicorn en un puerto disponible. Una señal Event confirma el arranque en un máximo de diez segundos; cada solicitud tiene cinco segundos de espera. La sincronización depende de una condición observable.

El bloque finally cierra la sesión HTTP y el socket, detiene el servidor, espera su hilo, restaura get_db y libera el motor. Antes de importar app.main, el ejecutor asigna DATABASE_URL y UPLOAD_DIR temporales porque la aplicación aplica migraciones al crearse. Usa JWT de prueba y pago contra entrega para mantener el aislamiento.

### Preparación y comando único

Preparación inicial desde la raíz de cocktail-app, usando el entorno virtual del backend y Node.js instalado:

```powershell
backend/venv/Scripts/python.exe -m pip install -r backend/requirements-test.txt
npm --prefix frontend ci
```

Ejecución completa después de instalar las dependencias:

```powershell
python scripts/run_unit3.py
```

El script usa backend/venv si existe o el Python que lo invocó. Ejecuta las tres etapas, guarda la consola y obtiene los conteos de JUnit XML y JSON de Jest. Ante un fallo devuelve un código de error. Las dependencias se instalan previamente. En .github/workflows/ci.yml, pytest y CitaSalud se incorporan al trabajo de backend; frontend conserva sus comprobaciones. La verificación reportada es local.

<!-- pagebreak -->

### Resultados medidos y evidencia

La suite completa se verificó el 4 de noviembre de 2026 mediante python scripts/run_unit3.py --repeat 3. Cada ciclo comenzó con procesos y datos temporales nuevos. La tabla recoge la duración de cada proceso, incluido el arranque.

| Etapa | Pruebas por ciclo | Ciclo 1 | Ciclo 2 | Ciclo 3 |
| --- | --- | --- | --- | --- |
| Backend existente y nuevo | 26 | 5,052 s | 4,343 s | 4,512 s |
| React existente | 6 | 5,090 s | 4,538 s | 4,436 s |
| Ejemplo CitaSalud | 7 | 1,083 s | 1,253 s | 1,056 s |
| Total | 39 | 11,225 s | 10,134 s | 10,004 s |

Las 39 pruebas aprobaron en los tres ciclos, para un total de 117 resultados satisfactorios. El proyecto aporta 32 pruebas, incluidas las 12 nuevas, y el ejemplo pedagógico aporta siete ejecuciones. El promedio de las duraciones acumuladas por ciclo fue (11,225 + 10,134 + 10,004) ÷ 3 = 10,588 s.

Extracto literal del ciclo 1 de evidencias/suite-1.txt:

```text
======================== 26 passed, 1 warning in 2.99s ========================
Test Suites: 2 passed, 2 total
Tests:       6 passed, 6 total
============================== 7 passed in 0.22s ==============================
RESULT: PASS; 39 tests; cycle 1
```

La consola está en evidencias/suite-1.txt, suite-2.txt y suite-3.txt; los conteos y tiempos, en evidencias/suite-summary.json. La advertencia corresponde a httpx con TestClient en las pruebas existentes; los casos nuevos usan requests. No hubo fallos, errores ni omisiones.

La inestabilidad observada fue 0 ÷ 39 × 100 = 0 % en el conjunto y 0 ÷ 32 × 100 = 0 % en el proyecto. Ningún caso alternó entre aprobación y fallo sin cambios de código. Los tres ciclos, sin reintentos, ofrecen una primera referencia de estabilidad que deberá ampliarse con el uso.

### Registro de cambios y uso de inteligencia artificial

La implementación y las evidencias están en el commit local 890a60a9fa7ee33d3663e378538a1776a5243b43, rama codex/taller-unidad3-automatizacion. Su mensaje es «test: automatizar casos de pedidos y diagnostico de Unidad 3» y se revisa con git show 890a60a9. La documentación queda en commits posteriores.

El [enlace al commit de implementación](https://github.com/Destroc422/Desarrollo-avanzado-aplicaciones-en-red/commit/890a60a9fa7ee33d3663e378538a1776a5243b43) será accesible al publicar la rama en GitHub. Al preparar este informe, los commits permanecen locales.

Se utilizó Codex para analizar el proyecto y preparar casos, fixtures, pruebas y documentación. El código se contrastó con el contrato de pedidos y sus aserciones; se ejecutaron las 20 pruebas previas, las 12 nuevas y tres ciclos de 39 resultados. CitaSalud también aprobó siete ejecuciones en orden inverso. Los cálculos y supuestos quedan explícitos para su revisión.

<!-- pagebreak -->

## Actividad 7 Diagnóstico de una suite defectuosa

### Problemas de diseño y ejecución

| Problema identificado | Clasificación | Riesgo generado |
| --- | --- | --- |
| cita_id es global e inicia en None | Estado compartido | La cancelación necesita datos dejados por otra prueba y falla al ejecutarse sola. |
| test_1 y test_2 intentan imponer orden | Dependencia entre pruebas | Un orden diferente, la selección individual o la ejecución paralela cambian el resultado. |
| test_1 solo imprime el identificador | Falta de aserción | La prueba puede aprobar aunque no se cree una cita o el ID sea inválido. |
| Documento y fecha se reutilizan sin limpieza | Datos frágiles y residuos | Las citas pueden colisionar y las ejecuciones siguientes heredan reservas anteriores. |
| Fecha fija sin reloj ni zona controlados | Dependencia temporal | La fecha deja de ser futura o se interpreta en otra zona horaria. |
| time.sleep(10) | Espera fija | Desperdicia tiempo cuando el proceso es rápido y no garantiza disponibilidad cuando es lento. |
| enviar_recordatorio no se importa | Resolución de nombres | Un NameError impide comprobar el recordatorio. |
| Envío sin sustituir al proveedor | Dependencia externa | Red, credenciales o cuotas producen fallos ajenos al código y posibles mensajes reales. |
| assert resultado solo comprueba un valor verdadero | Aserción insuficiente | Un valor verdadero puede corresponder a otro destinatario o contenido incorrecto. |
| No se comprueba el vínculo cita teléfono | Cobertura incompleta | Podría enviarse un recordatorio de una cita a otra persona. |

### Contrato de la suite corregida

El contrato del ejemplo establece que Agenda.agendar_cita recibe documento, fecha con zona y teléfono, guarda la cita y devuelve su ID. cancelar_cita devuelve True al cancelar una cita activa y False si no existe o ya está cancelada. enviar_recordatorio obtiene el teléfono por el ID de la cita y envía solo si permanece activa.

ejemplo_citasalud/servicio.py y ejemplo_citasalud/test_servicio.py contienen el servicio y la suite. Esta implementación pedagógica permite ejecutar las correcciones. Su aplicación a CitaSalud real requeriría adaptar importaciones y firmas.

Las fixtures de alcance de función proporcionan un almacén nuevo, un reloj fijo y un doble del proveedor por prueba. Los datos ficticios pueden reutilizarse sin compartir estado. Las citas se calculan a partir del reloj controlado, por lo que la suite no caduca con la fecha del equipo.

<!-- pagebreak -->

### Fixtures y doble del servicio externo

Las fixtures preparan y limpian los datos en cada ejecución [1]. El doble se crea con create_autospec y spec_set para respetar el contrato Notificador y la firma de enviar. El bloque finally vacía el almacén aunque falle una aserción. Con esta preparación, las pruebas no necesitan red ni esperas fijas.

```python
from datetime import datetime, timedelta, timezone
from unittest.mock import create_autospec
import pytest
from .servicio import Agenda, Notificador

@pytest.fixture
def ahora():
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
    almacen = {}
    servicio = Agenda(almacen, reloj=lambda: ahora,
                      notificador=notificador)
    try:
        yield servicio
    finally:
        almacen.clear()
```

Las comprobaciones del doble permiten revisar el destinatario, el contenido y la respuesta que el servicio recibe del proveedor. La entrega efectiva de un SMS y el comportamiento de un planificador asíncrono requieren pruebas de integración adicionales.

Además de los tres casos originales, la suite comprueba que una cita cancelada no genere un recordatorio, que se propague el rechazo del proveedor y que se rechacen fechas pasadas o presentes. Son seis funciones y siete ejecuciones, debido a la parametrización del último caso.

Comando del ejemplo desde la raíz del proyecto:

```powershell
backend/venv/Scripts/python.exe -m pytest docs/unidad3/ejemplo_citasalud -v
```

<!-- pagebreak -->

### Reescritura de los tres casos iniciales

Cada caso crea la cita que necesita. Por eso, la cancelación y el recordatorio pueden probarse de manera individual o en un orden distinto. Las aserciones revisan los datos guardados y los efectos de cada operación.

```python
def test_agendar_guarda_los_datos_de_la_cita(
    agenda, datos_cita, notificador
):
    cita_id = agenda.agendar_cita(**datos_cita)
    assert cita_id
    assert set(agenda.citas) == {cita_id}
    cita = agenda.citas[cita_id]
    assert cita.documento == datos_cita["documento"]
    assert cita.inicio == datos_cita["inicio"]
    assert cita.telefono == datos_cita["telefono"]
    assert cita.cancelada is False
    notificador.enviar.assert_not_called()

def test_cancelar_modifica_solo_la_cita_indicada(
    agenda, datos_cita, notificador
):
    objetivo = agenda.agendar_cita(**datos_cita)
    otra = agenda.agendar_cita(
        **{**datos_cita, "documento": "1000000001"}
    )
    assert agenda.cancelar_cita(objetivo) is True
    assert agenda.citas[objetivo].cancelada is True
    assert agenda.citas[otra].cancelada is False
    assert agenda.cancelar_cita(objetivo) is False
    notificador.enviar.assert_not_called()

def test_recordatorio_envia_al_telefono_de_su_cita(
    agenda, datos_cita, notificador
):
    cita_id = agenda.agendar_cita(**datos_cita)
    resultado = agenda.enviar_recordatorio(cita_id)
    assert resultado is True
    notificador.enviar.assert_called_once_with(
        datos_cita["telefono"],
        f"Cita programada para {datos_cita['inicio'].isoformat()}",
    )
    assert agenda.citas[cita_id].cancelada is False
```

<!-- pagebreak -->

## Referencias y archivos de la entrega

Las fuentes oficiales se consultaron el 4 de noviembre de 2026 para contrastar las capacidades de las herramientas. Los puntajes de la matriz, las prioridades y los costos corresponden a las valoraciones y supuestos de este taller.

1. pytest. [Uso de fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) y [parametrización de pruebas](https://docs.pytest.org/en/stable/how-to/parametrize.html).

2. Selenium. [Documentación de WebDriver](https://www.selenium.dev/documentation/webdriver/).

3. Postman. [Instalación y ejecución de Newman](https://learning.postman.com/docs/collections/using-newman-cli/installing-running-newman).

4. Cypress. [Tipos de pruebas](https://docs.cypress.io/app/core-concepts/testing-types).

5. JUnit. [Guía de referencia y plataforma JVM](https://docs.junit.org/6.1.3/overview.html).

Los casos se basan en backend/app/schemas/order.py, backend/app/services/orders.py y backend/app/routes/orders.py. Las pruebas previas están en backend/tests y frontend/src. README.md y docs/CONTRATO_PEDIDOS.md describen las tecnologías y el flujo de pedidos.

| Archivo o carpeta | Propósito |
| --- | --- |
| docs/unidad3/Taller_Unidad_3_Informe_Profesional.docx | Informe editable con el desarrollo de las siete actividades. |
| docs/unidad3/ENTREGA.md | Versión de texto del mismo desarrollo. |
| backend/tests/unit3/ | Cuatro funciones unitarias, dos API y fixtures compartidas. |
| scripts/run_unit3.py | Ejecución única, aislamiento y registro de resultados. |
| docs/unidad3/evidencias/ | Consola completa de línea base y tres ciclos, más resúmenes JSON. |
| docs/unidad3/ejemplo_citasalud/ | Contrato pedagógico, pruebas corregidas y diagnóstico detallado. |
| backend/requirements-test.txt | Dependencias de pruebas, con pytest y requests. |
| .github/workflows/ci.yml | Integración de las nuevas pruebas en el job backend. |

Estos archivos permiten relacionar cada caso seleccionado con su implementación y su resultado. El inventario propuesto y las estimaciones económicas pueden ajustarse al trabajo previo y a los tiempos que el equipo registre durante el mantenimiento de la suite.
