"""Run in a dedicated background Blender 4.3 process. Only accepts preset choices."""
import bpy as b
import http.server, secrets, tempfile, pathlib, json

if not b.app.background:
    raise RuntimeError("Use blender --background --factory-startup --python blender-piston.py")
ORIGIN='https://yuubae96-rgb.github.io'
TOKEN=secrets.token_hex(6)
def render_movie(folder, angle, seconds, portrait):
    import bpy as b, mathutils as mu
    from math import pi,tau,sin,cos,sqrt,asin
    b.ops.wm.read_factory_settings(use_empty=True)
    s=b.context.scene
    s.render.engine='CYCLES'
    s.cycles.samples=6
    s.cycles.use_denoising=False
    s.cycles.max_bounces=1
    s.render.resolution_x=540
    s.render.resolution_y=960
    s.render.fps=24
    s.frame_end=48
    s.world=b.data.worlds.new('Studio')
    s.world.color=(.26,.33,.44)
    def mat(n,c,m=.65):
     a=b.data.materials.new(n);a.use_nodes=True
     p=a.node_tree.nodes.get('Principled BSDF').inputs
     p['Base Color'].default_value=(*c,1);p['Metallic'].default_value=m;p['Roughness'].default_value=.29
     return a
    steel=mat('Steel',(.58,.68,.77));black=mat('Graphite',(.028,.048,.072));gold=mat('Copper',(.95,.32,.044));blue=mat('Cylinder',(.028,.21,.33));bg=mat('Backdrop',(.009,.024,.047),0)
    def part(loc,size,m,p=None,axis=False):
     if len(size)==3:
      b.ops.mesh.primitive_cube_add(size=1,location=loc);o=b.context.object;o.dimensions=size;b.ops.object.transform_apply(location=False,rotation=False,scale=True)
     else:
      b.ops.mesh.primitive_cylinder_add(vertices=96,radius=size[0],depth=size[1],location=loc);o=b.context.object
      if axis:o.rotation_euler.x=pi/2
      for f in o.data.polygons:f.use_smooth=len(f.vertices)==4
     o.parent=p;o.data.materials.append(m)
     a=o.modifiers.new('Edge','BEVEL');a.width=min(.045,min(size)*.21);a.segments=3
     o.modifiers.new('Normals','WEIGHTED_NORMAL')
     return o
    def group(n):
     o=b.data.objects.new(n,None);s.collection.objects.link(o);return o
    P=group('Piston');R=group('Connecting rod');C=group('Crank')
    part((0,4,2),(40,.1,40),bg)
    for i in [-1,1]:
     part((i*1.125,0,4.27),(.26,1.48,4.16),blue)
     part((i*1.023,-.76,4.27),(.056,.05,4.16),steel)
     for j in range(8):part((i*1.34,0,4+j*.28),(.32,1.38,.115),blue)
    part((0,0,6.41),(2.91,1.65,.24),black)
    for i in [-1,1]:part((i*1.14,0,6.61),(.14,.18),steel)
    part((0,0,.2),(.965,1.28),steel,P)
    for z in [.36,.53,.7]:part((0,0,z),(.98,.075),black,P)
    for r,y,m in [(.3,-.935,black),(.21,-.96,gold),(.13,-.995,steel)]:part((0,y,0),(r,.1),m,P,True)
    for r,y,d,m in [(1.51,.6,.46,black),(1.42,.36,.055,steel),(1.33,.325,.05,blue),(.55,.28,.1,black)]:
     part((0,y,0),(r,d),m,C,True)
    for i in range(8):
     t=i*pi/4
     part((1.13*sin(t),.29,1.13*cos(t)),(.1,.1),steel,C,True)
    part((0,.09,.45),(.68,.3,1.18),gold,C)
    part((0,-.28,1.8),(.41,.36,3.6),gold,R)
    part((0,-.47,1.8),(.17,.04,2.44),black,R)
    for r,y,m in [(.48,-.28,gold),(.35,-.51,black),(.26,-.58,steel),(.12,-.65,black)]:part((0,y,0),(r,.28),m,R,True)
    for f in range(1,50):
     t=tau*(f-1)/48;x=1.06*sin(t);z=1.06*cos(t)
     P.location.z=z+sqrt(3.6**2-x*x);R.location=(x,0,z);R.rotation_euler.y=-asin(x/3.6);C.rotation_euler.y=t
     for o in [P,R,C]:
      for k in ['location','rotation_euler']:o.keyframe_insert(k,frame=f)
    def aim(o):o.rotation_euler=(mu.Vector((0,0,2.55))-o.location).to_track_quat('-Z','Y').to_euler()
    b.ops.object.camera_add(location=(angle,-24,6));s.camera=b.context.object;aim(s.camera);s.camera.data.type='ORTHO';s.camera.data.ortho_scale=11.3
    for pos,w,c in [((-4,-5,8),850,(1,.9,.78)),((4,-3,3),420,(.55,.75,1)),((1,2,7),900,(.6,.85,1))]:
     b.ops.object.light_add(type='AREA',location=pos);o=b.context.object;aim(o);o.data.energy=w;o.data.size=5;o.data.color=c
    s.frame_set(1)
    s.render.engine='BLENDER_WORKBENCH'
    s.display.shading.color_type='MATERIAL'
    s.display.shading.show_cavity=True
    s.display.shading.cavity_type='BOTH'
    s.display.shading.studio_light='paint.sl'
    s.display.render_aa='8'
    for m in b.data.materials:
        if m.use_nodes and m.node_tree.nodes.get('Principled BSDF'):
            m.diffuse_color=m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
    s.render.resolution_x,s.render.resolution_y=(720,1280) if portrait else (1280,720)
    s.camera.data.ortho_scale=11.3 if portrait else 18.3
    s.render.fps=48//seconds
    s.render.image_settings.file_format='FFMPEG'
    s.render.ffmpeg.format='MPEG4'
    s.render.ffmpeg.codec='H264'
    s.render.ffmpeg.constant_rate_factor='HIGH'
    s.render.filepath=str(folder/'piston.mp4')
    b.ops.render.render(animation=True)
    return next(folder.glob('*.mp4')).read_bytes()

class Handler(http.server.BaseHTTPRequestHandler):
    def valid(self):
        return self.headers.get('Origin')==ORIGIN and self.headers.get('Host')=='127.0.0.1:18763' and self.path=='/piston'
    def reply(self,status,data=b''):
        self.send_response(status)
        self.send_header('Access-Control-Allow-Origin',ORIGIN)
        self.send_header('Access-Control-Allow-Methods','POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers','Content-Type, X-Blender-Code')
        self.send_header('Access-Control-Allow-Private-Network','true')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Type','video/mp4' if status==200 else 'text/plain')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_OPTIONS(self):
        if self.valid(): self.reply(204)
        else: self.send_error(403)
    def do_POST(self):
        if not self.valid() or not secrets.compare_digest(self.headers.get('X-Blender-Code',''),TOKEN):
            return self.send_error(403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=256: raise ValueError()
            options=json.loads(self.rfile.read(size))
            angle={'front':0,'right':9,'left':-9}[options['view']]
            seconds={'1':1,'2':2,'3':3}[options['seconds']]
            portrait=options['portrait'] is True
        except (ValueError,TypeError,KeyError):
            return self.reply(400)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                data=render_movie(pathlib.Path(tmp),angle,seconds,portrait)
        except Exception:
            import traceback
            traceback.print_exc()
            return self.reply(500)
        self.reply(200,data)

with http.server.HTTPServer(('127.0.0.1',18763),Handler) as server:
    print('Blender 3D code:',TOKEN,flush=True)
    server.serve_forever()
