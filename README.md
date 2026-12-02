# Django Starter

Plantilla base para proyectos Django.

## Ejecutar localmente con la misma base de datos de Render

Render y el servidor local pueden compartir PostgreSQL. En el panel de Render,
copia la **External Database URL** de la base de datos (no la URL interna, que
solo funciona dentro de Render) y úsala en `.env`:

```powershell
Copy-Item .env.example .env
```

Edita `.env` y reemplaza `DATABASE_URL` por la URL externa real. No compartas ni
subas ese archivo: `.env` está excluido de Git. Si no se define `DATABASE_URL`,
Django conserva SQLite para desarrollo aislado; para compartir datos con Render,
la URL de PostgreSQL sí es necesaria. Las conexiones PostgreSQL remotas usan SSL.
Con la URL externa de Render, las operaciones locales escriben directamente en
la base de producción.

Instala dependencias, aplica las migraciones y luego inicia el servidor local:

```powershell
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

### Inicio de sesión con Google en localhost

La aplicación Google guardada en Django Admin > **Social applications** se lee
de la base compartida, si está asociada al sitio cuyo ID coincide con `SITE_ID`
(por defecto `2`). En Google Cloud Console, agrega esta URI de redirección al
cliente OAuth web:

```text
http://localhost:8000/accounts/google/login/callback/
```

Agrega también la URI de Render que corresponda a tu dominio desplegado. Como
alternativa, define `GOOGLE_CLIENT_ID` y `GOOGLE_CLIENT_SECRET` en `.env` y en
las variables de entorno de Render. La URI local debe estar autorizada en
Google para completar el retorno a localhost.

Para este despliegue, la URI de retorno de Render es:

```text
https://educatec.onrender.com/accounts/google/login/callback/
```

## 1. Clonar el proyecto

```bash
git clone <url-del-repositorio>
cd mi_parte
```

## 2. Crear entorno virtual

```bash
python3 -m venv env
python -m venv env
```

## 3. Activar entorno virtual
py
### Windows

```bash
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
env\Scripts\activate
```

### Configuracion de llaves local
```bash
coy .env
copy .env.example .env
```
### Linux / Mac

```bash
source env/bin/activate
```

## 4. Instalar dependencias

Si existe el archivo requirements.txt:

```bash
pip install -r requirements.txt
```

O instalar manualmente.:

```bash
pip install django
pip install django-allauth
pip install PyJWT
pip install cryptography
pip install django-embed-video
pip install pillow
pip install reportlab
pip install openpyxl
pip install django-extensions
pip install pydotplus
pip install pandas openpyxl
```

## 5. Instalar Graphviz (requerido por django-extensions)

`django-extensions` usa el comando `graph_models` para generar diagramas del
modelo de datos, y este necesita el programa **Graphviz** instalado en el
sistema (no se instala con pip).

1. Descarga la versión ZIP desde el sitio oficial:
   👉 https://graphviz.org/download/
2. Extrae el contenido en una carpeta de tu preferencia (evita nombres con
   espacios o caracteres especiales, ejemplo: `C:\Graphviz`).
3. Agrega Graphviz al PATH (solo para la sesión actual de la terminal):

   **Windows (CMD):**
   ```bash
   set PATH=C:\Graphviz\bin;%PATH%
   ```
   Ajusta la ruta según la ubicación donde hayas descomprimido Graphviz.

4. Verifica la instalación:
   ```bash
   dot -V
   ```
   Deberías ver algo como `dot - graphviz version 15.0.0 (...)`.

> Nota: si cierras la terminal, la variable PATH configurada con `set` se
> pierde y debes repetir el paso 3. Si quieres que sea permanente, agrégala
> desde "Variables de entorno del sistema" en Windows.

## 6. Agregar `django_extensions` a `INSTALLED_APPS`

En `settings.py`, agrega la app (una sola vez, sin duplicarla):

```python
INSTALLED_APPS = [
    ...
    'django_extensions',
]
```

## 7. Crear migraciones

```bash
python manage.py makemigrations
```

## 8. Aplicar migraciones

```bash
python manage.py migrate
```

## 9. Crear superusuario

```bash
python manage.py createsuperuser
```

## 10. Ejecutar servidor

```bash
python manage.py runserver
```

Abrir en el navegador:

```text
http://127.0.0.1:8000/
```

## Dependencias utilizadas

- Django
- django-allauth
- django-embed-video
- Pillow
- ReportLab
- OpenPyXL
- django-extensions
- pydotplus
- Graphviz (programa externo, no se instala con pip)

## Generar requirements.txt

Después de instalar todas las librerías:

```bash
pip freeze > requirements.txt
```

## Actualizar requirements.txt

Cada vez que instales una nueva librería:

```bash
pip freeze > requirements.txt
```

## Reporte de notas (Excel y PDF)

Para que funcionen los reportes:

```bash
pip install reportlab openpyxl
```

o

```bash
pip install -r requirements.txt
```

## Generar diagrama del modelo de datos

Una vez instalado Graphviz y `django-extensions` (ver pasos 5 y 6):

```bash
python manage.py graph_models -a -o diagrama.png
```

Esto genera una imagen `diagrama.png` con el diagrama de todos los modelos
de la aplicación.

## Documentacion Final del proyecto

```bash
https://docs.google.com/document/d/1eJkrSnKn4-1FR5Jp-ycxFhXxSG62HRXKtZRv06OV84M/edit?usp=drive_link
```
