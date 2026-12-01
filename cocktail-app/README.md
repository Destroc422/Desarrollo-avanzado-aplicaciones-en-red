# Estanco y Coctelería El Grillo

Aplicación web para consultar el menú local, descubrir recetas externas, crear cuentas, hacer pedidos con entrega programada y administrar productos y servicios adicionales.

## Tecnologías

- **Frontend:** React, Axios, Lucide y CSS adaptable.
- **API:** FastAPI bajo `/api/v1`, SQLAlchemy y SQLite.
- **Sesión:** cookie HTTP-only firmada con JWT; el navegador no guarda el token.
- **Pagos:** integración preparada para Wompi Checkout en COP; la confirmación se recibe mediante evento firmado.

## Puesta en marcha

### API

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edita `backend/.env` antes de iniciar: establece un `SECRET_KEY` aleatorio de al menos 32 caracteres. Configura el origen real del frontend en `FRONTEND_ORIGINS` y `FRONTEND_URL`. No publiques el archivo `.env`.

```powershell
python -m app.main
```

La API queda en `http://localhost:8000`; la documentación interactiva está en `/docs`. Las comprobaciones operativas están en `/health` y `/ready`.

### Administrador inicial

Con el servidor detenido o en otra consola, desde `backend` ejecuta:

```powershell
python -m app.bootstrap_admin
```

El programa solicita usuario y contraseña de forma interactiva. No existe una cuenta ni contraseña predeterminada. Este procedimiento puede promover una cuenta existente a administradora.

### Interfaz web

```powershell
cd frontend
npm install
npm start
```

Para una API en otro origen, define `REACT_APP_API_URL` en `frontend/.env.local` con el origen de la API. Debe coincidir con `FRONTEND_ORIGINS`; en desarrollo, usa `localhost` en ambos extremos para que la cookie de sesión se envíe con las solicitudes.

## Funciones

- Menú local con búsqueda, filtros por categoría, detalle e ingredientes con cantidades.
- Recetas externas del servicio TheCocktailDB a través de un proxy del backend.
- Registro de clientes con nombre, correo, teléfono, documento, dirección y ciudad.
- Carrito, servicios adicionales, creación y consulta de pedidos y programación de entrega.
- Panel de personal para mantener cócteles, costos de ingredientes, precios, imágenes, servicios y estados de pedido.
- Texto alternativo editable para cada imagen de producto, usado en las vistas de catálogo y detalle.
- Imágenes limitadas a 5 MB y formatos JPG, PNG, GIF o WebP; los archivos reciben nombres aleatorios.
- Respuestas de error uniformes, rutas versionadas, control de roles y compatibilidad con pantallas móviles.

## Arquitectura y contrato de pedidos

La funcionalidad vertical de referencia es crear un pedido:

```text
Frontend → POST /api/v1/orders → route/controller → service → repository → SQLAlchemy/SQLite
          ← OrderRead JSON ←───────────────────────────────────────────────────────────────
```

La ruta HTTP valida identidad y formato, el servicio comprueba disponibilidad y calcula el total, y el repositorio concentra las consultas y escrituras. El frontend nunca envía precios confiables: estos se obtienen del catálogo del servidor. Request, response, códigos HTTP y pruebas están descritos en [docs/CONTRATO_PEDIDOS.md](docs/CONTRATO_PEDIDOS.md); el estado del proyecto está en [docs/SEMÁFORO.md](docs/SEMÁFORO.md).

## Migraciones, pruebas y copias

Al iniciar la API se aplica el esquema versionado con Alembic. La migración `20261110_0002` agrega el texto alternativo a las imágenes de los cócteles. Para los productos existentes, el campo empieza vacío y el catálogo usa el nombre del cóctel. La revisión inicial crea una base vacía o adopta el SQLite anterior y conserva sus registros. Como puede adoptar datos existentes, la revisión base no permite `downgrade`; para volver a un estado anterior se debe restaurar una copia verificada.

```powershell
cd backend
python -m alembic upgrade head
python -m pip install -r requirements-test.txt
python -m pytest tests -v
```

Para ejecutar todas las pruebas de la Unidad 3 desde la raíz de `cocktail-app`, después de instalar las dependencias del backend y ejecutar `npm ci` en `frontend`:

```powershell
python scripts/run_unit3.py
```

El ejecutor selecciona `backend/venv` si existe, aísla la base y las imágenes antes de importar la aplicación, y ejecuta las pruebas del backend, las de React y el ejemplo corregido de CitaSalud. Guarda la consola y los conteos en `docs/unidad3/evidencias`; devuelve un código distinto de cero si falla una etapa. `--repeat 3` permite observar la estabilidad en tres ciclos independientes. El informe y las instrucciones están en [docs/unidad3/ENTREGA.md](docs/unidad3/ENTREGA.md).

Para crear una copia verificada de la base y las imágenes (retención local por defecto de 30 días):

```powershell
python -m scripts.backup_sqlite
```

Para extraer y validar una copia en una carpeta nueva, sin reemplazar la base activa:

```powershell
python -m scripts.backup_sqlite --restore .\backups\elgrillo-backup-YYYYMMDDTHHMMSSZ.zip --restore-to .\restore-check
```

## Ejecución con Docker Compose

Configura primero `backend/.env` como se describe arriba y luego desde la raíz:

```powershell
docker compose up --build
```

La interfaz queda en `http://localhost:3000`, la API en `http://localhost:8000`, y los datos e imágenes persisten en el volumen `grillo_data`. La imagen de la API y la del frontend usan usuarios no root. Para producción se necesita todavía un proxy TLS, orígenes y URLs reales, almacenamiento de backups fuera del host y revisar la configuración con los secretos del ambiente.

## Datos y pagos

La aplicación crea tablas nuevas y aplica cambios aditivos al archivo SQLite existente. No borra los datos previos. Las cuentas antiguas con rol administrador pasan a cliente al aplicar la actualización; usa el comando de administrador para volver a otorgar el rol autorizado. Los cócteles antiguos sin precio válido quedan ocultos hasta que el personal los complete con un precio real.

Para habilitar Wompi, configura `WOMPI_PUBLIC_KEY`, `WOMPI_INTEGRITY_SECRET` y `WOMPI_EVENTS_SECRET` con credenciales del ambiente elegido. En producción usa HTTPS y configura en Wompi el endpoint público `https://tu-dominio/api/v1/orders/wompi-webhook`. Un retorno del navegador no confirma el pago; solo el evento firmado y validado actualiza el pedido. Sin estas credenciales, se puede elegir pago contra entrega, pero no iniciar un pago en línea.

Completa teléfono, dirección, correo e Instagram del negocio con datos reales en el archivo `.env`; la interfaz no inventa esos datos. El carrito se guarda localmente en el navegador. La cookie de sesión HTTP-only se crea al iniciar sesión o registrarse; la aplicación no utiliza cookies de analítica.

## Límites conocidos

- SQLite y Alembic cubren el desarrollo y la actualización del esquema local; PostgreSQL aún no está configurado ni probado como base compartida.
- Hay pruebas automáticas de API, servicios, migración y backup, además de CI para frontend y backend; aún faltan pruebas de pantallas, revisión manual de accesibilidad, métricas y alertas.
- Se añadió Docker Compose para desarrollo. No hay despliegue productivo, proxy TLS, backups externos ni política de recuperación operativa.
- La integración de Wompi requiere credenciales, URL pública HTTPS y configuración de webhooks antes de aceptar pagos reales.
