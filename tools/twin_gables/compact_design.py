"""Compact A dimensional contract. Coordinates are feet, measured at finish faces.

Model authoring converts these dimensions to meters. Room bounds describe usable
floor reservations; openings and operation allowances remain concept geometry.
"""
SLUG = 'eichler-twin-gables'
WIDTH, DEPTH = 64., 50.
COURT = (25., 7., 39., 27.)
AREA = WIDTH * DEPTH - 14 * 20
EAVE, RIDGE = 12.9, 18.5
CEILING_EAVE, CEILING_RIDGE = 12.2, 17.8
FLAT_HEIGHT = 10.
ROOFS = [('West', 0., 25., 12.5), ('East', 39., 64., 51.5)]
ROOMS = [
    ('Primary suite west', (.75,.75,19.25,13.75), 'vault'),
    ('West ensuite', (.75,14.25,10.75,26.25), 10),
    ('West dressing', (11.25,14.25,19.25,23.25), 10),
    ('Primary suite east', (44.75,.75,63.25,13.75), 'vault'),
    ('East ensuite', (53.25,14.25,63.25,26.25), 10),
    ('East dressing', (44.75,14.25,52.75,23.25), 10),
    ('Office / guest', (7.25,26.75,19.25,35.25), 10),
    ('Office closet / study alcove', (11.25,23.75,19.25,26.25), 10),
    ('Guest bath', (.75,26.75,6.75,35.25), 10),
    ('Laundry', (44.75,23.75,50.25,33.75), 10),
    ('Butlers pantry', (50.75,26.75,63.25,35.75), 10),
        ('West gallery', (19.75,.75,24.75,35.25), 10),
    ('East gallery', (39.25,.75,44.25,35.25), 10),
    ('Entry', (25.25,.75,38.75,6.75), 12),
    ('Living', (.75,36.25,25.,49.25), 'vault'),
    ('Dining', (25.,27.5,39.,49.25), 12),
    ('Kitchen', (39.,36.25,63.25,49.25), 'vault'),
]
# Walls use centerlines; internal partitions are 6 inches thick.
WALLS = [
    ('West gallery partition',(19.5,.75),(19.5,35.5),[(6.,3.),(27.,3.)]),
    ('East gallery partition',(44.5,.75),(44.5,35.5),[(6.,3.),(26.,3.)]),
    ('West bedroom services',(.75,14),(19.5,14),[(4.5,3.),(13.5,3.)]),
    ('East bedroom services',(44.5,14),(63.25,14),[(2.5,3.),(11.25,3.)]),
    ('West dressing bath',(11,14),(11,26.5),[]),
    ('East dressing bath',(53,14),(53,26),[]),
    ('West dressing office',(11,23.5),(19.5,23.5),[]),
    ('East dressing laundry',(44.5,23.5),(53.,23.5),[]),
    ('East bath pantry',(53.,26.5),(63.25,26.5),[]),
    ('West bath office',(.75,26.5),(11,26.5),[]),
    ('Guest bathroom partition',(7,26.5),(7,35.5),[(5.75,3.)]),
    ('Office living',(.75,35.5),(19.5,35.5),[]),
    ('Laundry pantry',(50.5,26.5),(50.5,34.),[]),
    ('Laundry bookcase backing',(44.5,33.9166667),(50.5,33.9166667),[]),
    ('Pantry bookcase backing',(50.5,34.),(55.5,34.),[]),
    ('Pantry recess side',(55.5,34.),(55.5,36.),[]),
    ('Pantry kitchen',(55.5,36.),(63.25,36.),[(3.5,3.)]),
]
DOORS = {}
for wall, opening, door_id in [
    ('West gallery partition',0,'west-suite-entry'),
    ('East gallery partition',0,'east-suite-entry'),
    ('West gallery partition',1,'office-entry'),
]:
    DOORS[(wall,opening)] = dict(id=door_id,type='door',hinge='start',swing_sign=1,angle_degrees=90)
for wall, opening, door_id in [
    ('West bedroom services',0,'west-ensuite-entry'),
    ('East bedroom services',1,'east-ensuite-entry'),
    ('Guest bathroom partition',0,'guest-bath-entry'),
    ('East gallery partition',1,'laundry-entry'),
]:
    DOORS[(wall,opening)] = dict(id=door_id,type='pocket',pocket_direction=1,privacy=True)
for wall, opening, door_id in [
    ('West bedroom services',1,'west-dressing-entry'),
    ('East bedroom services',0,'east-dressing-entry'),
    ('Pantry kitchen',0,'pantry-entry'),
]:
    DOORS[(wall,opening)] = dict(id=door_id,type='cased opening')


def mirror(rect):
    """Reflect a west reservation around the house centerline."""
    x1,y1,x2,y2 = rect
    return WIDTH-x2,y1,WIDTH-x1,y2


WC_ROOMS = []
FURNISHINGS = []

def reserve(name, rect, kind='cabinetry', **properties):
    properties.setdefault('plan_label', {'Laundry two premium stacks':'2 W/D STACKS','48 inch flush refrigeration':'FRIDGE','Kitchen cooking run':'RANGE / OVEN','Laundry stain sink':'STAIN SINK','Pantry paired prep sink':'PREP SINK','Office desk':'DESK','Office guest hanging closet':'GUEST CLOSET'}.get(name,''))
    FURNISHINGS.append(dict(name=name,rect=list(rect),kind=kind,**properties))

# Bath fixtures are arranged along perimeter with a useful central dry approach.
for side in ('West','East'):
    transform = (lambda rect: rect) if side=='West' else mirror
    wc = transform((7.25,20.75,10.75,26.25))
    WC_ROOMS.append(dict(name=side+' toilet room',rect=wc,wall_rect=transform((7,20.5,11,26.5)),door=dict(wall_name=side+' WC side',offset=.25,width=2.75,pocket_direction=1),clear_passage_ft=2.75-2.5/12))
    for label,rect,kind in [
        ('double vanity',(8.75,14.25,10.75,20.25),'counter'),
        ('separate shower',(.75,14.25,4.75,19.25),'fixtures'),
        ('separate tub',(.75,23.25,6.75,26.25),'fixtures'),
        ('linen inside bath',(.75,19.75,2.75,21.75),'cabinetry'),
        ('bidet toilet',(8.05,23.4,9.95,26.05),'fixtures'),
    ]: reserve(side+' '+label,transform(rect),kind)
    for label,rect in [
        ('WIC long hang',(11.25,14.25,13.25,17.25)),
        ('WIC double hang',(11.25,17.25,13.25,21.25)),
        ('WIC drawers / shoes',(17.25,14.25,19.25,18.25)),
        ('WIC shelves / hamper',(17.25,18.25,19.25,21.25)),
        ('WIC corner storage',(11.25,21.25,19.25,23.25)),
    ]: reserve(side+' '+label,transform(rect))
    reserve(side+' king bed',transform((.85,3.5085,8.18,10.4915)), 'furniture',headboard_side='west' if side=='West' else 'east')
    reserve(side+' bedside south',transform((.85,1.5,2.8,3.45)), 'furniture')
    reserve(side+' bedside north',transform((.85,10.55,2.8,12.5)), 'furniture')
for label,rect,kind in [
    ('Office queen bed',(7.35,26.916667,14.683333,32.566667),'furniture'),
    ('Office guest hanging closet',(15.25,23.75,19.25,25.75),'cabinetry'),
    ('Office desk',(17.25,31.25,19.25,35.25),'furniture'),
    ('Guest shower',(.75,32.25,3.75,35.25),'fixtures'),
    ('Guest toilet',(.75,29.5,3.4,31.4),'fixtures'),
    ('Guest vanity',(.75,27.,2.75,29.),'counter'),
    ('Laundry two premium stacks',(44.75,23.75,50.25,26.25),'appliances'),
    ('Laundry stain sink',(48.25,30.,50.25,33.),'counter'),
    ('Pantry paired prep sink',(50.75,30.,52.75,33.),'counter'),
    ('Pantry west joined run',(50.75,29.75,52.75,33.75),'counter'),
    ('Pantry southwest L corner',(50.75,26.75,53.75,29.75),'cabinetry'),
    ('Pantry north west shelves',(55.75,34.75,58.75,35.75),'cabinetry'),
    ('Pantry north east shelves',(62.25,34.75,63.25,35.75),'cabinetry'),
    ('Pantry east reachable shelves',(62.25,26.75,63.25,34.75),'cabinetry'),
    ('Pantry useful island',(56.333333,29.75,59.166667,31.75),'counter'),
    ('Bookcase refrigerator landing',(49.25,34.25,51.25,36.25),'counter'),
    ('Bookcase lower storage',(51.25,34.25,55.25,36.25),'cabinetry'),
    ('48 inch flush refrigeration',(44.75,34.1666667,48.75,36.25),'appliances'),
    ('Entry coat storage',(25.25,.75,29.25,2.75),'cabinetry'),
    ('Entry seat shoe drop',(35.75,.75,38.75,2.75),'furniture'),
    ('Living sofa',(1.,39.,4.25,47.),'furniture'),
    ('Living coffee table',(7.,40.5,11.,44.),'furniture'),
    ('Dining table',(28.,40.25,36.,44.),'furniture'),
    ('Kitchen island',(49.,40.4,56.833333,43.9),'counter'),
    ('Kitchen cooking run',(61.166667,38.25,63.25,48.75),'counter'),
]: reserve(label,rect,kind)
ASSET_PLACEMENTS = []  # Native owner maps these reservations to manifest footprints.
FACADE_OPENINGS = []  # Native owner coordinates lower privacy glazing and gable shades.
VIEWS = {
    '01-front':((32,-90,14),(32,14,7),45),
    '02-rear':((32,132,20),(32,36,7),45),
    '03-side':((-70,22,8),(14,25,7),40),
    '04-living':((5,37,5.5),(22,44,6),22),
    '05-kitchen':((45,45,5.5),(62,41,5),22),
    '06-courtyard':((37,16,5.5),(28,32,6),24),
    '07-primary':((17,12,5.5),(6,6,6),24),
    '08-primary-bath':((5.5,18,5.5),(5,24,4),20),
    '13-dressing':((15.25,15,5.5),(15.25,22,4),20),
    '15-butlers-pantry':((60.5,27,5.5),(54,33,4),20),
    '19-laundry':((46,33,5.5),(48,26,4),20),
}

def roof_z(x):
    center = 12.5 if x<=25 else 51.5
    return RIDGE-abs(x-center)*(RIDGE-EAVE)/12.5


def plan_data():
    return dict(dimension_convention='finished_faces',selected_direction=True,units='feet',footprint=[0,0,WIDTH,DEPTH],courtyard=list(COURT),rooms=ROOMS,
                furnishings=FURNISHINGS,wc_rooms=WC_ROOMS,walls=plan_walls(),openings=[],site=[],
                title='Selected compact A / dimensional coordination draft',proposed=True,
                option_key='a',summary='64 x 50 ft envelope; 2,920 sq ft gross enclosed.',
                tradeoffs=['Finished bath 10 x 12 ft; WIC 8 x 9 ft; both galleries 5 ft clear.'],
                detail_views=[dict(title='West suite',rect=[.75,14.25,19.25,26.25]),dict(title='East suite',rect=[44.75,14.25,63.25,26.25]),dict(title='Pantry / laundry',rect=[44.75,24.75,63.25,37.75])])


def plan_walls():
    walls = []
    for name, start, end, gaps in WALLS:
        openings = []
        for index, (offset, width) in enumerate(gaps):
            properties = DOORS[(name,index)].copy()
            properties.update(offset=offset,width=width,swing=properties.get('swing_sign',1))
            openings.append(properties)
        walls.append(dict(name=name,a=start,b=end,openings=openings))
    for name,start,end in [('Front',(.375,.375),(63.625,.375)),('West',(.375,.375),(.375,49.625)),('Rear',(.375,49.625),(63.625,49.625)),('East',(63.625,.375),(63.625,49.625))]:
        walls.append(dict(name=name,a=start,b=end,exterior=True,openings=[]))
    walls.extend([dict(name='Courtyard west glass',a=(25.,7.),b=(25.,27.),openings=[dict(type='glazing',offset=0,width=20)]),dict(name='Courtyard east glass',a=(39.,7.),b=(39.,27.),openings=[dict(type='glazing',offset=0,width=20)]),dict(name='Courtyard entry glass',a=(25.,7.),b=(39.,7.),openings=[dict(type='glazing',offset=0,width=14)]),dict(name='Courtyard dining glass',a=(25.,27.),b=(39.,27.),openings=[dict(type='glazing',offset=0,width=14)])])
    for wc in WC_ROOMS:
        x1,y1,x2,y2=wc['wall_rect']
        walls.extend([dict(name=wc['name']+' WC front',a=(x1,y1),b=(x2,y1),openings=[]),dict(name=wc['name']+' WC side',a=((x1 if wc['name'].startswith('West') else x2),y1),b=((x1 if wc['name'].startswith('West') else x2),y2),openings=[dict(type='pocket',offset=.25,width=2.75,pocket_direction=1)])])
    return walls

# Privacy doors operate wholly within their destination rooms and host cavities.
DOORS[('East gallery partition',0)]['swing_sign'] = -1
DOORS[('West bedroom services',0)]['pocket_direction'] = -1

DOORS[('Guest bathroom partition',0)]['pocket_direction'] = -1
for reservation in FURNISHINGS:
    if reservation['name'] == 'Office queen bed':
        reservation['headboard_side'] = 'west'
