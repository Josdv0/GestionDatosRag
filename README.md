# Gestión de Datos Personales

Aplicación web CRUD construida con **Django 6.1**, autenticación Microsoft
Entra ID, integración RAG con n8n y arquitectura preparada para contenedores.

El proyecto permite registrar personas, consultar datos, modificar registros,
eliminar información y revisar el historial de transacciones desde una interfaz
responsive con tema claro y oscuro.

## Características principales

- Página principal con resumen del sistema y accesos rápidos.
- CRUD completo de personas.
- Validaciones de documento, nombres, apellidos, nacimiento, género, correo,
  celular y fotografía.
- Documento único por persona.
- Foto JPG/PNG de máximo 2 MB.
- Historial persistente de creación, modificación, eliminación y consultas RAG.
- Filtros del historial por tipo de documento, número y fecha.
- Consulta en lenguaje natural mediante webhook n8n.
- API protegida para que n8n consulte los registros.
- Inicio de sesión Microsoft Entra ID mediante SSO.
- Acceso local para desarrollo.
- Diseño responsive desde móviles hasta pantallas grandes.
- Modo claro y oscuro.
- Arquitectura con servicios independientes y PostgreSQL.

## Tecnologías

| Componente | Tecnología |
| --- | --- |
| Backend | Django 6.1 |
| Base de datos local | SQLite |
| Base de datos contenedorizada | PostgreSQL 17 |
| Autenticación | django-allauth + Microsoft Entra ID |
| Integración IA/RAG | n8n mediante webhook |
| Fotografías | Pillow |
| Contenedores | Docker Compose |
| Frontend | Django Templates, CSS y JavaScript |

## Inicio rápido local

Requisitos:

- Python 3.15 recomendado.
- PowerShell en Windows para los asistentes `.cmd`.

Instala dependencias y prepara la base de datos:

```powershell
python -m pip install -r requirements.txt
python manage.py migrate
```

Crear usuario local de desarrollo:

```powershell
.\crear-admin.cmd
```

El asistente solicita usuario, correo y contraseña. También puede ejecutarse
directamente:

```powershell
.\crear-admin.ps1 -Username "admin" -Email "admin@example.com"
```

Inicia el servidor:

```powershell
python manage.py runserver
```

Abre:

```text
http://127.0.0.1:8000/accounts/login/
```

Con `DJANGO_DEBUG=True`, la pantalla de acceso incluye el formulario local.

## Inicio rápido con Docker

El proyecto incluye servicios independientes para cada opción principal:

- `app`: página principal y autenticación.
- `create-service`: crear personas.
- `modify-service`: modificar personas.
- `consult-service`: consultar personas.
- `delete-service`: eliminar personas.
- `log-service`: historial de actividad.
- `rag-service`: consulta RAG.
- `db`: PostgreSQL.

Crea el archivo de entorno:

```powershell
Copy-Item .env.example .env
```

Edita `.env` y luego inicia:

```powershell
docker compose up --build
```

Aplicación principal:

```text
http://localhost:8000/
```

Servicios:

| Servicio | URL |
| --- | --- |
| Crear | `http://localhost:8001/crear/` |
| Modificar | `http://localhost:8002/modificar/` |
| Consultar | `http://localhost:8003/consultar/` |
| Eliminar | `http://localhost:8004/borrar/` |
| Historial | `http://localhost:8005/log/` |
| Consulta RAG | `http://localhost:8006/lenguaje-natural/` |

Los servicios comparten PostgreSQL y el volumen de fotografías.

## Datos personales solicitados

| Campo | Reglas |
| --- | --- |
| Tipo de documento | Cédula o Tarjeta de identidad |
| Número de documento | Solo números, máximo 10 caracteres |
| Primer nombre | Solo letras, máximo 30 caracteres |
| Segundo nombre | Opcional, solo letras, máximo 30 caracteres |
| Apellidos | Solo letras, máximo 60 caracteres |
| Fecha de nacimiento | Formato `dd-mm-yyyy`, no puede ser futura |
| Género | Masculino, Femenino, No binario o Prefiero no reportar |
| Correo electrónico | Formato de correo válido |
| Celular | Solo números, máximo 16 caracteres |
| Foto | JPG o PNG, máximo 2 MB |

## Rutas principales

| Ruta | Función |
| --- | --- |
| `/` | Página principal |
| `/crear/` | Registrar persona |
| `/modificar/` | Seleccionar persona para modificar |
| `/modificar/<id>/` | Actualizar persona |
| `/consultar/` | Buscar personas |
| `/borrar/` | Seleccionar persona para eliminar |
| `/borrar/<id>/` | Confirmar eliminación |
| `/lenguaje-natural/` | Consulta RAG con n8n |
| `/log/` | Historial de actividad |
| `/api/n8n/personas/` | API protegida de personas |
| `/accounts/login/` | Inicio de sesión |
| `/admin/` | Administración Django |

## Microsoft Entra ID

El proyecto usa django-allauth con el proveedor Microsoft.

Registra esta URI de callback en Microsoft Entra ID:

```text
http://127.0.0.1:8000/accounts/microsoft/login/callback/
```

En producción utiliza el dominio HTTPS de la aplicación.

Configura mediante el asistente de Windows:

```powershell
.\configurar-entra.cmd
```

El asistente solicita:

- ID de aplicación.
- Secreto de aplicación — entrada oculta.
- Tenant ID — `common` por defecto.

Los valores se guardan en `.env`. Este asistente está pensado para el flujo
Docker Compose.

Variables relacionadas:

```text
MICROSOFT_CLIENT_ID
MICROSOFT_CLIENT_SECRET
MICROSOFT_TENANT_ID
```

## Integración n8n

La consulta RAG utiliza exclusivamente n8n. No existe una respuesta local de
respaldo.

Configura el webhook:

```powershell
.\configurar-n8n.cmd
```

O define las variables manualmente:

```powershell
$env:N8N_WEBHOOK_URL = "http://localhost:5678/webhook/crud-rag"
$env:N8N_WEBHOOK_SECRET = "secreto-del-webhook"
$env:N8N_API_TOKEN = "token-de-consulta"
python manage.py runserver
```

Variables:

| Variable | Uso |
| --- | --- |
| `N8N_WEBHOOK_URL` | URL del webhook RAG |
| `N8N_WEBHOOK_SECRET` | Secreto enviado como `X-N8N-Secret` |
| `N8N_API_TOKEN` | Token para consultar la API de personas |
| `N8N_TIMEOUT` | Tiempo máximo de espera, por defecto 10 segundos |
| `N8N_EDITOR_URL` | URL del editor n8n, por defecto `https://n8n.io/` |

El webhook recibe:

```json
{
  "question": "¿Cuál es la persona más joven registrada?",
  "source": "django-crud"
}
```

El flujo n8n debe finalizar con un nodo **Respond to Webhook**. La aplicación
admite respuestas JSON en `answer`, `response`, `output`, `text`, `result`,
`message`, `content`, `body`, `data` o `json`, además de texto plano.

### API de datos para n8n

Solicitud:

```http
GET /api/n8n/personas/?q=Ana&limit=50
X-N8N-Token: token-de-consulta
```

- `q`: filtro opcional por nombre, documento, género, correo o celular.
- `limit`: cantidad máxima, entre 1 y 100.
- El encabezado `X-N8N-Token` es obligatorio.

La respuesta contiene nombres completos, valores originales y etiquetas
legibles de tipo de documento y género.

## Variables de entorno

El archivo `.env.example` contiene una configuración de referencia.

Principales variables:

| Variable | Descripción |
| --- | --- |
| `DJANGO_SECRET_KEY` | Clave secreta de Django |
| `DJANGO_DEBUG` | Activa modo desarrollo |
| `DJANGO_ALLOWED_HOSTS` | Hosts permitidos separados por coma |
| `DB_NAME` | Nombre de la base PostgreSQL |
| `DB_USER` | Usuario PostgreSQL |
| `DB_PASSWORD` | Contraseña PostgreSQL |
| `SERVICE_MODE` | Modo de microservicio |
| `SERVICE_*_URL` | URLs de los servicios en el menú |

Para producción:

- Cambia `DJANGO_SECRET_KEY`.
- Usa `DJANGO_DEBUG=False`.
- Configura `DJANGO_ALLOWED_HOSTS`.
- Usa HTTPS.
- Usa secretos seguros para Entra ID, n8n y PostgreSQL.
- Configura el callback de Entra con el dominio HTTPS.

## Pruebas

Ejecuta toda la suite:

```powershell
python manage.py test
```

Comprueba configuración y migraciones:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
```

## Estructura del proyecto

```text
CRUD/
├── config/                  Configuración Django y middleware
├── persons/                 Aplicación principal
│   ├── migrations/          Migraciones de base de datos
│   ├── static/persons/      CSS, JavaScript e imágenes
│   ├── templates/persons/   Plantillas CRUD y dashboard
│   ├── forms.py             Validación de formularios
│   ├── models.py            Personas y actividad
│   ├── services.py          Integración n8n
│   ├── views.py             Vistas y API
│   └── tests.py             Pruebas
├── templates/account/       Pantalla de inicio de sesión
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── configurar-entra.cmd
├── configurar-n8n.cmd
└── crear-admin.cmd
```

## Seguridad

- Las vistas CRUD requieren autenticación.
- La API n8n requiere `X-N8N-Token`.
- Los secretos no se incluyen en el código fuente.
- Las consultas y respuestas RAG quedan registradas.
- La aplicación usa protección CSRF de Django.
- El acceso local está disponible únicamente con modo debug.

## Solución de problemas

### Vercel responde `no such table: django_site`

El despliegue necesita una base PostgreSQL persistente y migraciones ejecutadas.

1. Define `DATABASE_URL` o `POSTGRES_URL` en las variables de entorno de Vercel.
2. Asegúrate de que `vercel.json` esté en la raíz del proyecto.
3. Redespliega para ejecutar el `buildCommand` de migraciones.

No uses SQLite en Vercel: `/tmp/db.sqlite3` no es persistente entre
invocaciones.

### Conectar Neon PostgreSQL

Define `DATABASE_URL` con la URL de Neon. La URL debe conservar
`sslmode=require` y `channel_binding=require`.

Para desarrollo local, el proyecto carga automáticamente el archivo `.env`.
No copies la URL real en `README.md`, código fuente o commits.

### Microsoft responde `AADSTS50014`

El ID de aplicación está vacío o no se cargó. Ejecuta
`configurar-entra.cmd` y verifica `MICROSOFT_CLIENT_ID`,
`MICROSOFT_CLIENT_SECRET` y `MICROSOFT_TENANT_ID`.

### n8n no responde

Verifica:

- Que `N8N_WEBHOOK_URL` sea una URL válida.
- Que el webhook esté activo.
- Que el flujo termine con **Respond to Webhook**.
- Que el secreto coincida con `N8N_WEBHOOK_SECRET`.

### Docker no inicia

Comprueba que Docker Desktop esté abierto y ejecuta:

```powershell
docker compose config
docker compose up --build
```
