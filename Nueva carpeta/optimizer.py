"""
optimizer.py
============
Módulo de generación de propuestas de optimización del transporte público.
Basado en los patrones identificados por analyzer.py, genera recomendaciones
operativas clasificadas por tipo de problema y nivel de prioridad.
Proyecto: Optimización del Transporte Público en Bogotá con IA
"""

import json
import os
from datetime import datetime

# Umbral mínimo de menciones para considerar un problema significativo
DEFAULT_THRESHOLD = 5

# Plantillas de recomendaciones por categoría de problema
RECOMMENDATION_TEMPLATES = {
    "hacinamiento": (
        "ALTA",
        "Aumentar la frecuencia de buses en {location} durante horas pico "
        "(06:00-08:00 y 17:00-19:00). Considerar activación de flota auxiliar."
    ),
    "espera": (
        "ALTA",
        "Reducir el intervalo de despacho en {location}. "
        "Meta: máximo 5 minutos en hora pico, 10 minutos en valle."
    ),
    "falla_mecanica": (
        "MEDIA",
        "Priorizar mantenimiento preventivo de la flota asignada a {location}. "
        "Revisar vehículos con más de 500.000 km de recorrido."
    ),
    "inseguridad": (
        "ALTA",
        "Coordinar con la Policía Nacional el aumento de presencia en el entorno de {location}. "
        "Activar cámaras de seguridad y mejorar iluminación perimetral."
    ),
    "informacion": (
        "MEDIA",
        "Actualizar en tiempo real los paneles informativos y la app oficial en {location}. "
        "Implementar alertas push de desvíos y cancelaciones."
    ),
    "general": (
        "BAJA",
        "Aumentar la frecuencia de buses en {location} y revisar el estado general del servicio."
    ),
}


def propose_optimizations(
    issues: dict,
    problem_categories: dict = None,
    threshold: int = DEFAULT_THRESHOLD,
) -> list[dict]:
    """
    Genera propuestas de optimización para ubicaciones con menciones significativas.

    Args:
        issues: Diccionario {ubicación: conteo} generado por analyzer.analyze_data().
        problem_categories: Diccionario {categoría: conteo} generado por analyzer.analyze_problems().
        threshold: Número mínimo de menciones para generar una propuesta.

    Returns:
        Lista de diccionarios con propuestas de optimización estructuradas.
    """
    optimizations = []

    # Determinar la categoría de problema dominante (si está disponible)
    dominant_category = "general"
    if problem_categories:
        dominant_category = max(problem_categories, key=problem_categories.get, default="general")

    for location, count in sorted(issues.items(), key=lambda x: x[1], reverse=True):
        if count > threshold:
            priority, template = RECOMMENDATION_TEMPLATES.get(
                dominant_category, RECOMMENDATION_TEMPLATES["general"]
            )
            recommendation = template.format(location=location)
            optimizations.append({
                "location": location,
                "mention_count": count,
                "priority": priority,
                "problem_category": dominant_category,
                "recommendation": recommendation,
            })

    return optimizations


def format_report(optimizations: list[dict]) -> str:
    """
    Formatea las propuestas de optimización como un reporte de texto legible.

    Args:
        optimizations: Lista de propuestas generadas por propose_optimizations().

    Returns:
        String con el reporte formateado.
    """
    if not optimizations:
        return "No se identificaron problemas significativos que requieran optimización."

    lines = [
        "=" * 60,
        "  REPORTE DE PROPUESTAS DE OPTIMIZACIÓN — SITP / TRANSMILENIO",
        f"  Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 60,
        "",
    ]

    for i, opt in enumerate(optimizations, 1):
        lines += [
            f"[{i}] {opt['location']}",
            f"    Menciones:  {opt['mention_count']}",
            f"    Prioridad:  {opt['priority']}",
            f"    Problema:   {opt['problem_category']}",
            f"    Propuesta:  {opt['recommendation']}",
            "",
        ]

    lines.append("=" * 60)
    return "\n".join(lines)


def save_optimizations(optimizations: list[dict], output_path: str = "data/optimizations.json"):
    """
    Guarda las propuestas de optimización en un archivo JSON.

    Args:
        optimizations: Lista de propuestas.
        output_path: Ruta del archivo de salida.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(
            {"generated_at": datetime.now().isoformat(), "optimizations": optimizations},
            f,
            ensure_ascii=False,
            indent=2,
        )
    print(f"[INFO] Propuestas guardadas en: {output_path}")


if __name__ == "__main__":
    analysis_path = "data/analysis_results.json"

    if not os.path.exists(analysis_path):
        print("[ERROR] No se encontró el archivo de análisis. Ejecute analyzer.py primero.")
    else:
        with open(analysis_path, "r", encoding="utf-8") as f:
            results = json.load(f)

        issues = results.get("locations", {})
        problems = results.get("problem_categories", {})

        optimizations = propose_optimizations(issues, problems)
        report = format_report(optimizations)

        print(report)
        save_optimizations(optimizations)
