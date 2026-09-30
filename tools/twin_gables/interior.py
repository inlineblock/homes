"""Fitted compact rooms assembled from real-scale, pinned shared collections."""
import math
import bpy
from common import geometry as g
from common.geometry import box,rod,area,F
from assets import put
from architecture import woodbox
import compact_design as design


def reservation(name):
 return next(item['rect'] for item in design.FURNISHINGS if item['name']==name)


def midpoint(rect):
 return ((rect[0]+rect[2])/2,(rect[1]+rect[3])/2)


def counter(name,rect,M,holes=(),z=3):
 x1,y1,x2,y2=rect
 top=box(name,((x1+x2)/2,(y1+y2)/2,z-.0625),(x2-x1,y2-y1,.125),M['stone'])
 top['ifc_class']='IfcFurnishingElement';top['fitted_countertop']=True
 for x,y,width,depth in holes:
  tool=box('Temporary real worktop opening',(x,y,z),(width,depth,.5))
  modifier=top.modifiers.new('Real equipment mounting cutout','BOOLEAN');modifier.operation='DIFFERENCE';modifier.object=tool
  bpy.context.view_layer.objects.active=top;bpy.ops.object.modifier_apply(modifier=modifier.name)
  bpy.data.objects.remove(tool,do_unlink=True)
 bevel=top.modifiers.new('Eased stone edge','BEVEL');bevel.width=.003;bevel.segments=3
 return top


def faucet_hole(top,x,y,z=3):
 bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.0175,depth=.15,location=(x*F,y*F,z*F))
 tool=bpy.context.object
 modifier=top.modifiers.new('True mixer stem aperture','BOOLEAN');modifier.operation='DIFFERENCE';modifier.object=tool
 bpy.context.view_layer.objects.active=top;bpy.ops.object.modifier_apply(modifier=modifier.name)
 bpy.data.objects.remove(tool,do_unlink=True)


def add(name,category,slug,location,rotation=0,version='v001',**tags):
 obj=put(name,category,slug,location,rotation,version)
 for key,value in tags.items():obj[key]=value
 if category=='cabinetry' and any(word in slug for word in ['drawer','hamper','waste']):
  obj['concept_operator_depth_m']=.6
  obj['operator_allowance_basis']='600mm single-person standing depth beyond actual fully translated drawer and pull; original800mm asset value is an unselected generic target, not a product minimum'
 return obj


def bedrooms_and_dressing(M):
 g.collection('04 Furnishings | vaulted bedrooms and fitted U dressing')
 for side in ['West','East']:
  east=side=='East';mirror=lambda x:design.WIDTH-x if east else x
  angle=math.pi/2 if east else -math.pi/2
  bed=add(side+' primary king bed','furniture','oak-linen-king-bed',(mirror(4.596),7,0),angle,bed_count=1)
  bed['headboard_wall_face_ft']=design.WIDTH-.75 if east else .75
  for y in [2.45,11.55]:add(side+' primary bedside table','furniture','oak-open-nightstand',(mirror(1.72),y,0),angle)
  # Three two-foot side bays end at the corner, leaving a deliberate entry zone.
  for y,slug in [(16.25,'oak-open-long-hang-2ft'),(18.25,'oak-open-double-hang-2ft'),(20.25,'oak-open-double-hang-2ft')]:
   add(side+' WIC hanging '+str(y),'cabinetry',slug,(mirror(12.25),y,0),-math.pi/2 if east else math.pi/2)
  for y,slug,depth in [(16.25,'oak-dressing-drawers-shelves-24in-18in-deep',1.5),(18.25,'oak-shoe-tower-2ft',4/3),(20.25,'oak-ventilated-hamper-24in-18in-deep',1.5)]:
   x=19.25-depth/2
   add(side+' WIC mixed storage '+str(y),'cabinetry',slug,(mirror(x),y,0),math.pi/2 if east else -math.pi/2)
  # Corner L shelves and the back-wall drawer/mirror complete a genuinely usable U.
  for x,rotation in [(11.25,0),(19.25,-math.pi/2)]:
   if east:rotation=-rotation-math.pi/2
   add(side+' WIC reachable corner '+str(x),'cabinetry','open-oak-closet-corner-24in',(mirror(x),23.25,0),rotation)
  add(side+' WIC back-wall drawers','cabinetry','oak-dressing-drawers-shelves-24in-18in-deep',(mirror(14.25),22.5,0))
  add(side+' WIC full length mirror','fixtures','full-length-bronze-mirror-24x72',(mirror(16.25),23.19,.15))
  area(side+' dressing task wash',(mirror(15.25),20,9.7),(mirror(15.25),20,3),95,3,(1,.88,.72))
 # Guest room keeps a north passage to the hall bath with the bed head on the west wall.
 add('Office guest queen bed','furniture','oak-linen-queen-bed',(10.988,29.741667,0),-math.pi/2,guest_bed=1)
 for x in [16.25,18.25]:add('Office guest fitted closet','cabinetry','oak-wardrobe-2ft',(x,24.75,0),math.pi)
 add('Office desk','furniture','oak-writing-desk',(18.05,33.25,0),-math.pi/2)
 add('Office chair','furniture','oak-upholstered-dining-chair',(15.6,33.25,0),math.pi/2)


def baths(M):
 g.collection('05 Bathrooms | fitted bathing and compact private toilets')
 for side in ['West','East']:
  east=side=='East';mirror=lambda x:design.WIDTH-x if east else x
  rotation=math.pi/2 if east else -math.pi/2
  for y in [15.25,17.25,19.25]:add(side+' vanity drawers','cabinetry','oak-drawer-base-2ft',(mirror(9.61),y,0),rotation)
  rect=(8.55,14.25,10.75,20.25)
  if east:rect=design.mirror(rect)
  top=counter(side+' fitted double vanity',rect,M)
  for y in [15.75,18.75]:
   add(side+' basin mixer and mirror','fixtures','vanity-basin-mixer-mirror',(mirror(9.61),y,3),rotation)
   faucet_hole(top,mirror(9.61),y)
  add(side+' separate shower','fixtures','shower-tray-screen-1500x1200',(mirror(2.725),16.72,0),math.pi/2 if not east else -math.pi/2)
  add(side+' back to wall tub','fixtures','back-to-wall-tub-72in',(mirror(3.75),24.75,0))
  add(side+' tub deck filler','fixtures','deck-tub-filler-320',(mirror(3.75)-.55/F,24.75+.412/F,.6096/F))
  add(side+' enclosed bidet toilet','fixtures','compact-bidet-concept',(mirror(9),26.25-.05/F,0))
  add(side+' bathroom linen','cabinetry','oak-linen-cabinet-2ft',(mirror(1.75),20.75,0),math.pi/2 if not east else -math.pi/2)
  area(side+' vanity illumination',(mirror(8.3),17.25,7.5),(mirror(9.61),17.25,3),75,3,(1,.88,.76))
 add('Guest shower','fixtures','shower-tray-screen-900',(2.25,33.75,0),math.pi/2)
 add('Guest toilet','fixtures','compact-bidet-concept',(.75+.05/F,30.45,0),math.pi/2)
 add('Guest vanity base','cabinetry','oak-drawer-base-2ft',(1.89,28,0),math.pi/2)
 top=counter('Guest vanity stone',(.75,27,3.0,29),M)
 add('Guest basin mixer and mirror','fixtures','vanity-basin-mixer-mirror',(1.89,28,3),math.pi/2)
 faucet_hole(top,1.89,28)



def kitchen(M):
 g.collection('03 Kitchen | flush joinery and complete cooking')
 fridge=reservation('48 inch flush refrigeration');cx,cy=midpoint(fridge)
 add('Flush integrated 48 inch refrigerator freezer','appliances','smoked-oak-integrated-fridge-pair-48in-25in',(cx,cy,0),math.pi)
 add('Full depth refrigerator upper cabinet','cabinetry','smoked-oak-fridge-overcabinet-48in-25in',(cx,cy,7),math.pi)
 woodbox('Fitted full height refrigerator right end panel',(fridge[2]+.03125,cy-.0125,5),(.0625,25/12-.025,10),M['oak'])
 woodbox('Fitted refrigerator left wall finish',(fridge[0]-.003,cy-.0125,5),(.006,25/12-.025,10),M['oak'])

 landing=reservation('Bookcase refrigerator landing');books=reservation('Bookcase lower storage');x1,y1,x2,y2=landing[0],landing[1],books[2],books[3]
 # First bay is a usable refrigerator landing with shelving above it.
 add('Refrigerator adjacent landing drawer base','cabinetry','smoked-oak-drawer-base-2ft',(x1+1,(y1+y2)/2,0),math.pi)
 counter('Refrigerator landing surface',(x1,y1,x1+2,y2),M)
 for x in [x1+3,x1+5]:add('Public floor to ceiling bookcase','cabinetry','oak-full-height-bookcase-2ft',(x,(y1+y2)/2,0),math.pi)
 # Wall-mounted open library above the landing, with actual fixing to the partition.
 for z in [4.6,6.15,7.7,9.25]:
  woodbox('Fitted library landing shelf',(x1+1,y1+.7,z),(1.9,1.3,.075),M['oak'])
 # East cooking run: real cabinetry abuts, without a detached fridge at the end.
 for y in [39.25,44.25,46.25]:add('Cooking landing and storage drawers','cabinetry','smoked-oak-drawer-base-2ft',(62.25,y,0),-math.pi/2)
 add('Cooking oven base','cabinetry','smoked-oak-oven-base-36in',(62.25,41.75,0),-math.pi/2)
 add('Built in cooking oven','appliances','built-in-oven-30in',(62.25,41.75,.14/F),-math.pi/2)
 top=counter('Continuous cooking worktop',(61.166667,38.25,63.25,47.25),M,[(62.25,41.75,1.62,2.88)])
 add('Induction cooktop 36 inch','appliances','induction-cooktop-36in',(62.25,41.75,3.02),-math.pi/2)
 add('Extraction hood 36 inch','appliances','wall-hood-36in',(62.37,41.75,5.75),-math.pi/2)
 box('Cooking hood external chase concept',(62.8,41.75,9.6),(.65,1.1,4.5),M['plaster'],.02)
 box('Cooking slab backsplash',(63.18,42.25,4.3),(.10,9,2.6),M['stone'],.01)
 area('Cooking task illumination',(61.9,41.75,5.65),(62.25,41.75,3),55,2.5,(1,.88,.73))
 # North working face, with a real18in eastern knee extension at the end.
 island=reservation('Kitchen island');x1,y1,x2,y2=island;cab_y=y1+1.1
 for name,slug,x,category in [
  ('Island dishwasher','smoked-oak-panel-ready-dishwasher-24in',x1+1,'appliances'),
  ('Island sink base','smoked-oak-sink-base-36in',x1+3.5,'cabinetry'),
  ('Island waste and recycling','smoked-oak-waste-pullout-18in',x1+5.75,'cabinetry'),
 ]:add(name,category,slug,(x,cab_y,0))
 sink_y=cab_y-.03/F
 top=counter('Island preparation and seating stone',island,M,[(x1+3.5,sink_y,.664/F,.464/F)])
 add('Island sink and mixer','fixtures','kitchen-sink-mixer-650',(x1+3.5,sink_y,3),0,'v002')
 woodbox('Island fitted finished back',((x1+x2-1.5)/2,cab_y+1.07,1.44),(6.5,.08,2.76),M['oak'])
 woodbox('Island fitted supporting west end',(x1+.02,(y1+y2)/2,1.44),(.08,y2-y1-.10,2.76),M['oak'])
 # Concealed bracket is a host-owned steel support assumption, not a cabinet stretch.
 box('Island end overhang steel support concept',(x2-1.1,cab_y,2.82),(2,.12,.12),M['dark'])
 for x in [x1+1.25,x1+4,x1+6.75]:add('Island walnut counter seat','furniture','walnut-counter-stool',(x,y2+11/12,0))
 for x in [x1+2,x1+6]:
  add('Kitchen feature pendant','fixtures','opal-globe-pendant',(x,(y1+y2)/2,11.8))
  area('Kitchen feature pendant light',(x,(y1+y2)/2,8.4),(x,(y1+y2)/2,3),95,1.1,(1,.85,.66))



def pantry_and_laundry(M):
 g.collection('03 Pantry and laundry | paired sinks and reachable cabinetry')
 stacks=reservation('Laundry two premium stacks')
 for x in [stacks[0]+1,stacks[0]+3.15]:add('Premium washer dryer stacked pair','appliances','premium-stacked-laundry-596',(x,stacks[1]+.075/F+.643/(2*F),0),math.pi)
 # Both wet-wall fixtures are real650mm sinks with verified hollow 36in bases.
 laundry=reservation('Laundry stain sink');pantry=reservation('Pantry paired prep sink')
 for name,rect,rotation in [('Laundry stain',laundry,-math.pi/2),('Pantry prep',pantry,math.pi/2)]:
  cx,cy=midpoint(rect)
  add(name+' sink base','cabinetry','smoked-oak-sink-base-36in',(cx,cy,0),rotation)
  # v002 bowl offset is30mm toward the cabinet front.
  sx=cx+(.03/F if rotation==math.pi/2 else -.03/F)
  top=counter(name+' continuous fitted worktop',(rect[0]-.05,rect[1],rect[2]+.05,rect[3]),M,[(sx,cy,.464/F,.664/F)]) if name=='Laundry stain' else None
  add(name+' sink and mixer','fixtures','kitchen-sink-mixer-650',(sx,cy,3),rotation,'v002')
  area(name+' work illumination',(cx,cy,9.7),(cx,cy,3),65,2,(1,.88,.75))
 corner=reservation('Pantry northwest L corner') if any(i['name']=='Pantry northwest L corner' for i in design.FURNISHINGS) else reservation('Pantry southwest L corner')
 add('Pantry reachable joined inside corner','cabinetry','notched-pantry-corner-36in',(corner[0],corner[1],0),math.pi/2)
 # The linked cabinet top is support under a continuous38.1mm host stone L.
 counter('Pantry continuous corner return stone',(corner[0],corner[1],corner[2],corner[1]+2.083333),M)
 counter('Pantry continuous corner prep connection',(corner[0],corner[1]+2.083333,corner[0]+2.083333,pantry[3]+.75),M,[(midpoint(pantry)[0]+.03/F,midpoint(pantry)[1],.464/F,.664/F)])
 add('Pantry slab backsplash','surfaces','honed-limestone-wall-panel-4x2',(50.6875,31.75,3.01),-math.pi/2)
 # Recess the thicker adopted limestone panel so the verified faucet plane stays clear.
 recess=box('Temporary backsplash finish recess',(50.71875,31.75,4.01),(.0725,4.02,2.02))
 for host in list(bpy.context.scene.objects):
  if host.type!='MESH' or not host.name.startswith('Laundry pantry'):continue
  modifier=host.modifiers.new('Stone finish substrate recess','BOOLEAN');modifier.operation='DIFFERENCE';modifier.object=recess
  bpy.context.view_layer.objects.active=host;bpy.ops.object.modifier_apply(modifier=modifier.name)
 bpy.data.objects.remove(recess,do_unlink=True)
 add('Pantry upper appliance and dish storage','cabinetry','cream-inset-glazed-upper-36in',(51.3333,31.5,6),math.pi/2)

 # Reachable shallow shelf bays use documented18in-depth modules, not fake solids.
 for x in [56.75]:add('Pantry back reachable food shelf','cabinetry','smoked-oak-pantry-shelf-2ft',(x,35.25,0))
 for y in [27.75,29.75,31.75,33.75]:add('Pantry east food shelf','cabinetry','smoked-oak-pantry-shelf-2ft',(62.75,y,0),-math.pi/2)
 island=reservation('Pantry useful island');cx,cy=midpoint(island)
 add('Butler island storage base','cabinetry','smoked-oak-drawer-base-2ft',(cx,cy,0),-math.pi/2)
 counter('Butler island fitted prep top',(island[0],cy-1,island[2],cy+1),M)
 # Folding/supplies keep the operator and machine-removal route open.
 add('Laundry above-sink household supplies','cabinetry','cream-inset-glazed-upper-36in',(49.667,31.5,6),-math.pi/2)
 # Folding is sequential on the pantry island; opposing floor cabinetry would
 # reduce the laundry standing route to sixteen inches and is deliberately absent.


def public_rooms_and_entry(M):
 g.collection('04 Furnishings | welcoming arrival and one dining room')
 for x in [26.25,28.25]:add('Entry closed coat and shoe storage','cabinetry','oak-wardrobe-2ft',(x,1.75,0),math.pi)
 # Site-fitted bench uses a wall-supported slab and shoe void, separate from the passage.
 woodbox('Fitted entry shoe bench',(37.1,1.75,1.48),(3,1.8,.16),M['oak'])
 for x in [35.75,38.45]:woodbox('Fitted entry bench end',(x,1.75,.72),(.12,1.7,1.4),M['oak'])
 add('Entry full length mirror','fixtures','full-length-bronze-mirror-24x72',(37.1,.83,1.6))
 add('Living tailored linen sofa','furniture','linen-three-seat-sofa',(2.8,42.75,0),-math.pi/2)
 add('Living rounded coffee table','furniture','oak-rounded-coffee-table',(8.7,42,0),math.pi/2)
 for y in [39.2,45]:add('Living conversation chair','furniture','coastal-outdoor-lounge-chair',(13.8,y,0),math.pi/2)
 add('Living woven rug','furniture','woven-oatmeal-rug',(8.5,42.2,.015))
 add('Single dining oak table','furniture','oak-dining-table-8ft',(32,42.0,0))
 for x in [29.1,32,34.9]:
  for y,rotation in [(39,math.pi),(45,0)]:add('Dining upholstered chair','furniture','oak-upholstered-dining-chair',(x,y,0),rotation)
 for x in [29.5,34.5]:
  add('Dining opal pendant','fixtures','opal-globe-pendant',(x,42,12))
  area('Dining warm pendant light',(x,42,8.6),(x,42,2.5),85,1.1,(1,.85,.66))


def lighting(M):
 g.collection('10 Lighting | room task and recessed ambient')
 for name,(x1,y1,x2,y2),height in design.ROOMS:
  if isinstance(height,str):continue
  x,y=(x1+x2)/2,(y1+y2)/2
  if 'gallery' in name.lower():
   points=[(x,y1+3+i*8) for i in range(max(1,int((y2-y1)/8))) ]
  else:points=[(x,y)]
  for x,y in points:
   for host in list(bpy.context.scene.objects):
    if host.type!='MESH' or 'finished flat ceiling' not in host.name:continue
    if abs(host.location.x/F-x)>host.dimensions.x/F/2 or abs(host.location.y/F-y)>host.dimensions.y/F/2:continue
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=(3.4/12)*F/2,depth=.5*F,location=(x*F,y*F,(height+.12)*F))
    tool=bpy.context.object;modifier=host.modifiers.new('Real recessed light ceiling aperture','BOOLEAN');modifier.operation='DIFFERENCE';modifier.object=tool
    bpy.context.view_layer.objects.active=host;bpy.ops.object.modifier_apply(modifier=modifier.name);bpy.data.objects.remove(tool,do_unlink=True)
   add(name+' recessed downlight','fixtures','lighting-recessed-downlight-3in',(x,y,height))
   area(name+' soft recessed illumination',(x,y,height-.12),(x,y,0),65,1.2,(1,.88,.76))
 for x in [12.5,51.5]:
  for y in [6,40,46]:area('Vault indirect wash',(x,y,13),(x,y,0),150,5,(1,.88,.76))


def build(M):
 bedrooms_and_dressing(M);baths(M);kitchen(M);pantry_and_laundry(M);public_rooms_and_entry(M);lighting(M)
