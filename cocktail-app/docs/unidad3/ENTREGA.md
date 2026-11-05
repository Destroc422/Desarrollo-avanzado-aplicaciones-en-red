# Automatización de pruebas en el proyecto El Grillo

Taller práctico de la Unidad 3

Proyecto integrador Estanco y Coctelería El Grillo

## Integrantes del proyecto

Jose Alejandro Quintero Cardenas

Juan Felipe Rojas Escalante

Wilder Esneider Zapasata

4 de noviembre de 2026

<!-- pagebreak -->

## Presentación

Para este taller elegí el flujo de pedidos de El Grillo. Me interesaba comprobar que la aplicación rechazara datos incorrectos, exigiera iniciar sesión y calculara el total con los precios del catálogo. Son reglas que afectan directamente a quien compra y conviene revisar cada vez que cambia el proyecto.

El trabajo añadió seis casos que, al probar distintas entradas, generan doce ejecuciones nuevas. En conjunto, las 32 pruebas del proyecto y las siete del ejemplo de CitaSalud aprobaron en cada uno de tres ciclos. A lo largo del informe explico cómo elegí los casos, qué herramientas resultaron convenientes y qué muestran estas comprobaciones.

## Actividad 1 Ficha tecnológica de automatización

| Campo | Datos del proyecto |
| --- | --- |
| Tipo de aplicación | Aplicación web con interfaz React y API REST construida con FastAPI, disponible bajo /api/v1. |
| Lenguajes y frameworks de prueba | Python 3.14.7, con unittest y pytest 8.4.2; JavaScript y Jest para componentes React. |
| Versiones observadas | FastAPI 0.142.0, SQLAlchemy 2.1.1, Pydantic 2.13.5, requests 2.34.2 y Uvicorn 0.54.0. Corresponden al entorno de la medición. |
| Interfaces automatizables | Validaciones y servicios Python, API de catálogo, sesión y pedidos, además de los componentes y la navegación web. |
| Dependencias externas | TheCocktailDB aporta recetas y Wompi interviene en los pagos. Para aislar esas integraciones se necesitan respuestas simuladas. Las pruebas del taller usan pago contra entrega. |
| Entorno de prueba | Windows, backend/venv, SQLite temporal y Uvicorn local con puerto de prueba. GitHub Actions está configurado; las mediciones son locales. |
| Pruebas previas medidas | 14 de backend y 6 de React. Todas aprobadas. Tiempo de proceso: 3,437 s + 6,188 s = 9,625 s. Tiempo interno informado por unittest: 0,468 s; por Jest: 3,171 s. |

Antes de ampliar las pruebas, revisé las 20 que ya existían. Sus resultados están en evidencias/baseline-1.txt y baseline-summary.json. El tiempo de proceso incluye el arranque y la carga de módulos; por eso es mayor que el tiempo interno de cada herramienta.

Supuesto S1. Para organizar el análisis reconstruí los casos CP01 a CP08 a partir del proyecto. Sus identificadores y prioridades deben contrastarse con el inventario del taller anterior.

Supuesto S2. Las calificaciones y los costos previstos son estimaciones de este taller. Los tiempos de ejecución reportados corresponden a las mediciones reales.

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

Contrasté estas relaciones con la documentación oficial [1 a 5]. Cypress también permite probar componentes y API, además de recorridos completos desde el navegador.

## Actividad 3 Selección de los casos de prueba

Para elegir los casos apliqué IA = F + R + E − C, con valores de 1 a 5: frecuencia (F), riesgo (R), estabilidad del requisito (E) y costo de automatización y mantenimiento (C). Para R utilicé alta = 5, media = 3 y baja = 1.

Seguí la regla de automatizar con IA ≥ 8, evaluar los resultados entre 4 y 7 y mantener manuales los casos con IA ≤ 3. La exploración y la usabilidad conservan su revisión manual.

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

### Cómo se tomaron las decisiones

En **CP01 y CP02** me concentré en entradas que la aplicación debe resolver siempre de la misma manera. Las cantidades 0, 1, 30 y 31 permiten comprobar el rango de 1 a 30, incluidos los valores que quedan justo por fuera. El carrito vacío debe rechazarse y señalar items como origen del error. Ambas reglas son estables y se prueban sin consultar la base de datos, por lo que resulta sencillo repetirlas después de un cambio.

Para **CP03 y CP04** también elegí pruebas unitarias. Las direcciones de 4, 5, 250 y 251 caracteres comprueban los límites del contrato, aunque su longitud por sí sola no garantiza que pueda hacerse una entrega. Por eso asigné riesgo medio a CP03. En CP04, repetir un adicional puede volver ambigua la solicitud o causar un cobro duplicado si se procesa dos veces. El validador unique_addons permite comprobar esta regla con poco esfuerzo; su riesgo se estimó medio.

En **CP05 y CP06** era necesario pasar por la API. CP05 envía dos unidades de 25.000 COP, un adicional de 5.000 COP y un total alterado de 1 COP. La respuesta debe ser 201 y conservar los 55.000 COP calculados por el servidor, tanto en el desglose como en la base de datos. CP06 comprueba que una petición sin sesión devuelva 401 y no guarde ningún pedido. El riesgo económico y el control de acceso justifican preparar una base temporal y autenticación de prueba.

Dejé **CP07 y CP08** como actividades manuales. Para valorar el carrito móvil hace falta observar si una persona entiende los productos, los costos y la entrega. La exploración, por su parte, busca problemas al combinar búsquedas, filtros y situaciones inesperadas que todavía no tienen un resultado esperado definido. Si aparece un defecto reproducible, podrá convertirse después en una prueba automática. Estas decisiones coinciden con los índices obtenidos y con el criterio del taller.

## Actividad 4 Pirámide y selección de herramientas

### Distribución de los casos seleccionados

| Nivel | Casos | Número | Porcentaje |
| --- | --- | --- | --- |
| Unitarias | CP01 CP02 CP03 CP04 | 4 | 66,67 % |
| Integración y API | CP05 CP06 | 2 | 33,33 % |
| Interfaz y E2E | Ninguno en esta implementación | 0 | 0,00 % |
| Total automatizado | CP01 a CP06 | 6 | 100,00 % |

Calculé cada porcentaje como casos del nivel ÷ 6 × 100. La selección concentra más pruebas en la base unitaria, como propone la pirámide. La API cubre el nivel superior del taller; para completar la estrategia faltan algunos recorridos de compra desde el navegador. Al contar los parámetros, las pruebas nuevas se reparten en 10 unitarias de 12 = 83,33 % y 2 API de 12 = 16,67 %. Las seis pruebas React previas evalúan componentes con respuestas de API simuladas.

<!-- pagebreak -->

### Matriz de decisión ponderada

Comparé cuatro herramientas según el trabajo que necesitaba resolver: validar entradas Python y probar la API de pedidos. Las notas van de 1 a 5 y reflejan una valoración para este proyecto. Di más peso a la compatibilidad y a la integración continua para aprovechar las tecnologías que ya utiliza la aplicación.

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

Las notas de compatibilidad se apoyan en las capacidades de cada herramienta: pytest admite Python y unittest; Cypress trabaja con JavaScript y React; Newman ejecuta colecciones HTTP desde Node, y Selenium controla navegadores desde Python [1 a 5]. Para aprendizaje y mantenimiento supuse familiaridad con las tecnologías actuales. El costo contempla la ejecución local, sin servicios alojados ni funciones comerciales adicionales.

### Herramienta elegida por nivel

Para las unitarias elegí pytest porque permite repetir un caso con distintas entradas y preparar sus datos mediante fixtures. También ejecuta las clases unittest existentes. JUnit exigiría trabajar con Java, que no forma parte del backend; las demás candidatas se orientan a HTTP o al navegador.

Para la API mantuve pytest y añadí requests. Así pude comprobar la respuesta HTTP y los datos guardados desde Python. Newman sería útil para compartir colecciones, aunque supondría mantener otro formato. Selenium y Cypress aportan más al trabajo de interfaz que a estas comprobaciones del contrato HTTP.

Los componentes continúan con Jest. Para futuros recorridos E2E considero conveniente Cypress por su relación con React y su depuración visual. Selenium queda como alternativa si se necesita ampliar los navegadores o escribir las pruebas en Python [2, 4].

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

Tomé CP05 para estimar cuándo se recuperaría el esfuerzo de automatizar. Los minutos de la tabla son estimaciones de planificación, identificadas como supuesto S3.

| Variable | Valor | Procedencia y composición |
| --- | --- | --- |
| C_auto | 180 min | Estimación inicial: diseño 60 + fixture HTTP y datos 75 + aserciones 30 + documentación 15. |
| C_man | 8 min por ciclo | Estimación: preparar 3 + ejecutar 2 + verificar 2 + registrar 1. |
| C_aut | 1 min por ciclo | Estimación amortizada: ejecución 0,1 + revisión y mantenimiento 0,9. Incluye trabajo humano; no equivale al tiempo del runner. |
| Ciclos previstos | 60 | Supuesto S4: tres regresiones semanales durante veinte semanas. |

Con estos valores, N* = C_auto ÷ (C_man − C_aut) = 180 ÷ (8 − 1) = 25,714 ciclos. Redondeé hacia arriba: desde el ciclo 26 se recuperaría la inversión. Esto exige que C_aut sea menor que C_man.

En 60 ciclos, la prueba manual costaría 480 min (60 × 8) y la automática 240 min (180 + 60 × 1). El ahorro sería de 240 min, cuatro horas, con un retorno de 240 ÷ 240 × 100 = 100 % sobre el costo automatizado total.

Por eso considero conveniente automatizar en los 60 ciclos previstos. En solo 10 ciclos, el costo manual sería 80 min y el automático 190 min. Si C_aut subiera a 3 min, N* = 180 ÷ (8 − 3) = 36 y el ahorro en 60 ciclos bajaría a 120 min.

<!-- pagebreak -->

## Actividad 6 Implementación de la suite

### Trazabilidad entre selección y código

Implementé los seis casos con IA ≥ 8. En cuatro comprobé las reglas de entrada sin usar red ni base de datos. En los otros dos envié solicitudes a la API para revisar la autenticación y comprobar qué se guardaba en SQLite. La tabla relaciona cada caso con su prueba.

| Caso | Archivo dentro de backend/tests/unit3 | Comportamiento y ejecuciones |
| --- | --- | --- |
| CP01 | test_order_validation.py | test_cp01_quantity_boundaries; 0 y 31 rechazados, 1 y 30 admitidos; 4 ejecuciones. |
| CP02 | test_order_validation.py | test_cp02_empty_cart_is_rejected; error items y tipo too_short; 1 ejecución. |
| CP03 | test_order_validation.py | test_cp03_address_boundaries; 4 y 251 rechazados, 5 y 250 admitidos; 4 ejecuciones. |
| CP04 | test_order_validation.py | test_cp04_duplicate_addons_are_rejected; error de addon_ids; 1 ejecución. |
| CP05 | test_orders_http.py | test_cp05_create_order_uses_catalog_prices; 201, desglose, 55.000 COP y fila persistida; 1 ejecución. |
| CP06 | test_orders_http.py | test_cp06_order_requires_session_and_does_not_write; 401, detalle de sesión y tabla vacía; 1 ejecución. |

Cada prueba necesita empezar sin los datos que dejó la anterior. Para lograrlo utilicé las fixtures order_payload y order_http. La primera entrega una solicitud nueva; la segunda prepara cliente, producto y adicional en SQLite temporal, sustituye get_db e inicia Uvicorn. Una señal Event confirma el arranque en un máximo de diez segundos. Cada solicitud tiene cinco segundos para responder.

La limpieza queda en finally para cerrar las conexiones, detener el servidor y restaurar get_db incluso si una prueba falla. El ejecutor también asigna DATABASE_URL y UPLOAD_DIR temporales antes de importar app.main, que aplica migraciones al crearse. Las pruebas usan JWT de prueba y pago contra entrega para evitar cambios en los datos y pagos del negocio.

### Preparación y comando único

Para repetir la ejecución desde la raíz de cocktail-app, primero deben estar instaladas las dependencias del backend y del frontend:

```powershell
backend/venv/Scripts/python.exe -m pip install -r backend/requirements-test.txt
npm --prefix frontend ci
```

Después basta con ejecutar este comando:

```powershell
python scripts/run_unit3.py
```

El script usa backend/venv si existe o el Python que lo invocó. Ejecuta las tres etapas, guarda los resultados y devuelve un error si alguna falla. Las pruebas nuevas también quedaron incluidas en .github/workflows/ci.yml; los resultados presentados aquí son locales.

<!-- pagebreak -->

### Resultados medidos y evidencia

Para revisar la estabilidad ejecuté python scripts/run_unit3.py --repeat 3 el 4 de noviembre de 2026. Cada ciclo empezó con procesos y datos temporales nuevos. Los tiempos de la tabla incluyen el arranque de cada proceso.

| Etapa | Pruebas por ciclo | Ciclo 1 | Ciclo 2 | Ciclo 3 |
| --- | --- | --- | --- | --- |
| Backend existente y nuevo | 26 | 5,052 s | 4,343 s | 4,512 s |
| React existente | 6 | 5,090 s | 4,538 s | 4,436 s |
| Ejemplo CitaSalud | 7 | 1,083 s | 1,253 s | 1,056 s |
| Total | 39 | 11,225 s | 10,134 s | 10,004 s |

Los tres ciclos terminaron con las 39 pruebas aprobadas. En total fueron 117 resultados satisfactorios, correspondientes a las mismas 39 pruebas ejecutadas tres veces. De ellas, 32 pertenecen al proyecto y siete al ejemplo de CitaSalud. Las 12 ejecuciones nuevas están incluidas en las 32 del proyecto. El promedio por ciclo fue (11,225 + 10,134 + 10,004) ÷ 3 = 10,588 s.

Extracto literal del ciclo 1 de evidencias/suite-1.txt:

```text
======================== 26 passed, 1 warning in 2.99s ========================
Test Suites: 2 passed, 2 total
Tests:       6 passed, 6 total
============================== 7 passed in 0.22s ==============================
RESULT: PASS; 39 tests; cycle 1
```

Guardé la salida completa en evidencias/suite-1.txt, suite-2.txt y suite-3.txt, y el resumen en evidencias/suite-summary.json. La advertencia que aparece proviene de httpx con TestClient en las pruebas anteriores; las nuevas usan requests. No hubo fallos, errores ni pruebas omitidas.

Ninguna prueba pasó en un ciclo y falló en otro sin cambiar el código. La inestabilidad observada fue, por tanto, 0 ÷ 39 × 100 = 0 % en el conjunto y 0 ÷ 32 × 100 = 0 % en el proyecto. Tres ciclos sin reintentos ofrecen una primera referencia; hará falta seguir observando la suite durante su uso.

### Registro de cambios y uso de inteligencia artificial

La implementación y las evidencias quedaron en el commit local 890a60a9fa7ee33d3663e378538a1776a5243b43, en la rama codex/taller-unidad3-automatizacion. El mensaje es «test: automatizar casos de pedidos y diagnostico de Unidad 3». Puede revisarse con git show 890a60a9; la documentación está en commits posteriores.

El [enlace al commit de implementación](https://github.com/Destroc422/Desarrollo-avanzado-aplicaciones-en-red/commit/890a60a9fa7ee33d3663e378538a1776a5243b43) será accesible al publicar la rama en GitHub. Al preparar este informe, los commits permanecen locales.

Utilicé Codex como apoyo para analizar el proyecto y preparar casos, fixtures, pruebas y documentación. La verificación del código incluyó contrastarlo con el contrato de pedidos y revisar las aserciones. También se ejecutaron las 20 pruebas anteriores, las 12 nuevas y los tres ciclos completos. El ejemplo de CitaSalud aprobó sus siete ejecuciones incluso al invertir el orden. Los cálculos permiten revisar las decisiones y sus supuestos.

<!-- pagebreak -->

## Actividad 7 Diagnóstico de una suite defectuosa

### Problemas de diseño y ejecución

Al revisar el ejemplo de CitaSalud, encontré problemas que podían hacer fallar una prueba por razones ajenas a la función que intentaba comprobar. La tabla explica el riesgo de cada uno.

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

Para corregir las pruebas definí un servicio de ejemplo. Agenda.agendar_cita recibe documento, fecha con zona y teléfono, guarda la cita y devuelve su ID. cancelar_cita devuelve True al cancelar una cita activa y False si no existe o ya está cancelada. enviar_recordatorio obtiene el teléfono de esa cita y envía solo si sigue activa.

El servicio y las pruebas están en ejemplo_citasalud/servicio.py y test_servicio.py. Son un ejemplo pedagógico ejecutable; para usarlos con el servicio real de CitaSalud habría que adaptar sus importaciones y firmas.

Cada prueba recibe un almacén nuevo, un reloj fijo y un proveedor simulado. Esto permite reutilizar datos ficticios sin heredar citas de otros casos. La fecha de la cita se calcula a partir de ese reloj, de modo que no deja de funcionar al cambiar la fecha del equipo.

<!-- pagebreak -->

### Fixtures y doble del servicio externo

Utilicé fixtures para preparar los datos de cada prueba y limpiarlos al terminar [1]. El proveedor simulado se crea con create_autospec y spec_set, que lo ajustan al contrato Notificador y a la firma de enviar. finally vacía el almacén aunque falle una aserción. Así se puede comprobar el envío sin acceder a la red ni esperar un tiempo fijo.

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

Con este doble pude comprobar a qué teléfono se solicita el envío, qué mensaje se prepara y cómo se maneja la respuesta del proveedor. Para comprobar la entrega real de un SMS o el funcionamiento de un planificador asíncrono harían falta otras pruebas de integración.

Además de corregir los tres casos iniciales, las pruebas cubren una cita cancelada, el rechazo del proveedor y las fechas pasadas o presentes. En total son seis funciones y siete ejecuciones, porque el último caso se repite con dos valores.

Comando del ejemplo desde la raíz del proyecto:

```powershell
backend/venv/Scripts/python.exe -m pytest docs/unidad3/ejemplo_citasalud -v
```

<!-- pagebreak -->

### Reescritura de los tres casos iniciales

En la versión corregida, cada caso crea la cita que va a utilizar. Esto permite ejecutar la cancelación o el recordatorio por separado, sin depender de que otra prueba se haya ejecutado antes. Las aserciones comprueban los datos guardados y el efecto de cada operación.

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

Consulté la documentación oficial el 4 de noviembre de 2026 para contrastar las capacidades de las herramientas. Las notas de la matriz, las prioridades y los costos son valoraciones de este taller y conservan los supuestos indicados en el análisis.

1. pytest. [Uso de fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) y [parametrización de pruebas](https://docs.pytest.org/en/stable/how-to/parametrize.html).

2. Selenium. [Documentación de WebDriver](https://www.selenium.dev/documentation/webdriver/).

3. Postman. [Instalación y ejecución de Newman](https://learning.postman.com/docs/collections/using-newman-cli/installing-running-newman).

4. Cypress. [Tipos de pruebas](https://docs.cypress.io/app/core-concepts/testing-types).

5. JUnit. [Guía de referencia y plataforma JVM](https://docs.junit.org/6.1.3/overview.html).

Los casos se basan en backend/app/schemas/order.py, backend/app/services/orders.py y backend/app/routes/orders.py. Las pruebas previas están en backend/tests y frontend/src. README.md y docs/CONTRATO_PEDIDOS.md describen las tecnologías y el flujo de pedidos.

| Archivo o carpeta | Propósito |
| --- | --- |
| docs/unidad3/Taller_Unidad_3_Informe_Con_Portada.docx | Informe editable con portada y desarrollo de las siete actividades. |
| docs/unidad3/ENTREGA.md | Versión de texto del mismo desarrollo. |
| backend/tests/unit3/ | Cuatro funciones unitarias, dos API y fixtures compartidas. |
| scripts/run_unit3.py | Ejecución única, aislamiento y registro de resultados. |
| docs/unidad3/evidencias/ | Consola completa de línea base y tres ciclos, más resúmenes JSON. |
| docs/unidad3/ejemplo_citasalud/ | Contrato pedagógico, pruebas corregidas y diagnóstico detallado. |
| backend/requirements-test.txt | Dependencias de pruebas, con pytest y requests. |
| .github/workflows/ci.yml | Integración de las nuevas pruebas en el job backend. |

Los archivos permiten seguir cada caso desde su selección hasta la salida de consola. Para continuar el trabajo, queda por contrastar el inventario con el taller anterior y reemplazar las estimaciones económicas por los tiempos que se registren al mantener las pruebas.
