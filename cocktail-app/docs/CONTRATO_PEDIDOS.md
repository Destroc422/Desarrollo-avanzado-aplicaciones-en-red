# Contrato y flujo: crear un pedido

Esta es la funcionalidad vertical elegida para demostrar la comunicación entre
la interfaz, la API y la persistencia. El total y los precios se calculan con
datos de la base de datos del servidor; el navegador no puede decidir cuánto
cuesta un producto.

## Recorrido

```text
Carrito React
  -> POST /api/v1/orders (JSON + cookie de sesión HTTP-only)
  -> routes.orders.create_order (HTTP/controller)
  -> services.orders.create_order (reglas del pedido)
  -> repositories.orders (consultas y persistencia SQLAlchemy)
  -> SQLite / SQLAlchemy models
  <- OrderRead (JSON con id, líneas, total y estado)
  <- el frontend vacía el carrito y muestra el número del pedido
```

## Request

`POST /api/v1/orders` requiere una sesión válida. La cookie se envía con las
solicitudes del cliente. Un consumidor de API puede enviar el token como
`Authorization: Bearer <token>`.

```json
{
  "items": [
    { "cocktail_id": 12, "quantity": 2 }
  ],
  "addon_ids": [3],
  "delivery_address": "Calle 10 # 20-30, Bogotá",
  "delivery_scheduled_at": null,
  "delivery_notes": "Timbre azul",
  "additional_service": "",
  "payment_method": "cash_on_delivery"
}
```

`items` debe tener entre 1 y 30 líneas. Cada `cocktail_id` debe ser positivo y
`quantity` debe estar entre 1 y 30; el servicio también agrega líneas repetidas
y rechaza más de 30 unidades del mismo producto. Los servicios adicionales son
únicos. El pedido se calcula con el precio vigente en la base de datos.

## Response

Una solicitud válida devuelve `201 Created` con `id`, `items`, `addons`,
`total_cop`, `payment_method`, `payment_status`, `status` y los datos de entrega.
El snapshot de cada línea incluye el nombre, cantidad, precio unitario y total
de línea vigentes al crear el pedido.

## Errores documentados

| Caso | HTTP | Comportamiento |
|---|---:|---|
| Pedido creado | 201 | Devuelve el recurso creado |
| Falta sesión | 401 | No guarda el pedido |
| Cliente intenta modificar catálogo | 403 | Rechaza la operación por rol |
| Body o cantidad inválida | 422 | Incluye el detalle de validación; no guarda |
| Producto/servicio dejó de estar disponible | 409 | No crea pedido parcial |
| Consulta de cóctel inexistente | 404 | Devuelve un mensaje controlado |
| Estado incompatible con el pago | 409 | Conserva el estado actual |
| Error inesperado | 500 | Respuesta genérica, sin detalles internos |

## Pruebas

Desde `backend/` ejecuta:

```powershell
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
```

Las pruebas de API cubren `201`, `401`, `403`, `404` y `422`; las de servicio
cubren el cálculo confiable del total, producto no disponible, pedido no
encontrado y aislamiento entre clientes. También se prueba la migración desde
un esquema SQLite legado y la restauración de un backup.
