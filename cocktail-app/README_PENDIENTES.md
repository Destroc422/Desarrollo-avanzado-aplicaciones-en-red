# Pendientes posteriores al refactor cliente-servidor

Este documento reúne el trabajo necesario para llevar la aplicación desde el
refactor funcional a un nivel seguro, mantenible y desplegable. Las prioridades
se ordenan por riesgo e impacto: `P0` debe resolverse antes de publicar una
versión accesible fuera del equipo de desarrollo.

## P0 — Bloqueantes de seguridad y operación

### Seguridad y gestión de secretos

- [x] Mover `SECRET_KEY`, URL de base de datos, orígenes CORS, credenciales
  iniciales y demás configuración sensible a variables de entorno validadas al
  arrancar la aplicación.
- [x] Añadir un archivo `.env.example` sin valores reales y asegurar que `.env`,
  bases de datos locales, directorios de subida y entornos virtuales estén
  ignorados por Git.
- [x] Eliminar credenciales por defecto, accesos de diagnóstico y cualquier
  secreto embebido en el código.
- [x] Restringir CORS a los orígenes configurados. **Pendiente:** terminar la
  configuración de HTTPS en el entorno de producción.
- [x] Validar y limitar las cargas de archivos: autenticación, tipo MIME,
  extensión, tamaño máximo, nombre generado por el servidor y protección contra
  recorridos de directorio.

**Criterios de finalización verificables**

- La aplicación no inicia si falta una variable crítica y explica cuál falta sin
  revelar secretos.
- Una búsqueda por `SECRET`, `PASSWORD` y claves conocidas no encuentra valores
  sensibles en archivos versionados.
- Un origen no autorizado no recibe cabeceras CORS; uno autorizado sí.
- Las pruebas de carga rechazan archivos ejecutables, extensiones falsas,
  nombres con `../` y archivos que exceden el límite configurado.

### Gestión de usuarios y roles

- [x] Definir roles explícitos (`admin`, `editor` y `customer`) y permisos por
  operación, en vez de depender únicamente de que exista un JWT válido.
- [x] Limitar la creación, desactivación y cambio de rol de usuarios a
  administradores autorizados; establecer un flujo seguro para el primer
  administrador.
- [x] Incluir expiración configurable de sesión y respuestas uniformes ante
  sesiones inválidas. **Pendiente:** implementar revocación/rotación si el
  despliegue lo requiere.
- [x] No registrar contraseñas, tokens ni datos de autenticación en consola o
  logs.

**Criterios de finalización verificables**

- Una petición sin token responde `401`, una con permiso insuficiente `403` y
  un administrador autorizado puede completar el flujo esperado.
- No existe un endpoint público que permita escalar privilegios.
- Las pruebas cubren al menos los casos de token vencido, token inválido,
  usuario desactivado y acceso por rol.

## P1 — Estabilidad, datos y calidad

### Migraciones y preparación para producción

- [x] Sustituir la creación automática de tablas por una revisión inicial
  versionada con Alembic y documentar actualización/restauración. La revisión
  base no permite `downgrade` porque podría adoptar tablas con datos previos;
  para volver a un estado anterior se restaura una copia verificada.
- [ ] Mantener SQLite únicamente para desarrollo y configurar PostgreSQL para
  los entornos compartidos o de producción.
- [x] Usar rutas absolutas configurables para la base de datos y el
  almacenamiento de imágenes, para que el directorio de trabajo no cambie el
  comportamiento.
- [x] Añadir script de copia SQLite e imágenes, comprobación de integridad,
  extracción a una carpeta aislada y retención local configurable.

**Criterios de finalización verificables**

- En una base vacía, el comando de migración crea el esquema completo sin
  ejecutar código de siembra involuntario.
- La revisión inicial se aplica en bases nuevas y SQLite legado; al no ser
  reversible con seguridad, la vuelta atrás se realiza restaurando una copia
  verificada.
- La aplicación se conecta a PostgreSQL mediante configuración de entorno y
  ejecuta su suite de pruebas de integración.
- Se puede restaurar una copia de seguridad documentada en un entorno aislado.

### Pruebas y CI

- [x] Añadir pruebas unitarias para reglas de pedidos, validaciones,
  autorización y privacidad entre clientes.
- [x] Añadir pruebas de API para creación de pedidos, autenticación,
  autorización, validación y recurso inexistente. **Pendiente:** ampliar la
  cobertura de CRUD, filtros y carga de imágenes.
- [x] Añadir pruebas de interfaz para estados de carga, vacío, error, formulario
  de administración y cierre de sesión. Queda ampliar validaciones y CRUD.
- [x] Configurar integración continua para las pruebas de backend, pruebas
  frontend disponibles, lint estricto y build de producción. **Pendiente:**
  formateo y análisis de dependencias.

**Criterios de finalización verificables**

- Los comandos documentados de pruebas de backend y frontend terminan con
  código `0` en una instalación limpia.
- Cada cambio en una rama ejecuta lint, build y pruebas en CI; un fallo bloquea
  la integración.
- Los flujos críticos cubren respuestas `200`, `201`, `400`, `401`, `403`,
  `404` y validación de errores en pruebas automatizadas.

### Contrato y evolución de la API

- [x] Mantener un contrato único versionado bajo `/api/v1` y eliminar rutas o
  servidores heredados cuando todos los clientes hayan migrado.
- [x] Documentar paginación, filtros, ordenamiento, formatos de error y el DTO
  de cóctel en OpenAPI y en el README.
- [x] Centralizar el cliente HTTP del frontend, incluyendo URL base por entorno,
  encabezado de autorización y manejo consistente de errores `401`.

**Criterios de finalización verificables**

- El catálogo público y el panel administrativo consumen la misma API y no
  realizan llamadas directas a una fuente externa desde componentes.
- La documentación OpenAPI muestra y valida todos los endpoints públicos.
- Un cambio incompatible se publica en una nueva versión de API o cuenta con un
  plan de deprecación documentado.

## P2 — Experiencia, observabilidad y mantenibilidad

### Observabilidad

- [x] Implementar logs JSON con identificador validado, usuario anonimizado con
  HMAC, ruta, método, estado, fecha y duración. Los errores evitan exponer
  trazas al cliente. **Pendiente:** recogerlos en un agregador operativo.
- [x] Exponer endpoints de salud y preparación (`/health` y `/ready`) sin datos
  sensibles.
- [ ] Registrar métricas operativas: latencia, tasa de errores, autenticaciones,
  cargas de imágenes y disponibilidad de base de datos.
- [ ] Configurar alertas para errores sostenidos, fallos de base de datos y uso
  anómalo de almacenamiento.

**Criterios de finalización verificables**

- Cada respuesta de la API puede correlacionarse con un identificador de
  solicitud en los logs.
- Los endpoints de salud diferencian entre proceso vivo y dependencia lista.
- Se puede consultar un panel o salida agregada con errores 5xx y latencia por
  endpoint durante una prueba controlada.

### Gestión de imágenes

- [x] Usar nombres únicos y volumen persistente en el Compose de desarrollo;
  al reemplazar o eliminar un producto se limpia su imagen local.
- [ ] Usar almacenamiento de objetos/CDN en producción cuando corresponda y
  generar miniaturas optimizadas.
- [x] Conservar `alt` descriptivo como dato editable del cóctel y usarlo en
  las imágenes del catálogo y del detalle.

**Criterios de finalización verificables**

- Dos cargas con el mismo nombre no sobrescriben contenido existente.
- Las tarjetas cargan una variante optimizada y el detalle puede acceder a la
  imagen adecuada.
- Una eliminación de cóctel no deja medios sin referencia, según una tarea de
  limpieza comprobable.

### Accesibilidad y experiencia de usuario

- [ ] Usar elementos semánticos, etiquetas asociadas a controles, foco visible,
  navegación completa por teclado y contraste suficiente.
- [x] Gestionar el foco, contener navegación `Tab` y cerrar con `Escape` en
  modales; anunciar estados de carga y errores mediante regiones accesibles.
- [ ] Proporcionar textos alternativos útiles, estados vacíos y mensajes de
  error recuperables en catálogo, autenticación y administración.
- [ ] Verificar diseño adaptable en móvil, tableta y escritorio.

**Criterios de finalización verificables**

- Se completa la búsqueda, inicio de sesión y CRUD básico usando solo teclado.
- Un análisis automatizado de accesibilidad no informa errores críticos ni de
  contraste en las rutas principales.
- Las pruebas manuales en anchos de 320 px, 768 px y 1280 px no producen
  desbordamiento horizontal ni controles inaccesibles.

## P3 — Entrega y despliegue

### Despliegue reproducible

- [x] Crear imágenes de contenedor para frontend y backend y un
  `docker-compose` integrado para desarrollo.
- [ ] Definir variables de entorno por ambiente, un proxy inverso/TLS y una
  configuración separada para desarrollo, pruebas y producción.
- [x] Automatizar pruebas y build en CI. **Pendiente:** automatizar el
  despliegue en un ambiente externo después de aprobar migraciones y salud.
- [ ] Documentar configuración, arranque local, despliegue, reversión y
  respuesta ante incidentes.

**Criterios de finalización verificables**

- Una persona nueva puede levantar el sistema completo con el procedimiento
  documentado y acceder al frontend, API, documentación y persistencia.
- Una publicación en entorno de prueba ejecuta migraciones, pasa health checks
  y permite volver a la versión anterior sin pérdida de datos.
- Las imágenes de contenedor no se ejecutan como `root`, no incluyen secretos y
  superan el análisis de vulnerabilidades acordado por el equipo.

## Estado tras las correcciones de noviembre de 2026

El flujo de pedido ahora está separado entre route/controller, service y
repository. Se añadieron pruebas de servicio y API, una revisión inicial de
Alembic compatible con el esquema SQLite anterior, pruebas de migración y un
script probado para copiar/restaurar SQLite e imágenes. Se añadieron CI y
Docker Compose de desarrollo. Pasan las 14 pruebas de backend, las 6 pruebas de
frontend, lint estricto y build de producción. Los escenarios de catálogo,
formulario de administración y cierre de sesión ya tienen cobertura; siguen
pendientes más validaciones y CRUD. El Compose y los servicios externos deben
probarse en un ambiente de despliegue. `docker compose config` valida; la
construcción de imágenes queda sin comprobar mientras Docker Desktop Engine no
esté iniciado.

La API incorpora logs JSON por solicitud, un ID de correlación devuelto en
`X-Request-ID` y un identificador de actor con HMAC; los logs no incluyen
credenciales ni datos de contacto.

Wompi requiere credenciales reales, URL HTTPS pública y webhook configurado; el
catálogo y los datos de contacto deben completarse con precios e información
reales. PostgreSQL, observabilidad, accesibilidad manual, optimización de
imágenes, CI de despliegue y backups externos siguen pendientes.

## Revisión de cierre

Antes de declarar el proyecto listo, comprobar que todos los puntos `P0` y
`P1` estén completados, que no queden secretos ni archivos generados en el
control de versiones y que la demostración cubra catálogo público,
autenticación, autorización, CRUD, imagen, prueba automatizada y despliegue
desde una instalación limpia.
