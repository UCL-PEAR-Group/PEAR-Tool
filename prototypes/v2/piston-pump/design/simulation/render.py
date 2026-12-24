"""Render the PEAR five-part CAD export. Only display changes are the two
exploded plates and a cut through the near half of the barrel. No mesh bevel."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector

source, target = map(Path, sys.argv[sys.argv.index("--") + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 12
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 2
scene.cycles.use_adaptive_sampling = True
scene.render.resolution_percentage = 100
scene.render.resolution_x = 1850
scene.render.resolution_y = 740
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.film_transparent = False
scene.render.filepath = str(target)
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'

# Scene world is white to the camera and softly lit for indirect illumination.
world = bpy.data.worlds.new("White studio")
scene.world = world
world.use_nodes = True
nodes = world.node_tree.nodes
links = world.node_tree.links
bg = nodes.get("Background")
ray = nodes.new("ShaderNodeLightPath")
mix = nodes.new('ShaderNodeMixRGB')
mix.inputs[1].default_value = (.47, .49, .53, 1)
mix.inputs[2].default_value = (1, 1, 1, 1)
links.new(ray.outputs['Is Camera Ray'], mix.inputs[0])
links.new(mix.outputs[0], bg.inputs[0])

cam_dir=Vector((.61,-1,.20)).normalized()


def material(name, color, metal, rough):
    """Studio lighting evaluated analytically plus traced cavity shading."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes=m.node_tree.nodes
    links=m.node_tree.links

    def math_op(op, a, b):
        node = nodes.new('ShaderNodeMath')
        node.operation=op
        for idx,v in enumerate((a,b)):
            if isinstance(v,(float,int)): node.inputs[idx].default_value=v
            else: links.new(v,node.inputs[idx])
        return node.outputs[0]
    def color_mix(op, a, b):
        node = nodes.new('ShaderNodeMixRGB')
        node.blend_type=op
        node.inputs[0].default_value=1
        for idx,v in enumerate((a,b),1):
            if isinstance(v,tuple): node.inputs[idx].default_value=(*v,1)
            else: links.new(v,node.inputs[idx])
        return node.outputs[0]

    edge = nodes.new("ShaderNodeBevel")
    edge.inputs["Radius"].default_value = .27
    edge.samples = 4
    def cosine(direction):
        dot = nodes.new("ShaderNodeVectorMath")
        dot.operation='DOT_PRODUCT'
        links.new(edge.outputs[0],dot.inputs[0])
        dot.inputs[1].default_value=direction.normalized()
        return math_op('MAXIMUM',dot.outputs[1],0)

    studio=[((.70,-.35,1),.75,.60), ((.82,-.10,-1),.21,.18),
            ((-1,-.88,.05),.43,.24), ((-.36,.66,1),.28,.40), ((-.52,-.05,.87),.04,.75), ((-.52,-.48,-.70),.03,.35)]
    diffuse=.31
    highlights=.0
    for pos, strength, shine in studio:
        direct=Vector(pos).normalized()
        diffuse=math_op('ADD',diffuse,math_op('MULTIPLY',cosine(direct),strength))
        gloss=math_op('POWER',cosine(direct+cam_dir),5/rough**2)
        highlights=math_op('ADD',highlights,math_op('MULTIPLY',gloss,shine*metal))

    geom=nodes.new('ShaderNodeNewGeometry')
    axis=nodes.new('ShaderNodeSeparateXYZ')
    links.new(geom.outputs['Position'], axis.inputs[0])
    gradient=math_op('ADD',1.06,math_op('MULTIPLY',axis.outputs['Z'],.008))
    diffuse=math_op('MULTIPLY',gradient,diffuse)
    base=color_mix('MULTIPLY',color,diffuse)
    combined=color_mix('ADD',base,highlights)
    rim=math_op('POWER',math_op('SUBTRACT',1,cosine(cam_dir)),4)
    combined=color_mix('ADD',combined,math_op('MULTIPLY',rim,.23))
    ao = nodes.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value=22
    ao.samples=8
    shade=math_op('ADD',.18,math_op('MULTIPLY',ao.outputs['AO'],.82))
    final=color_mix('MULTIPLY',combined,shade)
    em=nodes.new('ShaderNodeEmission')
    links.new(final,em.inputs[0])
    links.new(em.outputs[0],nodes.get('Material Output').inputs[0])
    return m

plate = material('Cool aluminium', (.28,.38,.46), .59, .32)
barrel = material('Teal barrel', (.007,.139,.16), .43, .27)
cut = material('Section', (.09,.47,.49), .38, .37)
plunger = material('Warm plunger', (.615,.305,.075), .57, .31)
rod = material('Steel rod', (.23,.31,.39), .80, .23)
parts = {}
flip = Matrix(((0,0,1),(0,-1,0),(1,0,0)))
for name, mat, offset in [('cap',plate,66),('rear',plate,-88),('barrel',barrel,0),
                          ('plunger',plunger,0),('rod',rod,0)]:
    bpy.ops.wm.stl_import(filepath=str(source / (name+'.stl')))
    part = bpy.context.active_object
    part.name = name
    mesh = part.data
    mesh.transform(flip.to_4x4())
    mesh.update()
    part.location.x = offset
    mesh.materials.append(mat)
    parts[name] = part
    if name == 'barrel':
        mesh.materials.append(cut)
        bpy.ops.mesh.primitive_cube_add(size=1,location=(0,-100,0))
        knife=bpy.context.object
        knife.dimensions = (300,200,300)
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        mod = part.modifiers.new('Near half cut','BOOLEAN')
        mod.operation = 'DIFFERENCE'
        mod.solver = 'EXACT'
        mod.object = knife
        bpy.context.view_layer.objects.active = part
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(knife,do_unlink=True)
        mesh=part.data
        mesh.update()
        for f in mesh.polygons:
            if f.normal.y < -.99999 and abs(f.center.y) < .0001:
                f.material_index=1
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
    for f in bm.faces: f.smooth = True
    for e in bm.edges: e.smooth = e.calc_face_angle(math.pi)<.15
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

camera = bpy.data.cameras.new("Orthographic")
camera.type = 'ORTHO'
eye = bpy.data.objects.new("View", camera)
scene.collection.objects.link(eye)
scene.camera = eye
q=(-cam_dir).to_track_quat('-Z','Y')
eye.rotation_euler=q.to_euler()
bpy.context.view_layer.update()
coords=[q.inverted()@(obj.matrix_world@v.co) for obj in parts.values() for v in obj.data.vertices]
x0,x1=min(p.x for p in coords),max(p.x for p in coords)
y0,y1=min(p.y for p in coords),max(p.y for p in coords)
camera.ortho_scale=max(x1-x0, (y1-y0)*scene.render.resolution_x/scene.render.resolution_y)*1.065
eye.location=q@Vector(((x0+x1)/2,(y0+y1)/2,425))
camera.clip_end=900
bpy.ops.render.render(write_still=True)
