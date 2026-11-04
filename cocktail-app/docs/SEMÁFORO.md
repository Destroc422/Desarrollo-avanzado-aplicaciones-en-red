# Semáforo técnico

| Área | Estado | Evidencia / siguiente paso |
|---|---|---|
| Interfaz y catálogo | 🟢 Implementado | React consulta catálogo, recetas proxy, carrito y pedidos mediante el cliente API |
| Flujo vertical de pedido | 🟢 Implementado | Ruta → servicio → repositorio → SQLAlchemy → JSON, documentado en `CONTRATO_PEDIDOS.md` |
| Persistencia | 🟢 Implementado | SQLite local y revisión Alembic para base nueva o esquema legado |
| Validación y seguridad | 🟢 Implementado | Modelos Pydantic, cookie HTTP-only, roles, precios calculados por servidor, carga de imágenes limitada |
| Pruebas de backend | 🟢 Implementado | `python -m unittest discover -s tests -v`; éxito, validación, recurso inexistente, auth, permisos, migración y backup |
| Pruebas y accesibilidad del frontend | 🟡 Parcial | 6 pruebas cubren foco, Escape, Tab, catálogo, formulario de administración y cierre de sesión; falta revisión manual con teclado |
| PostgreSQL | 🟡 Pendiente | Usar el dialecto y driver apropiados y validar integración/migraciones en base de datos de pruebas |
| Logs y métricas | 🟡 Parcial | Logs JSON llevan request ID y actor anonimizado; faltan agregador, métricas y alertas |
| Pagos Wompi | 🟡 Configuración externa | Requiere llaves reales, URL HTTPS pública y webhook configurado en Wompi |
| Producción | 🔴 No desplegado | Configurar dominio, TLS, backups externos, restauración operativa, monitoreo y datos reales del negocio |

Este semáforo describe evidencia disponible en el repositorio. No afirma que
los pagos o el despliegue productivo hayan sido probados con cuentas externas.
