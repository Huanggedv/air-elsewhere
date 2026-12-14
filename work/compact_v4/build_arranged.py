from pathlib import Path
import json,uuid,zipfile,xml.etree.ElementTree as E
import numpy as np,trimesh
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'outputs/小型版_200x160_V4'
OUT=SRC
NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
PN='http://schemas.microsoft.com/3dmanufacturing/production/2015/06'
RN='http://schemas.openxmlformats.org/package/2006/relationships'
E.register_namespace('',NS);E.register_namespace('p',PN)
def mid():return str(uuid.uuid4())
def xml(e):return E.tostring(e,encoding='utf-8',xml_declaration=True)
def meta(e,k,v):return E.SubElement(e,'metadata',key=k,value=str(v))
def mtag(e,k,v):e2=E.SubElement(e,f'{{{NS}}}metadata',name=k);e2.text=v
def tf(x,y,z):return f'1 0 0 0 1 0 0 0 1 {x:.6f} {y:.6f} {z:.6f}'
meshes={p.stem:trimesh.load_mesh(p) for p in (SRC/'STL').glob('*.stl')}
# Positions are bbox lower-left, in millimetres. All objects stay inside 248x248.
# Small accessories are moved into otherwise unused space next to the narrow halves.
plan=[('C01_base_open_floor',0,12,12),('C03_service_hat',0,12,190)]
plan += [('C04_floor_retaining_foot',0,x,196) for x in [110,138,166,194]]
plan += [('C02_city_roof',1,12,12),('C05_mirror_support_bridge',1,12,190)]
names=['01 小底座+维修顶帽+4脚','02 空心城市顶盖+承重桥']
def make(path,items,plate_names):
    root=E.Element(f'{{{NS}}}model',{'unit':'millimeter','xml:lang':'en-US','requiredextensions':'p'})
    mtag(root,'Application','BambuStudio-02.09.01.70');mtag(root,'BambuStudio:3mfVersion','1')
    mtag(root,'Title',path.stem)
    res=E.SubElement(root,f'{{{NS}}}resources');build=E.SubElement(root,f'{{{NS}}}build',{f'{{{PN}}}UUID':mid()})
    config=E.Element('config');rels=E.Element('Relationships',xmlns=RN);files={};manifest=[]
    plates=[]
    for i,name in enumerate(plate_names):
        plate=E.Element('plate');meta(plate,'plater_id',i+1);meta(plate,'plater_name',name);meta(plate,'locked','false');meta(plate,'filament_map_mode','Auto For Flush');meta(plate,'filament_maps','1');meta(plate,'filament_volume_maps','0')
        plates.append(plate)
    assembly=E.Element('assemble')
    for i,(code,pl,x,y) in enumerate(items):
        tm=meshes[code];ext=tm.extents;assert x>=8 and y>=8 and x+ext[0]<=248.1 and y+ext[1]<=248.1
        for prior in manifest:
            if prior['plate']!=pl+1:continue
            ax,ay=prior['xy_mm'];aw,ah=prior['size_mm'][:2]
            assert x+ext[0]<=ax or ax+aw<=x or y+ext[1]<=ay or ay+ah<=y,(code,prior)
        center=tm.bounds.mean(0);v=tm.vertices-center
        vid=2*i+1;oid=vid+1;objpath=f'/3D/Objects/object_{i+1}.model'
        om=E.Element(f'{{{NS}}}model',unit='millimeter');rr=E.SubElement(om,f'{{{NS}}}resources');ob=E.SubElement(rr,f'{{{NS}}}object',{'id':str(vid),'type':'model',f'{{{PN}}}UUID':mid()})
        me=E.SubElement(ob,f'{{{NS}}}mesh');vs=E.SubElement(me,f'{{{NS}}}vertices');fs=E.SubElement(me,f'{{{NS}}}triangles')
        for vv in v:E.SubElement(vs,f'{{{NS}}}vertex',{a:f'{vv[j]:.6f}' for j,a in enumerate('xyz')})
        for ff in tm.faces:E.SubElement(fs,f'{{{NS}}}triangle',{f'v{j+1}':str(ff[j]) for j in range(3)})
        files[objpath[1:]]=xml(om)
        co=E.SubElement(res,f'{{{NS}}}object',{'id':str(oid),'type':'model',f'{{{PN}}}UUID':mid()})
        comps=E.SubElement(co,f'{{{NS}}}components');E.SubElement(comps,f'{{{NS}}}component',{'objectid':str(vid),f'{{{PN}}}path':objpath,f'{{{PN}}}UUID':mid(),'transform':tf(0,0,0)})
        # H2D project bed dimensions:350x320. Native multi-plate spacing is 1.2x.
        ox=(pl%2)*307.2;oy=-(pl//2)*307.2
        transform=tf(ox+x+ext[0]/2,oy+y+ext[1]/2,ext[2]/2)
        E.SubElement(build,f'{{{NS}}}item',{'objectid':str(oid),f'{{{PN}}}UUID':mid(),'transform':transform,'printable':'1'})
        E.SubElement(rels,'Relationship',Target=objpath,Id=f'rel-{i+1}',Type='http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel')
        oc=E.SubElement(config,'object',id=str(oid));name=f'{code}_{i+1:02d}'
        meta(oc,'name',name);meta(oc,'extruder','1');E.SubElement(oc,'metadata',face_count=str(len(tm.faces)))
        if code not in ['C01_base_open_floor','C02_city_roof']:
            meta(oc,'brim_type','no_brim');meta(oc,'wall_loops','3')
        part=E.SubElement(oc,'part',id=str(vid),subtype='normal_part',uuid=mid());meta(part,'name',name);meta(part,'matrix','1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1')
        meta(part,'source_file',f'{code}.stl');meta(part,'source_object_id','0');meta(part,'source_volume_id','0')
        for j,a in enumerate('xyz'):meta(part,f'source_offset_{a}',center[j])
        E.SubElement(part,'mesh_stat',face_count=str(len(tm.faces)),edges_fixed='0',degenerate_facets='0',facets_removed='0',facets_reversed='0',backwards_edges='0')
        inst=E.SubElement(plates[pl],'model_instance');meta(inst,'object_id',oid);meta(inst,'instance_id','0');meta(inst,'identify_id',1000+i)
        E.SubElement(assembly,'assemble_item',object_id=str(oid),instance_id='0',transform=transform,offset='0 0 0')
        E.SubElement(assembly,'assemble_item',object_id=str(oid),volume_id='0',transform=tf(0,0,0))
        manifest.append({'name':code,'plate':pl+1,'xy_mm':[x,y],'size_mm':ext.round(4).tolist(),'object_id':oid})
    for p in plates:config.append(p)
    config.append(assembly)
    with zipfile.ZipFile(ROOT/'outputs/轻量版_已排盘_X2D/01_X2D_四盘已排好.3mf') as prev:
        settings=json.loads(prev.read('Metadata/project_settings.config'))
    settings.update(curr_bed_type='Textured PEI Plate',filament_colour=['#202020'],print_settings_id='Ambient Compact V4 X2D 0.4 - 0.28 Shell',print_sequence='by layer',enable_prime_tower='0',brim_type='outer_only',brim_width='8',brim_object_gap='0.15')
    settings['different_settings_to_system']=['']*3
    files.update({'3D/3dmodel.model':xml(root),'3D/_rels/3dmodel.model.rels':xml(rels),'Metadata/model_settings.config':xml(config),'Metadata/project_settings.config':json.dumps(settings,ensure_ascii=False,indent=2).encode()})
    with zipfile.ZipFile(ROOT/'work/四盘布局模板.3mf') as z:files['[Content_Types].xml']=z.read('[Content_Types].xml')
    files['_rels/.rels']=b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for f,b in files.items():z.writestr(f,b)
    return manifest
manifest=make(OUT/'01_小型版_X2D_两盘已排好.3mf',plan,names)
(OUT/'排盘与数量.json').write_text(json.dumps({'main':manifest,'machine':'Bambu Lab X2D 0.4 nozzle','plates':2,'objects':8,'scale':'1:1 millimetres; never scale this project in Bambu Studio','m3_clearance_mm':3.4},ensure_ascii=False,indent=2))
print(json.dumps({'objects':len(manifest),'plates':2,'output':str(OUT)},ensure_ascii=False))
