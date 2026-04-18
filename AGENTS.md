# Guía para Agentes - YouTube Playlist Extractor

**Versión**: 1.0.0  
**Última actualización**: 2026-04-18

---

## 🎯 Propósito de esta herramienta

Esta CLI permite extraer el contenido de playlists de YouTube usando la API v3 de YouTube Data. Soporta:

- Exportar todas las playlists o filtrar por nombre
- Generar archivos JSON con metadatos completos
- Generar archivos de texto con URLs de videos
- Modo de solo lectura (seguro)

---

## 📋 Prerrequisitos

Antes de usar la herramienta, el usuario debe:

1. Tener credenciales OAuth2 de Google Cloud (archivo `credentials.json`)
2. Haber configurado la variable de entorno `YOUTUBE_CREDENTIALS_PATH`
3. Tener Python 3.8+ y `uv` instalado

---

## 🚀 Comandos comunes

### Verificar instalación

```bash
uv run youtube_playlists.py --help
```

### Listar playlists de tu canal

```bash
uv run youtube_playlists.py --list
```

### Exportar una playlist pública por URL

```bash
# Desde URL de playlist
uv run youtube_playlists.py --url "https://www.youtube.com/playlist?list=PLxxxxx"

# Desde URL de video que incluye playlist
uv run youtube_playlists.py --url "https://www.youtube.com/watch?v=xxxxx&list=PLxxxxx"

# Con archivos de salida personalizados
uv run youtube_playlists.py --url "URL" -o public_playlist.json -u urls.txt
```

### Exportar una playlist pública por ID

```bash
uv run youtube_playlists.py --id "PLdxuOh58KNA5J8PWsu1PZ550VIAeYDNMR"
```

### Exportar playlists de tu canal

```bash
# Por nombre (búsqueda parcial)
uv run youtube_playlists.py --playlist "Python"

# Todas las playlists
uv run youtube_playlists.py

---

## 📁 Archivos generados

| Archivo | Descripción | Formato |
|---------|-------------|---------|
| `playlists_export.json` | Datos completos de playlists y videos | JSON |
| `playlists_urls.txt` | Lista de URLs de videos (una por línea) | Texto plano |
| `token.json` | Token OAuth2 para autenticación (auto-generado) | JSON |

**Nota de seguridad**: Los archivos generados tienen permisos restrictivos (`-rw-------`).

---

## 🔧 Solución de problemas

### Error: No se encontró credentials.json

```
❌ Error: No se encontró credentials.json
```

**Solución**: Verificar que `YOUTUBE_CREDENTIALS_PATH` esté configurada:

```bash
echo $YOUTUBE_CREDENTIALS_PATH
# Debe mostrar: /ruta/a/tu/credentials.json

# Si no está configurada:
export YOUTUBE_CREDENTIALS_PATH="/ruta/completa/a/credentials.json"
```

### Error de autenticación

Si hay problemas con el token OAuth:

```bash
# Eliminar token existente y re-autorizar
rm token.json
uv run youtube_playlists.py --list
# Se abrirá navegador para autorización
```

### Error de rate limiting

Si se excede la quota de la API, esperar antes de reintentar:

```bash
# La API tiene quota diaria de 10,000 unidades
# Cada operación de lectura consume 1 unidad
# Exportar 26 playlists ≈ 300 unidades
```

---

## 📝 Estructura del JSON de exportación

```json
{
  "export_date": "2026-04-18T13:28:40.964013",
  "total_playlists": 26,
  "total_videos": 279,
  "playlists": [
    {
      "id": "PLKJ0MZEXB4jZymSfs4OwV9SKoUili-J3g",
      "title": "Context Engineering",
      "description": "",
      "published_at": "2025-12-13T20:12:31.638841Z",
      "thumbnail": "https://i.ytimg.com/vi/.../default.jpg",
      "video_count": 41,
      "videos": [
        {
          "position": 0,
          "title": "Título del video",
          "description": "Descripción...",
          "video_id": "rmvDxxNubIg",
          "url": "https://www.youtube.com/watch?v=rmvDxxNubIg",
          "published_at": "2025-12-02T22:52:58Z",
          "thumbnail": "https://i.ytimg.com/vi/.../default.jpg",
          "playlist_item_id": "UExLSjBNWkVYQjRq..."
        }
      ]
    }
  ]
}
```

---

## 🔒 Consideraciones de seguridad

1. **Nunca commitear**:
   - `credentials.json`
   - `token.json`
   - Archivos de exportación (pueden contener datos personales)

2. **Permisos de archivos**:
   - Los archivos se crean con permisos restrictivos automáticamente
   - `credentials.json` debe tener permisos `600`

3. **Scopes OAuth**:
   - Actualmente usa `youtube.readonly` (solo lectura)
   - Para operaciones de escritura, ver `YOUTUBE_API_PLAYLISTS.md`

---

## 🧪 Testing

Para verificar que todo funciona correctamente:

```bash
# Test 1: Ayuda
uv run youtube_playlists.py --help

# Test 2: Listar playlists (requiere autenticación)
uv run youtube_playlists.py --list

# Test 3: Exportar playlist pequeña
uv run youtube_playlists.py --playlist "Finanzas" -o test.json --no-urls

# Test 4: Verificar permisos
cat test.json | head -5
ls -la test.json  # Debe mostrar -rw-------
```

---

## 📚 Documentación relacionada

- `README.md` - Instalación y configuración inicial
- `YOUTUBE_API_PLAYLISTS.md` - Operaciones CRUD disponibles
- `SECURITY_AUDIT.md` - Análisis de seguridad

---

## ⚠️ Limitaciones conocidas

1. **Quota API**: 10,000 unidades/día (cada lectura = 1 unidad)
2. **Videos privados**: No incluyen `published_at` (aparece como `null`)
3. **Playlists automáticas**: No se pueden modificar (ej: "Ver más tarde")
4. **Máximo videos por playlist**: 5,000 videos

---

## 🤝 Extendiendo la herramienta

Para agregar nuevas funcionalidades:

1. Las funciones principales están en `youtube_playlists.py`
2. La autenticación está en `auth_handler.py`
3. Usar `get_youtube_service()` para obtener cliente autenticado
4. Seguir el patrón de paginación con `next_page_token`

Ejemplo de extensión:

```python
def mi_nueva_funcion(youtube, playlist_id):
    # Obtener servicio autenticado
    # Implementar lógica
    # Manejar paginación si aplica
    pass
```

---

## 📞 Contacto y soporte

Si encuentras problemas:

1. Revisar `SECURITY_AUDIT.md` para problemas de seguridad
2. Verificar que `YOUTUBE_CREDENTIALS_PATH` esté configurada
3. Eliminar `token.json` y re-autorizar si hay problemas de auth
4. Revisar quota en [Google Cloud Console](https://console.cloud.google.com/)

---

## 📝 Guía de Commits (Conventional Commits en Español)

Al realizar cambios en este repositorio, usa **Conventional Commits** en español:

### Tipos de commit

| Prefijo | Descripción | Ejemplo |
|---------|-------------|---------|
| `feat:` | Nueva funcionalidad | `feat: agregar soporte para filtrar por fecha` |
| `fix:` | Corrección de bug | `fix: manejar error cuando video no tiene fecha` |
| `refactor:` | Cambio de código sin nueva funcionalidad | `refactor: simplificar lógica de paginación` |
| `docs:` | Cambios en documentación | `docs: actualizar ejemplos de uso` |
| `chore:` | Tareas de mantenimiento | `chore: actualizar dependencias` |
| `test:` | Agregar o modificar tests | `test: agregar tests para filtros` |
| `style:` | Cambios de formato (espacios, puntos y coma) | `style: formatear con black` |
| `sec:` | Mejoras de seguridad | `sec: sanitizar paths de salida` |

### Formato del mensaje

```
tipo: descripción breve en infinitivo

Cuerpo opcional con más detalles...
```

### Ejemplos

```bash
# Feature
feat: agregar exportación a CSV

# Fix
fix: corregir path traversal en nombres de archivo

# Documentación
docs: agregar sección de troubleshooting

# Refactor
refactor: extraer función de sanitización

# Seguridad
sec: implementar validación de URLs de entrada
```

### Reglas

1. Usar español en los mensajes
2. Descripción en infinitivo ("agregar", "corregir", "actualizar")
3. Primera línea máximo 72 caracteres
4. No puntos al final del título
5. Cuerpo opcional separado por línea en blanco

---

**Mantenedor**: Andres Sotelo  
**Licencia**: MIT
