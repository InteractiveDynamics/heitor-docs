# Blender: separa as rodas do Buggy_2, põe em escala real e exporta uma peça por .glb.
# Uso (de gdjolt/): blender -b --python tools/prep_buggy.py -- <scene.gltf do Buggy_2> demo/buggy 0.005 0.57
# 0.005 = ×0,5 sobre o modelo, que o importador traz em cm; 0.57 = quanto o centro
# das rodas fica abaixo do centro da caixa do chassi com a mola parada.
import bpy, sys, mathutils
argv = sys.argv[sys.argv.index('--')+1:]
src, out, scale, drop = argv[0], argv[1], float(argv[2]), float(argv[3])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in meshes:  # tira a hierarquia, mantendo a posição no mundo
    m = o.matrix_world.copy(); o.parent = None; o.matrix_world = m
for o in [o for o in bpy.data.objects if o.type != 'MESH']:
    bpy.data.objects.remove(o)
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# raiz em metros? a medida crua é ~2x; escala pedida
for o in bpy.data.objects:
    o.select_set(True)
bpy.ops.transform.resize(value=(scale, scale, scale), center_override=(0, 0, 0))
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

ban = next(o for o in bpy.data.objects if o.name.startswith('1 BAN'))
bpy.ops.object.select_all(action='DESELECT'); ban.select_set(True)
bpy.context.view_layer.objects.active = ban
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
pieces = [o for o in bpy.data.objects if o.name.startswith('1 BAN')]
def center(o):
    cs = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
    return sum(cs, mathutils.Vector()) / 8
# Blender Z-up: glTF +Z (frente) = Blender -Y ; glTF +X = Blender +X
ally = [center(p).y for p in pieces]; ymid = (min(ally) + max(ally)) / 2
quad = {}
for p in pieces:
    c = center(p); side = 0 if c.x > 0 else 1; front = c.y < ymid
    quad.setdefault((side, front), []).append(p)
print('pedaços por roda:', {k: len(v) for k, v in quad.items()})
wheels = {}
for (side, front), ps in quad.items():
    idx = side * 2 + (0 if front else 1)
    bpy.ops.object.select_all(action='DESELECT')
    for p in ps: p.select_set(True)
    bpy.context.view_layer.objects.active = ps[0]
    if len(ps) > 1: bpy.ops.object.join()
    w = bpy.context.view_layer.objects.active; w.name = f'Wheel{idx}'
    wheels[idx] = w
body = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Wheel')]
bpy.ops.object.select_all(action='DESELECT')
for o in body: o.select_set(True)
bpy.context.view_layer.objects.active = body[0]; bpy.ops.object.join()
chassis = bpy.context.view_layer.objects.active; chassis.name = 'Chassis'
# meio das quatro rodas vai para (0, 0, -drop): o nó Chassis fica no centro da caixa
wc = {i: center(w) for i, w in wheels.items()}
mid = sum(wc.values(), mathutils.Vector()) / 4
shift = mathutils.Vector((0, 0, -drop)) - mid
for o in [chassis] + list(wheels.values()):
    o.location += shift
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.transform_apply(location=True)
for i, w in wheels.items():
    bpy.ops.object.select_all(action='DESELECT'); w.select_set(True)
    bpy.context.view_layer.objects.active = w
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    c = w.location; d = w.dimensions
    print(f'Wheel{i}: centro(godot x,y,z)=({c.x:+.3f},{c.z:+.3f},{-c.y:+.3f}) dim(x,y,z blender)=({d.x:.3f},{d.y:.3f},{d.z:.3f})')
bb = [chassis.matrix_world @ mathutils.Vector(c) for c in chassis.bound_box]
print('Chassis bbox godot y: %.3f..%.3f  comprimento %.3f  largura %.3f' % (
    min(v.z for v in bb), max(v.z for v in bb), max(v.y for v in bb) - min(v.y for v in bb), max(v.x for v in bb) - min(v.x for v in bb)))
for o in [chassis] + list(wheels.values()):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    loc = o.location.copy(); o.location = (0, 0, 0)   # cada peça exporta no próprio referencial
    bpy.ops.export_scene.gltf(filepath=f'{out}/{o.name.lower()}.glb', use_selection=True, export_format='GLB')
    o.location = loc
    print('exportado', o.name, 'faces', len(o.data.polygons))
