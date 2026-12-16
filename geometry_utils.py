
import logging

from shapely.geometry import shape, mapping


logger = logging.getLogger("AEGIS.Geometry")

SIMPLIFICATION_TOLERANCE = 0.005


def simplify_geometry(
    geometry,
    tolerance=SIMPLIFICATION_TOLERANCE
):

    if not isinstance(geometry, dict):
        return geometry

    geometry_type = geometry.get("type")

    # Preserve individual incident coordinates
    if geometry_type not in [
        "Polygon",
        "MultiPolygon"
    ]:
        return geometry

    try:

        original = shape(geometry)

        if original.is_empty or not original.is_valid:
            return geometry

        simplified = original.simplify(
            tolerance,
            preserve_topology=True
        )

        if (
            simplified.is_empty
            or not simplified.is_valid
            or simplified.geom_type != original.geom_type
        ):
            return geometry

        return mapping(simplified)

    except Exception:

        logger.warning(
            "Geometry simplification failed"
        )

        return geometry
