"""Extractor de playlists de YouTube - CLI Tool."""

import argparse
import json
import os
import random
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from googleapiclient.errors import HttpError
from auth_handler import get_youtube_service


# Constantes de seguridad
MAX_URL_LENGTH = 2048
MAX_RETRIES = 5
ALLOWED_DOMAINS = ['youtube.com', 'www.youtube.com', 'youtu.be', 'm.youtube.com']


def sanitize_output_path(file_path, allow_absolute=False):
    """
    Sanitiza y valida la ruta de salida para prevenir path traversal.
    
    Args:
        file_path: Ruta proporcionada por el usuario
        allow_absolute: Si True, permite rutas absolutas válidas
    
    Returns:
        Path seguro
    """
    path = Path(file_path)
    
    # Si no se permiten rutas absolutas, convertir a nombre de archivo seguro
    if not allow_absolute and (path.is_absolute() or '..' in path.parts):
        # Extraer solo el nombre base para evitar path traversal
        path = Path(path.name)
    
    # Validar caracteres peligrosos en el nombre de archivo
    filename = path.name
    dangerous_chars = ['<', '>', '|', '\0', ':', '*', '?', '"', '|']
    if any(c in filename for c in dangerous_chars):
        raise ValueError(f"Nombre de archivo contiene caracteres no permitidos: {filename}")
    
    # Limitar longitud del nombre
    if len(filename) > 255:
        raise ValueError("Nombre de archivo demasiado largo (máx 255 caracteres)")
    
    return path


def validate_playlist_name(name):
    """Valida que el nombre de playlist sea seguro."""
    if not name:
        raise ValueError("El nombre de playlist no puede estar vacío")
    
    if len(name) > 200:
        raise ValueError("Nombre de playlist demasiado largo (máx 200 caracteres)")
    
    return name


def validate_youtube_domain(url):
    """
    Valida que la URL pertenezca a un dominio de YouTube permitido.
    
    Args:
        url: URL a validar
    
    Returns:
        bool: True si el dominio es válido
    
    Raises:
        ValueError: Si el dominio no está permitido
    """
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        # Remover puerto si existe
        if ':' in domain:
            domain = domain.split(':')[0]
        
        # Verificar dominio
        if domain not in ALLOWED_DOMAINS:
            raise ValueError(f"Dominio no permitido: {domain}. Solo se permiten URLs de YouTube.")
        
        return True
    except Exception as e:
        raise ValueError(f"URL inválida: {e}")


def extract_playlist_id_from_url(url_or_id):
    """
    Extrae el ID de playlist desde una URL o devuelve el ID si ya se proporcionó.
    
    Soporta formatos:
    - PLxxxxxxxxxxxxxxxxxxx (ID directo)
    - https://www.youtube.com/playlist?list=PLxxxxxxxxxxxxxxxxxxx
    - https://www.youtube.com/watch?v=xxxxx&list=PLxxxxxxxxxxxxxxxxxxx
    - https://www.youtube.com/watch?v=xxxxx&list=PLxxxxxxxxxxxxxxxxxxx&index=1
    
    Args:
        url_or_id: URL de YouTube o ID de playlist
    
    Returns:
        str: ID de la playlist
    
    Raises:
        ValueError: Si no se puede extraer un ID válido
    """
    # Validar longitud máxima para prevenir DoS
    if len(url_or_id) > MAX_URL_LENGTH:
        raise ValueError(f"URL demasiado larga (máx {MAX_URL_LENGTH} caracteres)")
    
    # Si parece un ID directo (comienza con PL, OL, UU, LL, FL)
    if re.match(r'^(PL|OL|UU|LL|FL)[a-zA-Z0-9_-]+$', url_or_id):
        return url_or_id
    
    # Si es una URL, parsearla
    if url_or_id.startswith(('http://', 'https://', 'www.youtube.com', 'youtube.com', 'youtu.be')):
        # Validar dominio primero (seguridad)
        validate_youtube_domain(url_or_id)
        
        parsed = urlparse(url_or_id)
        query_params = parse_qs(parsed.query)
        
        # Buscar en query params (formato /playlist?list=... o /watch?v=...&list=...)
        if 'list' in query_params:
            playlist_id = query_params['list'][0]
            # Validar formato del ID extraído
            if re.match(r'^(PL|OL|UU|LL|FL)[a-zA-Z0-9_-]+$', playlist_id):
                return playlist_id
            else:
                raise ValueError(f"ID de playlist con formato inválido: {playlist_id}")
        
        # Si no se encontró en query params, error
        raise ValueError(f"No se encontró ID de playlist válido en la URL: {url_or_id}")
    
    # Si llegamos aquí, no es ni URL ni ID válido
    raise ValueError(f"Formato de URL/ID no reconocido: {url_or_id}")


def secure_write_file(file_path, content, is_json=False):
    """Escribe archivo con permisos restrictivos (solo propietario)."""
    # Crear directorio padre si no existe
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    if is_json:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(content, f, ensure_ascii=False, indent=2)
    else:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    # Establecer permisos restrictivos (solo lectura/escritura para propietario)
    os.chmod(file_path, 0o600)


def make_api_request_with_backoff(request_func, max_retries=MAX_RETRIES):
    """
    Ejecuta una petición a la API con backoff exponencial.
    
    Maneja errores de rate limiting (HTTP 429) y reintentos con espera progresiva.
    
    Args:
        request_func: Función que ejecuta la petición (lambda o callable)
        max_retries: Número máximo de reintentos
    
    Returns:
        Resultado de la petición
    
    Raises:
        HttpError: Si se exceden los reintentos o hay error no recuperable
    """
    for attempt in range(max_retries):
        try:
            return request_func()
        except HttpError as e:
            status_code = e.resp.status
            
            # Rate limiting - reintentar con backoff
            if status_code == 429:
                if attempt < max_retries - 1:
                    # Backoff exponencial: 2^attempt + random(0,1)
                    wait_time = (2 ** attempt) + random.uniform(0, 1)
                    print(f"  ⚠️  Rate limit alcanzado. Esperando {wait_time:.1f}s antes de reintentar...")
                    time.sleep(wait_time)
                    continue
                else:
                    print(f"  ❌ Rate limit persistente después de {max_retries} intentos")
                    raise
            
            # Errores de cliente (4xx) - no reintentar
            elif 400 <= status_code < 500:
                raise
            
            # Errores de servidor (5xx) - reintentar con backoff más largo
            elif 500 <= status_code < 600:
                if attempt < max_retries - 1:
                    wait_time = (2 ** (attempt + 2)) + random.uniform(0, 2)
                    print(f"  ⚠️  Error del servidor ({status_code}). Esperando {wait_time:.1f}s...")
                    time.sleep(wait_time)
                    continue
                else:
                    raise
            
            # Otros errores HTTP
            else:
                raise
        except Exception as e:
            # Errores de red o conexión - reintentar
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt
                print(f"  ⚠️  Error de conexión. Reintentando en {wait_time}s...")
                time.sleep(wait_time)
                continue
            else:
                raise
    
    raise Exception(f"Max retries ({max_retries}) alcanzados")


def get_my_playlists(youtube):
    """Obtiene todas las playlists del canal autenticado con reintentos."""
    playlists = []
    next_page_token = None
    
    print("Obteniendo playlists...")
    
    try:
        while True:
            # Usar backoff para cada petición
            def make_request():
                request = youtube.playlists().list(
                    part='snippet,contentDetails',
                    mine=True,
                    maxResults=50,
                    pageToken=next_page_token
                )
                return request.execute()
            
            response = make_api_request_with_backoff(make_request)
            
            for item in response['items']:
                playlists.append({
                    'id': item['id'],
                    'title': item['snippet']['title'],
                    'description': item['snippet']['description'],
                    'published_at': item['snippet']['publishedAt'],
                    'thumbnail': item['snippet'].get('thumbnails', {}).get('default', {}).get('url', ''),
                    'video_count': item['contentDetails']['itemCount']
                })
            
            next_page_token = response.get('nextPageToken')
            if not next_page_token:
                break
    except HttpError as e:
        print(f"  ❌ Error al obtener playlists: {e}")
        raise
    
    print(f"  Encontradas {len(playlists)} playlists")
    return playlists


def get_playlist_by_id(youtube, playlist_id):
    """
    Obtiene información de una playlist específica por su ID con reintentos.
    
    Args:
        youtube: Servicio autenticado de YouTube
        playlist_id: ID de la playlist
    
    Returns:
        Dict con información de la playlist o None si no se encuentra
    """
    try:
        def make_request():
            request = youtube.playlists().list(
                part='snippet,contentDetails',
                id=playlist_id,
                maxResults=1
            )
            return request.execute()
        
        response = make_api_request_with_backoff(make_request)
        
        if not response['items']:
            return None
        
        item = response['items'][0]
        return {
            'id': item['id'],
            'title': item['snippet']['title'],
            'description': item['snippet']['description'],
            'published_at': item['snippet']['publishedAt'],
            'thumbnail': item['snippet'].get('thumbnails', {}).get('default', {}).get('url', ''),
            'video_count': item['contentDetails']['itemCount']
        }
    except HttpError as e:
        if e.resp.status == 404:
            return None
        print(f"Error al obtener playlist: {e}")
        return None


def get_playlist_videos(youtube, playlist_id, playlist_title):
    """Obtiene todos los videos de una playlist con reintentos."""
    videos = []
    next_page_token = None
    
    print(f"  Extrayendo videos de: {playlist_title}")
    
    try:
        while True:
            def make_request():
                request = youtube.playlistItems().list(
                    part='snippet,contentDetails',
                    playlistId=playlist_id,
                    maxResults=50,
                    pageToken=next_page_token
                )
                return request.execute()
            
            response = make_api_request_with_backoff(make_request)
            
            for item in response['items']:
                video_id = item['contentDetails']['videoId']
                video = {
                    'position': item['snippet']['position'],
                    'title': item['snippet']['title'],
                    'description': item['snippet']['description'],
                    'video_id': video_id,
                    'url': f'https://www.youtube.com/watch?v={video_id}',
                    'published_at': item['contentDetails'].get('videoPublishedAt'),
                    'thumbnail': item['snippet'].get('thumbnails', {}).get('default', {}).get('url', ''),
                    'playlist_item_id': item['id']
                }
                videos.append(video)
            
            next_page_token = response.get('nextPageToken')
            if not next_page_token:
                break
    except HttpError as e:
        print(f"  ❌ Error al obtener videos: {e}")
        raise
    
    print(f"    Extraídos {len(videos)} videos")
    return videos


def list_playlists(playlists):
    """Muestra una lista formateada de las playlists disponibles."""
    print("\n" + "=" * 60)
    print("PLAYLISTS DISPONIBLES")
    print("=" * 60)
    print()
    
    for i, playlist in enumerate(playlists, 1):
        print(f"{i:2d}. {playlist['title']}")
        print(f"    Videos: {playlist['video_count']} | ID: {playlist['id']}")
        print()
    
    print(f"Total: {len(playlists)} playlists")
    print("=" * 60)


def filter_playlists(playlists, search_term):
    """
    Filtra playlists por nombre (búsqueda parcial, case-insensitive).
    
    Args:
        playlists: Lista de playlists
        search_term: Término de búsqueda
    
    Returns:
        Lista de playlists que coinciden
    """
    search_lower = search_term.lower()
    matches = []
    
    for playlist in playlists:
        if search_lower in playlist['title'].lower():
            matches.append(playlist)
    
    return matches


def export_urls_text(playlists, output_file):
    """
    Exporta las URLs de todos los videos a un archivo de texto.
    Formato: una URL por línea, separadas por saltos de línea.
    """
    urls = []
    
    for playlist in playlists:
        for video in playlist.get('videos', []):
            if video.get('url'):
                urls.append(video['url'])
    
    # Guardar URLs en archivo con permisos seguros
    content = '\n'.join(urls)
    secure_write_file(output_file, content, is_json=False)
    
    print(f"  - Archivo URLs: {output_file}")
    return output_file


def export_playlists(youtube, playlists, output_file, urls_file=None):
    """
    Exporta playlists con sus videos a JSON y opcionalmente URLs.
    
    Args:
        youtube: Servicio autenticado de YouTube
        playlists: Lista de playlists a exportar
        output_file: Ruta del archivo JSON de salida
        urls_file: Ruta opcional del archivo de URLs
    """
    # Obtener videos de cada playlist
    total_videos = 0
    for playlist in playlists:
        videos = get_playlist_videos(youtube, playlist['id'], playlist['title'])
        playlist['videos'] = videos
        total_videos += len(videos)
    
    # Crear estructura de exportación
    export_data = {
        'export_date': datetime.now().isoformat(),
        'total_playlists': len(playlists),
        'total_videos': total_videos,
        'playlists': playlists
    }
    
    # Guardar a JSON con permisos seguros
    secure_write_file(output_file, export_data, is_json=True)
    
    print(f"  - Archivo JSON: {output_file}")
    
    # Exportar URLs si se solicitó
    if urls_file:
        export_urls_text(playlists, urls_file)
    
    print(f"\n✓ Exportación completada:")
    print(f"  - Playlists: {len(playlists)}")
    print(f"  - Videos totales: {total_videos}")
    
    return export_data


def create_parser():
    """Crea y configura el parser de argumentos."""
    parser = argparse.ArgumentParser(
        description='Extractor de playlists de YouTube',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  # Exportar todas mis playlists
  uv run youtube_playlists.py

  # Listar mis playlists disponibles
  uv run youtube_playlists.py --list

  # Exportar una playlist específica de mi canal por nombre
  uv run youtube_playlists.py --playlist "Python"

  # Exportar una playlist pública por URL
  uv run youtube_playlists.py --url "https://www.youtube.com/playlist?list=PLxxxxx"

  # Exportar una playlist pública por ID
  uv run youtube_playlists.py --id "PLdxuOh58KNA5J8PWsu1PZ550VIAeYDNMR"

  # Exportar desde URL de video con playlist
  uv run youtube_playlists.py --url "https://www.youtube.com/watch?v=xxxxx&list=PLxxxxx"

  # Especificar archivos de salida personalizados
  uv run youtube_playlists.py --url "URL" -o output.json -u urls.txt

  # Exportar sin archivo de URLs
  uv run youtube_playlists.py --id "PLxxxxx" --no-urls
        """
    )
    
    # Grupo mutuamente excluyente para seleccionar modo
    mode_group = parser.add_mutually_exclusive_group()
    
    mode_group.add_argument(
        '-p', '--playlist',
        metavar='NOMBRE',
        help='Nombre (o parte del nombre) de tu playlist a exportar'
    )
    
    mode_group.add_argument(
        '--url',
        metavar='URL',
        help='URL de una playlist pública de YouTube'
    )
    
    mode_group.add_argument(
        '--id',
        metavar='PLAYLIST_ID',
        help='ID de una playlist pública (ej: PLxxxxxxxxxxx)'
    )
    
    mode_group.add_argument(
        '-l', '--list',
        action='store_true',
        help='Listar todas las playlists de tu canal sin exportar'
    )
    
    parser.add_argument(
        '-o', '--output',
        metavar='ARCHIVO',
        default='playlists_export.json',
        help='Archivo JSON de salida (default: playlists_export.json)'
    )
    
    parser.add_argument(
        '-u', '--urls',
        metavar='ARCHIVO',
        default='playlists_urls.txt',
        help='Archivo de texto con las URLs (default: playlists_urls.txt)'
    )
    
    parser.add_argument(
        '--no-urls',
        action='store_true',
        help='No generar archivo de URLs'
    )
    
    return parser


def main():
    """Punto de entrada principal."""
    parser = create_parser()
    args = parser.parse_args()
    
    print("=" * 60)
    print("YouTube Playlist Extractor")
    print("=" * 60)
    print()
    
    try:
        # Obtener ruta de credenciales desde variable de entorno
        credentials_path = os.environ.get('YOUTUBE_CREDENTIALS_PATH', 'credentials.json')
        
        # Validar y sanitizar rutas de salida
        try:
            output_path = sanitize_output_path(args.output)
            urls_path = sanitize_output_path(args.urls) if not args.no_urls else None
        except ValueError as e:
            print(f"\n❌ Error en ruta de salida: {e}")
            return 1
        
        # Validar nombre de playlist si se proporcionó
        if args.playlist:
            try:
                validate_playlist_name(args.playlist)
            except ValueError as e:
                print(f"\n❌ Error en nombre de playlist: {e}")
                return 1
        
        # Autenticar
        youtube = get_youtube_service(credentials_path=credentials_path)
        
        # Modo: Exportar playlist pública por URL
        if args.url:
            try:
                playlist_id = extract_playlist_id_from_url(args.url)
                print(f"Extrayendo playlist desde URL...")
                print(f"  ID detectado: {playlist_id}")
            except ValueError as e:
                print(f"\n❌ Error: {e}")
                return 1
            
            playlist = get_playlist_by_id(youtube, playlist_id)
            if not playlist:
                print(f"\n❌ No se encontró la playlist con ID: {playlist_id}")
                print("Verifica que:")
                print("  - La URL/ID sea correcto")
                print("  - La playlist sea pública o no esté lista como privada")
                return 1
            
            print(f"\n✓ Playlist encontrada: '{playlist['title']}'")
            playlists = [playlist]
            
            # Determinar archivo de URLs
            urls_file = None if args.no_urls else urls_path
            
            # Exportar
            print(f"\nExportando a '{output_path}'...")
            export_playlists(youtube, playlists, output_path, urls_file)
            return 0
        
        # Modo: Exportar playlist pública por ID
        if args.id:
            playlist_id = args.id.strip()
            print(f"Extrayendo playlist por ID...")
            print(f"  ID: {playlist_id}")
            
            playlist = get_playlist_by_id(youtube, playlist_id)
            if not playlist:
                print(f"\n❌ No se encontró la playlist con ID: {playlist_id}")
                print("Verifica que:")
                print("  - El ID sea correcto")
                print("  - La playlist sea pública")
                return 1
            
            print(f"\n✓ Playlist encontrada: '{playlist['title']}'")
            playlists = [playlist]
            
            # Determinar archivo de URLs
            urls_file = None if args.no_urls else urls_path
            
            # Exportar
            print(f"\nExportando a '{output_path}'...")
            export_playlists(youtube, playlists, output_path, urls_file)
            return 0
        
        # Modo: Listar playlists del canal
        if args.list:
            playlists = get_my_playlists(youtube)
            if playlists:
                list_playlists(playlists)
            else:
                print("\n⚠️  No se encontraron playlists en tu canal")
            return 0
        
        # Modo: Exportar de mi canal (por nombre o todas)
        playlists = get_my_playlists(youtube)
        
        if not playlists:
            print("\n⚠️  No se encontraron playlists en tu canal")
            return 0
        
        # Filtrar por nombre si se especificó
        if args.playlist:
            filtered = filter_playlists(playlists, args.playlist)
            
            if not filtered:
                print(f"\n⚠️  No se encontró ninguna playlist que coincida con: '{args.playlist}'")
                print("\nPlaylists disponibles:")
                list_playlists(playlists)
                return 1
            
            if len(filtered) == 1:
                print(f"\n✓ Playlist encontrada: '{filtered[0]['title']}'")
            else:
                print(f"\n✓ Playlists encontradas ({len(filtered)}):")
                for pl in filtered:
                    print(f"  - {pl['title']}")
            
            playlists = filtered
        
        # Determinar archivo de URLs
        urls_file = None if args.no_urls else urls_path
        
        # Exportar
        print(f"\nExportando a '{output_path}'...")
        export_playlists(youtube, playlists, output_path, urls_file)
        
    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}")
        print("\nPara usar este script:")
        print("1. Ve a https://console.cloud.google.com/")
        print("2. Crea un proyecto y habilita YouTube Data API v3")
        print("3. Ve a APIs & Services > Credentials")
        print("4. Crea credenciales OAuth 2.0 (Desktop app)")
        print("5. Descarga el JSON y guárdalo en una ubicación segura")
        print("6. Configura la variable de entorno:")
        print("   export YOUTUBE_CREDENTIALS_PATH=/ruta/a/tu/credentials.json")
        print("7. Ejecuta este script de nuevo")
        return 1
    except KeyboardInterrupt:
        print("\n\n⚠️  Operación cancelada por el usuario")
        return 1
    except Exception as e:
        print(f"\n❌ Error inesperado: {e}")
        if os.environ.get('DEBUG'):
            import traceback
            traceback.print_exc()
            print("\nUse DEBUG=1 para ver detalles completos del error")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
