# Diagnóstico de la suite de CitaSalud

El enunciado solo proporciona las pruebas defectuosas. `servicio.py` es un
contrato mínimo pedagógico que permite ejecutar la corrección; no se presenta
como la implementación real de CitaSalud. En el proyecto real se sustituirían
estas importaciones y se adaptarían las fixtures al contrato existente.

## Problemas encontrados

| Problema | Clasificación | Riesgo y corrección |
| --- | --- | --- |
| `cita_id` es global y empieza en `None`. | Estado compartido y dependencia entre pruebas. | Cancelar solo funciona si antes se ejecutó agendar y dejó un ID válido. Cada prueba debe crear su propia cita con un almacén nuevo. |
| Los nombres `test_1`, `test_2` y `test_3` intentan imponer un orden. | Dependencia del orden de ejecución. | La ejecución individual, aleatoria o paralela puede fallar. Los nombres deben describir conductas y cada prueba preparar sus datos. |
| Agendar solo ejecuta `print(cita_id)`. | Falta de aserción. | Pasa aunque el ID sea `None` o la cita no se haya guardado. Se comprueban ID, persistencia y datos de la cita. |
| Se repiten documento y fecha sin limpiar las citas. | Datos compartidos y falta de limpieza. | Quedan reservas residuales, colisiones o errores por cita duplicada entre ejecuciones. Una fixture de función proporciona un almacén vacío y `finally` lo limpia. |
| Se fija la fecha `2026-11-20 10:00` sin controlar el reloj ni la zona. | Datos temporales frágiles. | Esa fecha deja de ser futura y puede interpretarse de manera diferente por zona horaria. Se inyecta un reloj UTC fijo y se deriva la cita como `ahora + timedelta(days=1)`. |
| `time.sleep(10)` intenta esperar el recordatorio. | Espera fija. | Consume diez segundos y no garantiza que un sistema lento haya terminado. Se comprueba de forma síncrona la llamada al doble del proveedor. Un planificador asíncrono real requeriría una condición observable y un plazo acotado. |
| `enviar_recordatorio` no está importado ni definido. | Error de importación o resolución de nombres. | Se produce `NameError` antes de verificar el comportamiento. El ejemplo importa expresamente `Agenda` y llama a su método. |
| El envío utiliza un proveedor real si no se sustituye. | Dependencia externa. | La red, las credenciales y las cuotas generan fallos ajenos al código y podrían enviar mensajes reales. Se inyecta un doble con `create_autospec` y `spec_set=True`. |
| `assert resultado` solo comprueba un valor verdadero. | Aserción insuficiente. | Un resultado de otra cita o de otro destinatario podría dar un falso positivo. Se exige `is True`, el teléfono correcto, el contenido y una única llamada. |
| La prueba agenda por documento y envía por teléfono sin comprobar la relación. | Cobertura incompleta del contrato. | Puede notificarse a otra persona. El servicio de ejemplo envía por ID de cita y obtiene de ella el teléfono; la prueba verifica esa asociación. |

## Contrato y límites de la corrección

`Agenda.agendar_cita(documento, inicio, telefono)` devuelve un ID y conserva
los datos; exige fecha con zona horaria y posterior al reloj inyectado.
`cancelar_cita(id)` devuelve `True` al cancelar una cita activa y `False` si
no existe o ya estaba cancelada. `enviar_recordatorio(id)` no envía si está
cancelada y devuelve la aceptación del proveedor en caso contrario.

La fixture `agenda` tiene alcance de función, de modo que los datos no se
comparten entre pruebas aunque se reutilicen los mismos valores ficticios.
`ahora` y `datos_cita` controlan el tiempo. El doble de `Notificador` verifica
la firma del método, la cantidad de llamadas y sus argumentos; no demuestra
la entrega de un SMS real. La integración real con el proveedor y el
planificador necesita pruebas de contrato o de sandbox separadas.

La suite contiene seis funciones y siete ejecuciones, porque los valores
pasado y presente del último caso se ejecutan por separado. Cubre creación,
cancelación aislada, envío correcto, supresión al cancelar, rechazo del
proveedor y límites temporales. Cada prueba se puede ejecutar por separado.

Desde la raíz de `cocktail-app`, con las dependencias de prueba instaladas:

```powershell
python -m pytest docs/unidad3/ejemplo_citasalud -v
```

La comprobación local del 4 de noviembre de 2026 con Python 3.14.7 y pytest
8.4.2 produjo `7 passed in 0.17s`. Para verificar la independencia se
ejecutaron después las seis funciones en orden inverso y se obtuvo
`7 passed in 0.13s`. Estos tiempos corresponden a pytest y no incluyen el
arranque del proceso. El ejecutor general `python scripts/run_unit3.py`
incorpora este ejemplo junto con la suite del proyecto.
