"""Raised framed floor and a partly excavated, accessible crawlspace concept.

These are dimensional visualization assumptions, not a foundation design.
The crawlspace ends at the enclosed floor footprint; the planted court is soil.
"""
import bpy
from common import geometry as g
from common.geometry import box, F
from common.architecture import pitched_plate
from design import WIDTH, DEPTH, COURT

EXTERIOR_GRADE_FT = -1.5
CRAWL_BASE_FT = -4.0
FLOOR_UNDERSIDE_FT = -.9
FLOOR_FINISH_FT = 0.0


def floor_rectangles():
    west, south, east, north = COURT
    return [
        ('West wing', (0, 0, west, DEPTH)),
        ('East wing', (east, 0, WIDTH, DEPTH)),
        ('Front link', (west, 0, east, south)),
        ('Rear link', (west, north, east, DEPTH)),
    ]


def slab(name, rectangle, top, thickness, material):
    x1, y1, x2, y2 = rectangle
    return box(name, ((x1+x2)/2, (y1+y2)/2, top-thickness/2),
               (x2-x1, y2-y1, thickness), material, .012)


def foundation_wall(name, start, end, material, opening=None, top=FLOOR_UNDERSIDE_FT):
    """Horizontal/vertical stem wall, optionally with a real service opening."""
    ax, ay = start
    bx, by = end
    length = abs(bx-ax)+abs(by-ay)
    ux, uy = (bx-ax)/length, (by-ay)/length
    segments = [(0, length, CRAWL_BASE_FT, top)]
    if opening:
        offset, width, sill, head = opening
        segments = [(0, offset, CRAWL_BASE_FT, FLOOR_UNDERSIDE_FT),
                    (offset+width, length, CRAWL_BASE_FT, FLOOR_UNDERSIDE_FT),
                    (offset, offset+width, CRAWL_BASE_FT, sill),
                    (offset, offset+width, head, FLOOR_UNDERSIDE_FT)]
    for left, right, bottom, top in segments:
        if right-left <= .001 or top-bottom <= .001:
            continue
        middle = (left+right)/2
        wall = box(name, (ax+ux*middle, ay+uy*middle, (bottom+top)/2),
                   (right-left if ux else .42, right-left if uy else .42, top-bottom),
                   material, .008)
        wall['ifc_class'] = 'IfcWall'


def build(materials):
    g.collection('02 Architecture | raised floor and accessible crawlspace')
    for name, rectangle in floor_rectangles():
        finish = slab(name+' floor', rectangle, 0, .15, materials['stone'])
        finish['area_plate'] = True
        finish['floor_area_role'] = 'enclosed'
        slab(name+' framed subfloor', rectangle, -.15, .065, materials['oak'])
        ground = slab(name+' crawlspace sealed ground concept', rectangle,
                      CRAWL_BASE_FT, .08, materials['foundation'])
        ground['ifc_class'] = 'IfcSlab'
        x1, y1, x2, y2 = rectangle
        count = max(1, round((y2-y1)/(16/12)))
        for index in range(count+1):
            y = y1+(y2-y1)*index/count
            joist = box(name+' floor joist concept', ((x1+x2)/2, y, -.56),
                        (x2-x1, .125, .68), materials['oak'])
            joist['ifc_class'] = 'IfcBeam'
            joist['engineering_status'] = 'Unengineered framing visualization'
    court_west, court_south, court_east, court_north = COURT
    hatch_y = DEPTH-12
    foundation_wall('West insulated foundation', (0, 0), (0, DEPTH),
                    materials['foundation'], (hatch_y-1.5, 3, -3.85, -.95))
    foundation_wall('East insulated foundation', (WIDTH, 0), (WIDTH, DEPTH), materials['foundation'])
    foundation_wall('Front insulated foundation', (0, 0), (WIDTH, 0), materials['foundation'])
    foundation_wall('Rear insulated foundation', (0, DEPTH), (WIDTH, DEPTH), materials['foundation'])
    for name, start, end in [
        ('West court foundation', (court_west, court_south), (court_west, court_north)),
        ('East court foundation', (court_east, court_south), (court_east, court_north)),
        ('Front court foundation', (court_west, court_south), (court_east, court_south)),
        ('Rear court foundation', (court_west, court_north), (court_east, court_north)),
    ]:
        foundation_wall(name, start, end, materials['foundation'])
    # Demountable wall panels and the actual opening remain distinct.
    hatch = box('Crawlspace exterior insulated access hatch', (-.245, hatch_y, -2.40),
                (.12, 2.90, 2.90), materials['dark'], .018)
    hatch['opening_center_ft'] = [0, hatch_y, -2.40]
    hatch['access_opening_ft'] = [3, 2.90]
    hatch['service_state'] = 'Closed; detached for crawlspace access view'
    hatch['ifc_class'] = 'IfcDoor'
    # Exterior service court below grade, with an open-bottom approach at the hatch.
    pit = (-7, hatch_y-3.5, -.35, hatch_y+9.5)
    slab('Service pit landing', pit, CRAWL_BASE_FT, .15, materials['foundation'])
    for name, start, end in [
        ('Service pit west retaining concept', (pit[0], pit[1]), (pit[0], pit[3])),
        ('Service pit south retaining concept', (pit[0], pit[1]), (pit[2], pit[1])),
        ('Service pit north retaining concept', (pit[0], pit[3]), (pit[2], pit[3])),
    ]:
        foundation_wall(name, start, end, materials['foundation'], top=EXTERIOR_GRADE_FT)
    for step in range(6):
        top = CRAWL_BASE_FT+(step+1)*(EXTERIOR_GRADE_FT-CRAWL_BASE_FT)/6
        slab('Crawl service approach step', (-5.0, hatch_y+3.5+step, -1.0, hatch_y+4.5+step),
             top, top-CRAWL_BASE_FT+.05, materials['foundation'])
    cover = box('Crawl service pit closed ground-level cover',
                ((pit[0]+pit[2])/2, (pit[1]+pit[3])/2, EXTERIOR_GRADE_FT+.04),
                (pit[2]-pit[0], pit[3]-pit[1], .10), materials['dark'], .025)
    cover['service_state'] = 'Closed; supported load-rated cover product unselected'
    cover['ifc_class'] = 'IfcSlab'
    box('Crawlspace drying equipment reservation', (WIDTH-3, DEPTH-5, -3.1),
        (2.0, 2.0, 1.3), materials['dark'], .04)
    scene = bpy.context.scene
    scene['floor_finish_ft'] = FLOOR_FINISH_FT
    scene['exterior_grade_ft'] = EXTERIOR_GRADE_FT
    scene['crawl_base_ft'] = CRAWL_BASE_FT
    scene['floor_frame_underside_ft'] = FLOOR_UNDERSIDE_FT
    scene['crawl_clear_height_ft'] = FLOOR_UNDERSIDE_FT-CRAWL_BASE_FT
    scene['crawlspace_limitations'] = 'Partial excavation, sealed ground and drying allowance; drainage, footing, ventilation and climate design unverified'
