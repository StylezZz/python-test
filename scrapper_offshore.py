from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from bs4 import BeautifulSoup
import pandas as pd
import json
import logging
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import time
import random

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ICIJOffshoreLeaksScraper:
    """
    Scraper para ICIJ Offshore Leaks Database
    Extrae información de entidades offshore usando Playwright
    con comportamiento humano para evitar detección de AWS WAF
    """
    
    BASE_URL = "https://offshoreleaks.icij.org"
    SEARCH_URL = f"{BASE_URL}/search"
    
    # Parámetros de comportamiento humano
    MIN_DELAY = 4  # segundos mínimos entre páginas
    MAX_DELAY = 10  # segundos máximos entre páginas
    MAX_PAGES_PER_RUN = 5  # límite de páginas por ejecución para evitar bloqueo
    
    def __init__(self, headless: bool = False):
        """
        Inicializa el scraper
        
        Args:
            headless: DEBE ser False para comportamiento humano
        """
        if headless:
            logger.warning("⚠️ Se recomienda usar headless=False para evitar detección")
        
        self.headless = headless
        self.all_entities = []
        self.human_challenge_detected = False
        
    def human_delay(self, min_seconds: float = None, max_seconds: float = None):
        """
        Implementa un delay aleatorio para simular comportamiento humano
        
        Args:
            min_seconds: Mínimo de segundos (usa MIN_DELAY si no se especifica)
            max_seconds: Máximo de segundos (usa MAX_DELAY si no se especifica)
        """
        min_s = min_seconds or self.MIN_DELAY
        max_s = max_seconds or self.MAX_DELAY
        delay = random.uniform(min_s, max_s)
        logger.info(f"⏳ Esperando {delay:.2f} segundos (comportamiento humano)...")
        time.sleep(delay)
    
    def simulate_human_reading(self, page):
        """
        Simula comportamiento de lectura humana: scroll, pausas
        
        Args:
            page: Página de Playwright
        """
        try:
            # Scroll progresivo
            page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.3)")
            time.sleep(random.uniform(0.5, 1.5))
            
            page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.6)")
            time.sleep(random.uniform(0.5, 1.5))
            
            page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.9)")
            time.sleep(random.uniform(0.5, 1.0))
            
            # Volver arriba como si leyera
            page.evaluate("window.scrollTo(0, 0)")
            time.sleep(random.uniform(0.3, 0.8))
            
        except Exception as e:
            logger.warning(f"No se pudo simular scroll: {e}")
    
    def detect_human_verification_challenge(self, html: str) -> bool:
        """
        Detecta si apareció la página de verificación humana
        
        Args:
            html: HTML de la página
            
        Returns:
            True si se detectó el challenge
        """
        # Patrones comunes de AWS WAF / CloudFront challenge
        challenge_patterns = [
            "verify you are human",
            "verif",
            "human verification",
            "cloudfront",
            "aws waf",
            "checking your browser",
            "please wait",
            "just a moment",
            "security check"
        ]
        
        html_lower = html.lower()
        
        for pattern in challenge_patterns:
            if pattern in html_lower:
                logger.error(f"🚨 CHALLENGE DETECTADO: '{pattern}' encontrado en HTML")
                return True
        
        return False
    
    def accept_terms(self, page) -> bool:
        """
        Acepta los términos y condiciones del modal inicial
        
        Args:
            page: Página de Playwright
            
        Returns:
            True si se aceptaron los términos
        """
        try:
            logger.info("Buscando modal de términos y condiciones...")
            
            # Esperar el checkbox y marcarlo
            checkbox = page.locator('input[type="checkbox"]#accept')
            if checkbox.is_visible(timeout=5000):
                time.sleep(random.uniform(1, 2))  # Pausa humana antes de marcar
                checkbox.click()
                logger.info("✓ Checkbox marcado")
                
                time.sleep(random.uniform(0.5, 1.5))  # Pausa antes de submit
                
                # Hacer clic en el botón Submit
                submit_btn = page.locator('button[type="submit"]').filter(has_text="Submit")
                submit_btn.click()
                logger.info("✓ Términos aceptados")
                
                # Esperar a que desaparezca el modal
                time.sleep(random.uniform(2, 4))
                return True
        except Exception as e:
            logger.warning(f"No se encontró modal de términos: {e}")
            return False
    
    def extract_entities_from_html(self, html: str, query: str) -> List[Dict]:
        """
        Extrae las entidades de un HTML
        
        Args:
            html: HTML de la página
            query: Término de búsqueda
            
        Returns:
            Lista de entidades extraídas
        """
        entities = []
        
        # Parsear con BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        
        # Buscar la tabla de resultados
        table = soup.find('table', class_='search__results__table')
        
        if not table:
            logger.warning("⚠️ No se encontró tabla de resultados")
            return entities
        
        # Extraer filas de la tabla
        tbody = table.find('tbody')
        if not tbody:
            logger.warning("⚠️ No se encontró tbody en la tabla")
            return entities
            
        rows = tbody.find_all('tr')
        
        if not rows:
            logger.warning("⚠️ No hay filas en la tabla")
            return entities
        
        logger.info(f"📊 Extrayendo {len(rows)} resultados...")
        
        for row in rows:
            try:
                cells = row.find_all('td')
                
                if len(cells) >= 4:
                    # Extraer información de cada celda
                    entity_cell = cells[0]
                    entity_link = entity_cell.find('a')
                    entity_name = entity_link.get_text(strip=True) if entity_link else 'N/A'
                    entity_url = entity_link.get('href') if entity_link else None
                    
                    jurisdiction = cells[1].get_text(strip=True) or 'N/A'
                    linked_to = cells[2].get_text(strip=True) or 'N/A'
                    
                    data_from_cell = cells[3]
                    data_from_link = data_from_cell.find('a')
                    data_from = data_from_link.get_text(strip=True) if data_from_link else 'N/A'
                    data_from_url = data_from_link.get('href') if data_from_link else None
                    
                    entity = {
                        'entity_name': entity_name,
                        'entity_url': f"{self.BASE_URL}{entity_url}" if entity_url else None,
                        'jurisdiction': jurisdiction,
                        'linked_to': linked_to,
                        'data_from': data_from,
                        'data_from_url': data_from_url,
                        'search_query': query,
                        'scraped_at': datetime.now().isoformat()
                    }
                    
                    entities.append(entity)
                    
            except Exception as e:
                logger.error(f"Error al procesar fila: {e}")
                continue
        
        return entities
    
    def get_next_page_url(self, html: str) -> Optional[str]:
        """
        Obtiene la URL de la siguiente página desde el botón "More results"
        
        Args:
            html: HTML de la página actual
            
        Returns:
            URL completa de la siguiente página o None si no hay más
        """
        soup = BeautifulSoup(html, 'html.parser')
        
        # Buscar el botón "More results"
        more_btn = soup.find('a', {'data-more-results': True})
        
        if more_btn and more_btn.get('href'):
            next_url = more_btn.get('href')
            # Construir URL completa
            full_url = f"{self.BASE_URL}{next_url}"
            logger.info(f"➡️ Siguiente página encontrada: {next_url}")
            return full_url
        
        logger.info("✋ No hay más páginas disponibles")
        return None
    
    def scrape_search_results(self, query: str, max_pages: int = None) -> Tuple[List[Dict], bool]:
        """
        Realiza búsqueda y extrae resultados con comportamiento humano
        
        Args:
            query: Término de búsqueda
            max_pages: Número máximo de páginas (default: MAX_PAGES_PER_RUN)
            
        Returns:
            Tupla (lista de entidades, challenge_detectado)
        """
        entities = []
        self.human_challenge_detected = False
        
        # Limitar páginas por defecto para evitar bloqueo
        if max_pages is None:
            max_pages = self.MAX_PAGES_PER_RUN
            logger.info(f"⚠️ Límite por defecto: {max_pages} páginas por ejecución")
        
        logger.info(f"Iniciando scraping para: '{query}'")
        print(f"\n{'='*60}")
        print(f"🕵️ ICIJ OFFSHORE LEAKS SCRAPER (Modo Humano)")
        print(f"{'='*60}")
        print(f"🔍 Búsqueda: {query}")
        print(f"🌐 Headless: {self.headless}")
        print(f"📄 Páginas máximas: {max_pages}")
        print(f"⏱️ Delay entre páginas: {self.MIN_DELAY}-{self.MAX_DELAY}s")
        print(f"{'='*60}")
        
        with sync_playwright() as p:
            # Lanzar navegador con configuración humana
            browser = p.chromium.launch(
                headless=self.headless,
                slow_mo=50  # Ralentizar acciones para parecer más humano
            )
            
            # Contexto con configuración realista
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                viewport={'width': 1920, 'height': 1080},
                locale='en-US',
                timezone_id='America/New_York'
            )
            
            page = context.new_page()
            
            try:
                # URL inicial
                current_url = f"{self.SEARCH_URL}?q={query}"
                page_count = 0
                
                while current_url and page_count < max_pages:
                    page_count += 1
                    
                    logger.info(f"📄 Navegando a página {page_count}/{max_pages}")
                    print(f"\n{'─'*60}")
                    print(f"📄 PÁGINA {page_count}/{max_pages}")
                    print(f"{'─'*60}")
                    
                    # Navegar con timeout generoso
                    try:
                        page.goto(current_url, wait_until="networkidle", timeout=30000)
                    except PlaywrightTimeout:
                        logger.warning("⚠️ Timeout al cargar página, intentando continuar...")
                        time.sleep(3)
                    
                    # Aceptar términos solo en la primera página
                    if page_count == 1:
                        self.accept_terms(page)
                        # Delay extra después de aceptar términos
                        self.human_delay(3, 6)
                    
                    # Simular comportamiento humano de lectura
                    print("👤 Simulando lectura humana...")
                    self.simulate_human_reading(page)
                    
                    # Obtener el HTML
                    html = page.content()
                    
                    # DETECTAR CHALLENGE HUMANO
                    if self.detect_human_verification_challenge(html):
                        self.human_challenge_detected = True
                        print("\n" + "="*60)
                        print("🚨 CHALLENGE DE VERIFICACIÓN HUMANA DETECTADO")
                        print("="*60)
                        print("⚠️ El sitio está solicitando verificación humana")
                        print("✋ Deteniendo scraping para evitar bloqueo")
                        print(f"💾 Guardando {len(entities)} resultados obtenidos hasta ahora")
                        print("="*60)
                        break
                    
                    # Extraer entidades de esta página
                    page_entities = self.extract_entities_from_html(html, query)
                    
                    if page_entities:
                        entities.extend(page_entities)
                        print(f"✅ Extraídos {len(page_entities)} resultados")
                        print(f"📊 Total acumulado: {len(entities)}")
                    else:
                        logger.warning("⚠️ No se encontraron entidades en esta página")
                        # Guardar HTML para debug
                        debug_file = f"debug_page_{page_count}.html"
                        with open(debug_file, 'w', encoding='utf-8') as f:
                            f.write(html)
                        logger.info(f"💾 HTML guardado en {debug_file} para análisis")
                        break
                    
                    # Obtener URL de la siguiente página
                    next_url = self.get_next_page_url(html)
                    
                    if next_url and page_count < max_pages:
                        current_url = next_url
                        
                        # DELAY HUMANO entre páginas
                        print(f"⏳ Pausando antes de siguiente página...")
                        self.human_delay()
                    else:
                        if not next_url:
                            logger.info("✅ No hay más páginas para procesar")
                        else:
                            logger.info(f"✋ Límite de {max_pages} páginas alcanzado")
                        break
                
                # Resumen final
                print(f"\n{'='*60}")
                if self.human_challenge_detected:
                    print("⚠️ SCRAPING DETENIDO POR CHALLENGE")
                else:
                    print("✅ SCRAPING COMPLETADO")
                print(f"{'='*60}")
                print(f"📊 Total de entidades extraídas: {len(entities)}")
                print(f"📄 Páginas procesadas: {page_count}")
                print(f"🚨 Challenge detectado: {'SÍ' if self.human_challenge_detected else 'NO'}")
                print(f"{'='*60}")
                
            except Exception as e:
                logger.error(f"❌ Error durante el scraping: {e}")
                import traceback
                traceback.print_exc()
                
            finally:
                # Pequeña pausa antes de cerrar
                time.sleep(2)
                browser.close()
        
        self.all_entities = entities
        return entities, self.human_challenge_detected
    
    def display_results(self, entities: List[Dict] = None, max_display: int = 20):
        """
        Muestra los resultados en formato tabla
        """
        if entities is None:
            entities = self.all_entities
        
        if not entities:
            print("\n❌ No hay resultados para mostrar")
            return
        
        print(f"\n{'='*60}")
        print(f"RESULTADOS ENCONTRADOS: {len(entities)}")
        print(f"{'='*60}\n")
        
        display_count = min(len(entities), max_display)
        
        for i, entity in enumerate(entities[:display_count], 1):
            print(f"{i}. Entity: {entity['entity_name']}")
            print(f"   Jurisdiction: {entity['jurisdiction']}")
            print(f"   Linked to: {entity['linked_to']}")
            print(f"   Data from: {entity['data_from']}")
            if entity.get('entity_url'):
                print(f"   URL: {entity['entity_url']}")
            print()
        
        if len(entities) > max_display:
            print(f"... y {len(entities) - max_display} resultados más")
    
    def get_as_dataframe(self, entities: List[Dict] = None) -> pd.DataFrame:
        """
        Convierte los resultados a DataFrame de pandas
        """
        if entities is None:
            entities = self.all_entities
        
        if not entities:
            return pd.DataFrame()
        
        df = pd.DataFrame(entities)
        
        print(f"\n{'='*60}")
        print(f"DATAFRAME - {len(df)} registros")
        print(f"{'='*60}")
        print(df[['entity_name', 'jurisdiction', 'linked_to', 'data_from']].head(20))
        
        return df
    
    def save_to_csv(self, entities: List[Dict] = None, filename: str = None) -> str:
        """
        Guarda los resultados en CSV
        """
        if entities is None:
            entities = self.all_entities
        
        if not entities:
            logger.warning("No hay datos para guardar")
            return None
        
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"icij_offshore_leaks_{timestamp}.csv"
        
        os.makedirs('output', exist_ok=True)
        filepath = os.path.join('output', filename)
        
        df = pd.DataFrame(entities)
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
        
        logger.info(f"✅ Datos guardados en CSV: {filepath}")
        print(f"💾 Archivo CSV guardado: {filepath}")
        
        return filepath
    
    def save_to_json(self, entities: List[Dict] = None, filename: str = None) -> str:
        """
        Guarda los resultados en JSON
        """
        if entities is None:
            entities = self.all_entities
        
        if not entities:
            logger.warning("No hay datos para guardar")
            return None
        
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"icij_offshore_leaks_{timestamp}.json"
        
        os.makedirs('output', exist_ok=True)
        filepath = os.path.join('output', filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'source': self.SEARCH_URL,
                'total_entities': len(entities),
                'challenge_detected': self.human_challenge_detected,
                'data': entities
            }, f, indent=2, ensure_ascii=False)
        
        logger.info(f"✅ Datos guardados en JSON: {filepath}")
        print(f"💾 Archivo JSON guardado: {filepath}")
        
        return filepath


def main():
    """
    Función principal con ejemplos de uso
    """
    print("="*60)
    print("🕵️ ICIJ Offshore Leaks Scraper (Modo Humano)")
    print("="*60)
    print("\n⚠️ IMPORTANTE:")
    print("- Usa delays de 4-10 segundos entre páginas")
    print("- Limita páginas por ejecución (default: 5)")
    print("- Detecta y detiene si aparece challenge humano")
    print("- Simula comportamiento humano (scroll, pausas)")
    print()
    
    # Crear instancia del scraper (headless=False recomendado)
    scraper = ICIJOffshoreLeaksScraper(headless=False)
    
    # Menú interactivo
    while True:
        print("\n" + "="*60)
        print("MENÚ DE OPCIONES")
        print("="*60)
        print("1. Buscar entidades (con límite de seguridad)")
        print("2. Ver resultados actuales")
        print("3. Exportar a CSV y JSON")
        print("4. Ver como DataFrame")
        print("5. Configurar límites")
        print("6. Salir")
        print("="*60)
        
        opcion = input("\nSelecciona una opción: ").strip()
        
        if opcion == "1":
            query = input("\n🔍 Ingresa el término de búsqueda: ").strip()
            if query:
                max_pages_input = input(f"📄 ¿Cuántas páginas? (Enter = {scraper.MAX_PAGES_PER_RUN}): ").strip()
                max_pages = int(max_pages_input) if max_pages_input.isdigit() else None
                
                entities, challenge = scraper.scrape_search_results(query, max_pages=max_pages)
                
                if challenge:
                    print("\n⚠️ Se detectó challenge. Guarda los datos y espera antes de continuar.")
                
                scraper.display_results(entities)
            else:
                print("❌ Debes ingresar un término de búsqueda")
        
        elif opcion == "2":
            scraper.display_results()
        
        elif opcion == "3":
            if scraper.all_entities:
                scraper.save_to_csv()
                scraper.save_to_json()
            else:
                print("\n❌ No hay datos para exportar. Primero realiza una búsqueda.")
        
        elif opcion == "4":
            if scraper.all_entities:
                scraper.get_as_dataframe()
            else:
                print("\n❌ No hay datos para mostrar. Primero realiza una búsqueda.")
        
        elif opcion == "5":
            print(f"\nConfiguración actual:")
            print(f"- Delay mínimo: {scraper.MIN_DELAY}s")
            print(f"- Delay máximo: {scraper.MAX_DELAY}s")
            print(f"- Páginas máximas: {scraper.MAX_PAGES_PER_RUN}")
            
            min_delay = input(f"\nNuevo delay mínimo (Enter = {scraper.MIN_DELAY}): ").strip()
            if min_delay.isdigit():
                scraper.MIN_DELAY = int(min_delay)
            
            max_delay = input(f"Nuevo delay máximo (Enter = {scraper.MAX_DELAY}): ").strip()
            if max_delay.isdigit():
                scraper.MAX_DELAY = int(max_delay)
            
            max_pages = input(f"Nuevas páginas máximas (Enter = {scraper.MAX_PAGES_PER_RUN}): ").strip()
            if max_pages.isdigit():
                scraper.MAX_PAGES_PER_RUN = int(max_pages)
            
            print("✅ Configuración actualizada")
        
        elif opcion == "6":
            print("\n👋 ¡Hasta luego!")
            break
        
        else:
            print("\n❌ Opción inválida")


if __name__ == "__main__":
    main()