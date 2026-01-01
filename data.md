Buenísima pregunta, porque **esto cambia el enfoque** 👌
Lo que te están pidiendo **NO es solo scraping**, sino **diseñar una funcionalidad tipo API “seria”**, con controles, límites y errores claros.

Voy por partes y **lo aterrizo a algo que sí puedes cumplir**, incluso usando OffshoreLeaks sin meterte en problemas.

---

# 🧩 Qué significa realmente lo que te piden

## 1️⃣ “Buscar el nombre de la entidad en por lo menos una fuente usando web scraping”

✅ **Correcto lo que ya hiciste**
No dicen:

* “tiempo real”
* “resultados completos siempre”
* “sin intervención humana”

👉 **Puedes usar scraping controlado** (como OffshoreLeaks con Playwright).

📌 IMPORTANTE
No dicen que **todas las llamadas al API deban scrapear**.
Solo dicen que *la función* use scraping.

➡️ Esto abre la puerta a **cache / almacenamiento intermedio** (clave).

---

## 2️⃣ “Retornar número de hits y arreglo de elementos”

Esto significa que tu **endpoint REST** debe devolver algo como:

```json
{
  "source": "offshoreleaks",
  "query": "London",
  "total_hits": 356,
  "results": [
    {
      "name": "London Technology Ltd",
      "type": "Entity",
      "jurisdiction": "Panama",
      "source": "Panama Papers"
    }
  ]
}
```

🔹 `total_hits`

* NO tiene que ser exacto al 100%
* Puede venir de:

  * contador visible en la web
  * número total de resultados cargados
  * suma de páginas cargadas

🔹 `results`

* Array de objetos normalizados
* No copies todo el HTML
* Solo atributos relevantes

---

## 3️⃣ “Validaciones para su uso” (ESTO ES CLAVE)

Aquí muchos se caen. Veamos una por una.

---

## 🔐 Autenticación del REST API

👉 **NO tiene nada que ver con la web scrapeada**

Esto es SOLO para **tu API**.

### Soluciones aceptables (académicas):

* API Key simple en headers
* Token Bearer estático
* Basic Auth

Ejemplo:

```http
Authorization: Bearer TU_API_KEY
```

📌 Esto **NO autentica contra OffshoreLeaks**,
solo controla quién usa **tu API**.

---

## ⏱️ Número máximo de llamadas: 20 por minuto

🚨 ESTO NO ES PARA OFFSHORELEAKS
ES PARA TU API

Tú debes implementar **rate limiting**.

### ¿Por qué importa?

* Evita que te pidan scraping masivo
* Evita que AWS WAF se active
* Cumple requisito del enunciado

### Implementación típica:

* 20 requests / minuto / API key o IP
* Respuesta HTTP 429 si excede

```json
{
  "error": "Rate limit exceeded",
  "message": "Maximum 20 requests per minute allowed"
}
```

---

## 🧠 ¿Cómo encaja el scraping aquí? (La clave)

### ❌ Lo que NO debes hacer

* Scrapear OffshoreLeaks **en cada request**
* Lanzar Playwright por cada llamada
* Buscar en tiempo real siempre

### ✅ Lo correcto (y defendible)

### Arquitectura recomendada:

```
Cliente
   |
   |--> REST API (FastAPI / .NET)
             |
             |--> Cache (DB / Redis / JSON)
             |
             |--> Scraper (Playwright)
```

---

## 🔁 Flujo correcto de la función

1. Cliente llama:

```http
GET /search?entity=London
Authorization: Bearer XXX
```

2. API valida:

* token válido
* rate limit OK

3. API revisa cache:

* ¿London fue buscado hace < X horas?

  * ✅ Devuelve datos
  * ❌ Ejecuta scraping

4. Scraper:

* corre con Playwright
* obtiene HTML
* maneja “More results”
* **si sale human verification → aborta**

5. Guarda resultado
6. Devuelve respuesta normalizada

---

## ⚠️ Manejo de errores (OBLIGATORIO)

Te van a evaluar esto.

### Ejemplos de errores relevantes:

#### 🔸 Scraping bloqueado

```json
{
  "error": "SCRAPING_BLOCKED",
  "message": "Source temporarily unavailable. Human verification triggered."
}
```

#### 🔸 Sin resultados

```json
{
  "hits": 0,
  "results": []
}
```

#### 🔸 Autenticación inválida

```json
{
  "error": "UNAUTHORIZED",
  "message": "Invalid API key"
}
```

#### 🔸 Rate limit

```json
{
  "error": "RATE_LIMIT",
  "message": "Max 20 requests per minute"
}
```

---

## 🧾 Cómo defender esto ante un evaluador

Frase clave que **te salva el proyecto**:

> “Debido a las restricciones técnicas y mecanismos anti-bots de las fuentes externas, se implementó una arquitectura con control de tasa, cache y scraping responsable, priorizando estabilidad, cumplimiento y trazabilidad de errores.”

Eso es **ingeniería**, no scraping salvaje.

---

## 🏁 Conclusión clara

✅ **Lo que ya hiciste sirve**
✅ **No tienes que scrapear siempre**
✅ **Stealth NO es requisito**
✅ **Rate limit + auth son de TU API**
✅ **Cache es tu mejor aliado**
✅ **Errores bien definidos suman puntos**

Si quieres, en el próximo mensaje puedo:

* 📐 darte el **contract del endpoint**
* 🧪 mostrar cómo probarlo en Postman
* 🧱 ayudarte a escribir esto como **justificación académica**
* 🛠️ bajarlo a **FastAPI o .NET Core**

Dime cómo lo necesitas.
