# Prompt: configurar PostgreSQL para Gestión de Datos Personales

Copia el siguiente texto en ChatGPT, Copilot, Claude o cualquier asistente
capaz de trabajar con PostgreSQL:

---

Actúa como arquitecto de bases de datos PostgreSQL y especialista en Django.

Necesito preparar una base de datos PostgreSQL para el proyecto
**Gestión de Datos Personales**.

## Objetivo

Crear una configuración PostgreSQL segura, persistente y lista para producción,
compatible con Django 6.1 y el proyecto actual.

El proyecto usa:

- Django 6.1.
- `psycopg[binary]`.
- Migraciones de Django.
- Variables `DATABASE_URL`, `POSTGRES_URL`,
  `POSTGRES_URL_NON_POOLING`, `DB_HOST`, `DB_NAME`, `DB_USER`,
  `DB_PASSWORD`, `DB_PORT` y `DB_CONN_MAX_AGE`.
- Entorno local con Docker Compose.
- Despliegue en Vercel.
- `django-allauth` y Microsoft Entra ID.
- n8n mediante webhook y API protegida.

## Requisitos de la base

1. Crear una base PostgreSQL nueva con nombre configurable.
2. Crear un usuario de aplicación con permisos mínimos necesarios.
3. No usar el usuario administrador para ejecutar la aplicación.
4. Configurar SSL cuando el proveedor lo requiera.
5. Configurar pooling cuando el proveedor lo permita.
6. Evitar datos de prueba o datos semilla salvo que se soliciten.
7. Usar nombres de tablas y columnas compatibles con las migraciones de Django.
8. Crear las tablas mediante migraciones de Django, no mediante SQL manual
   independiente.
9. Proteger las credenciales y no incluir secretos reales en respuestas.
10. Entregar instrucciones para ejecutar migraciones y verificar la conexión.

## Modelo de datos principal

### Tabla `persons_person`

Campos:

- `id`: clave primaria bigint autoincremental.
- `document_type`: texto, máximo 20 caracteres. Valores permitidos:
  `CC` y `TI`.
- `document_number`: texto, máximo 10 caracteres, único. Solo números.
- `first_name`: texto, máximo 30 caracteres. No contiene números.
- `second_name`: texto, máximo 30 caracteres, opcional. No contiene números.
- `last_names`: texto, máximo 60 caracteres. No contiene números.
- `birth_date`: fecha.
- `gender`: texto, máximo 20 caracteres. Valores permitidos:
  `FEMALE`, `MALE`, `NO_BINARY`, `PREFER_NOT`.
- `email`: correo electrónico, máximo 120 caracteres.
- `mobile`: texto, máximo 16 caracteres. Solo números.
- `photo`: ruta de fotografía, opcional.
- `created_at`: fecha y hora de creación.
- `updated_at`: fecha y hora de actualización.

Restricciones:

- `document_number` debe ser único.
- `birth_date` no puede ser futura.
- Los nombres y apellidos no deben contener números.
- El celular solo debe contener números.
- El correo debe tener formato válido.

### Tabla `persons_activitylog`

Campos:

- `id`: clave primaria bigint autoincremental.
- `action`: texto, máximo 20 caracteres.
  Valores: `CREATE`, `UPDATE`, `DELETE`, `NATURAL_QUERY`.
- `details`: texto largo.
- `document_type`: texto, máximo 20 caracteres, opcional.
- `document_number`: texto, máximo 10 caracteres, opcional.
- `question`: texto largo, opcional.
- `response`: texto largo, opcional.
- `created_at`: fecha y hora de creación.

Índices recomendados:

- Índice en `persons_activitylog.created_at`.
- Índice en `persons_activitylog.action`.
- Índice en `persons_activitylog.document_type`.
- Índice en `persons_activitylog.document_number`.

## Tablas adicionales

Django también necesita sus tablas estándar:

- `django_migrations`.
- `django_content_type`.
- `auth_permission`.
- `auth_group`.
- `auth_user`.
- `auth_group_permissions`.
- `auth_user_groups`.
- `auth_user_user_permissions`.
- `django_admin_log`.
- `django_session`.
- `django_site`.
- `account_emailaddress`.
- `socialaccount_socialapp`.
- `socialaccount_socialaccount`.
- `socialaccount_socialtoken`.

Estas tablas deben crearse mediante las migraciones de Django.

## Configuración de conexión

El proyecto debe aceptar una URL PostgreSQL con este formato:

```text
postgresql://usuario:contraseña@host:5432/nombre_base?sslmode=require
```

Para Docker Compose, la configuración debe usar:

```text
DB_HOST=db
DB_NAME=crud
DB_USER=crud
DB_PASSWORD=<contraseña>
DB_PORT=5432
```

Para Vercel, la variable principal debe ser:

```text
DATABASE_URL=<url_postgresql>
```

También pueden usarse:

```text
POSTGRES_URL=<url_postgresql>
POSTGRES_URL_NON_POOLING=<url_postgresql>
```

## Comandos esperados

Entregar comandos para:

1. Crear el usuario y la base PostgreSQL.
2. Conceder permisos mínimos.
3. Configurar variables de entorno.
4. Instalar dependencias:

   ```powershell
   python -m pip install -r requirements.txt
   ```

5. Verificar la conexión:

   ```powershell
   python manage.py check
   python manage.py showmigrations
   ```

6. Ejecutar migraciones:

   ```powershell
   python manage.py migrate
   ```

7. Crear usuario administrativo:

   ```powershell
   python manage.py createsuperuser
   ```

8. Ejecutar pruebas:

   ```powershell
   python manage.py test
   ```

## Entregables esperados

Devuelve:

1. SQL PostgreSQL para crear usuario y base.
2. SQL opcional para permisos y extensiones necesarias.
3. Ejemplo seguro de `DATABASE_URL`.
4. Ejemplo de `.env`.
5. Comandos de migración.
6. Lista de comprobaciones de seguridad.
7. Diferencias entre PostgreSQL local, Docker y Vercel.
8. Advertencias sobre SSL, pooling y persistencia.

No ejecutes cambios reales en ningún servidor. Primero explica los comandos
y marca los valores que el usuario debe reemplazar.

No inventes nombres de tablas fuera de las migraciones existentes.
No uses SQLite como solución persistente para Vercel.
No incluyas contraseñas reales ni datos personales reales.

---
