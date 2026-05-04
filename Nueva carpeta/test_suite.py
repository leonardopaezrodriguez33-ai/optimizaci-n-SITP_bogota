"""
tests/test_suite.py
===================
Suite completa de pruebas automatizadas con PyTest e Hypothesis.
Cubre pruebas unitarias, de integración y basadas en propiedades.
Proyecto: Optimización del Transporte Público en Bogotá con IA
"""

import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from unittest.mock import MagicMock, patch

# Importar módulos del proyecto
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analyzer import analyze_data, analyze_problems, normalize_location, detect_problem_category
from optimizer import propose_optimizations, format_report, DEFAULT_THRESHOLD


# ─── FIXTURES ────────────────────────────────────────────────────────────────

@pytest.fixture
def sample_tweets():
    """Corpus de tweets de muestra para pruebas."""
    return [
        "El TransMilenio en Portal Norte está completamente lleno, imposible subir #Bogota",
        "Llevo 25 minutos esperando el SITP en Suba, esto es un desastre",
        "Bus varado en Calle 100, falla mecánica otra vez. TransMilenio no funciona",
        "Atraco en Portal Usme, muy inseguro ese lugar por las noches",
        "La app del SITP caída, sin información de rutas en Chapinero",
        "Portal 80 colapsado a las 7am, hacinamiento total",
        "TransMilenio retrasado 30 minutos en Jiménez, nadie da información",
        "Kennedy sin buses desde hace una hora, el SITP es un caos",
        "Bosa Portal Sur: pantallas apagadas, nadie sabe nada",
        "Otro día de retraso en TransMilenio, esto no mejora nunca",
    ]


@pytest.fixture
def sample_issues():
    """Diccionario de ubicaciones con conteos de muestra."""
    return {
        "Portal Norte": 15,
        "Portal 80": 12,
        "TransMilenio": 10,
        "Calle 100": 8,
        "Portal Usme": 7,
        "Suba": 4,
        "Chapinero": 3,
        "Kennedy": 2,
    }


@pytest.fixture
def sample_problems():
    """Diccionario de categorías de problema de muestra."""
    return {
        "hacinamiento": 42,
        "espera": 31,
        "falla_mecanica": 12,
        "inseguridad": 9,
        "informacion": 6,
    }


# ─── PRUEBAS UNITARIAS: analyzer.py ──────────────────────────────────────────

class TestNormalizeLocation:
    """Pruebas unitarias para la función normalize_location."""

    def test_normaliza_alias_transmi(self):
        assert normalize_location("transmi") == "TransMilenio"

    def test_normaliza_alias_tm(self):
        assert normalize_location("tm") == "TransMilenio"

    def test_normaliza_mayusculas(self):
        assert normalize_location("SITP") == "SITP"

    def test_retorna_none_si_no_existe(self):
        assert normalize_location("lugar_inexistente_xyz") is None

    def test_normaliza_con_espacios(self):
        assert normalize_location("  portal norte  ") == "Portal Norte"

    def test_normaliza_engativa_sin_tilde(self):
        assert normalize_location("engativa") == "Engativá"


class TestDetectProblemCategory:
    """Pruebas unitarias para la función detect_problem_category."""

    def test_detecta_hacinamiento(self):
        text = "El bus está completamente lleno, imposible subir"
        categories = detect_problem_category(text)
        assert "hacinamiento" in categories

    def test_detecta_espera(self):
        text = "Llevo 30 minutos esperando, el bus no llega"
        categories = detect_problem_category(text)
        assert "espera" in categories

    def test_detecta_falla_mecanica(self):
        text = "Bus varado por falla mecánica en la troncal"
        categories = detect_problem_category(text)
        assert "falla_mecanica" in categories

    def test_detecta_inseguridad(self):
        text = "Hubo un atraco en la estación, muy inseguro"
        categories = detect_problem_category(text)
        assert "inseguridad" in categories

    def test_detecta_informacion(self):
        text = "La app caída, sin información sobre desvíos"
        categories = detect_problem_category(text)
        assert "informacion" in categories

    def test_detecta_multiples_categorias(self):
        text = "Bus lleno y además varado, imposible llegar"
        categories = detect_problem_category(text)
        assert "hacinamiento" in categories
        assert "falla_mecanica" in categories

    def test_retorna_lista_vacia_sin_keywords(self):
        text = "Hoy el clima en Bogotá está muy agradable"
        categories = detect_problem_category(text)
        assert categories == []

    def test_retorna_lista_para_texto_vacio(self):
        assert detect_problem_category("") == []


class TestAnalyzeData:
    """Pruebas unitarias para la función analyze_data."""

    def test_retorna_diccionario(self, sample_tweets):
        result = analyze_data(sample_tweets)
        assert isinstance(result, dict)

    def test_claves_son_strings(self, sample_tweets):
        result = analyze_data(sample_tweets)
        for key in result.keys():
            assert isinstance(key, str)

    def test_valores_son_enteros(self, sample_tweets):
        result = analyze_data(sample_tweets)
        for value in result.values():
            assert isinstance(value, int)

    def test_valores_son_positivos(self, sample_tweets):
        result = analyze_data(sample_tweets)
        for value in result.values():
            assert value > 0

    def test_lista_vacia_retorna_diccionario_vacio(self):
        result = analyze_data([])
        assert result == {}

    def test_ignora_strings_vacios(self):
        result = analyze_data(["", "   ", "\n"])
        assert isinstance(result, dict)

    def test_detecta_transmilenio(self, sample_tweets):
        result = analyze_data(sample_tweets)
        assert "TransMilenio" in result

    def test_detecta_portal_norte(self, sample_tweets):
        result = analyze_data(sample_tweets)
        assert "Portal Norte" in result


class TestAnalyzeProblems:
    """Pruebas unitarias para la función analyze_problems."""

    def test_retorna_diccionario(self, sample_tweets):
        result = analyze_problems(sample_tweets)
        assert isinstance(result, dict)

    def test_claves_son_categorias_validas(self, sample_tweets):
        valid_categories = {"hacinamiento", "espera", "falla_mecanica", "inseguridad", "informacion"}
        result = analyze_problems(sample_tweets)
        for key in result.keys():
            assert key in valid_categories

    def test_valores_son_enteros_positivos(self, sample_tweets):
        result = analyze_problems(sample_tweets)
        for value in result.values():
            assert isinstance(value, int) and value > 0

    def test_lista_vacia_retorna_diccionario_vacio(self):
        result = analyze_problems([])
        assert result == {}

    def test_ignora_elementos_no_string(self):
        data = [None, 123, ["lista"], "Bus lleno en Portal Norte"]
        result = analyze_problems(data)
        assert isinstance(result, dict)


# ─── PRUEBAS UNITARIAS: optimizer.py ─────────────────────────────────────────

class TestProposeOptimizations:
    """Pruebas unitarias para la función propose_optimizations."""

    def test_retorna_lista(self, sample_issues):
        result = propose_optimizations(sample_issues)
        assert isinstance(result, list)

    def test_solo_incluye_ubicaciones_sobre_umbral(self, sample_issues):
        result = propose_optimizations(sample_issues, threshold=5)
        for opt in result:
            assert opt["mention_count"] > 5

    def test_excluye_ubicaciones_bajo_umbral(self, sample_issues):
        result = propose_optimizations(sample_issues, threshold=10)
        locations = [opt["location"] for opt in result]
        assert "Chapinero" not in locations
        assert "Kennedy" not in locations

    def test_cada_propuesta_tiene_campos_requeridos(self, sample_issues):
        required_fields = {"location", "mention_count", "priority", "problem_category", "recommendation"}
        result = propose_optimizations(sample_issues)
        for opt in result:
            assert required_fields.issubset(opt.keys())

    def test_prioridad_es_valor_valido(self, sample_issues, sample_problems):
        valid_priorities = {"ALTA", "MEDIA", "BAJA"}
        result = propose_optimizations(sample_issues, sample_problems)
        for opt in result:
            assert opt["priority"] in valid_priorities

    def test_diccionario_vacio_retorna_lista_vacia(self):
        result = propose_optimizations({})
        assert result == []

    def test_umbral_cero_incluye_todo(self, sample_issues):
        result = propose_optimizations(sample_issues, threshold=0)
        assert len(result) == len(sample_issues)

    def test_ordena_por_menciones_descendente(self, sample_issues):
        result = propose_optimizations(sample_issues, threshold=0)
        counts = [opt["mention_count"] for opt in result]
        assert counts == sorted(counts, reverse=True)

    def test_recommendation_contiene_location(self, sample_issues):
        result = propose_optimizations(sample_issues, threshold=5)
        for opt in result:
            assert opt["location"] in opt["recommendation"]


class TestFormatReport:
    """Pruebas unitarias para la función format_report."""

    def test_retorna_string(self, sample_issues):
        opts = propose_optimizations(sample_issues)
        result = format_report(opts)
        assert isinstance(result, str)

    def test_lista_vacia_retorna_mensaje_sin_problemas(self):
        result = format_report([])
        assert "No se identificaron" in result

    def test_reporte_contiene_ubicaciones(self, sample_issues):
        opts = propose_optimizations(sample_issues, threshold=5)
        result = format_report(opts)
        assert "Portal Norte" in result
        assert "Portal 80" in result

    def test_reporte_contiene_prioridad(self, sample_issues, sample_problems):
        opts = propose_optimizations(sample_issues, sample_problems)
        result = format_report(opts)
        assert "ALTA" in result or "MEDIA" in result or "BAJA" in result


# ─── PRUEBAS BASADAS EN PROPIEDADES (HYPOTHESIS) ─────────────────────────────

class TestHypothesisAnalyzeData:
    """Pruebas de propiedades para analyze_data con entradas generadas por Hypothesis."""

    @given(st.lists(st.text()))
    @settings(max_examples=200, suppress_health_check=[HealthCheck.too_slow])
    def test_siempre_retorna_diccionario(self, data):
        result = analyze_data(data)
        assert isinstance(result, dict)

    @given(st.lists(st.text()))
    @settings(max_examples=200, suppress_health_check=[HealthCheck.too_slow])
    def test_valores_siempre_son_enteros(self, data):
        result = analyze_data(data)
        for v in result.values():
            assert isinstance(v, int)

    @given(st.lists(st.text()))
    @settings(max_examples=200, suppress_health_check=[HealthCheck.too_slow])
    def test_nunca_lanza_excepcion(self, data):
        try:
            analyze_data(data)
        except Exception as e:
            pytest.fail(f"analyze_data lanzó excepción inesperada: {e}")

    @given(st.lists(st.text(min_size=1)))
    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    def test_valores_son_positivos(self, data):
        result = analyze_data(data)
        for v in result.values():
            assert v > 0


class TestHypothesisAnalyzeProblems:
    """Pruebas de propiedades para analyze_problems."""

    @given(st.lists(st.text()))
    @settings(max_examples=200, suppress_health_check=[HealthCheck.too_slow])
    def test_siempre_retorna_diccionario(self, data):
        result = analyze_problems(data)
        assert isinstance(result, dict)

    @given(st.lists(st.text()))
    @settings(max_examples=200, suppress_health_check=[HealthCheck.too_slow])
    def test_nunca_lanza_excepcion(self, data):
        try:
            analyze_problems(data)
        except Exception as e:
            pytest.fail(f"analyze_problems lanzó excepción inesperada: {e}")


class TestHypothesisProposeOptimizations:
    """Pruebas de propiedades para propose_optimizations."""

    @given(st.dictionaries(st.text(min_size=1), st.integers(min_value=0, max_value=1000)))
    @settings(max_examples=300, suppress_health_check=[HealthCheck.too_slow])
    def test_siempre_retorna_lista(self, issues):
        result = propose_optimizations(issues)
        assert isinstance(result, list)

    @given(st.dictionaries(st.text(min_size=1), st.integers(min_value=0, max_value=1000)))
    @settings(max_examples=300, suppress_health_check=[HealthCheck.too_slow])
    def test_nunca_lanza_excepcion(self, issues):
        try:
            propose_optimizations(issues)
        except Exception as e:
            pytest.fail(f"propose_optimizations lanzó excepción inesperada: {e}")

    @given(
        st.dictionaries(st.text(min_size=1), st.integers(min_value=0, max_value=1000)),
        st.integers(min_value=0, max_value=50),
    )
    @settings(max_examples=200, suppress_health_check=[HealthCheck.too_slow])
    def test_umbral_se_aplica_consistentemente(self, issues, threshold):
        result = propose_optimizations(issues, threshold=threshold)
        for opt in result:
            assert opt["mention_count"] > threshold

    @given(st.dictionaries(st.text(min_size=1), st.integers(min_value=0, max_value=1000)))
    @settings(max_examples=200, suppress_health_check=[HealthCheck.too_slow])
    def test_resultado_no_supera_input(self, issues):
        result = propose_optimizations(issues, threshold=0)
        assert len(result) <= len(issues)

    @given(st.dictionaries(st.text(min_size=1), st.integers(min_value=DEFAULT_THRESHOLD + 1, max_value=1000)))
    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    def test_todos_sobre_umbral_generan_propuesta(self, issues):
        """Cuando todos los valores superan el umbral, todos deben generar propuesta."""
        result = propose_optimizations(issues, threshold=DEFAULT_THRESHOLD)
        assert len(result) == len(issues)


# ─── PRUEBAS DE INTEGRACIÓN ───────────────────────────────────────────────────

class TestIntegration:
    """Pruebas de integración entre módulos analyzer y optimizer."""

    def test_pipeline_completo(self, sample_tweets):
        """Verifica que el pipeline analyzer → optimizer funciona end-to-end."""
        issues = analyze_data(sample_tweets)
        problems = analyze_problems(sample_tweets)
        optimizations = propose_optimizations(issues, problems)
        report = format_report(optimizations)

        assert isinstance(issues, dict)
        assert isinstance(problems, dict)
        assert isinstance(optimizations, list)
        assert isinstance(report, str)
        assert len(report) > 0

    def test_pipeline_con_lista_vacia(self):
        """Verifica que el pipeline maneja correctamente un corpus vacío."""
        issues = analyze_data([])
        problems = analyze_problems([])
        optimizations = propose_optimizations(issues, problems)
        report = format_report(optimizations)

        assert issues == {}
        assert problems == {}
        assert optimizations == []
        assert "No se identificaron" in report

    def test_ubicaciones_criticas_generan_propuestas(self, sample_tweets):
        """Verifica que ubicaciones con muchas menciones generan propuestas."""
        # Amplificar menciones de Portal Norte para superar umbral con seguridad
        amplified = sample_tweets * 10
        issues = analyze_data(amplified)
        optimizations = propose_optimizations(issues, threshold=DEFAULT_THRESHOLD)

        locations = [opt["location"] for opt in optimizations]
        assert "Portal Norte" in locations or "TransMilenio" in locations


# ─── PRUEBAS DE COLECCIÓN (mock Selenium) ────────────────────────────────────

class TestCollectorMocked:
    """Pruebas del módulo collector usando mocks de Selenium."""

    @patch("collector.webdriver.Chrome")
    def test_collect_data_retorna_lista(self, mock_chrome):
        from collector import collect_data

        mock_driver = MagicMock()
        mock_element = MagicMock()
        mock_element.text = "Tweet de prueba sobre TransMilenio"
        mock_driver.find_elements.return_value = [mock_element]
        mock_chrome.return_value = mock_driver

        result = collect_data(mock_driver, "https://twitter.com/search?q=test", wait_seconds=0)
        assert isinstance(result, list)
        assert len(result) > 0

    @patch("collector.webdriver.Chrome")
    def test_collect_data_filtra_vacios(self, mock_chrome):
        from collector import collect_data

        mock_driver = MagicMock()
        mock_empty = MagicMock()
        mock_empty.text = "   "
        mock_valid = MagicMock()
        mock_valid.text = "TransMilenio lleno en Portal Norte"
        mock_driver.find_elements.return_value = [mock_empty, mock_valid]

        result = collect_data(mock_driver, "https://twitter.com/search?q=test", wait_seconds=0)
        assert "" not in result
        assert "   " not in result


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
