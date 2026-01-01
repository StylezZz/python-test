# Ejemplos de Solicitudes - Financial Risk Entities API

Este documento contiene ejemplos prácticos de cómo usar el API para diferentes casos de uso.

## Requisitos Previos

- API ejecutándose en `http://localhost:8000`
- API Key válida (usar una de las keys de prueba)

## Configuración Básica

### Variables de entorno

```bash
export API_URL="http://localhost:8000"
export API_KEY="demo-api-key-12345"
```

## Ejemplos con cURL

### 1. Health Check (Sin autenticación)

```bash
curl -X GET "$API_URL/health"
```

**Respuesta:**
```json
{
  "status": "healthy",
  "timestamp": "2026-01-01T12:00:00",
  "version": "1.0.0"
}
```

### 2. Consultar estado de Rate Limit

```bash
curl -X GET "$API_URL/api/v1/rate-limit" \
  -H "X-API-Key: $API_KEY"
```

**Respuesta:**
```json
{
  "api_key": "demo-api...-2345",
  "rate_limit": {
    "limit": 20,
    "remaining": 19,
    "reset": 1704110460,
    "used": 1,
    "window_seconds": 60
  },
  "timestamp": "2026-01-01T12:00:00"
}
```

### 3. Búsqueda en OFAC

```bash
curl -X POST "$API_URL/api/v1/search/ofac" \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "entity_name": "Venezuela"
  }'
```

**Respuesta:**
```json
{
  "source": "OFAC",
  "query": "Venezuela",
  "hits": 15,
  "results": [
    {
      "name": "VENEZUELA GOVERNMENT",
      "address": "Caracas, Venezuela",
      "type": "Entity",
      "programs": "VENEZUELA-EO13850",
      "list": "SDN",
      "score": "100"
    }
  ],
  "timestamp": "2026-01-01T12:00:00",
  "error": null
}
```

### 4. Búsqueda en Offshore Leaks

```bash
curl -X POST "$API_URL/api/v1/search/offshore-leaks" \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "entity_name": "Panama"
  }'
```

**Respuesta:**
```json
{
  "source": "ICIJ Offshore Leaks",
  "query": "Panama",
  "hits": 25,
  "results": [
    {
      "entity_name": "PANAMA FOUNDATION",
      "entity_url": "https://offshoreleaks.icij.org/nodes/12345",
      "jurisdiction": "Panama",
      "linked_to": "British Virgin Islands",
      "data_from": "Panama Papers"
    }
  ],
  "timestamp": "2026-01-01T12:00:00",
  "error": null
}
```

### 5. Búsqueda en World Bank

```bash
curl -X POST "$API_URL/api/v1/search/world-bank" \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "entity_name": "Construction"
  }'
```

**Respuesta:**
```json
{
  "source": "World Bank Debarred Firms",
  "query": "Construction",
  "hits": 8,
  "results": [
    {
      "firm_name": "ABC CONSTRUCTION CO., LTD.",
      "address": "123 Main St, City",
      "country": "China",
      "from_date": "2020-01-15",
      "to_date": "2025-01-15",
      "grounds": "Fraudulent Practices"
    }
  ],
  "timestamp": "2026-01-01T12:00:00",
  "error": null
}
```

### 6. Búsqueda en todas las fuentes

```bash
curl -X POST "$API_URL/api/v1/search/all" \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "entity_name": "London"
  }'
```

**Respuesta:**
```json
{
  "query": "London",
  "total_hits": 45,
  "sources": [
    {
      "source": "OFAC",
      "query": "London",
      "hits": 10,
      "results": [...]
    },
    {
      "source": "ICIJ Offshore Leaks",
      "query": "London",
      "hits": 30,
      "results": [...]
    },
    {
      "source": "World Bank Debarred Firms",
      "query": "London",
      "hits": 5,
      "results": [...]
    }
  ],
  "timestamp": "2026-01-01T12:00:00"
}
```

## Ejemplos con Python

### Setup

```python
import requests
import json

API_URL = "http://localhost:8000"
API_KEY = "demo-api-key-12345"

headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}
```

### Búsqueda simple

```python
def search_entity(source, entity_name):
    """
    Busca una entidad en una fuente específica
    """
    url = f"{API_URL}/api/v1/search/{source}"
    payload = {"entity_name": entity_name}

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code == 200:
        return response.json()
    else:
        print(f"Error: {response.status_code}")
        print(response.json())
        return None

# Ejemplo de uso
result = search_entity("ofac", "Venezuela")
print(json.dumps(result, indent=2))
```

### Búsqueda multi-fuente con manejo de rate limit

```python
import time

def search_all_sources_safe(entity_name):
    """
    Busca en todas las fuentes con manejo de rate limit
    """
    url = f"{API_URL}/api/v1/search/all"
    payload = {"entity_name": entity_name}

    max_retries = 3
    retry_delay = 2

    for attempt in range(max_retries):
        response = requests.post(url, headers=headers, json=payload)

        if response.status_code == 200:
            return response.json()

        elif response.status_code == 429:  # Rate limit exceeded
            retry_after = response.headers.get('Retry-After', retry_delay)
            print(f"Rate limit exceeded. Retrying after {retry_after} seconds...")
            time.sleep(int(retry_after))

        else:
            print(f"Error: {response.status_code}")
            print(response.json())
            return None

    print("Max retries exceeded")
    return None

# Ejemplo de uso
result = search_all_sources_safe("China")
if result:
    print(f"Total hits: {result['total_hits']}")
    for source in result['sources']:
        print(f"  {source['source']}: {source['hits']} hits")
```

### Procesamiento de resultados

```python
def process_search_results(entity_name):
    """
    Busca y procesa resultados de todas las fuentes
    """
    url = f"{API_URL}/api/v1/search/all"
    payload = {"entity_name": entity_name}

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code != 200:
        return None

    data = response.json()

    # Procesar resultados
    results = {
        "entity": entity_name,
        "total_hits": data['total_hits'],
        "sources": {}
    }

    for source in data['sources']:
        source_name = source['source']
        results['sources'][source_name] = {
            "hits": source['hits'],
            "entities": []
        }

        # Extraer nombres de entidades
        for item in source['results']:
            if 'name' in item:
                results['sources'][source_name]['entities'].append(item['name'])
            elif 'entity_name' in item:
                results['sources'][source_name]['entities'].append(item['entity_name'])
            elif 'firm_name' in item:
                results['sources'][source_name]['entities'].append(item['firm_name'])

    return results

# Ejemplo de uso
results = process_search_results("London")
if results:
    print(f"\nResultados para '{results['entity']}':")
    print(f"Total hits: {results['total_hits']}\n")

    for source, data in results['sources'].items():
        print(f"{source}: {data['hits']} resultados")
        for entity in data['entities'][:5]:  # Mostrar primeros 5
            print(f"  - {entity}")
```

### Verificar rate limit

```python
def check_rate_limit():
    """
    Verifica el estado actual del rate limit
    """
    url = f"{API_URL}/api/v1/rate-limit"
    response = requests.get(url, headers=headers)

    if response.status_code == 200:
        data = response.json()
        rate_limit = data['rate_limit']

        print(f"Rate Limit Status:")
        print(f"  Limit: {rate_limit['limit']} requests")
        print(f"  Used: {rate_limit['used']} requests")
        print(f"  Remaining: {rate_limit['remaining']} requests")
        print(f"  Window: {rate_limit['window_seconds']} seconds")

        return rate_limit
    else:
        print(f"Error: {response.status_code}")
        return None

# Verificar antes de hacer múltiples solicitudes
check_rate_limit()
```

## Ejemplos con JavaScript/Node.js

### Setup

```javascript
const axios = require('axios');

const API_URL = 'http://localhost:8000';
const API_KEY = 'demo-api-key-12345';

const headers = {
  'X-API-Key': API_KEY,
  'Content-Type': 'application/json'
};
```

### Búsqueda simple

```javascript
async function searchEntity(source, entityName) {
  try {
    const response = await axios.post(
      `${API_URL}/api/v1/search/${source}`,
      { entity_name: entityName },
      { headers }
    );

    return response.data;
  } catch (error) {
    console.error('Error:', error.response?.status, error.response?.data);
    return null;
  }
}

// Uso
(async () => {
  const result = await searchEntity('ofac', 'Venezuela');
  console.log(JSON.stringify(result, null, 2));
})();
```

### Búsqueda multi-fuente

```javascript
async function searchAllSources(entityName) {
  try {
    const response = await axios.post(
      `${API_URL}/api/v1/search/all`,
      { entity_name: entityName },
      { headers }
    );

    const data = response.data;

    console.log(`\nResultados para '${entityName}':`);
    console.log(`Total hits: ${data.total_hits}\n`);

    data.sources.forEach(source => {
      console.log(`${source.source}: ${source.hits} resultados`);
      source.results.slice(0, 3).forEach(item => {
        const name = item.name || item.entity_name || item.firm_name;
        console.log(`  - ${name}`);
      });
      console.log('');
    });

    return data;
  } catch (error) {
    if (error.response?.status === 429) {
      const retryAfter = error.response.headers['retry-after'];
      console.log(`Rate limit exceeded. Retry after ${retryAfter} seconds`);
    }
    return null;
  }
}

// Uso
searchAllSources('London');
```

## Casos de Uso Prácticos

### 1. Due Diligence de Cliente

```bash
# Buscar información de un cliente potencial
curl -X POST "$API_URL/api/v1/search/all" \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "entity_name": "Nombre del Cliente"
  }'
```

### 2. Verificación de Proveedores

```bash
# Verificar si un proveedor está en listas de sanciones
curl -X POST "$API_URL/api/v1/search/world-bank" \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "entity_name": "Nombre del Proveedor"
  }'
```

### 3. Investigación de Entidades Offshore

```bash
# Buscar información sobre entidades offshore
curl -X POST "$API_URL/api/v1/search/offshore-leaks" \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "entity_name": "Foundation Trust Ltd"
  }'
```

### 4. Monitoreo de Sanciones Internacionales

```bash
# Verificar sanciones OFAC
curl -X POST "$API_URL/api/v1/search/ofac" \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "entity_name": "País o Entidad"
  }'
```

## Manejo de Errores

### Error 401 - No autenticado

```json
{
  "error": "API Key is required. Please provide a valid API key in the X-API-Key header.",
  "detail": "API Key is required. Please provide a valid API key in the X-API-Key header.",
  "timestamp": "2026-01-01T12:00:00"
}
```

### Error 403 - API Key inválida

```json
{
  "error": "Invalid API Key. Please check your credentials.",
  "detail": "Invalid API Key. Please check your credentials.",
  "timestamp": "2026-01-01T12:00:00"
}
```

### Error 422 - Validación

```json
{
  "detail": [
    {
      "loc": ["body", "entity_name"],
      "msg": "ensure this value has at least 1 characters",
      "type": "value_error.any_str.min_length"
    }
  ]
}
```

### Error 429 - Rate Limit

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

## Tips y Mejores Prácticas

1. **Verificar Rate Limit**: Consulta `/api/v1/rate-limit` antes de hacer múltiples solicitudes
2. **Manejo de Errores**: Implementa reintentos con backoff exponencial
3. **Usar búsqueda multi-fuente**: El endpoint `/search/all` cuenta como 1 solicitud, no 3
4. **Guardar resultados**: Procesa y almacena los resultados para evitar consultas repetidas
5. **Monitorear headers**: Revisa los headers `X-RateLimit-*` en cada respuesta
