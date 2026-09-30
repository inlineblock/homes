"""Actual pinned collection/material adoption; no asset publication side effects."""
import json
from pathlib import Path
import bpy
from common.library import linked_collection,instance
ROOT=Path(__file__).resolve().parents[2]
PINS={};CACHE={}
def asset(category,slug,version='v001',state=None):
 key=f'{category}/{slug}';PINS[key]=version
 cache_key=(key,version,state)
 if cache_key not in CACHE:
  if state is None:
   CACHE[cache_key]=linked_collection(ROOT,category,slug,version)
  else:
   folder=ROOT/'library'/key/version
   metadata=json.loads((folder/'asset.json').read_text())
   collection_name=metadata['blender']['states'][state]
   with bpy.data.libraries.load(str(folder/metadata['files']['blender']),link=True) as (source,target):
    if collection_name not in source.collections:raise ValueError('Missing asset state: '+collection_name)
    target.collections=[collection_name]
   CACHE[cache_key]=target.collections[0]
 return CACHE[cache_key]
def material(slug,version='v001'):
 key='materials/'+slug;PINS[key]=version
 if (key,version) not in CACHE:
  p=ROOT/'library'/key/version/f'{slug}.blend'
  with bpy.data.libraries.load(str(p),link=True) as (a,b):b.materials=[a.materials[0]]
  CACHE[key,version]=b.materials[0]
 return CACHE[key,version]
def put(name,category,slug,loc,rotation=0,version='v001',scale=1,state=None):
 o=instance(name,asset(category,slug,version,state),loc,rotation,scale)
 o['shared_asset_id']=category+'/'+slug;o['shared_asset_version']=version
 if state is not None:o['shared_asset_state']=state
 return o
