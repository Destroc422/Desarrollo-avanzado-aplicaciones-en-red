# Automatización de pruebas del proyecto El Grillo

Taller práctico de la Unidad 3

Proyecto integrador Estanco y Coctelería El Grillo

Fecha de ejecución 4 de noviembre de 2026

Se implementaron seis casos de pedidos con pytest, con cuatro funciones unitarias y dos pruebas de API mediante requests. La parametrización produce doce ejecuciones nuevas. El comando único ejecuta 32 pruebas del proyecto y siete del ejemplo corregido de CitaSalud. Los tres ciclos de verificación finalizaron con 39 pruebas aprobadas cada uno.

Este informe desarrolla las siete actividades del taller, justifica la selección de pruebas y herramientas y presenta los cálculos de automatización y retorno de inversión. Los archivos de prueba, las salidas completas de consola y el ejemplo ejecutable acompañan la entrega en el repositorio.

## Actividad 1 Ficha tecnológica de automatización

| Campo | Datos del proyecto |
| --- | --- |
| Tipo de aplicación | Aplicación web con interfaz React y API REST FastAPI bajo /api/v1. |
| Lenguajes y frameworks de prueba | Python 3.14.7 local; unittest existente y pytest 8.4.2 añadido. JavaScript y Jest para componentes React. |
| Versiones observadas | FastAPI 0.142.0, SQLAlchemy 2.1.1, Pydantic 2.13.5, requests 2.34.2 y Uvicorn 0.54.0. Son versiones instaladas; requirements conserva rangos. |
| Interfaces automatizables | Validadores Pydantic, servicios y repositorios Python; endpoints HTTP de catálogo, sesión y pedidos; componentes y navegación web. |
| Dependencias externas | TheCocktailDB para recetas y Wompi para pagos. En pruebas aisladas conviene sustituir sus respuestas y configuración; el flujo verificado usa pago contra entrega y no contacta proveedores. |
| Entorno de prueba | Windows local, entorno backend/venv, SQLite temporal y servidor Uvicorn en loopback con puerto efímero. CI configurado en GitHub Actions; su ejecución remota no se incluye en estas mediciones. |
| Pruebas previas medidas | 14 de backend y 6 de React. Todas aprobadas. Tiempo de proceso: 3,437 s + 6,188 s = 9,625 s. Tiempo interno informado por unittest: 0,468 s; por Jest: 3,171 s. |

La medición inicial consta en evidencias/baseline-1.txt y baseline-summary.json. El tiempo de proceso incluye arranque e importaciones; no debe compararse como si fuera únicamente el tiempo de las aserciones.

Supuesto S1. El inventario CP01 a CP08 se reconstruye para este taller a partir del contrato de pedidos y de las funciones del proyecto. Sus identificadores y prioridades son una propuesta para homologar con el inventario del taller anterior.

Supuesto S2. Frecuencia, estabilidad, costo de automatización y prioridades de riesgo son valoraciones técnicas de este ejercicio. Las duraciones y frecuencias del cálculo económico son estimaciones de planificación y se distinguen de los tiempos medidos.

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

Las capacidades se contrastaron con la documentación oficial de pytest, Selenium, Postman, Cypress y JUnit [1 a 5]. Cypress también permite pruebas de componentes y API; la relación solicitada resume su papel E2E.

## Actividad 3 Selección de los casos de prueba

Se aplica IA = F + R + E − C. Cada variable toma valores de 1 a 5. R vale 5 para prioridad alta, 3 para media y 1 para baja. F alta representa una regresión frecuente; E alta, una regla estable; C alta, mayor esfuerzo de automatización y mantenimiento.

La regla es automatizar con IA ≥ 8, evaluar entre 4 y 7 y mantener manual con IA ≤ 3. Las pruebas exploratorias y de usabilidad se conservan manuales.

| ID y caso | F | R | E | C | IA | Decisión |
| --- | --- | --- | --- | --- | --- | --- |
| CP01 Cantidades en límites 0 1 30 31 | 5 | 5 | 5 | 1 | 14 | Automatizar |
| CP02 Carrito vacío | 5 | 5 | 5 | 1 | 14 | Automatizar |
| CP03 Dirección de 4 5 250 251 caracteres | 5 | 3 | 5 | 1 | 12 | Automatizar |
| CP04 Servicios adicionales duplicados | 4 | 3 | 5 | 1 | 11 | Automatizar |
| CP05 Crear pedido y calcular total en servidor | 5 | 5 | 5 | 3 | 12 | Automatizar |
| CP06 Crear pedido sin sesión | 5 | 5 | 5 | 2 | 13 | Automatizar |
| CP07 Usabilidad del carrito en móvil | 3 | 3 | 2 | 5 | 3 | Manual |
| CP08 Exploración de catálogo y recuperación | 2 | 3 | 1 | 5 | 1 | Manual |

Procedimiento. CP01: 5 + 5 + 5 − 1 = 14; CP02: 5 + 5 + 5 − 1 = 14; CP03: 5 + 3 + 5 − 1 = 12; CP04: 4 + 3 + 5 − 1 = 11. CP05: 5 + 5 + 5 − 3 = 12; CP06: 5 + 5 + 5 − 2 = 13; CP07: 3 + 3 + 2 − 5 = 3; CP08: 2 + 3 + 1 − 5 = 1.

<!-- pagebreak -->

### Justificación de cada decisión

CP01. La cantidad debe permanecer entre 1 y 30. Una regresión afecta directamente la validez del pedido. Los cuatro valores cubren ambos límites y sus vecinos exteriores; un validador puro permite probarlos con bajo costo.

CP02. Un pedido sin productos carece de sentido de negocio. Se verifica que Pydantic rechace items vacío y que el error corresponda a ese campo. La regla es estable y se comprueba sin base de datos.

CP03. El contrato exige de 5 a 250 caracteres en la dirección. Su riesgo se estima medio porque la validación de formato no garantiza que una dirección sea entregable. Se automatiza el límite técnico con cuatro valores y se conserva la evaluación del contenido real para el proceso operativo.

CP04. Un adicional repetido puede producir una solicitud ambigua y cobros incorrectos si se procesa dos veces. El validador unique_addons ya expresa una regla estable, de bajo costo y comprobable con una lista duplicada.

CP05. El total debe provenir del catálogo del servidor. Se envían dos productos de 25.000 COP, un adicional de 5.000 COP y un total falso de 1 COP. Se exige respuesta 201, total real de 55.000 COP, desglose y persistencia. El riesgo económico justifica preparar servidor, autenticación y SQLite temporal.

CP06. La ausencia de sesión debe producir 401 y ningún pedido nuevo. Es una frontera de acceso de riesgo alto y su prueba API es repetible. La fixture entrega una base nueva para demostrar que el rechazo no escribió registros.

CP07. Se observa si una persona comprende el carrito, los costos y la programación de entrega en móvil. Las aserciones funcionales no sustituyen el juicio sobre claridad y facilidad de uso. Se mantiene manual, en concordancia con el IA y la excepción de usabilidad del taller.

CP08. La exploración combina búsquedas, filtros y recuperación ante estados inesperados para descubrir problemas que no tienen todavía un oráculo definido. Automatizar un guion fijo perdería parte del objetivo exploratorio; se conserva manual y se automatizarán después los defectos reproducibles que se descubran.

Las ocho decisiones respetan la regla. Las prioridades propuestas de CP03, CP04, CP07 y CP08 son medias; las demás son altas. No se usa una prioridad baja en este conjunto.

## Actividad 4 Pirámide y selección de herramientas

### Distribución de los casos seleccionados

| Nivel | Casos | Número | Porcentaje |
| --- | --- | --- | --- |
| Unitarias | CP01 CP02 CP03 CP04 | 4 | 66,67 % |
| Integración y API | CP05 CP06 | 2 | 33,33 % |
| Interfaz y E2E | Ninguno en esta implementación | 0 | 0,00 % |
| Total automatizado | CP01 a CP06 | 6 | 100,00 % |

Porcentaje = casos del nivel ÷ 6 × 100. La distribución tiene una base mayor que el nivel de integración. La cima queda pendiente: añadir pocos recorridos de compra desde navegador completaría la pirámide. La API satisface el nivel superior exigido para esta entrega. Por ejecuciones parametrizadas, la distribución nueva es 10 unitarias de 12 = 83,33 % y 2 API de 12 = 16,67 %. Las seis pruebas React previas son de componentes con dobles de API, por lo que no se cuentan como E2E.

<!-- pagebreak -->

### Matriz de decisión ponderada

Se comparan cuatro candidatas compatibles con al menos una interfaz del stack. Las notas son valoraciones propuestas de 1 a 5, donde 5 representa mayor conveniencia. Se evalúa el alcance concreto de esta entrega: validadores Python y API de pedidos. Los pesos priorizan compatibilidad y ejecución en CI. No son resultados de un benchmark.

| Criterio | Peso | pytest | Newman | Cypress | Selenium |
| --- | --- | --- | --- | --- | --- |
| Compatibilidad con el stack | 25 % | 5 | 4 | 5 | 4 |
| Integración con CI | 20 % | 5 | 5 | 5 | 5 |
| Facilidad de aprendizaje estimada | 15 % | 4 | 4 | 3 | 3 |
| Cobertura del alcance unitario y API | 15 % | 5 | 2 | 3 | 3 |
| Mantenibilidad para este equipo | 15 % | 5 | 3 | 3 | 3 |
| Costo de ejecución local sin servicio alojado | 10 % | 5 | 5 | 5 | 5 |
| Total de pesos | 100 % | | | | |
| Puntaje ponderado sobre 5 | | 4,85 | 3,85 | 4,10 | 3,85 |

Se calcula S = Σ(peso × nota) ÷ 100, usando pesos expresados como enteros porcentuales.

pytest: (25×5 + 20×5 + 15×4 + 15×5 + 15×5 + 10×5) ÷ 100 = (125+100+60+75+75+50) ÷ 100 = 4,85.

Newman: (25×4 + 20×5 + 15×4 + 15×2 + 15×3 + 10×5) ÷ 100 = 385 ÷ 100 = 3,85.

Cypress: (25×5 + 20×5 + 15×3 + 15×3 + 15×3 + 10×5) ÷ 100 = 410 ÷ 100 = 4,10.

Selenium: (25×4 + 20×5 + 15×3 + 15×3 + 15×3 + 10×5) ÷ 100 = 385 ÷ 100 = 3,85.

Las notas de compatibilidad reflejan que pytest ejecuta Python y admite la suite unittest existente; Cypress encaja con JavaScript y React; Newman prueba la API HTTP desde Node; Selenium dispone de bindings Python para navegador. Newman no sustituye directamente las unitarias del schema y los navegadores añaden preparación que esta entrega API no requiere. Las notas de aprendizaje y mantenimiento presuponen experiencia del equipo en su stack actual. El costo se refiere al ejecutor local; no presupone gratuidad de todos los servicios comerciales asociados [1 a 5].

### Herramienta elegida por nivel

Unitarias del backend. Se elige pytest por parametrización, fixtures e integración con las pruebas existentes. Se conserva unittest como API de asercciones de las clases previas. JUnit se descarta porque el backend no utiliza Java. Newman, Cypress y Selenium no aportan ventajas para ejecutar directamente los validadores Python.

Integración y API. Se elige pytest con requests para enviar HTTP real al servidor de prueba y revisar tanto JSON como persistencia. Newman es viable para compartir colecciones, pero introduciría otro formato y otra preparación de datos para seis casos ya mantenidos en Python. Selenium y Cypress añaden un navegador innecesario para este contrato HTTP.

Interfaz. Las pruebas de componentes existentes conservan Jest. Para una futura cima E2E se propone Cypress por el frontend React y su depuración visual; no se ha implementado ese nivel. Selenium queda como alternativa si se requiere una matriz de navegadores o mantener las pruebas de navegador en Python [2, 4].

<!-- pagebreak -->

## Actividad 5 Pruebas manuales y retorno de inversión

### Escenarios del proyecto

| Escenario | Tipo | Decisión | Justificación |
| --- | --- | --- | --- |
| CP01 Cantidades en los límites | Unitaria de contrato | Automatizada | Cuatro entradas deterministas cubren la regla de 1 a 30. |
| CP04 Adicional repetido | Unitaria de validación | Automatizada | Evita solicitudes ambiguas con una aserción estable. |
| CP05 Pedido con total confiable | Integración API | Automatizada | Verifica cálculo de 55.000 COP y persistencia ante total falso. |
| CP06 Pedido sin sesión | Integración de acceso | Automatizada | Exige 401 y ausencia de escritura en cada regresión. |
| CP07 Comprensión del carrito móvil | Usabilidad | Manual | Requiere observar a personas y valorar claridad y facilidad. |
| CP08 Navegación y recuperación no guionada | Exploratoria | Manual | Busca comportamientos todavía no convertidos en casos repetibles. |

### Punto de equilibrio del flujo de creación de pedido

El flujo económico corresponde a CP05: preparar cliente y catálogo, crear un pedido con adicional, comprobar el desglose y revisar su almacenamiento. Los costos siguientes son supuestos S3 de planificación en minutos de trabajo. No proceden de una medición de productividad del equipo.

| Variable | Valor | Procedencia y composición |
| --- | --- | --- |
| C_auto | 180 min | Estimación inicial: diseño 60 + fixture HTTP y datos 75 + aserciones 30 + documentación 15. |
| C_man | 8 min por ciclo | Estimación: preparar 3 + ejecutar 2 + verificar 2 + registrar 1. |
| C_aut | 1 min por ciclo | Estimación amortizada: ejecución 0,1 + revisión y mantenimiento 0,9. Incluye trabajo humano; no equivale al tiempo del runner. |
| Ciclos previstos | 60 | Supuesto S4: tres regresiones semanales durante veinte semanas. |

N* = C_auto ÷ (C_man − C_aut) = 180 ÷ (8 − 1) = 25,714 ciclos. Se redondea hacia arriba: desde el ciclo 26 el costo acumulado automatizado resulta menor. El denominador es positivo; si C_aut fuese igual o mayor a C_man, no habría ahorro por repetición.

Con 60 ciclos, el costo manual sería 60×8 = 480 min. El automatizado sería 180 + 60×1 = 240 min. El ahorro neto estimado es 480 − 240 = 240 min, es decir, cuatro horas. El retorno respecto al costo automatizado total es 240÷240×100 = 100 %.

Conviene automatizar bajo estos supuestos porque 60 supera 26 y el flujo tiene riesgo alto. Con solo 10 ciclos, el manual costaría 80 min y el automatizado 190 min; no se recuperaría la inversión en ese horizonte. Si el mantenimiento sube a 3 min por ciclo, N* = 180÷(8−3) = 36; con 60 ciclos aún habría ahorro, de 120 min. El equipo debe reemplazar los supuestos por tiempos reales conforme use la suite.

<!-- pagebreak -->

## Actividad 6 Implementación de la suite

### Trazabilidad entre selección y código

Todos los casos implementados tienen IA ≥ 8. Las cuatro funciones unitarias prueban el schema sin red ni base de datos; las dos funciones API recorren HTTP, autenticación, servicio, repositorio y SQLite temporal.

| Caso | Archivo dentro de backend/tests/unit3 | Comportamiento y ejecuciones |
| --- | --- | --- |
| CP01 | test_order_validation.py | test_cp01_quantity_boundaries; 0 y 31 rechazados, 1 y 30 admitidos; 4 ejecuciones. |
| CP02 | test_order_validation.py | test_cp02_empty_cart_is_rejected; error items y tipo too_short; 1 ejecución. |
| CP03 | test_order_validation.py | test_cp03_address_boundaries; 4 y 251 rechazados, 5 y 250 admitidos; 4 ejecuciones. |
| CP04 | test_order_validation.py | test_cp04_duplicate_addons_are_rejected; error de addon_ids; 1 ejecución. |
| CP05 | test_orders_http.py | test_cp05_create_order_uses_catalog_prices; 201, desglose, 55.000 COP y fila persistida; 1 ejecución. |
| CP06 | test_orders_http.py | test_cp06_order_requires_session_and_does_not_write; 401, detalle de sesión y tabla vacía; 1 ejecución. |

La fixture order_payload crea un diccionario nuevo por caso y parámetro. La fixture order_http crea SQLite por prueba, prepara cliente, producto y adicional, sustituye get_db y abre Uvicorn en un puerto efímero. Una señal Event confirma el arranque con plazo máximo de diez segundos. Las solicitudes tienen timeout de cinco segundos. No hay espera fija para sincronizar.

El bloque finally cierra requests.Session, detiene y espera el hilo del servidor, cierra el socket, restaura la dependencia anterior y libera el motor. Las credenciales JWT son solo de prueba. El runner fija DATABASE_URL y UPLOAD_DIR temporales antes de importar app.main, cuya factoría aplica migraciones. La base local del negocio no se utiliza. El flujo verificado es contra entrega y no hace cobros.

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

El script usa backend/venv si existe y, en su defecto, el Python que lo ejecutó. Lanza las tres etapas, conserva stdout y stderr, extrae conteos de JUnit XML y JSON de Jest, y devuelve un código distinto de cero cuando alguna falla. No instala paquetes durante las pruebas. La actualización de .github/workflows/ci.yml incorpora pytest y el ejemplo CitaSalud al job backend; el job frontend mantiene sus comprobaciones. La verificación reportada aquí es local.

<!-- pagebreak -->

### Resultados medidos y evidencia

La verificación conjunta se hizo el 4 de noviembre de 2026 con python scripts/run_unit3.py --repeat 3. Cada ciclo inició procesos y datos temporales nuevos. Los tiempos son duraciones de proceso, incluidos sus arranques.

| Etapa | Pruebas por ciclo | Ciclo 1 | Ciclo 2 | Ciclo 3 |
| --- | --- | --- | --- | --- |
| Backend existente y nuevo | 26 | 5,052 s | 4,343 s | 4,512 s |
| React existente | 6 | 5,090 s | 4,538 s | 4,436 s |
| Ejemplo CitaSalud | 7 | 1,083 s | 1,253 s | 1,056 s |
| Total | 39 | 11,225 s | 10,134 s | 10,004 s |

Los 117 resultados observados fueron aprobados: 39 pruebas × 3 ciclos. Hay 32 pruebas del proyecto, de las cuales 12 son nuevas, y siete ejecuciones del ejemplo pedagógico. No se suman los tres ciclos para inflar el tamaño de la suite. El promedio de los tiempos de las etapas por ciclo es (11,225 + 10,134 + 10,004) ÷ 3 = 10,588 s.

Extracto literal del ciclo 1 de evidencias/suite-1.txt:

```text
======================== 26 passed, 1 warning in 2.99s ========================
Test Suites: 2 passed, 2 total
Tests:       6 passed, 6 total
============================== 7 passed in 0.22s ==============================
RESULT: PASS; 39 tests; cycle 1
```

Las salidas completas están en evidencias/suite-1.txt, suite-2.txt y suite-3.txt; los conteos y tiempos estructurados, en evidencias/suite-summary.json. El warning corresponde al uso de httpx en TestClient de las pruebas existentes y permanece visible. La nueva API usa requests. No hubo fallos, errores ni omisiones en los ciclos.

Tasa de inestabilidad observada. Se consideran inestables las pruebas que alternan aprobado y fallido sin cambios de código. No se observó ninguna: 0÷39×100 = 0 % en la suite conjunta y 0÷32×100 = 0 % para las pruebas del proyecto. Tres ciclos permiten una observación inicial, no demostrar ausencia definitiva de inestabilidad. No se aplicaron reintentos para ocultar fallos.

### Commit y declaración del uso de IA

Commit local de implementación y evidencias: 890a60a9fa7ee33d3663e378538a1776a5243b43. Mensaje: test: automatizar casos de pedidos y diagnostico de Unidad 3. Rama: codex/taller-unidad3-automatizacion. Se inspecciona con git show 890a60a9. El informe se incorpora en un commit posterior.

Enlace de referencia al commit en GitHub, utilizable cuando se publique la rama: https://github.com/Destroc422/Desarrollo-avanzado-aplicaciones-en-red/commit/890a60a9fa7ee33d3663e378538a1776a5243b43. La entrega conserva commits locales; no se afirma que esa revisión esté publicada en el remoto.

Se utilizó Codex para analizar el código, proponer los casos, generar fixtures, pruebas y documentación. La verificación consistió en revisar el contrato real y las aserciones, ejecutar primero las 20 pruebas anteriores, ejecutar las 12 pruebas nuevas y comprobar tres ciclos completos de 39 resultados. El ejemplo de CitaSalud también se ejecutó con orden inverso y aprobó sus siete ejecuciones. Los cálculos del IA, puntajes y retorno se muestran para poder revisarlos; sus supuestos se mantienen explícitos.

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
| assert resultado solo exige truthiness | Aserción insuficiente | Un valor verdadero puede corresponder a otro destinatario o contenido incorrecto. |
| No se comprueba el vínculo cita teléfono | Cobertura incompleta | Podría enviarse un recordatorio de una cita a otra persona. |

### Contrato de la suite corregida

El siguiente ejemplo utiliza un contrato pedagógico explícito. Agenda.agendar_cita recibe documento, fecha con zona y teléfono; devuelve un ID y guarda la cita. cancelar_cita devuelve True cuando cancela una cita activa y False cuando no existe o ya está cancelada. enviar_recordatorio recibe el ID, obtiene el teléfono de esa cita y llama al proveedor; si está cancelada, no envía.

El servicio y la suite completos están en ejemplo_citasalud/servicio.py y ejemplo_citasalud/test_servicio.py. Este contrato permite ejecutar y comprobar la corrección del ejemplo; la integración con una implementación real de CitaSalud requeriría adaptar sus importaciones y firmas. Su función no es añadir una agenda médica al proyecto El Grillo.

Las fixtures tienen alcance de función. Cada prueba obtiene un almacén nuevo, un reloj fijo y un doble del proveedor. Los mismos valores ficticios pueden reutilizarse porque no hay estado compartido. El reloj fijo establece ahora y la fecha de cada cita se deriva a partir de él, por lo que la suite no caduca cuando cambia la fecha del equipo.

<!-- pagebreak -->

### Fixtures y doble del servicio externo

La preparación siguiente corresponde a la suite ejecutable. create_autospec con spec_set limita el doble al contrato Notificador y comprueba la firma de enviar. El bloque finally limpia el almacén incluso si falla una aserción. No hay red ni espera fija [1].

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

La comprobación del doble demuestra qué se pidió enviar y si el servicio propaga la respuesta del proveedor. La entrega de un SMS y un eventual planificador asíncrono necesitan pruebas de integración separadas; un mock no demuestra esos comportamientos externos.

El ejemplo amplía los tres casos iniciales con la supresión del recordatorio al cancelar, el rechazo del proveedor y los límites temporales pasado y presente. En total son seis funciones y siete ejecuciones por la parametrización del último caso.

Comando del ejemplo desde la raíz del proyecto:

```powershell
backend/venv/Scripts/python.exe -m pytest docs/unidad3/ejemplo_citasalud -v
```

<!-- pagebreak -->

### Reescritura de los tres casos iniciales

Cada caso prepara su cita, de modo que cancelar y recordar funcionan sin ejecutar antes la prueba de creación. Las aserciones comprueban datos y efectos concretos.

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

Las capacidades de herramientas se consultaron el 4 de noviembre de 2026 en documentación oficial. Los puntajes, prioridades y costos son decisiones justificadas de este taller, no evaluaciones publicadas por esas fuentes.

1. pytest. Fixtures y parametrización. https://docs.pytest.org/en/stable/how-to/fixtures.html y https://docs.pytest.org/en/stable/how-to/parametrize.html

2. Selenium. WebDriver. https://www.selenium.dev/documentation/webdriver/

3. Postman. Instalación y ejecución de Newman. https://learning.postman.com/docs/collections/using-newman-cli/installing-running-newman

4. Cypress. Tipos de pruebas. https://docs.cypress.io/app/core-concepts/testing-types

5. JUnit. Guía de referencia y plataforma JVM. https://docs.junit.org/6.1.3/overview.html

El código del proyecto que fundamenta los casos se encuentra en backend/app/schemas/order.py, backend/app/services/orders.py y backend/app/routes/orders.py. Las pruebas previas se conservan en backend/tests y frontend/src. README.md y docs/CONTRATO_PEDIDOS.md describen el stack y el flujo de pedidos.

| Archivo o carpeta | Propósito |
| --- | --- |
| docs/unidad3/Taller_Unidad_3_Desarrollado.docx | Informe editable con el desarrollo de las siete actividades. |
| docs/unidad3/ENTREGA.md | Versión de texto del mismo desarrollo. |
| backend/tests/unit3/ | Cuatro funciones unitarias, dos API y fixtures compartidas. |
| scripts/run_unit3.py | Ejecución única, aislamiento y registro de resultados. |
| docs/unidad3/evidencias/ | Consola completa de línea base y tres ciclos, más resúmenes JSON. |
| docs/unidad3/ejemplo_citasalud/ | Contrato pedagógico, pruebas corregidas y diagnóstico detallado. |
| backend/requirements-test.txt | Dependencias de pruebas, con pytest y requests. |
| .github/workflows/ci.yml | Integración de las nuevas pruebas en el job backend. |

La entrega permite revisar cada decisión desde su caso CP, localizar su prueba y contrastar el resultado con la salida de consola. Las estimaciones económicas y el inventario propuesto se identifican como supuestos para que puedan ajustarse al trabajo previo del equipo.
