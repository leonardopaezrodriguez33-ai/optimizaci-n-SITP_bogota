"""
collector.py
============
Módulo de recolección de datos de Twitter/X mediante Selenium WebDriver.
Proyecto: Optimización del Transporte Público en Bogotá con IA
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import json
import os
from datetime import datetime


SEARCH_QUERIES = [
    "transporte público Bogotá",
    "TransMilenio",
    "SITP Bogotá",
    "TransMilenio retraso",
    "SITP hacinamiento",
    "TransMilenio falla",
]

OUTPUT_DIR = "data"


def setup_selenium(chromedriver_path: str = "/usr/local/bin/chromedriver") -> webdriver.Chrome:
    """
    Configura e inicializa el WebDriver de Chrome en modo headless.

    Args:
        chromedriver_path: Ruta al ejecutable de ChromeDriver.

    Returns:
        Instancia configurada de Chrome WebDriver.
    """
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )

    service = Service(chromedriver_path)
    driver = webdriver.Chrome(service=service, options=options)
    return driver


def collect_data(driver: webdriver.Chrome, url: str, wait_seconds: int = 5) -> list[str]:
    """
    Navega a la URL dada y extrae el texto de los tweets encontrados.

    Args:
        driver: Instancia activa de WebDriver.
        url: URL de búsqueda de Twitter/X.
        wait_seconds: Segundos de espera para carga de página.

    Returns:
        Lista de strings con el texto de cada tweet encontrado.
    """
    driver.get(url)
    time.sleep(wait_seconds)

    # Scroll para cargar más tweets
    for _ in range(3):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)

    tweets = driver.find_elements(By.CSS_SELECTOR, "article")
    data = [tweet.text for tweet in tweets if tweet.text.strip()]
    return data


def collect_all_queries(chromedriver_path: str = "/usr/local/bin/chromedriver") -> list[str]:
    """
    Ejecuta todas las consultas definidas en SEARCH_QUERIES y consolida los resultados.

    Args:
        chromedriver_path: Ruta al ejecutable de ChromeDriver.

    Returns:
        Lista consolidada y deduplicada de tweets recolectados.
    """
    driver = setup_selenium(chromedriver_path)
    all_data = []

    try:
        for query in SEARCH_QUERIES:
            encoded_query = query.replace(" ", "%20")
            url = f"https://twitter.com/search?q={encoded_query}&src=typed_query&f=live"
            print(f"[INFO] Recolectando: '{query}'")
            tweets = collect_data(driver, url)
            all_data.extend(tweets)
            print(f"[INFO] Tweets obtenidos: {len(tweets)}")
            time.sleep(3)  # Pausa entre consultas
    finally:
        driver.quit()

    # Deduplicar
    unique_data = list(dict.fromkeys(all_data))
    print(f"[INFO] Total tweets únicos recolectados: {len(unique_data)}")
    return unique_data


def save_data(data: list[str], filename: str = None) -> str:
    """
    Guarda los datos recolectados en un archivo JSON con timestamp.

    Args:
        data: Lista de tweets a guardar.
        filename: Nombre del archivo (opcional; si no se indica, se genera automáticamente).

    Returns:
        Ruta del archivo guardado.
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"tweets_{timestamp}.json"

    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump({"collected_at": datetime.now().isoformat(), "tweets": data}, f, ensure_ascii=False, indent=2)

    print(f"[INFO] Datos guardados en: {filepath}")
    return filepath


if __name__ == "__main__":
    data = collect_all_queries()
    save_data(data)
