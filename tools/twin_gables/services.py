"""Visible service routes and outdoor plant allowances for the raised-floor concept."""
from common import geometry as g
from common.geometry import rod,box,cyl
from compact_design import WIDTH,DEPTH,AREA


def build(materials):
    g.collection('05 Services | accessible crawl plumbing concept')
    # These are reachable below-floor trunks, outside the main crawling route.
    for x in [10.5,50.5]:
        trunk=rod('Accessible underfloor waste trunk',(x,14,-1.15),(x,35,-1.38),.10,materials['dark'])
        trunk['service_status']='Unengineered drain route and slope; sizes, traps, vents and connections unselected'
        for offset in [-.22,.22]:
            rod('Accessible underfloor water trunk',(x+offset,14,-1.10),(x+offset,35,-1.10),.025,materials['dark'])
    for x,y in [(9,25.5),(3.75,25),(2.75,16.5),(54,25.5),(60.25,25),(61.25,16.5),(49.15,31.5),(51.85,31.5)]:
        nearest=10.5 if x<32 else 50.5
        rod('Concept fixture drain branch',(x,y,-.5),(x,y,-1.2),.055,materials['dark'])
        rod('Concept accessible drain lateral',(x,y,-1.2),(nearest,y,-1.2),.055,materials['dark'])
    # Do not place standing-height air handlers or tanks into a kneeling crawlspace.
    pad=box('Outdoor HVAC service pad reservation',(WIDTH+3,DEPTH-10,-1.35),(5,5,.30),materials['foundation'],.04)
    pad['service_status']='Outdoor heat-pump and equipment-removal allowance; exact plant, clearances and system design unselected'
    # Horizontal air-handler allowance: supported above the sealed crawl base.
    handler=box('Horizontal crawl air handler dimensional allowance',(7.5,DEPTH-12,-2.625),
                (5,2.5,2.25),materials['dark'],.025)
    handler['service_status']='Original unselected 5x2.5x2.25-ft body allowance; Goodman AMST horizontal dimensional precedent, no load or equipment selection'
    box('Horizontal equipment supported drain pan',(7.5,DEPTH-12,-3.875),(5.2,2.7,.25),materials['foundation'])
    for x in [5,10]:
        box('Horizontal equipment plenum allowance',(x,DEPTH-12,-2.55),(.7,1.5,1.5),materials['dark'])
    handler['front_service_rect_ft']=[5,DEPTH-16.25,10,DEPTH-13.25]
    handler['removal_route_ft']='Coil/end withdrawal toward west hatch; 7x7-ft below-grade landing turns a 5x2.5-ft body before six approach steps'
    # A freeze-safe, air-managed hot-water cabinet is separately budgeted.
    # Four-foot gross shell yields a three-foot finished interior allowance.
    g.collection('05 Services | nonoccupied hot water utility cupboard')
    x,y=WIDTH,30
    box('Utility cupboard floor',(x+2,y+2,-1.125),(4,4,.25),materials['foundation'])
    for name,location,size in [
        ('west',(x+.25,y+2,2.5),(.5,4,7)),
        ('south',(x+2,y+.25,2.5),(4,.5,7)),
        ('north',(x+2,y+3.75,2.5),(4,.5,7)),
    ]:
        wall=box('Insulated utility cupboard '+name,location,size,materials['cedar'],.015)
        wall['ifc_class']='IfcWall'
    roof=box('Utility cupboard positively drained roof',(x+2,y+2,6.25),(4.2,4.2,.5),materials['roof'],.03)
    roof.rotation_euler.y=.025
    door=box('Utility cupboard removable full front',(x+4,y+2,2.5),(.10,3,7),materials['cedar'],.015)
    door['ifc_class']='IfcDoor';door['service_state']='Full-height removable front; no obstructing door sweep'
    tank=cyl('65 gallon hot water body dimensional allowance',(x+2,y+2,-1+65/24),27.5/24,65/12,materials['dark'])
    tank['service_status']='Unselected 27.5in-diameter,65in-high body allowance; Rheem ProTerra dimensional precedent, not a selected product'
    tank['clear_top_allowance_in']=84-65
    box('Utility cupboard clear external service apron',(x+5.5,y+2,-1.42),(3,4,.16),materials['stone'])
    for yy in [y+.9,y+3.1]:
        duct=rod('Hot water intake or exhaust duct concept',(x+4.05,yy,5.5),(x+4.5,yy,5.5),.20,materials['dark'])
        duct['service_status']='Intake/exhaust air management locations; selected-product airflow, separation, freezing and condensate design unverified'
    import bpy
    bpy.context.scene['auxiliary_service_enclosure_sqft']=16.
    bpy.context.scene['total_house_and_auxiliary_planning_sqft']=AREA+16
