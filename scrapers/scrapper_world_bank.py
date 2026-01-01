"""
Web Scraping - World Bank Debarred Firms
Obtiene información de empresas sancionadas del World Bank usando API y Web Scraping
Utiliza dos fuentes:
1. API del World Bank (requests)
2. Página web con protección AWS WAF (Playwright)
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import json
from datetime import datetime
import time
import os
from typing import List, Dict, Optional
import logging
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class WorldBankScraper:
    """
    Cliente para obtener información de empresas sancionadas del World Bank usando API y Web Scraping
    Combina datos de:
    1. API oficial (requests)
    2. Página web con AWS WAF (Playwright)
    """
    
    # Constantes de la API
    API_URL = "https://apigwext.worldbank.org/dvsvc/v1.0/json/APPLICATION/ADOBE_EXPRNCE_MGR/FIRM/SANCTIONED_FIRM"
    API_KEY = "z9duUaFUiEUYSHs97CU38fcZO7ipOPvm"
    
    # URL de la página web (Agregar la URL real aquí)
    WEB_URL = "https://www.worldbank.org/en/projects-operations/procurement/debarred-firms"
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'apikey': self.API_KEY,
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.all_firms = []  # Almacenar todas las empresas
        self.api_firms = []  # Empresas de la API
        self.web_firms = []  # Empresas del scraping web
        
    def fetch_api_data(self, params: Dict = None, retries: int = 3) -> Optional[Dict]:
        """
        Obtiene datos de la API
        
        Args:
            params: Parámetros de consulta (opcional)
            retries: Número de reintentos en caso de fallo
            
        Returns:
            Datos JSON o None si falla
        """
        if params is None:
            params = {}
            
        for attempt in range(retries):
            try:
                logger.info(f"Consultando API (intento {attempt + 1}/{retries})")
                print(f"\n🔄 Consultando API...")
                print(f"URL: {self.API_URL}")
                print(f"API Key: {self.API_KEY[:20]}...")
                
                response = self.session.get(
                    self.API_URL,
                    params=params,
                    timeout=30
                )
                
                print(f"Status Code: {response.status_code}")
                
                response.raise_for_status()
                
                data = response.json()
                logger.info(f"✅ Datos obtenidos exitosamente")
                return data
                
            except requests.HTTPError as e:
                logger.error(f"Error HTTP {response.status_code}: {e}")
                print(f"❌ Error HTTP: {response.status_code}")
                print(f"Respuesta: {response.text[:500]}")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    return None
                    
            except requests.RequestException as e:
                logger.warning(f"Error al consultar API (intento {attempt + 1}): {e}")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    logger.error(f"Fallo tras {retries} intentos")
                    return None
                    
            except json.JSONDecodeError as e:
                logger.error(f"Error al decodificar JSON: {e}")
                print(f"❌ Respuesta no es JSON válido")
                print(f"Respuesta: {response.text[:500]}")
                return None
    
    def parse_api_response(self, data: Dict) -> List[Dict]:
        """
        Parsea la respuesta de la API
        
        Args:
            data: Datos JSON de la API
            
        Returns:
            Lista de empresas sancionadas
        """
        firms = []
        
        try:
            # Imprimir estructura de la respuesta para debug
            print("\n" + "="*60)
            print("ESTRUCTURA DE LA RESPUESTA API")
            print("="*60)
            print(f"Claves principales: {list(data.keys())}")
            
            # Buscar los datos en la estructura response.ZPROCSUPP
            if 'response' in data and 'ZPROCSUPP' in data['response']:
                firms = data['response']['ZPROCSUPP']
                logger.info(f"✅ Encontrados {len(firms)} registros en response.ZPROCSUPP")
            elif 'data' in data:
                firms = data['data']
            elif 'results' in data:
                firms = data['results']
            elif isinstance(data, list):
                firms = data
            else:
                # Si no encontramos una estructura conocida, mostrar para debug
                logger.warning("Estructura de API desconocida")
                print(f"\nRespuesta completa (preview):")
                print(json.dumps(data, indent=2)[:1000])
                print("...")
                firms = [data]
            
            # Guardar todas las empresas
            self.all_firms = firms
            logger.info(f"Se procesaron {len(firms)} empresas de la API")
            
        except Exception as e:
            logger.error(f"Error al parsear respuesta de API: {e}")
            
        return firms
    
    def filter_by_name(self, name: str, firms: List[Dict] = None) -> List[Dict]:
        """
        Filtra empresas por nombre
        
        Args:
            name: Nombre o parte del nombre a buscar
            firms: Lista de empresas (opcional, usa self.all_firms si no se proporciona)
            
        Returns:
            Lista de empresas filtradas
        """
        if firms is None:
            firms = self.all_firms
        
        if not firms:
            logger.warning("No hay empresas para filtrar")
            return []
        
        name_lower = name.lower().strip()
        
        filtered = []
        for firm in firms:
            # Buscar en el campo SUPP_NAME
            supp_name = firm.get('SUPP_NAME', '')
            if supp_name and name_lower in supp_name.lower():
                filtered.append(firm)
        
        print(f"\n🔍 Búsqueda: '{name}'")
        print(f"✅ Se encontraron {len(filtered)} resultados")
        
        return filtered
    
    def search_by_filters(self, 
                          name: str = None, 
                          country: str = None,
                          country_code: str = None,
                          status: str = None,
                          firms: List[Dict] = None) -> List[Dict]:
        """
        Filtra empresas por múltiples criterios
        
        Args:
            name: Nombre o parte del nombre
            country: Nombre del país
            country_code: Código del país (ej: CN, US)
            status: Estado de elegibilidad
            firms: Lista de empresas (opcional)
            
        Returns:
            Lista de empresas filtradas
        """
        if firms is None:
            firms = self.all_firms
        
        if not firms:
            logger.warning("No hay empresas para filtrar")
            return []
        
        filtered = firms.copy()
        
        # Filtrar por nombre
        if name:
            name_lower = name.lower().strip()
            filtered = [f for f in filtered if name_lower in f.get('SUPP_NAME', '').lower()]
            print(f"🔍 Filtro por nombre '{name}': {len(filtered)} resultados")
        
        # Filtrar por país
        if country:
            country_lower = country.lower().strip()
            filtered = [f for f in filtered if country_lower in f.get('COUNTRY_NAME', '').lower()]
            print(f"🌍 Filtro por país '{country}': {len(filtered)} resultados")
        
        # Filtrar por código de país
        if country_code:
            country_code_upper = country_code.upper().strip()
            filtered = [f for f in filtered if f.get('LAND1', '') == country_code_upper]
            print(f"🌍 Filtro por código país '{country_code}': {len(filtered)} resultados")
        
        # Filtrar por estado
        if status:
            status_upper = status.upper().strip()
            filtered = [f for f in filtered if status_upper in f.get('ELIG_STAT', '').upper()]
            print(f"📋 Filtro por estado '{status}': {len(filtered)} resultados")
        
        print(f"\n✅ Total después de filtros: {len(filtered)} empresas")
        
        return filtered
    
    def display_firm_list(self, firms: List[Dict]):
        """
        Muestra una lista resumida de empresas encontradas
        
        Args:
            firms: Lista de empresas
        """
        if not firms:
            print("\n❌ No hay empresas para mostrar")
            return
        
        print("\n" + "="*60)
        print(f"LISTA DE EMPRESAS ENCONTRADAS ({len(firms)} resultados)")
        print("="*60)
        
        for i, firm in enumerate(firms, 1):
            print(f"\n{i}. Firm Name: {firm.get('SUPP_NAME', 'N/A')}")
            print(f"    Country: {firm.get('COUNTRY_NAME', 'N/A')}")
            print(f"    Address: {firm.get('SUPP_ADDR', 'N/A')}")
            print(f"    Ineligibility Period: {firm.get('DEBAR_FROM_DATE', 'N/A')} - {firm.get('DEBAR_TO_DATE', 'N/A')}")
        
        print("\n" + "="*60)
    
    def display_firm_details(self, firm: Dict):
        """
        Muestra los detalles de una empresa de forma legible
        
        Args:
            firm: Diccionario con datos de la empresa
        """
        print("\n" + "="*60)
        print(f"FIRM NAME: {firm.get('SUPP_NAME', 'N/A')}")
        print("="*60)
        print(f"Address: {firm.get('SUPP_ADDR', 'N/A')}")
        print(f"Country: {firm.get('COUNTRY_NAME', 'N/A')}")
        print(f"\nINELIGIBILITY PERIOD:")
        print(f"  FROM DATE: {firm.get('DEBAR_FROM_DATE', 'N/A')}")
        print(f"  TO DATE: {firm.get('DEBAR_TO_DATE', 'N/A')}")
        print(f"\nGROUNDS: {firm.get('DEBAR_REASON', 'N/A')}")
        print("="*60)
    
    def scrape(self, params: Dict = None) -> List[Dict]:
        """
        Ejecuta el proceso completo de obtención de datos
        
        Args:
            params: Parámetros de consulta opcionales
            
        Returns:
            Lista de empresas sancionadas
        """
        print("\n" + "="*60)
        print("WORLD BANK DEBARRED FIRMS - API CLIENT")
        print("="*60)
        
        logger.info("Iniciando consulta a API de World Bank")
        
        # Obtener datos de la API
        data = self.fetch_api_data(params)
        
        if not data:
            logger.error("No se pudo obtener datos de la API")
            return []
        
        # Parsear respuesta
        firms = self.parse_api_response(data)
        
        if firms:
            print(f"\n✅ Se obtuvieron {len(firms)} empresas sancionadas")
            
            # Mostrar estructura de un registro de ejemplo
            if len(firms) > 0:
                print("\n" + "="*60)
                print("EJEMPLO DE REGISTRO (Primera empresa)")
                print("="*60)
                sample = firms[0]
                print(json.dumps(sample, indent=2, ensure_ascii=False)[:800])
                print("...")
                print(f"\nCampos disponibles: {list(sample.keys()) if isinstance(sample, dict) else 'N/A'}")
        
        logger.info(f"Consulta completada: {len(firms)} empresas obtenidas")
        return firms
    
    def get_as_dataframe(self, firms: List[Dict]) -> pd.DataFrame:
        """
        Convierte los datos a DataFrame de pandas
        
        Args:
            firms: Lista de empresas
            
        Returns:
            DataFrame con los datos
        """
        if not firms:
            return pd.DataFrame()
        
        df = pd.DataFrame(firms)
        
        print("\n" + "="*60)
        print("RESULTADOS")
        print("="*60)
        print(f"Total de empresas: {len(df)}")
        print("\n" + "-"*60)
        # Mostrar solo columnas solicitadas
        main_cols = ['SUPP_NAME', 'SUPP_ADDR', 'COUNTRY_NAME', 'DEBAR_FROM_DATE', 'DEBAR_TO_DATE', 'DEBAR_REASON']
        display_cols = [col for col in main_cols if col in df.columns]
        if display_cols:
            print(df[display_cols].head(10))
        else:
            print(df.head(10))
        
        return df
    
    def save_to_csv(self, data: List[Dict], filename: str = None) -> str:
        """
        Guarda los datos en formato CSV
        
        Args:
            data: Lista de diccionarios con datos
            filename: Nombre del archivo (opcional)
            
        Returns:
            Ruta del archivo guardado
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"worldbank_debarred_firms_{timestamp}.csv"
        
        os.makedirs('output', exist_ok=True)
        filepath = os.path.join('output', filename)
        
        df = pd.DataFrame(data)
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
        
        logger.info(f"Datos guardados en CSV: {filepath}")
        return filepath
    
    def save_to_json(self, data: List[Dict], filename: str = None) -> str:
        """
        Guarda los datos en formato JSON
        
        Args:
            data: Lista de diccionarios con datos
            filename: Nombre del archivo (opcional)
            
        Returns:
            Ruta del archivo guardado
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"worldbank_debarred_firms_{timestamp}.json"
        
        os.makedirs('output', exist_ok=True)
        filepath = os.path.join('output', filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'source': self.API_URL,
                'total_firms': len(data),
                'data': data
            }, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Datos guardados en JSON: {filepath}")
        return filepath


def main():
    """
    Función principal con ejemplos de uso
    """
    print("=" * 60)
    print("World Bank Debarred Firms - API Client")
    print("=" * 60)
    print()
    
    # Crear instancia del cliente
    client = WorldBankScraper()
    
    # Ejecutar consulta a la API (obtiene todas las empresas)
    all_firms = client.scrape()
    
    if not all_firms:
        print("\n❌ No se obtuvieron datos")
        return
    
    # Menú interactivo
    while True:
        print("\n" + "="*60)
        print("MENÚ DE OPCIONES")
        print("="*60)
        print("1. Ver todas las empresas")
        print("2. Buscar por nombre")
        print("3. Buscar con filtros múltiples")
        print("4. Ver detalles de una empresa")
        print("5. Exportar resultados (CSV y JSON)")
        print("6. Salir")
        print("="*60)
        
        opcion = input("\nSelecciona una opción: ").strip()
        
        if opcion == "1":
            # Ver todas
            df = client.get_as_dataframe(all_firms)
            print(f"\n✅ Total: {len(all_firms)} empresas")
            
        elif opcion == "2":
            # Buscar por nombre
            nombre = input("\nIngresa el nombre a buscar: ").strip()
            if nombre:
                resultados = client.filter_by_name(nombre)
                if resultados:
                    if len(resultados) > 2:
                        # Mostrar lista completa
                        client.display_firm_list(resultados)
                    else:
                        # Mostrar detalles completos de cada uno
                        for firm in resultados:
                            client.display_firm_details(firm)
                else:
                    print("\n❌ No se encontraron resultados")
            
        elif opcion == "3":
            # Filtros múltiples
            print("\n🔍 Ingresa los filtros (deja en blanco para omitir)")
            nombre = input("Nombre: ").strip() or None
            pais = input("País: ").strip() or None
            codigo_pais = input("Código país (ej: CN, US): ").strip() or None
            estado = input("Estado (ej: DEBARRED): ").strip() or None
            
            resultados = client.search_by_filters(
                name=nombre,
                country=pais,
                country_code=codigo_pais,
                status=estado
            )
            
            if resultados:
                if len(resultados) > 2:
                    # Mostrar lista completa
                    client.display_firm_list(resultados)
                else:
                    # Mostrar detalles completos de cada uno
                    for firm in resultados:
                        client.display_firm_details(firm)
            else:
                print("\n❌ No se encontraron resultados")
        
        elif opcion == "4":
            # Ver detalles
            nombre = input("\nIngresa el nombre de la empresa: ").strip()
            if nombre:
                resultados = client.filter_by_name(nombre)
                if resultados:
                    for firm in resultados:
                        client.display_firm_details(firm)
                else:
                    print("\n❌ No se encontró la empresa")
        
        elif opcion == "5":
            # Exportar
            datos_a_exportar = all_firms
            usar_filtro = input("\n¿Exportar solo resultados filtrados? (s/n): ").strip().lower()
            
            if usar_filtro == 's':
                nombre = input("Nombre a filtrar (opcional): ").strip() or None
                if nombre:
                    datos_a_exportar = client.filter_by_name(nombre)
            
            if datos_a_exportar:
                csv_file = client.save_to_csv(datos_a_exportar)
                json_file = client.save_to_json(datos_a_exportar)
                print(f"\n✅ Archivos generados:")
                print(f"   - CSV: {csv_file}")
                print(f"   - JSON: {json_file}")
            else:
                print("\n❌ No hay datos para exportar")
        
        elif opcion == "6":
            print("\n👋 ¡Hasta luego!")
            break
        
        else:
            print("\n❌ Opción inválida")


if __name__ == "__main__":
    main()