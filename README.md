# YouTube Playlist Extractor

Extrae el contenido de tus playlists de YouTube usando la API v3 de YouTube Data.

## 🚀 Instalación Rápida

### 1. Clonar o descargar el proyecto

```bash
git clone <url-del-repositorio>
cd youtube_content
```

### 2. Instalar dependencias con uv

```bash
# Instalar uv si no lo tienes
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows PowerShell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# Sincronizar dependencias
uv sync
```

### 3. Configurar credenciales de Google Cloud

1. Ir a [Google Cloud Console](https://console.cloud.google.com/)
2. Crear un proyecto nuevo o seleccionar uno existente
3. Habilitar la **YouTube Data API v3**
   - Ir a "APIs & Services" > "Library"
   - Buscar "YouTube Data API v3"
   - Click en "Enable"
4. Crear credenciales OAuth 2.0
   - Ir a "APIs & Services" > "Credentials"
   - Click en "Create Credentials" > "OAuth client ID"
   - Seleccionar "Desktop app" como tipo de aplicación
   - Descargar el archivo JSON
5. Guardar el archivo como `credentials.json` en una ubicación segura (NO en el directorio del proyecto)

### 4. Configurar variable de entorno

```bash
# macOS/Linux (bash/zsh)
export YOUTUBE_CREDENTIALS_PATH="/ruta/completa/a/tu/credentials.json"

# Para hacerlo permanente, agregar al ~/.bashrc o ~/.zshrc
echo 'export YOUTUBE_CREDENTIALS_PATH="/ruta/completa/a/tu/credentials.json"' >> ~/.zshrc
source ~/.zshrc

# Verificar que está configurada
echo $YOUTUBE_CREDENTIALS_PATH
```

### 5. Primera ejecución (autorización)

```bash
# Listar playlists (requiere autorización la primera vez)
uv run youtube_playlists.py --list
```

Se abrirá tu navegador para autorizar la aplicación. Después de autorizar, se creará el archivo `token.json` (ya está en `.gitignore`).

---

## 📖 Uso

### Comandos básicos

```bash
# Ver ayuda
uv run youtube_playlists.py --help

# Listar todas tus playlists
uv run youtube_playlists.py --list

# Exportar todas tus playlists
uv run youtube_playlists.py

# Exportar una playlist específica de tu canal
uv run youtube_playlists.py --playlist "Python"

# Exportar una playlist pública por URL
uv run youtube_playlists.py --url "https://www.youtube.com/playlist?list=PLxxxxx"

# Exportar una playlist pública por ID
uv run youtube_playlists.py --id "PLdxuOh58KNA5J8PWsu1PZ550VIAeYDNMR"

# Exportar con nombres de archivo personalizados
uv run youtube_playlists.py --url "URL" -o output.json -u urls.txt

# Exportar sin archivo de URLs
uv run youtube_playlists.py --id "PLxxxxx" --no-urls
```

### Exportar playlists públicas

Puedes extraer el contenido de cualquier playlist pública sin importar quién sea el propietario:

```bash
# Desde URL de playlist completa
uv run youtube_playlists.py --url "https://www.youtube.com/playlist?list=PLxxxxx"

# Desde URL de video (extrae el playlist_id del parámetro list=)
uv run youtube_playlists.py --url "https://www.youtube.com/watch?v=xxxxx&list=PLxxxxx"

# Directamente por ID
uv run youtube_playlists.py --id "PLdxuOh58KNA5J8PWsu1PZ550VIAeYDNMR"
```

### Búsqueda parcial en tu canal

```bash
# Encuentra todas las playlists que contengan "data"
uv run youtube_playlists.py --playlist "data"
# Resultado: exporta "data", "Databricks", "Data warehouse", "PBI - Data"
```

### Búsqueda parcial

```bash
# Encuentra todas las playlists que contengan "data"
uv run youtube_playlists.py --playlist "data"
# Resultado: exporta "data", "Databricks", "Data warehouse", "PBI - Data"
```

---

## 📁 Archivos generados

| Archivo | Descripción |
|---------|-------------|
| `playlists_export.json` | Datos completos en formato JSON |
| `playlists_urls.txt` | Lista de URLs de videos (una por línea) |
| `token.json` | Token de autenticación OAuth (auto-generado) |

---

## 🔒 Seguridad

### Permisos de archivos

Los archivos generados automáticamente tienen permisos restrictivos:

- Archivos de salida: `-rw-------` (solo propietario)
- Token OAuth: `-rw-------` (solo propietario)

### Protección de credenciales

```bash
# Establecer permisos restrictivos en credentials.json
chmod 600 /ruta/a/tu/credentials.json

# Nunca commitear estos archivos (ya están en .gitignore)
# - credentials.json
# - token.json
# - playlists_export.json
# - playlists_urls.txt
```

### Scope de permisos

Esta herramienta usa `youtube.readonly` que permite solo:
- ✅ Leer playlists
- ✅ Leer videos
- ✅ Acceder a metadatos

No puede modificar, eliminar ni crear contenido.

---

## ⚙️ Configuración opcional

### Cambiar directorio de salida

```bash
# Crear directorio de exports
mkdir -p ~/youtube_exports
chmod 700 ~/youtube_exports

# Usar siempre rutas relativas
uv run youtube_playlists.py -o "./exports/backup.json"
```

### Modo debug

```bash
# Ver traceback completo en errores
DEBUG=1 uv run youtube_playlists.py --list
```

---

## 🐛 Solución de problemas

### "No se encontró credentials.json"

```bash
# Verificar que la variable está configurada
echo $YOUTUBE_CREDENTIALS_PATH

# Si está vacía, configurarla
export YOUTUBE_CREDENTIALS_PATH="/ruta/completa/a/credentials.json"
```

### Error de autenticación

```bash
# Eliminar token y re-autorizar
rm token.json
uv run youtube_playlists.py --list
```

### Rate limit (429)

La API tiene una quota diaria de 10,000 unidades. Cada operación de lectura consume 1 unidad.

```bash
# Si excedes la quota, espera 24 horas o solicita aumento en:
# https://console.cloud.google.com/apis/api/youtube.googleapis.com/quotas
```

---

## 📚 Documentación adicional

- `AGENTS.md` - Guía completa para agentes de IA
- `YOUTUBE_API_PLAYLISTS.md` - Operaciones CRUD disponibles
- `SECURITY_AUDIT.md` - Análisis de seguridad detallado

---

## 🛠️ Desarrollo

### Estructura del proyecto

```
youtube_content/
├── youtube_playlists.py    # CLI principal
├── auth_handler.py         # Manejo de autenticación
├── pyproject.toml          # Configuración de uv
├── README.md              # Este archivo
├── AGENTS.md              # Guía para agentes
├── YOUTUBE_API_PLAYLISTS.md  # Documentación API
├── SECURITY_AUDIT.md      # Análisis de seguridad
└── .venv/                 # Entorno virtual (auto-generado)
```

### Dependencias principales

- `google-auth-oauthlib` - Autenticación OAuth2
- `google-auth-httplib2` - Transporte HTTP
- `google-api-python-client` - Cliente de YouTube API

---

## 📄 Licencia

MIT License
