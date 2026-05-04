"""
analyzer.py
===========
Módulo de análisis de texto con NLP usando spaCy.
Identifica entidades, problemas recurrentes y patrones de queja en tweets
sobre el transporte público de Bogotá.
Proyecto: Optimización del Transporte Público en Bogotá con IA
"""

import spacy
import json
import os
from collections import defaultdict
from typing import Optional

# Mapa de normalización: variantes → entidad canónica
LOCATION_ALIASES = {
    "transmi": "TransMilenio",
    "tm": "TransMilenio",
    "transmilenio": "TransMilenio",
    "sitp": "SITP",
    "portal norte": "Portal Norte",
    "portal 80": "Portal 80",
    "portal usme": "Portal Usme",
    "portal sur": "Portal Sur",
    "calle 100": "Calle 100",
    "chapinero": "Chapinero",
    "kennedy": "Kennedy",
    "suba": "Suba",
    "bosa": "Bosa",
    "engativá": "Engativá",
    "engativa": "Engativá",
    "candelaria": "La Candelaria",
    "jiménez": "Av. Jiménez",
    "jimenez": "Av. Jiménez",
}

# Palabras clave por categoría de problema
PROBLEM_KEYWORDS = {
    "hacinamiento": ["hacinamiento", "lleno", "llena", "apiñado", "aglomeración", "no cabe", "imposible subir", "sardinas"],
    "espera": ["espera", "esperando", "tardó", "tarde", "retraso", "demorado", "nunca llega", "hora", "minutos"],
    "falla_mecanica": ["dañado", "varado", "falla", "avería", "no arranca", "humo", "incendio", "roto"],
    "inseguridad": ["robo", "atraco", "inseguro", "peligro", "ladrón", "hurto", "violencia"],
    "informacion": ["sin información", "app caída", "pantalla apagada", "no saben", "desvío", "cambio de ruta"],
}


def load_nlp_model(model_name: str = "es_core_news_sm"):
    """
    Carga el modelo de spaCy especificado.

    Args:
        model_name: Nombre del modelo spaCy a cargar.

    Returns:
        Objeto nlp de spaCy.
    """
    try:
        nlp = spacy.load(model_name)
        print(f"[INFO] Modelo NLP cargado: {model_name}")
        return nlp
    except OSError:
        print(f"[ERROR] Modelo '{model_name}' no encontrado.")
        print(f"[INFO] Ejecute: python -m spacy download {model_name}")
        raise


def normalize_location(text: str) -> Optional[str]:
    """
    Normaliza una cadena de texto a su entidad canónica de ubicación.

    Args:
        text: Texto a normalizar.

    Returns:
        Nombre canónico si existe en el mapa, None en caso contrario.
    """
    return LOCATION_ALIASES.get(text.lower().strip())


def detect_problem_category(text: str) -> list[str]:
    """
    Detecta las categorías de problema presentes en un texto.

    Args:
        text: Texto del tweet a analizar.

    Returns:
        Lista de categorías de problema detectadas.
    """
    text_lower = text.lower()
    detected = []
    for category, keywords in PROBLEM_KEYWORDS.items():
        if any(kw in text_lower for kw in keywords):
            detected.append(category)
    return detected


def analyze_data(data: list[str], nlp=None) -> dict:
    """
    Analiza una lista de textos y extrae conteo de ubicaciones mencionadas.

    Args:
        data: Lista de strings (tweets) a analizar.
        nlp: Objeto nlp de spaCy (se carga automáticamente si no se provee).

    Returns:
        Diccionario {ubicación: conteo_de_menciones}.
    """
    if nlp is None:
        nlp = load_nlp_model()

    issues = defaultdict(int)

    for text in data:
        if not isinstance(text, str) or not text.strip():
            continue

        doc = nlp(text)

        # Reconocimiento de entidades nombradas (NER)
        for ent in doc.ents:
            if ent.label_ in ("LOC", "GPE", "ORG"):
                canonical = normalize_location(ent.text)
                location = canonical if canonical else ent.text
                issues[location] += 1

        # Búsqueda directa de aliases en el texto completo
        for alias, canonical in LOCATION_ALIASES.items():
            if alias in text.lower():
                issues[canonical] += 1

    return dict(issues)


def analyze_problems(data: list[str]) -> dict:
    """
    Analiza la distribución de categorías de problema en el corpus.

    Args:
        data: Lista de tweets a analizar.

    Returns:
        Diccionario {categoria_problema: conteo}.
    """
    problem_counts = defaultdict(int)
    for text in data:
        if not isinstance(text, str):
            continue
        categories = detect_problem_category(text)
        for cat in categories:
            problem_counts[cat] += 1
    return dict(problem_counts)


def load_data_from_file(filepath: str) -> list[str]:
    """
    Carga datos desde un archivo JSON generado por collector.py.

    Args:
        filepath: Ruta al archivo JSON.

    Returns:
        Lista de tweets.
    """
    with open(filepath, "r", encoding="utf-8") as f:
        payload = json.load(f)
    return payload.get("tweets", [])


def save_analysis(issues: dict, problems: dict, output_path: str = "data/analysis_results.json"):
    """
    Guarda los resultados del análisis en un archivo JSON.

    Args:
        issues: Diccionario de ubicaciones y conteos.
        problems: Diccionario de categorías de problema y conteos.
        output_path: Ruta del archivo de salida.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    results = {
        "locations": dict(sorted(issues.items(), key=lambda x: x[1], reverse=True)),
        "problem_categories": dict(sorted(problems.items(), key=lambda x: x[1], reverse=True)),
    }
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"[INFO] Resultados guardados en: {output_path}")


if __name__ == "__main__":
    # Buscar el archivo de datos más reciente
    data_dir = "data"
    json_files = sorted(
        [f for f in os.listdir(data_dir) if f.startswith("tweets_") and f.endswith(".json")],
        reverse=True,
    )

    if not json_files:
        print("[ERROR] No se encontraron archivos de datos. Ejecute collector.py primero.")
    else:
        latest_file = os.path.join(data_dir, json_files[0])
        print(f"[INFO] Cargando datos desde: {latest_file}")
        data = load_data_from_file(latest_file)

        nlp = load_nlp_model()
        issues = analyze_data(data, nlp)
        problems = analyze_problems(data)

        print("\n=== UBICACIONES MÁS MENCIONADAS ===")
        for loc, count in sorted(issues.items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {loc}: {count} menciones")

        print("\n=== CATEGORÍAS DE PROBLEMA ===")
        for cat, count in sorted(problems.items(), key=lambda x: x[1], reverse=True):
            print(f"  {cat}: {count} menciones")

        save_analysis(issues, problems)
