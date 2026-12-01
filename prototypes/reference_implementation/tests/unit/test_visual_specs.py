"""
Visualizaciones declarativas de ADR-014 §6 (`NUMBER_LINE`, `SIMULATION`, `BLOCK_DIAGRAM`): modelos
Pydantic, acuerdo con JSON Schema y comprobaciones numéricas del servidor. La unión conserva la gráfica
cartesiana, incluida la especificación sin `kind` que usa `rich_content` (ADR-011).
"""

import copy
import json

import jsonschema
import pytest
from pydantic import TypeAdapter, ValidationError

from src.cloud_generation_service.validation.schema_validator import SCHEMA_PATH
from src.shared.models import (
    SIMULATION_PARAMETER_RANGES,
    ArtifactBlock,
    BlockDiagramSpec,
    CartesianPlotSpec,
    DiagramLayout,
    DiagramShape,
    NumberLineSpec,
    SimulationParameterName,
    SimulationSpec,
    SimulationTemplate,
    VisualBlock,
)

SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
DEFS = SCHEMA["$defs"]
BLOCK_ADAPTER = TypeAdapter(ArtifactBlock)

ACCESSIBILITY = {
    "alt_text": "Recta numérica con los valores marcados.",
    "long_description": "Se muestra una recta numérica con sus marcas y los valores que el ejercicio pide ubicar.",
}


def number_line(**overrides):
    spec = {
        "kind": "NUMBER_LINE",
        "x_min": -5,
        "x_max": 5,
        "tick_step": 1,
        "points": [{"value": -2, "label": "-2"}, {"value": 3, "label": "3", "filled": False}],
        "intervals": [{"start": 0, "end": 4, "start_open": True, "label": "0 < x ≤ 4"}],
        "jumps": [{"start": -2, "end": 1, "label": "+3"}],
        "accessibility": ACCESSIBILITY,
    }
    spec.update(overrides)
    return spec


def simulation(template="NEWTON_SECOND_LAW", **overrides):
    parameters = {
        "NEWTON_SECOND_LAW": [
            {"name": "mass_kg", "value": 2.0},
            {"name": "force_n", "value": 10.0, "adjustable": False},
        ],
        "DENSITY_FLOAT_SINK": [
            {"name": "object_density_g_cm3", "value": 0.8},
            {"name": "fluid_density_g_cm3", "value": 1.0, "adjustable": False},
        ],
    }[template]
    spec = {"kind": "SIMULATION", "template": template, "parameters": parameters, "accessibility": ACCESSIBILITY}
    spec.update(overrides)
    return spec


def diagram(layout="CHAIN", **overrides):
    nodes = [
        {"key": "a", "label": "Leer el problema", "shape": "START"},
        {"key": "b", "label": "Plantear la ecuación", "shape": "STEP"},
        {"key": "c", "label": "Resolver", "shape": "END"},
    ]
    edges = [{"source": "a", "target": "b"}, {"source": "b", "target": "c"}]
    if layout == "CYCLE":
        edges.append({"source": "c", "target": "a", "label": "Repetir"})
    spec = {"kind": "BLOCK_DIAGRAM", "layout": layout, "nodes": nodes, "edges": edges, "accessibility": ACCESSIBILITY}
    spec.update(overrides)
    return spec


def visual(spec):
    return {"kind": "VISUAL", "spec": spec}


# ---------------------------------------------------------------------------
# Unión y acuerdo con JSON Schema
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "spec, model",
    [
        (number_line(), NumberLineSpec),
        (simulation(), SimulationSpec),
        (simulation("DENSITY_FLOAT_SINK"), SimulationSpec),
        (diagram(), BlockDiagramSpec),
        (diagram("CYCLE"), BlockDiagramSpec),
    ],
)
def test_union_selects_the_spec_class_and_schema_agrees(spec, model):
    block = BLOCK_ADAPTER.validate_python(visual(spec))

    assert isinstance(block, VisualBlock)
    assert isinstance(block.spec, model)
    jsonschema.validate(instance={**visual(spec), "block_id": "art_b01"}, schema=DEFS["VisualBlock"] | {"$defs": DEFS})


def test_spec_without_kind_is_still_the_cartesian_plot():
    legacy = {
        "x_min": -5, "x_max": 5, "y_min": -5, "y_max": 5, "x_label": "x", "y_label": "y",
        "series": [{"label": "recta", "slope": 1, "intercept": 0}], "accessibility": ACCESSIBILITY,
    }

    block = BLOCK_ADAPTER.validate_python(visual(legacy))

    assert isinstance(block.spec, CartesianPlotSpec)
    jsonschema.validate(instance={**visual(legacy), "block_id": "art_b01"}, schema=DEFS["VisualBlock"] | {"$defs": DEFS})


def test_unknown_spec_kind_is_rejected():
    with pytest.raises(ValidationError):
        BLOCK_ADAPTER.validate_python(visual({**number_line(), "kind": "GEOMETRY"}))


@pytest.mark.parametrize(
    "name, model",
    [
        ("NumberLineSpec", NumberLineSpec),
        ("SimulationSpec", SimulationSpec),
        ("BlockDiagramSpec", BlockDiagramSpec),
    ],
)
def test_schema_properties_and_required_fields_match_pydantic(name, model):
    schema_def = DEFS[name]
    required = {field for field, info in model.model_fields.items() if info.is_required()}

    assert set(schema_def["properties"]) == set(model.model_fields)
    assert set(schema_def["required"]) == required
    assert schema_def["additionalProperties"] is False


def test_schema_visual_union_lists_every_spec():
    refs = {entry["$ref"].rsplit("/", 1)[-1] for entry in DEFS["VisualBlock"]["properties"]["spec"]["oneOf"]}

    assert refs == {"CartesianPlotSpec", "NumberLineSpec", "SimulationSpec", "BlockDiagramSpec"}


def test_schema_enums_and_bounds_match_pydantic():
    assert DEFS["SimulationSpec"]["properties"]["template"]["enum"] == [t.value for t in SimulationTemplate]
    assert DEFS["SimulationParameter"]["properties"]["name"]["enum"] == [n.value for n in SimulationParameterName]
    assert DEFS["DiagramNode"]["properties"]["shape"]["enum"] == [s.value for s in DiagramShape]
    assert DEFS["BlockDiagramSpec"]["properties"]["layout"]["enum"] == [l.value for l in DiagramLayout]
    assert DEFS["BlockDiagramSpec"]["properties"]["nodes"]["maxItems"] == 10
    assert DEFS["BlockDiagramSpec"]["properties"]["edges"]["maxItems"] == 14
    assert DEFS["NumberLineSpec"]["properties"]["points"]["maxItems"] == 8
    assert DEFS["NumberLineSpec"]["properties"]["intervals"]["maxItems"] == 4
    assert DEFS["NumberLineSpec"]["properties"]["jumps"]["maxItems"] == 4


def test_extra_properties_are_rejected():
    for spec in (number_line(color="red"), simulation(code="x = 1"), diagram(script="alert(1)")):
        with pytest.raises(ValidationError):
            BLOCK_ADAPTER.validate_python(visual(spec))


# ---------------------------------------------------------------------------
# NUMBER_LINE
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "overrides",
    [
        {"x_min": 5, "x_max": -5},
        {"tick_step": 0},
        {"tick_step": 0.1},  # 100 marcas
        {"points": [], "intervals": [], "jumps": []},
        {"points": [{"value": 9, "label": "9"}]},
        {"intervals": [{"start": 3, "end": 3}]},
        {"intervals": [{"start": 4, "end": 0}]},
        {"intervals": [{"start": 0, "end": 9}]},
        {"jumps": [{"start": 1, "end": 1, "label": "0"}]},
        {"jumps": [{"start": 1, "end": 9, "label": "+8"}]},
        {"points": [{"value": i, "label": str(i)} for i in range(9)]},
    ],
)
def test_number_line_rejects_invalid_values(overrides):
    with pytest.raises(ValidationError):
        NumberLineSpec.model_validate(number_line(**overrides))


def test_number_line_allows_only_intervals():
    spec = NumberLineSpec.model_validate(number_line(points=[], jumps=[]))

    assert spec.intervals[0].start_open is True and spec.intervals[0].end_open is False
    assert spec.intervals[0].unbounded_start is False and spec.intervals[0].unbounded_end is False


UNBOUNDED_RIGHT = {"start": 1, "end": 5, "start_open": True, "unbounded_end": True, "label": "x > 1"}
UNBOUNDED_LEFT = {"start": -5, "end": 2, "unbounded_start": True, "label": "x ≤ 2"}
WHOLE_LINE = {"start": -5, "end": 5, "unbounded_start": True, "unbounded_end": True}


@pytest.mark.parametrize("interval", [UNBOUNDED_RIGHT, UNBOUNDED_LEFT, WHOLE_LINE])
def test_unbounded_interval_on_the_edge_is_valid_in_pydantic_and_schema(interval):
    """B-D16: un conjunto sin cota llega al borde de la recta y se marca como no acotado."""
    spec = number_line(points=[], jumps=[], intervals=[interval])

    parsed = NumberLineSpec.model_validate(spec)
    jsonschema.validate(instance={**visual(spec), "block_id": "art_b01"}, schema=DEFS["VisualBlock"] | {"$defs": DEFS})

    assert parsed.intervals[0].unbounded_start is bool(interval.get("unbounded_start"))
    assert parsed.intervals[0].unbounded_end is bool(interval.get("unbounded_end"))


@pytest.mark.parametrize(
    "interval",
    [
        {"start": 1, "end": 4, "unbounded_end": True},  # no llega a x_max = 5
        {"start": -4, "end": 2, "unbounded_start": True},  # no empieza en x_min = -5
    ],
)
def test_unbounded_side_must_sit_on_the_edge_of_the_line(interval):
    with pytest.raises(ValidationError, match="sin cota"):
        NumberLineSpec.model_validate(number_line(intervals=[interval]))


def test_open_flag_of_an_unbounded_side_is_accepted_and_kept():
    """La marca de abierto en el lado sin cota no se usa al dibujar, pero no invalida la especificación."""
    interval = {**UNBOUNDED_RIGHT, "end_open": True}

    parsed = NumberLineSpec.model_validate(number_line(intervals=[interval]))

    assert parsed.intervals[0].end_open is True and parsed.intervals[0].unbounded_end is True


# ---------------------------------------------------------------------------
# SIMULATION
# ---------------------------------------------------------------------------

def test_every_template_has_two_ranged_parameters():
    assert set(SIMULATION_PARAMETER_RANGES) == set(SimulationTemplate)
    for ranges in SIMULATION_PARAMETER_RANGES.values():
        assert len(ranges) == 2 and all(low < high for low, high in ranges.values())


@pytest.mark.parametrize(
    "template, name, value",
    [
        ("NEWTON_SECOND_LAW", "mass_kg", 0.0),
        ("NEWTON_SECOND_LAW", "mass_kg", 101),
        ("NEWTON_SECOND_LAW", "force_n", -1),
        ("NEWTON_SECOND_LAW", "force_n", 501),
        ("DENSITY_FLOAT_SINK", "object_density_g_cm3", 0.05),
        ("DENSITY_FLOAT_SINK", "object_density_g_cm3", 25),
        ("DENSITY_FLOAT_SINK", "fluid_density_g_cm3", 0.4),
        ("DENSITY_FLOAT_SINK", "fluid_density_g_cm3", 15),
    ],
)
def test_simulation_rejects_values_outside_the_physical_range(template, name, value):
    spec = simulation(template)
    for parameter in spec["parameters"]:
        if parameter["name"] == name:
            parameter["value"] = value

    with pytest.raises(ValidationError, match="rango físico"):
        SimulationSpec.model_validate(spec)


def test_simulation_accepts_the_range_limits():
    for template, ranges in SIMULATION_PARAMETER_RANGES.items():
        for end in (0, 1):
            spec = simulation(template.value)
            for parameter, (name, limits) in zip(spec["parameters"], ranges.items()):
                parameter["name"], parameter["value"] = name.value, limits[end]
            SimulationSpec.model_validate(spec)


def test_simulation_requires_exactly_the_template_parameters():
    wrong_names = simulation()
    wrong_names["parameters"][1]["name"] = "fluid_density_g_cm3"
    repeated = simulation()
    repeated["parameters"][1] = copy.deepcopy(repeated["parameters"][0])
    other_template = {**simulation(), "template": "DENSITY_FLOAT_SINK"}

    for spec in (wrong_names, repeated, other_template):
        with pytest.raises(ValidationError, match="exactamente estos parámetros"):
            SimulationSpec.model_validate(spec)


def test_simulation_rejects_a_template_outside_the_closed_list():
    with pytest.raises(ValidationError):
        SimulationSpec.model_validate({**simulation(), "template": "FREE_FALL"})


# ---------------------------------------------------------------------------
# BLOCK_DIAGRAM
# ---------------------------------------------------------------------------

def test_branch_diagram_with_a_decision():
    spec = BlockDiagramSpec.model_validate(
        diagram(
            "BRANCH",
            nodes=[
                {"key": "ini", "label": "Resolver la ecuación", "shape": "START"},
                {"key": "ok", "label": "¿Comprobaste el resultado?", "shape": "DECISION"},
                {"key": "si", "label": "Listo", "shape": "END"},
                {"key": "no", "label": "Revisar los pasos", "shape": "STEP"},
            ],
            edges=[
                {"source": "ini", "target": "ok"},
                {"source": "ok", "target": "si", "label": "Sí"},
                {"source": "ok", "target": "no", "label": "No"},
            ],
        )
    )

    assert spec.layout is DiagramLayout.BRANCH


def test_diagram_rejects_duplicate_keys_and_unresolved_edges():
    nodes = diagram()["nodes"]
    duplicated = [*nodes[:2], {**nodes[2], "key": "a"}]
    for overrides in (
        {"nodes": duplicated},
        {"edges": [{"source": "a", "target": "zz"}]},
        {"edges": [{"source": "a", "target": "a"}]},
        {"edges": [{"source": "a", "target": "b"}, {"source": "a", "target": "b"}]},
    ):
        with pytest.raises(ValidationError):
            BlockDiagramSpec.model_validate(diagram(**overrides))


def test_chain_must_be_one_acyclic_line():
    cyclic = diagram("CYCLE")  # tiene la flecha que cierra el ciclo
    cyclic["layout"] = "CHAIN"
    forked = diagram(edges=[{"source": "a", "target": "b"}, {"source": "a", "target": "c"}])
    disconnected = diagram(edges=[{"source": "a", "target": "b"}])

    for spec in (cyclic, forked, disconnected):
        with pytest.raises(ValidationError):
            BlockDiagramSpec.model_validate(spec)


def test_cycle_must_be_a_single_ring_through_every_node():
    two_rings = diagram(
        "CYCLE",
        nodes=[{"key": k, "label": f"Paso {k}", "shape": "STEP"} for k in "abcd"],
        edges=[
            {"source": "a", "target": "b"}, {"source": "b", "target": "a"},
            {"source": "c", "target": "d"}, {"source": "d", "target": "c"},
        ],
    )
    open_chain = diagram("CYCLE", edges=[{"source": "a", "target": "b"}, {"source": "b", "target": "c"}])

    for spec in (two_rings, open_chain):
        with pytest.raises(ValidationError):
            BlockDiagramSpec.model_validate(spec)


def test_branch_must_be_acyclic_with_one_start_reaching_everything():
    cyclic = diagram("BRANCH", edges=[{"source": "a", "target": "b"}, {"source": "b", "target": "c"}, {"source": "c", "target": "b"}])
    two_roots = diagram("BRANCH", edges=[{"source": "a", "target": "c"}, {"source": "b", "target": "c"}])

    for spec in (cyclic, two_roots):
        with pytest.raises(ValidationError):
            BlockDiagramSpec.model_validate(spec)


def test_diagram_node_count_is_bounded():
    nodes = [{"key": f"n{i}", "label": f"Paso {i}", "shape": "STEP"} for i in range(11)]
    edges = [{"source": f"n{i}", "target": f"n{i + 1}"} for i in range(10)]

    with pytest.raises(ValidationError):
        BlockDiagramSpec.model_validate(diagram(nodes=nodes, edges=edges))
    with pytest.raises(ValidationError):
        BlockDiagramSpec.model_validate(diagram(nodes=nodes[:1], edges=[]))
