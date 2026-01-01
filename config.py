"""
Configuración del scraper
"""

# URLs
BASE_URL = "https://projects.worldbank.org/en/projects-operations/procurement/debarred-firms"

# Headers HTTP
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1'
}

# Configuración de reintentos
MAX_RETRIES = 3
RETRY_DELAY = 2  # segundos

# Configuración de timeout
REQUEST_TIMEOUT = 30  # segundos

# Directorios
OUTPUT_DIR = "output"

# Formatos de salida
OUTPUT_FORMATS = ['csv', 'json']