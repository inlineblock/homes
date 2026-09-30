"""Illustrative raised-floor site, drained court deck and two-car arrival."""
import random,math
import bpy
from common import geometry as g
from common.geometry import box,rod,F
from common.architecture import pitched_plate
from assets import put
from compact_design import WIDTH,DEPTH,COURT
from foundation import EXTERIOR_GRADE_FT,CRAWL_BASE_FT,floor_rectangles

def rectangle_box(name,rect,z,thickness,material,bevel=0):
 x1,y1,x2,y2=rect
 return box(name,((x1+x2)/2,(y1+y2)/2,z-thickness/2),(x2-x1,y2-y1,thickness),material,bevel)

def cut_out(host,rect,bottom,top):
 cutter=rectangle_box('Temporary terrain excavation',rect,top,top-bottom,None)
 modifier=host.modifiers.new('True soil excavation','BOOLEAN');modifier.operation='DIFFERENCE';modifier.object=cutter
 bpy.context.view_layer.objects.active=host;bpy.ops.object.modifier_apply(modifier=modifier.name)
 bpy.data.objects.remove(cutter,do_unlink=True)

def build(M):
 west,south,east,north=COURT;center=WIDTH/2
 g.collection('06 Landscape | separated soil and near-level courtyard deck')
 ground=box('Illustrative surrounding soil',(center,DEPTH/2,-4.25),(200,200,5.5),M['meadow'])
 for _,rect in floor_rectangles():cut_out(ground,rect,CRAWL_BASE_FT-.05,1)
 hatch_y=DEPTH-12
 cut_out(ground,(-7,hatch_y-3.5,-.35,hatch_y+9.5),CRAWL_BASE_FT-.2,1)
 # The court's root soil stays open to the ground and has no crawlspace below it.
 # Deck paving is exactly the near-level finished datum; plant beds are physical holes.
 court_fill=rectangle_box('Courtyard compacted terrace fill concept',COURT,-.33,1.17,M['foundation'])
 court_deck=rectangle_box('Courtyard raised drained terrace',COURT,-.08,.25,M['stone'],.015)
 planting=[
  ('shrubs',(west+1,south+1,west+3.5,south+4)),
  ('shrubs',(east-3.5,south+1,east-1,south+4)),
  ('tree',(west+1,north-6,west+4.3,north-1)),
 ]
 for index,(kind,rect) in enumerate(planting):
  cut_out(court_deck,rect,-1.6,.2);cut_out(court_fill,rect,-1.6,.2)
  soil_top=1.1 if kind=='tree' else EXTERIOR_GRADE_FT+.08
  rectangle_box('Courtyard native soil bed '+str(index+1),rect,soil_top,soil_top-EXTERIOR_GRADE_FT+.10,M['soil'],.05)
  x1,y1,x2,y2=rect
  for loc,size in [((x1,(y1+y2)/2,.65),(.18,y2-y1,1.5)),((x2,(y1+y2)/2,.65),(.18,y2-y1,1.5)),(((x1+x2)/2,y1,.65),(x2-x1,.18,1.5)),(((x1+x2)/2,y2,.65),(x2-x1,.18,1.5))]:
   edge=box('Raised planter edge and seat boundary',loc,size,M['stone'],.035);edge['ifc_class']='IfcWall'
  if kind=='tree':
   put('Courtyard lemon tree in native root soil','landscape','lemon-tree',(west+3.8,north-3.5,soil_top))
  else:
   for x in [x1+.4,x2-.4]:put('Courtyard understorey planting','landscape','sage-shrub',(x,(y1+y2)/2,EXTERIOR_GRADE_FT+.12),version='v002',scale=.75)
 for x in [west+6,west+9]:put('Courtyard sectional north armless module','furniture','oak-outdoor-sectional-armless-36in',(x,north-5,-.08),math.pi)
 for y in [south+9,south+12]:put('Courtyard sectional east armless module','furniture','oak-outdoor-sectional-armless-36in',(east-2,y,-.08),math.pi/2)
 put('Courtyard sectional fitted corner','furniture','oak-outdoor-sectional-corner-36in',(east-2,north-5,-.08),math.pi)
 put('Courtyard conversation coffee table','furniture','oak-rounded-coffee-table',(32.5,16.5,-.08),math.pi/2)
 # Narrow threshold drains make the selected near-level transition intelligible.
 for x in [west+.20,east-.20]:
  box('Court slider linear drain channel',(x,(south+north)/2,-.09),(.18,north-south-.4,.04),M['dark'],.003)
  for y in [south+.4+i*.25 for i in range(int((north-south-.8)/.25))]:box('Court drain grate slot',(x,y,-.064),(.15,.025,.012),M['stone'])
 overflow=rod('Court drainage discharge route concept',(west+.2,south+.2,-.3),(west-2,-4,-1.2),.075,M['dark'])
 overflow['engineering_status']='Illustrative positive drainage/discharge route; fall and outfall require site design'
 # Continuous arrival with a gentle rise and a dry pause outside the door.
 rectangle_box('Front arrival landing',(center-5,-4,center+5,0),-.06,.3,M['stone'],.02)
 pitched_plate('Broad continuous rising entry approach',center-4.05,center+4.05,-28,-4,EXTERIOR_GRADE_FT,-.06,M['stone'],.20)
 # pitched_plate varies X, so make the slope along Y explicitly below.
 ramp=bpy.data.objects['Broad continuous rising entry approach']
 for index,vertex in enumerate(ramp.data.vertices):
  fraction=(vertex.co.y/F+28)/24
  bottom=index>=4
  vertex.co.z=(EXTERIOR_GRADE_FT+fraction*(-.06-EXTERIOR_GRADE_FT)-(.2 if bottom else 0))*F
 # Same terrace datum as the home, with raised-floor support and ground edge.
 rear=(-1,DEPTH,WIDTH+1,DEPTH+12.4)
 rectangle_box('Rear terrace compacted fill concept',rear,-.38,1.12,M['foundation'])
 rectangle_box('Rear raised garden terrace',rear,-.08,.30,M['stone'],.025)
 for x in [-.5,WIDTH+.5]:box('Rear terrace support edge',(x,DEPTH+6.2,-.8),(.4,12.4,1.4),M['foundation'])
 for x in [2+i*4.04 for i in range(int(WIDTH/4.04))]:
  for y in [DEPTH+2,DEPTH+6.04,DEPTH+10.08]:put('Shared rear terrace limestone paver','surfaces','honed-limestone-paver-4ft',(x,y,-.065))
 for index in range(3):rectangle_box('Broad rear garden step',(-1,DEPTH+12.4+index,WIDTH+1,DEPTH+13.4+index),-.08-(index+1)*.475,max(.08,1.42-(index+1)*.475),M['stone'])
 # Native site furniture uses the same reviewed shared models at true size.
 put('Rear garden outdoor sofa','furniture','coastal-outdoor-sofa',(WIDTH-12,DEPTH+8,-.06),math.pi)
 put('Rear garden lounge chair','furniture','coastal-outdoor-lounge-chair',(WIDTH-3,DEPTH+7,-.06),math.pi/2)
 put('Rear outdoor coffee table','furniture','oak-rounded-coffee-table',(WIDTH-10,DEPTH+5,-.06))
 rng=random.Random(188)
 for index in range(135):
  if index<85:
   x=rng.uniform(-4,WIDTH+4);y=rng.uniform(-25,-5)
   if center-5<x<center+5:continue
  elif index<110:x=rng.choice([rng.uniform(-9,-6),rng.uniform(WIDTH+4,WIDTH+8)]);y=rng.uniform(0,DEPTH)
  else:x=rng.uniform(-6,WIDTH+6);y=rng.uniform(DEPTH+17,DEPTH+24)
  kind=['sage-shrub','ornamental-grass-clump','flowering-perennial-clump'][index%3]
  version='v002' if kind in ['sage-shrub','ornamental-grass-clump'] else 'v001'
  put('Layered woodland planting','landscape',kind,(x,y,EXTERIOR_GRADE_FT+.1),rng.uniform(0,6.28),version,scale=rng.uniform(.8,1.25))
 for index,(x,y) in enumerate([(-35,-28),(-35,DEPTH+25),(-17,DEPTH+45),(WIDTH+15,DEPTH+35),(WIDTH+35,DEPTH+12),(WIDTH+31,25),(WIDTH+18,-25),(-23,-30)]):
  put('Woodland canopy context','landscape','broad-canopy-oak',(x,y,EXTERIOR_GRADE_FT+.1),index*.77,scale=.9+(index%3)*.1)
 g.collection('07 Arrival | separated parking and pedestrian path')
 rectangle_box('Side driveway and parking',(WIDTH+3,-30,WIDTH+27,28),EXTERIOR_GRADE_FT+.05,.3,M['paving'],.03)
 rectangle_box('Illustrative front road',(-40,-50,WIDTH+40,-30),EXTERIOR_GRADE_FT+.05,.3,M['paving'])
 rectangle_box('Parking pedestrian link',(center-4,-29,WIDTH+9,-24),EXTERIOR_GRADE_FT+.07,.18,M['stone'])
 for x in [WIDTH+9.5,WIDTH+20.5]:
  for boundary in [x-4.5,x+4.5]:box('Parking bay inlay',(boundary,1,EXTERIOR_GRADE_FT+.06),(.06,20,.015),M['stone'])
  box('Parking wheelstop',(x,10,EXTERIOR_GRADE_FT+.23),(6,.45,.35),M['stone'],.04)
 bpy.context.scene['courtyard_terrace_ft']=-.08
 bpy.context.scene['courtyard_root_soil_ft']=EXTERIOR_GRADE_FT+.08
 bpy.context.scene['courtyard_grade_limitations']='Near-level terrace and independent soil wells with seat-height boundaries; threshold drainage and outfall are unengineered site assumptions'
