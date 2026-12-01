import duckdb
import pytest

from pic.crosswalk.candidates import build_candidates


@pytest.fixture
def con():
    connection = duckdb.connect(":memory:")
    connection.execute("CREATE SCHEMA bronze")
    connection.execute(
        """
        CREATE TABLE bronze.odepa_consumidor AS SELECT * FROM (VALUES
            ('Frutas', 'Limón|Sutil|Primera', '$/kilo', '2020-01-06'),
            ('Frutas', 'Sandia|Sin especificar|Primera', '$/kilo', '2020-01-06'),
            ('Hortalizas', 'Lechuga|Escarola|Primera', '$/unidad', '2020-01-06'),
            ('Hortalizas', 'Lechuga|Escarola|Primera', '$/unidad', '2010-01-04'),
            ('Frutas', 'Aceituna Negra (extra)', '$/kilo', '2020-01-06'),
            ('Carne bovina', 'Lomo Liso', '$/kilo', '2020-01-06')
        ) AS t("Grupo", "Producto", "Unidad", "Fecha inicio")
        """
    )
    connection.execute(
        """
        CREATE TABLE bronze.odepa_mayorista AS SELECT * FROM (VALUES
            ('Limon', 'Sutil', 'Primera', '$/saco 25 kilos', '2020-01-07'),
            ('Sandía', 'Sin especificar', 'Primera', '$/unidad', '2020-01-07'),
            ('Acelga', 'Sin especificar', 'Primera', '$/docena de atados', '2020-01-07')
        ) AS t("Producto", "Variedad / Tipo", "Calidad", "Unidad de comercializacion", "Fecha")
        """
    )
    yield connection
    connection.close()


def test_matches_ignore_accents_and_case_and_flag_one_sided_products(con):
    result = build_candidates(con).set_index("key")

    assert result.loc["limon", "match"] == "both"
    assert result.loc["sandia", "match"] == "both"
    assert result.loc["lechuga", "match"] == "consumer_only"
    assert result.loc["acelga", "match"] == "wholesale_only"
    assert result.loc["aceituna negra (extra)", "match"] == "consumer_only"


def test_non_fruit_and_pre_window_rows_are_excluded(con):
    result = build_candidates(con).set_index("key")

    assert "lomo liso" not in result.index
    assert result.loc["lechuga", "consumer_rows"] == 1


def test_units_are_listed_for_each_side(con):
    row = build_candidates(con).set_index("key").loc["limon"]

    assert row["consumer_units"] == "$/kilo"
    assert row["wholesale_units"] == "$/saco 25 kilos"
