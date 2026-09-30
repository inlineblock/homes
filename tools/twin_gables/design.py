"""Compatibility exports for the current Compact A dimensional contract.

New authoring should import compact_design directly. Existing tools that import
this module receive the same reviewed coordinate source rather than the former
68-by-60-foot grid.
"""
from compact_design import (
    AREA,
    ASSET_PLACEMENTS,
    CEILING_EAVE,
    CEILING_RIDGE,
    COURT,
    DEPTH,
    DOORS,
    EAVE,
    FACADE_OPENINGS,
    FLAT_HEIGHT,
    FURNISHINGS,
    RIDGE,
    ROOFS,
    ROOMS,
    SLUG,
    VIEWS,
    WALLS,
    WC_ROOMS,
    WIDTH,
    mirror,
    plan_data,
    plan_walls,
    reserve,
    roof_z,
)
