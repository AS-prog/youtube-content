# YouTube Data API v3 - Operaciones CRUD para Playlists

Este documento describe las operaciones disponibles para gestionar playlists y videos usando la YouTube Data API v3.

## 📋 Tabla de Operaciones

| Recurso | Operación | Método API | Descripción | Costo Quota |
|---------|-----------|------------|-------------|-------------|
| **Playlist** | Crear | `playlists.insert` | Crea una nueva playlist | 50 |
| **Playlist** | Actualizar | `playlists.update` | Modifica título, descripción, privacidad | 50 |
| **Playlist** | Eliminar | `playlists.delete` | Borra una playlist completa | 50 |
| **Video en Playlist** | Agregar | `playlistItems.insert` | Añade un video a la playlist | 50 |
| **Video en Playlist** | Reordenar | `playlistItems.update` | Cambia la posición de un video | 50 |
| **Video en Playlist** | Eliminar | `playlistItems.delete` | Quita un video de la playlist | 50 |

---

## 🔐 Scopes de Autorización

Para operaciones de **solo lectura** (extractor actual):

```python
SCOPES = ['https://www.googleapis.com/auth/youtube.readonly']
```

Para operaciones de **escritura** (modificar playlists):

```python
# Scope básico para gestionar playlists
SCOPES = ['https://www.googleapis.com/auth/youtube']

# Scope más permisivo (requiere HTTPS, incluye subir videos)
SCOPES = ['https://www.googleapis.com/auth/youtube.force-ssl']

# Scope para partners de YouTube
SCOPES = ['https://www.googleapis.com/auth/youtubepartner']
```

> ⚠️ **Nota**: Al cambiar el scope, debes eliminar el archivo `token.json` y volver a autorizar la aplicación.

---

## 💻 Implementación en Python

### 1. Agregar un video a una playlist

```python
def add_video_to_playlist(youtube, playlist_id, video_id, position=None):
    """
    Agrega un video a una playlist.
    
    Args:
        youtube: Servicio autenticado de YouTube API
        playlist_id: ID de la playlist destino
        video_id: ID del video a agregar (ej: 'dQw4w9WgXcQ')
        position: Posición opcional (0 = primero, None = al final)
    
    Returns:
        Dict con los datos del item creado
    """
    request = youtube.playlistItems().insert(
        part='snippet',
        body={
            'snippet': {
                'playlistId': playlist_id,
                'resourceId': {
                    'kind': 'youtube#video',
                    'videoId': video_id
                },
                'position': position
            }
        }
    )
    return request.execute()
```

**Ejemplo de uso:**

```python
# Agregar video al final de la playlist
result = add_video_to_playlist(youtube, 'PLxxxxx', 'dQw4w9WgXcQ')

# Agregar video en posición específica (primero)
result = add_video_to_playlist(youtube, 'PLxxxxx', 'dQw4w9WgXcQ', position=0)
```

---

### 2. Eliminar un video de una playlist

```python
def remove_video_from_playlist(youtube, playlist_item_id):
    """
    Elimina un video de una playlist.
    
    Args:
        youtube: Servicio autenticado de YouTube API
        playlist_item_id: ID del item en la playlist (NO el video_id)
                         Este ID se obtiene al listar los videos o al agregarlos.
    
    Returns:
        None (HTTP 204 No Content)
    """
    request = youtube.playlistItems().delete(id=playlist_item_id)
    return request.execute()
```

**Ejemplo de uso:**

```python
# El playlist_item_id viene del campo 'id' en cada video del export
# Ej: "UExLSjBNWkVYQjRqWnltU2ZzNE93VjlTS29VaWxpLUozZy41NkI0NEY2RDEwNTU3Q0M2"
remove_video_from_playlist(youtube, 'PLAYLIST_ITEM_ID')
```

---

### 3. Crear una nueva playlist

```python
def create_playlist(youtube, title, description='', privacy='private'):
    """
    Crea una nueva playlist.
    
    Args:
        youtube: Servicio autenticado de YouTube API
        title: Título de la playlist
        description: Descripción opcional
        privacy: 'public', 'private' o 'unlisted'
    
    Returns:
        Dict con los datos de la playlist creada, incluyendo su ID
    """
    request = youtube.playlists().insert(
        part='snippet,status',
        body={
            'snippet': {
                'title': title,
                'description': description
            },
            'status': {
                'privacyStatus': privacy
            }
        }
    )
    return request.execute()
```

**Ejemplo de uso:**

```python
new_playlist = create_playlist(
    youtube,
    title='Mis Videos Favoritos',
    description='Colección de videos interesantes',
    privacy='private'
)
print(f"Playlist creada con ID: {new_playlist['id']}")
```

---

### 4. Actualizar una playlist existente

```python
def update_playlist(youtube, playlist_id, title=None, description=None, privacy=None):
    """
    Actualiza los metadatos de una playlist.
    
    Args:
        youtube: Servicio autenticado de YouTube API
        playlist_id: ID de la playlist a actualizar
        title: Nuevo título (opcional)
        description: Nueva descripción (opcional)
        privacy: Nuevo estado ('public', 'private', 'unlisted') (opcional)
    
    Returns:
        Dict con los datos actualizados de la playlist
    """
    body = {'id': playlist_id}
    
    if title or description:
        body['snippet'] = {}
        if title:
            body['snippet']['title'] = title
        if description:
            body['snippet']['description'] = description
    
    if privacy:
        body['status'] = {'privacyStatus': privacy}
    
    request = youtube.playlists().update(
        part='snippet,status',
        body=body
    )
    return request.execute()
```

**Ejemplo de uso:**

```python
# Actualizar solo el título
update_playlist(youtube, 'PLxxxxx', title='Nuevo Título')

# Actualizar título y privacidad
update_playlist(youtube, 'PLxxxxx', 
                title='Nuevo Título', 
                privacy='public')
```

---

### 5. Reordenar un video en la playlist

```python
def move_video_in_playlist(youtube, playlist_item_id, new_position):
    """
    Cambia la posición de un video dentro de una playlist.
    
    Args:
        youtube: Servicio autenticado de YouTube API
        playlist_item_id: ID del item en la playlist
        new_position: Nueva posición (0-indexed)
    
    Returns:
        Dict con los datos actualizados del item
    """
    request = youtube.playlistItems().update(
        part='snippet',
        body={
            'id': playlist_item_id,
            'snippet': {
                'position': new_position
            }
        }
    )
    return request.execute()
```

**Ejemplo de uso:**

```python
# Mover video a la primera posición
move_video_in_playlist(youtube, 'PLAYLIST_ITEM_ID', 0)
```

---

### 6. Eliminar una playlist completa

```python
def delete_playlist(youtube, playlist_id):
    """
    Elimina una playlist completa.
    
    ⚠️ Advertencia: Esta operación no se puede deshacer.
    
    Args:
        youtube: Servicio autenticado de YouTube API
        playlist_id: ID de la playlist a eliminar
    
    Returns:
        None (HTTP 204 No Content)
    """
    request = youtube.playlists().delete(id=playlist_id)
    return request.execute()
```

---

## ⚠️ Consideraciones Importantes

### Límites y Restricciones

| Límite | Valor |
|--------|-------|
| Videos por playlist | Máximo 5,000 |
| Playlists por canal | Máximo 500 (aproximado) |
| Caracteres en descripción | Máximo 5,000 |
| Caracteres en notas de video | Máximo 280 |

### Errores Comunes

| Error | Causa | Solución |
|-------|-------|----------|
| `videoAlreadyInPlaylist` | El video ya existe en la playlist | Verificar antes de insertar |
| `playlistContainsMaximumNumberOfVideos` | Límite de 5,000 videos alcanzado | Eliminar videos o usar otra playlist |
| `playlistItemsNotAccessible` | Sin permisos de escritura | Cambiar a scope `youtube` o `youtube.force-ssl` |
| `playlistOperationUnsupported` | Playlist de sistema (ej: "Videos subidos") | No se pueden modificar playlists automáticas |
| `manualSortRequired` | La playlist usa orden automático | Cambiar a orden manual en configuración de YouTube |
| `videoNotFound` | El video no existe o fue eliminado | Verificar el video_id |

### Playlist Automáticas (No modificables)

No puedes agregar/eliminar videos de estas playlists:

- **WL** (Watch Later) - "Ver más tarde"
- **LL** (Liked Videos) - "Videos que me gustan"
- **Videos subidos** del canal

Para modificarlas, usa la interfaz web de YouTube.

---

## 📊 Costos de Quota

| Operación | Unidades |
|-----------|----------|
| Lectura (`list`, `get`) | 1 |
| Inserción (`insert`) | 50 |
| Actualización (`update`) | 50 |
| Eliminación (`delete`) | 50 |

**Quota diaria por defecto**: 10,000 unidades

Para 279 videos (como en el ejemplo actual):
- Solo lectura: ~279 unidades
- Crear playlist + agregar todos: 50 + (279 × 50) = 14,000 unidades (excede el límite)

> 💡 **Tip**: Si necesitas más quota, puedes solicitar un aumento en Google Cloud Console.

---

## 🔗 Enlaces Útiles

- [Documentación oficial - PlaylistItems](https://developers.google.com/youtube/v3/docs/playlistItems)
- [Documentación oficial - Playlists](https://developers.google.com/youtube/v3/docs/playlists)
- [Guía de implementación - Playlists](https://developers.google.com/youtube/v3/guides/implementation/playlists)
- [Códigos de error](https://developers.google.com/youtube/v3/docs/errors)

---

## 💡 Ideas de Implementación Futura

1. **Sincronización de playlists**: Exportar e importar entre cuentas
2. **Duplicar playlist**: Crear copia con otro nombre
3. **Mover videos entre playlists**: Transferir videos sin re-agregarlos
4. **Ordenar por fecha**: Reordenar videos cronológicamente
5. **Limpiar playlist**: Eliminar videos duplicados o no disponibles
6. **Backup/Restore**: Guardar estado completo y restaurarlo

---

**Última actualización**: 2026-04-18
