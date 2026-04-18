"""Manejador de autenticación OAuth2 para YouTube API."""

import os
import stat
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# Scopes necesarios para leer playlists y videos
SCOPES = ['https://www.googleapis.com/auth/youtube.readonly']


def _secure_file_permissions(file_path):
    """Establece permisos restrictivos en el archivo (solo propietario)."""
    try:
        os.chmod(file_path, stat.S_IRUSR | stat.S_IWUSR)  # 0o600
    except OSError:
        pass  # En algunos sistemas puede fallar


def get_youtube_service(credentials_path='credentials.json', token_path='token.json'):
    """
    Autentica y retorna el servicio de YouTube API.
    
    Args:
        credentials_path: Ruta al archivo credentials.json de Google Cloud
        token_path: Ruta donde guardar/cargar el token de autenticación
    
    Returns:
        Servicio autenticado de YouTube API v3
    """
    creds = None
    
    # Cargar token existente si está disponible
    if os.path.exists(token_path):
        try:
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        except Exception:
            # Si hay error al cargar, eliminar token corrupto
            try:
                os.remove(token_path)
            except OSError:
                pass
    
    # Si no hay credenciales válidas, iniciar flujo OAuth
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(credentials_path):
                raise FileNotFoundError(
                    f"No se encontró {credentials_path}. "
                    "Descárgalo desde Google Cloud Console > APIs & Services > Credentials"
                )
            
            flow = InstalledAppFlow.from_client_secrets_file(
                credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Guardar token para futuras ejecuciones con permisos seguros
        token_dir = os.path.dirname(token_path)
        if token_dir and not os.path.exists(token_dir):
            os.makedirs(token_dir, mode=0o700, exist_ok=True)
        
        with open(token_path, 'w') as token:
            token.write(creds.to_json())
        
        # Establecer permisos restrictivos
        _secure_file_permissions(token_path)
    
    return build('youtube', 'v3', credentials=creds)
