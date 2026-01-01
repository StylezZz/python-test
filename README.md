# Financial Risk Entities API

API REST para búsqueda automatizada de entidades en listas de alto riesgo financiero, incluyendo sanciones internacionales, listas de vigilancia y bases de datos relevantes.

## 📋 Descripción

Esta herramienta automatizada realiza búsquedas en línea para identificar entidades en listas de alto riesgo, proporcionando información estructurada de tres fuentes principales:

1. **OFAC** (Office of Foreign Assets Control) - Sanciones del Tesoro de EE.UU.
2. **ICIJ Offshore Leaks** - Base de datos de entidades offshore
3. **World Bank Debarred Firms** - Empresas sancionadas por el Banco Mundial

## ✨ Características

- 🔍 **Búsqueda en múltiples fuentes**: Consulta simultánea en las tres bases de datos
- 🔐 **Autenticación segura**: Sistema de API Keys con hash SHA-256
- ⏱️ **Rate Limiting**: Límite de 20 solicitudes por minuto por API key
- 📊 **Respuestas estructuradas**: Formato JSON con número de hits y detalles completos
- 🛡️ **Validaciones robustas**: Manejo de errores y mensajes descriptivos
- 📖 **Documentación interactiva**: Swagger UI y ReDoc incluidos
- 🚀 **Alto rendimiento**: Búsquedas asíncronas y concurrentes

## 🚀 Instalación

### Prerrequisitos

- Python 3.9 o superior
- pip (gestor de paquetes de Python)

### Paso 1: Clonar el repositorio

```bash
git clone <repository-url>
cd python-test
```

### Paso 2: Crear entorno virtual

```bash
# En Windows
python -m venv venv
venv\Scripts\activate

# En Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### Paso 3: Instalar dependencias

```bash
pip install -r requirements.txt
```

### Paso 4: Instalar navegadores de Playwright

```bash
playwright install chromium
```

## 🎯 Uso

### Iniciar el servidor

```bash
# Modo desarrollo (con auto-reload)
python run.py

# O usando uvicorn directamente
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# Modo producción
gunicorn api.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

El servidor estará disponible en: `http://localhost:8000`

### Documentación interactiva

Una vez iniciado el servidor, accede a:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🔑 Autenticación

El API utiliza autenticación por API Key. Debes incluir la clave en el header `X-API-Key` en todas las solicitudes.

### API Keys de prueba

Para testing y desarrollo, puedes usar las siguientes API keys:

```
demo-api-key-12345
test-api-key-67890
prod-api-key-abcdef
```

### Ejemplo de uso

```bash
curl -X POST "http://localhost:8000/api/v1/search/ofac" \
  -H "X-API-Key: demo-api-key-12345" \
  -H "Content-Type: application/json" \
  -d '{"entity_name": "London"}'
```

## 📡 Endpoints

### 1. Health Check

```http
GET /health
```

No requiere autenticación. Verifica el estado del servicio.

### 2. Búsqueda en OFAC

```http
POST /api/v1/search/ofac
```

**Request Body:**
```json
{
  "entity_name": "nombre de la entidad"
}
```

**Response:**
```json
{
  "source": "OFAC",
  "query": "nombre de la entidad",
  "hits": 5,
  "results": [
    {
      "name": "ENTITY NAME",
      "address": "Address",
      "type": "Individual/Entity",
      "programs": "Sanction programs",
      "list": "SDN",
      "score": "100"
    }
  ],
  "timestamp": "2026-01-01T12:00:00",
  "error": null
}
```

### 3. Búsqueda en Offshore Leaks

```http
POST /api/v1/search/offshore-leaks
```

**Request Body:**
```json
{
  "entity_name": "nombre de la entidad"
}
```

**Response:**
```json
{
  "source": "ICIJ Offshore Leaks",
  "query": "nombre de la entidad",
  "hits": 10,
  "results": [
    {
      "entity_name": "ENTITY NAME",
      "entity_url": "https://...",
      "jurisdiction": "Panama",
      "linked_to": "Belize",
      "data_from": "Panama Papers"
    }
  ],
  "timestamp": "2026-01-01T12:00:00",
  "error": null
}
```

### 4. Búsqueda en World Bank

```http
POST /api/v1/search/world-bank
```

**Request Body:**
```json
{
  "entity_name": "nombre de la empresa"
}
```

**Response:**
```json
{
  "source": "World Bank Debarred Firms",
  "query": "nombre de la empresa",
  "hits": 3,
  "results": [
    {
      "firm_name": "FIRM NAME",
      "address": "Address",
      "country": "Country",
      "from_date": "2020-01-01",
      "to_date": "2025-01-01",
      "grounds": "Fraudulent Practices"
    }
  ],
  "timestamp": "2026-01-01T12:00:00",
  "error": null
}
```

### 5. Búsqueda en todas las fuentes

```http
POST /api/v1/search/all
```

Busca simultáneamente en las tres fuentes y retorna resultados agregados.

**Request Body:**
```json
{
  "entity_name": "nombre de la entidad"
}
```

**Response:**
```json
{
  "query": "nombre de la entidad",
  "total_hits": 18,
  "sources": [
    {
      "source": "OFAC",
      "hits": 5,
      "results": [...]
    },
    {
      "source": "ICIJ Offshore Leaks",
      "hits": 10,
      "results": [...]
    },
    {
      "source": "World Bank Debarred Firms",
      "hits": 3,
      "results": [...]
    }
  ],
  "timestamp": "2026-01-01T12:00:00"
}
```

### 6. Estado de Rate Limit

```http
GET /api/v1/rate-limit
```

Consulta el estado actual de tu límite de peticiones.

## ⚡ Rate Limiting

El API implementa rate limiting de **20 solicitudes por minuto** por API key.

### Headers de respuesta

Todas las respuestas incluyen headers informativos:

```
X-RateLimit-Limit: 20
X-RateLimit-Remaining: 15
X-RateLimit-Reset: 1704110400
```

### Error de límite excedido

Cuando se excede el límite, recibirás:

```json
{
  "error": "Rate limit exceeded",
  "detail": {
    "error": "Rate limit exceeded",
    "message": "Maximum 20 requests per 60 seconds allowed",
    "retry_after": 30,
    "current_usage": 20,
    "limit": 20
  },
  "timestamp": "2026-01-01T12:00:00"
}
```

Status Code: `429 Too Many Requests`

## 🔒 Seguridad

### API Key Management

- Las API keys se almacenan hasheadas con SHA-256
- Nunca se exponen las claves completas en los logs
- Las claves se pueden activar/desactivar individualmente

### Producción

Para producción, se recomienda:

1. Almacenar las API keys en variables de entorno o base de datos segura
2. Usar HTTPS con certificados SSL/TLS
3. Implementar firewall y restricciones de IP
4. Monitorear logs y uso del API

## 🧪 Testing con Postman

Importa la colección de Postman incluida (`Financial_Risk_API.postman_collection.json`) para probar todos los endpoints.

### Configurar variables de entorno en Postman

1. Crea un entorno nuevo
2. Agrega las siguientes variables:

```
base_url: http://localhost:8000
api_key: demo-api-key-12345
```

## 📦 Estructura del Proyecto

```
python-test/
├── api/                             # Módulo API
│   ├── __init__.py
│   ├── main.py                      # Servidor FastAPI principal
│   ├── models.py                    # Modelos Pydantic
│   ├── auth.py                      # Sistema de autenticación
│   └── rate_limiter.py              # Rate limiting
├── scrapers/                        # Módulo de scrapers
│   ├── __init__.py
│   ├── scrapper_ofac.py             # Scraper de OFAC
│   ├── scrapper_offshore.py         # Scraper de Offshore Leaks
│   └── scrapper_world_bank.py       # Scraper de World Bank
├── run.py                           # Script para ejecutar el servidor
├── config.py                        # Configuración
├── requirements.txt                 # Dependencias
├── Dockerfile                       # Docker image
├── docker-compose.yml               # Docker compose
├── README.md                        # Documentación
├── EXAMPLES.md                      # Ejemplos de uso
├── Financial_Risk_API.postman_collection.json  # Colección Postman
└── output/                          # Directorio de salida de datos
```

## 🌐 Despliegue en Cloud

### AWS (Elastic Beanstalk)

```bash
# Instalar AWS CLI y EB CLI
pip install awscli awsebcli

# Inicializar aplicación
eb init -p python-3.9 financial-risk-api

# Crear entorno
eb create production

# Desplegar
eb deploy
```

### Azure (App Service)

```bash
# Crear recurso
az webapp up --name financial-risk-api --runtime "PYTHON:3.9"

# Configurar startup command
az webapp config set --startup-file "gunicorn -w 4 -k uvicorn.workers.UvicornWorker api.main:app"
```

### Docker

```dockerfile
# Dockerfile incluido
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN playwright install chromium
RUN playwright install-deps chromium

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
# Construir imagen
docker build -t financial-risk-api .

# Ejecutar contenedor
docker run -p 8000:8000 financial-risk-api
```

## 🐛 Troubleshooting

### Error: "Playwright not installed"

```bash
playwright install chromium
```

### Error: "Module not found"

```bash
pip install -r requirements.txt
```

### Error de rate limit en desarrollo

Espera 60 segundos o reinicia el servidor para limpiar el contador.

## 📝 Notas Importantes

1. **Web Scraping Ético**: Este proyecto implementa delays y comportamiento humano para evitar sobrecargar los servidores objetivo
2. **Rate Limiting**: Los scrapers tienen sus propios límites internos además del rate limit del API
3. **Headless Mode**: En producción, Offshore Leaks usa modo headless para mejor rendimiento
4. **Caché**: Considera implementar caché (Redis) para mejorar performance en producción

## 📄 Licencia

MIT License

## 👥 Contacto

Para soporte o preguntas, contacta a: support@example.com

## 🔄 Changelog

### v1.0.0 (2026-01-01)
- ✅ Implementación inicial del API
- ✅ Integración con tres fuentes de datos
- ✅ Sistema de autenticación con API Keys
- ✅ Rate limiting (20 req/min)
- ✅ Documentación completa
- ✅ Colección de Postman
