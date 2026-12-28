"""Small offline orthographic renderer for concept models.

Coordinates are relative layout units, never measured dimensions. Geometry is
constructed from finite analytic solids. A second depth buffer sees the same
scene from the area light. No asset library, external textures or network I/O.
"""
from __future__ import annotations

from math import ceil, cos, sin, radians
import numpy as np
from PIL import Image, ImageColor, ImageFilter

F = np.float32


def unit(v):
    v = np.asarray(v, F)
    return v / np.linalg.norm(v)


def frame(eye):
    eye = unit(eye)
    right = unit([-eye[1], eye[0], 0])
    return np.stack((right, np.cross(right, eye), eye))


SUN = unit([-.46, -.54, .83])
# metallic reflectivity, clear coat, roughness
FINISH = {"matte": (.08, .18, .77), "metal": (.93, .62, .24),
          "alloy": (.58, .48, .39), "dark": (.18, .38, .41),
          "enamel": (.33, .71, .32), "cut": (.36, .20, .68),
          "weave": (.21, .18, .73), "glass": (.4, .85, .19),
          "light": (.06, .41, .2), "foam": (.03, .1, .92)}


class Model:
    """Only optional callout names are visible in the final image."""
    def __init__(self, eye=(.58, -1, .51)):
        self.eye = eye
        self.parts = []
        self.labels = {}

    def tag(self, key, name, detail=""):
        self.labels[key] = (name, detail)

    def box(self, x, y, z, w, d, h, color, finish="matte", tag="", *, bevel=.52,
            radius=0, angle=0, notch=None):
        """z is the lower face. A notch opens the front right corner from (u,v)."""
        a = radians(angle)
        rot = np.array([[cos(a), sin(a), 0], [-sin(a), cos(a), 0], [0, 0, 1]], F)
        half = np.array([w/2, d/2, h/2], F)
        if radius and notch is not None:
            raise ValueError("Specify either rounded corners or a cutout")
        if radius and not 0 < radius < min(w, d)/2:
            raise ValueError("Corner radius is outside the part")
        self._part((x, y, z+h/2), half, color, finish, tag, bevel, rot,
                   ("box", radius, notch))

    def post(self, x, y, z, r, h, color, finish="metal", tag="", *, axis=2,
             bore=0, cut=False, bevel=.38):
        """Cylinder with origin on the low end. Optionally remove a coaxial core and quadrant."""
        if not 0 <= bore < r or axis not in (0, 1, 2):
            raise ValueError("Invalid cylinder")
        center = [x,y,z]
        center[axis] += h/2
        rot = np.roll(np.eye(3, dtype=F), 2-axis, axis=0)
        if cut and axis==2:
            # Open a vertical sleeve toward the same front-right corner as a box.
            rot[:2]*=-1
        elif cut and axis==1:
            rot[0]*=-1
        self._part(center, (r,r,h/2), color, finish, tag, min(bevel,(r-bore)*.33),
                   rot, ("post", bore, cut))

    def _part(self, center, half, color, finish, tag, bevel, rot, shape):
        if min(half) <= 0 or finish not in FINISH:
            raise ValueError("Invalid part dimensions or finish")
        self.parts.append((np.asarray(center,F), np.asarray(half,F), rot, shape,
                           min(bevel,min(half)*.78), ImageColor.getrgb(color)[:3], finish, tag))


def smooth(values, radius):
    alpha = Image.fromarray(np.uint8(np.clip(values*255,0,255)))
    return np.asarray(alpha.filter(ImageFilter.GaussianBlur(radius)), F)/255


class View:
    """Rays run from positive depth towards negative depth, with nearest-hit visibility."""
    def __init__(self, model, eye, width, height, pad, lighting=False):
        self.basis = frame(eye)
        lows, highs = [], []
        for center, half, rot, *_ in model.parts:
            mid = self.basis @ center
            extent = abs(self.basis @ rot.T) @ half
            lows.append(mid-extent)
            highs.append(mid+extent)
        lo, hi = np.min(lows,0), np.max(highs,0)
        self.scale = float(min((width-2*pad)/(hi[0]-lo[0]), (height-2*pad)/(hi[1]-lo[1])))
        self.offset = np.array((width/2, height/2), F)-self.scale*((lo+hi)/2)[:2]
        self.depth = np.full((height,width), -1.e5, F)
        self.lighting = lighting
        if not lighting:
            self.ids = np.zeros((height,width), np.int32)
            self.normal = np.zeros((height,width,3), F)
            self.section = np.zeros((height,width), bool)
        for i,part in enumerate(model.parts, 1):
            self._draw(i,*part[:5])

    def _draw(self, index, center, half, rot, shape, bevel):
        r, v, e = self.basis @ rot.T
        x,y,t = self.basis @ center
        a,b = abs(self.basis[:2] @ rot.T) @ half
        s = self.scale
        cx,cy = self.offset
        height,width = self.depth.shape
        i,j = max(0,int(cx+s*(x-a))),max(0,int(cy+s*(y-b)))
        u = (np.arange(i,min(width,ceil(cx+s*(x+a))),dtype=F)-cx)/s-x
        w = (np.arange(j,min(height,ceil(cy+s*(y+b))),dtype=F)[:,None]-cy)/s-y
        if not len(u) or not len(w):
            return
        region = np.s_[j:j+len(w),i:i+len(u)]
        p = [u*r[k]+w*v[k] for k in range(3)]
        # Avoid singular divisions for an exactly edge-on wall.
        e = np.where(abs(e)<1e-7, F(1e-7), e)
        z_front = (np.copysign(half[2],e[2])-p[2])/e[2]
        z_back = z_front - 2*half[2]/abs(e[2])
        mode, size, opening = shape
        cut = None
        if mode == "post":
            aa = e[0]**2+e[1]**2
            mid = -(p[0]*e[0]+p[1]*e[1])/aa
            sq = (p[0]*e[1]-p[1]*e[0])**2/aa
            radius = half[0]
            dr = np.sqrt(np.maximum(0,(radius*radius-sq)/aa))
            near = np.maximum(z_back,mid-dr)
            far = np.minimum(z_front,mid+dr)
            mask = (sq<=radius*radius)&(far>=near)
            if opening:
                # Cut quadrant x < 0, y > 0 in local cross section.
                k1,k2 = -p[0]/e[0],-p[1]/e[1]
                lower = np.maximum(k1 if e[0]<0 else -np.inf, k2 if e[1]>0 else -np.inf)
                upper = np.minimum(k1 if e[0]>0 else np.inf, k2 if e[1]<0 else np.inf)
            if size:
                delta = np.sqrt(np.maximum(0,(size*size-sq)/aa))
            z = far
            # Each subtraction can uncover the back of the other cut.
            for _ in range(2 if size and opening else 1):
                if size:
                    z = np.where((z>mid-delta)&(z<mid+delta),mid-delta,z)
                if opening:
                    z = np.where((z>lower)&(z<upper),lower,z)
            mask &= z>=near
            if opening and not self.lighting:
                cut = (z==lower)
        else:
            front = [(np.copysign(half[k],e[k])-p[k])/e[k] for k in (0,1)]
            back = [front[k]-2*half[k]/abs(e[k]) for k in (0,1)]
            z = np.minimum(np.minimum(*front),z_front)
            near = np.maximum(np.maximum(*back),z_back)
            if size:
                # Intersect the rounded vertical corners, rather than painting a faux radius.
                for ix,iy in ((1,1),(1,-1),(-1,1),(-1,-1)):
                    dx = p[0]-ix*(half[0]-size)
                    dy = p[1]-iy*(half[1]-size)
                    keep = (ix*(dx+z*e[0])>0)&(iy*(dy+z*e[1])>0)&(z>=near)
                    if not np.any(keep):
                        continue
                    aa = e[0]**2+e[1]**2
                    ax,ay = dx[keep],dy[keep]
                    mid = -(ax*e[0]+ay*e[1])/aa
                    disc = (size*size-(ax*e[1]-ay*e[0])**2/aa)/aa
                    entry = mid+np.sqrt(np.maximum(disc,0))
                    z[keep] = np.where((disc>=0)&(entry<=z[keep]+1e-4),entry,-1.e5)
            if opening is not None:
                # A notched sheet opens toward the camera (positive X, negative Y).
                if not (e[0]>0 and e[1]<0):
                    # General interval subtraction also works in the light's view.
                    lower,upper = -np.inf,np.inf
                    for k, sign in ((0,1),(1,-1)):
                        edge = (opening[k]-p[k])/e[k]
                        if sign*e[k]>0:
                            lower=np.maximum(lower,edge)
                        else:
                            upper=np.minimum(upper,edge)
                else:
                    lower=np.maximum((opening[0]-p[0])/e[0],(opening[1]-p[1])/e[1])
                    upper=np.inf
                cut = (z>lower)&(z<upper)
                z = np.where(cut,lower,z)
            mask = z>=near
        target = self.depth[region]
        mask &= (z+t)>target
        if not np.any(mask):
            return
        target[mask] = z[mask]+t
        if self.lighting:
            return
        coords = [p[k][mask]+e[k]*z[mask] for k in range(3)]
        x0,y0,z0 = coords
        n = [np.sign(q)*np.maximum(0,abs(q)-m+bevel) for q,m in zip(coords,half)]
        if mode == "post":
            distance = np.maximum(np.hypot(x0,y0),.00001)
            side = np.maximum(0,distance-half[0]+bevel)
            if size:
                side -= np.maximum(0,size-distance+bevel)
            n[0],n[1] = x0*side/distance,y0*side/distance
        elif size:
            dx,dy = (np.maximum(0,abs(coords[k])-half[k]+size) for k in (0,1))
            distance = np.maximum(np.hypot(dx,dy),.00001)
            side = np.maximum(0,distance-size+bevel)
            n[0],n[1] = np.sign(x0)*dx*side/distance,np.sign(y0)*dy*side/distance
        normal = np.stack(n,1)
        if cut is not None:
            which = cut[mask]
            if mode=="post":
                first = abs(x0[which])<abs(y0[which])
                sign = -1
            else:
                first = abs(x0[which]-opening[0])<abs(y0[which]-opening[1])
                sign = 1
            normal[which] = np.stack((sign*first, -sign*(~first), np.zeros(len(first))),1)
        normal /= np.maximum(np.sqrt((normal*normal).sum(1,keepdims=True)),1e-7)
        self.normal[region][mask] = normal @ rot
        self.ids[region][mask] = index
        self.section[region][mask] = cut[mask] if cut is not None else False

    def world(self,y,x,depth):
        uv=(np.stack((x,y),1).astype(F)-self.offset)/self.scale
        return uv @ self.basis[:2]+depth[:,None]*self.basis[2]

    def shadow(self,world,bias):
        proj=world @ self.basis.T
        ix,iy=np.rint(proj[:,:2]*self.scale+self.offset).astype(np.int32).T
        h,w=self.depth.shape
        inside=(ix>=0)&(ix<w)&(iy>=0)&(iy<h)
        return inside & (self.depth[np.clip(iy,0,h-1),np.clip(ix,0,w-1)]>proj[:,2]+bias)


def floor(view,light):
    """Project shadows onto the ground plane. Fade out at the illustration margins."""
    h,w=view.depth.shape
    right,down,eye=view.basis
    xi=(np.arange(w,dtype=F)-view.offset[0])/view.scale
    yi=(np.arange(h,dtype=F)-view.offset[1])/view.scale
    mask=np.zeros((h,w),F)
    for j in range(0,h,128):
        uv=xi[None,:,None]*right+yi[j:j+128,None,None]*down
        points=(uv-uv[:,:,2:3]/eye[2]*eye).reshape(-1,3)
        mask[j:j+128]=light.shadow(points,.03).reshape(-1,w)
    footprint=smooth(mask,w*.015)*.12+smooth(mask,w*.033)*.14
    fade_x=np.minimum(np.arange(w),np.arange(w)[::-1])/(.08*w)
    fade_y=np.minimum(np.arange(h),np.arange(h)[::-1])/(.08*h)
    fade=np.minimum(1,np.minimum(fade_x,fade_y[:,None])).astype(F)
    silhouette=(view.ids!=0)
    # Weight screen-space proximity by physical height, avoiding halos above the apparatus.
    y,x=np.nonzero(silhouette)
    altitude=view.world(y,x,view.depth[y,x])[:,2]
    foot=np.zeros_like(view.depth)
    foot[y,x]=np.exp(-np.maximum(0,altitude)*view.scale/(w*.07))
    contact=smooth(foot,w*.009)*.47+smooth(foot,w*.025)*.32
    return np.uint8(255-(fade*(footprint+contact))[:,:,None]*np.array((226,194,152),F))


def render(model, width=1450, height=1060):
    """Return the lit RGB view and a part-ID map for visibility-aware annotation."""
    view=View(model,model.eye,width,height,int(min(width,height)*.068))
    lamp=View(model,SUN,1500,1500,28,True)
    rgb=floor(view,lamp)
    y,x=np.nonzero(view.ids)
    depth=view.depth[y,x]
    n=view.normal[y,x]
    world=view.world(y,x,depth)
    occluders=np.zeros_like(view.depth)
    occluders[y,x]=lamp.shadow(world,.5/lamp.scale+.12)
    shadow=(.56*smooth(occluders,1.7)+.44*smooth(occluders,7))[y,x]
    nx,ny,ne=(n @ view.basis.T).T
    ambient=np.zeros(len(x),F)
    for rad in (.011,.037):
        px=max(1,int(rad*min(height,width)))
        d=px/view.scale
        for u,v in ((-1,0),(1,0),(0,1),(0,-1),(-1,-1),(-1,1),(1,-1),(1,1)):
            dz=view.depth[y+px*v,x+px*u]-depth
            dist=np.sqrt(d*d*(u*u+v*v)+dz*dz)
            dot=(d*(u*nx+v*ny)+ne*dz)/dist
            ambient+=np.maximum(dot-.05,0)*np.exp(-dist/14)
    ao=np.zeros_like(view.depth)
    ao[y,x]=np.minimum(.57,ambient*.15)
    indirect=1-smooth(ao,2.7)[y,x]
    keys=[part[6] for part in model.parts]
    pigments=np.asarray([(*p[5],*FINISH[p[6]]) for p in model.parts],F)
    part=view.ids[y,x]-1
    colors=pigments[part]
    base=colors[:,:3]
    metal,coat,rough=colors[:,3:].T
    key=np.maximum(0,n @ SUN)*(1-shadow)
    eye=view.basis[2]
    ray=2*ne[:,None]*n-eye
    a,b,c=world.T
    # Broad window and two strip lights reflected by curved surfaces.
    rx,ry,rz=ray.T
    sx=rx+.0026*a-.0018*b
    sz=rz+.0019*c-.003*b
    strip=.75*np.exp(-((sx+.41)/(.078+.19*rough))**2)
    strip+=.84*np.exp(-((sz-.73)/(.07+.12*rough))**2)
    strip+=.27*np.exp(-((ry-.26+.003*a)/.14)**2)
    halfway=unit(SUN+eye)
    specular=np.maximum(n @ halfway,0)**(12+75*(1-rough))
    rim=(1-np.clip(ne,0,1))**3
    grain=np.random.default_rng(218).standard_normal(len(y),dtype=F)
    gain=.65+.165*n[:,2]+.33*key-.00115*a+.0005*b+.0006*c
    gain*=1-.20*shadow
    gain+=metal*(.036*np.sin((c+b)*.14)+grain*.009)
    reflection=(strip*(metal*.40+coat*.13)+coat*(specular*.81*(1-shadow)+rim*.48))
    lit=(base*gain[:,None]+reflection[:,None]*np.array((225,236,250),F))*indirect[:,None]
    lit=np.minimum(lit,216)+39*(1-np.exp(-np.maximum(0,lit-216)/48))
    # Material cues are decorative. No simulated texture represents measured morphology.
    for kind in ("weave","foam","glass","light"):
        ids=[i for i,k in enumerate(keys) if k==kind]
        if not ids:
            continue
        m=np.isin(part,ids)
        if kind=="glass":
            streak=np.exp(-((a[m]+.36*c[m]+.19*b[m])/22)**2)
            lit[m]=base[m]*(.6+.6*indirect[m,None])+streak[:,None]*np.array([29,61,76])
        elif kind=="light":
            lit[m]=.15*lit[m]+.85*base[m]
        elif kind=="weave":
            weave=np.sin((a[m]+b[m])*2.55)*np.sin((a[m]-b[m]+c[m])*2.55)
            lit[m]*=(1+.18*weave+.024*grain[m])[:,None]
        else:
            lit[m]*=(1+.072*grain[m])[:,None]
    cut=view.section[y,x]
    if cut.any():
        hatch=(np.mod(x[cut]+y[cut],max(10,int(width/82)))<3)
        lit[cut]=lit[cut]*.80+46-hatch[:,None]*39
    rgb[y,x]=np.uint8(np.clip(lit,0,255))
    return Image.fromarray(rgb),view.ids
