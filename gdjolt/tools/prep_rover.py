# Blender: separa o Pragyan do OmniLRS nas peças da montagem, leva às medidas
# publicadas e exporta um .glb por peça, todos no referencial do rover em repouso.
# Uso (de gdjolt/): blender -b --python tools/prep_rover.py -- nograph_pragyaan.usd demo/rover
#
# O modelo tem 718 mm entre os eixos e 943 mm de largura; o publicado é 680 e
# 750 mm. Rodas: escala radial para 85 mm de raio, sem ovalizar.
import bpy, sys
from mathutils import Matrix, Vector
src, out = sys.argv[sys.argv.index('--') + 1:][:2]
LON, LAT = 680 / 718.3, 0.375 / 0.4715
R = 0.085 / 0.0972
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=src, import_visible_only=True, import_cameras=False,
                      import_textures_mode='IMPORT_NONE')
PECAS = {'Body': 'corpo', 'solarPanel': 'corpo', 'rocker_left': 'rocker0', 'rocker_right': 'rocker1',
         'bogie_left': 'bogie0', 'bogie_right': 'bogie1',
         'Wheel_front_left': 'roda0', 'Wheel_middle_left': 'roda1', 'Wheel_back_left': 'roda2',
         'Wheel_front_right': 'roda3', 'Wheel_middle_right': 'roda4', 'Wheel_back_right': 'roda5'}
EIXO = {0: (0.3731, -0.156), 1: (-0.0134, -0.1558), 2: (-0.3452, -0.156)}
ALVO = {0: 0.3532, 1: -0.0127, 2: -0.3268}
# USD (x frente, y esquerda, z cima) -> Blender que sai no glTF como (x esq, y cima, z frente)
GIRO = Matrix(((0, 1, 0), (-1, 0, 0), (0, 0, 1)))
grupos = {}
for o in [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('collision')]:
    p, nome = o, None
    while p and not nome:
        nome = PECAS.get(p.name); p = p.parent
    assert nome, o.name
    grupos.setdefault(nome, []).append(o)
for nome, objs in sorted(grupos.items()):
    for o in objs:
        me = o.data = o.data.copy(); mw = o.matrix_world.copy()
        flip = mw.determinant() < 0
        for v in me.vertices:
            x, y, z = mw @ v.co
            if nome.startswith('roda'):
                k = int(nome[-1]) % 3; ex, ez = EIXO[k]
                x, z = ALVO[k] + (x - ex) * R, -0.156 + (z - ez) * R
                y *= LAT
            else:
                y *= LAT
                x *= LON if nome != 'corpo' else 1.0
            v.co = GIRO @ Vector((x, y, z))
        if flip: me.flip_normals()
        me.update()
    for o in objs:
        o.parent = None; o.matrix_world = Matrix()
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.data.shade_smooth_by_angle(angle=0.6) if hasattr(o.data, 'shade_smooth_by_angle') else None
    lo = [min(v.co[i] for v in o.data.vertices) for i in range(3)]; hi = [max(v.co[i] for v in o.data.vertices) for i in range(3)]
    print('PECA', nome, 'x', round(lo[0], 3), round(hi[0], 3), 'y', round(lo[2], 3), round(hi[2], 3), 'z', round(-hi[1], 3), round(-lo[1], 3),
          [m.name for m in o.data.materials])
    bpy.ops.export_scene.gltf(filepath=f'{out}/{nome}.glb', use_selection=True, export_yup=True, export_image_format='NONE')
