"""Hand-authored 60 mm relief. Reference landmarks are positions, never heights.

The reference is the original 1000 x 500 photograph, each coin 460 px across.
Heights and stroke widths use mm. Feather radii and bends use reference pixels.
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

P = json.loads((Path(__file__).resolve().parents[1] / 'parameters.json').read_text())
BASE, BACKGROUND, RADIUS = P['base_mm'], P['background_mm'], P['diameter_mm']/2
PPM = P['pixels_per_mm']
SIZE = int(P['diameter_mm'] * PPM) + 1
AXIS = np.linspace(-RADIUS, RADIUS, SIZE)
X, Y = np.meshgrid(AXIS, -AXIS)


def world(points):
    return [((a - 248.5) * RADIUS / 230, (249 - b) * RADIUS / 230) for a, b in points]


def mask(points):
    im = Image.new('L', (SIZE, SIZE))
    ImageDraw.Draw(im).polygon([((x + RADIUS) * PPM, (RADIUS - y) * PPM) for x, y in points], fill=255)
    return np.asarray(im) > 0


def polygon(points, bevel=.45):
    points=np.asarray(world(points))
    # Round hand-traced corners without introducing spline overshoot at feather tips.
    for _ in range(2):
        nxt=np.roll(points,-1,axis=0)
        points=np.stack((.85*points+.15*nxt,.15*points+.85*nxt),axis=1).reshape(-1,2)
    inside = mask(points)
    d = distance_transform_edt(inside) / PPM
    t = np.clip(d / bevel, 0, 1)
    return gaussian_filter(t * t * (3 - 2 * t), 1.45)


def stroke(points, width):
    """Smooth the centreline and restrict distance evaluation to its bounds."""
    from scipy.interpolate import CubicSpline
    path = np.asarray(world(points))
    if len(path) > 2:
        t = np.arange(len(path))
        path = CubicSpline(t, path, bc_type='natural')(np.linspace(0, t[-1], 5*t[-1]+1))
    x, y = path.T
    cols = slice(*AXIS.searchsorted([x.min()-2*width, x.max()+2*width]))
    rows = slice(*AXIS.searchsorted([-y.max()-2*width, -y.min()+2*width]))
    out = np.zeros_like(X)
    xx, yy = X[rows, cols], Y[rows, cols]
    d = np.full(xx.shape, np.inf)
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        dx, dy = bx-ax, by-ay
        t = np.clip(((xx-ax)*dx + (yy-ay)*dy)/(dx*dx+dy*dy), 0, 1)
        d = np.minimum(d, (xx-ax-t*dx)**2 + (yy-ay-t*dy)**2)
    out[rows, cols] = np.exp(-.5*d/(width/2.355)**2)
    return out


def mound(cx, cy, rx, ry):
    (cx, cy), (ex, ey) = world([(cx, cy), (cx + rx, cy + ry)])
    return np.exp(-.5 * (((X - cx) / (ex - cx)) ** 2 + ((Y - cy) / (ey - cy)) ** 2))


def portrait():
    """Project the open Blender surface, in coin coordinates (mm)."""
    import trimesh
    from scipy.interpolate import LinearNDInterpolator
    path = Path(__file__).resolve().parents[1] / 'source/portrait.ply'
    vertices = trimesh.load_mesh(path, process=False).vertices
    height = LinearNDInterpolator(vertices[:, :2], vertices[:, 2], fill_value=0)
    z = np.zeros_like(X)
    region = (X > -10) & (X < 17) & (Y > -9) & (Y < 18)
    z[region] = height(X[region], Y[region])
    face = polygon([(200,218),(228,163),(274,122),(319,129),(342,145),
                    (350,170),(351,192),(356,216),(354,233),(347,252),
                    (343,270),(335,283),(322,295),(298,295),(271,287),
                    (243,273),(216,252)], 1.05)
    return z*face


def obverse():
    neck = polygon([(191,233),(313,268),(322,300),(284,348),(189,308)])
    z = neck*(.71 + .66*mound(259,286,54,35)
              - .29*stroke([(222,267),(255,288),(296,300)],1.4))
    z = np.maximum(z, portrait())

    # Swept locks follow two sets of arcs from the part to the nape.
    cap = polygon([(147,271),(154,243),(149,210),(148,177),(160,143),
                   (182,117),(214,101),(253,90),(284,93),(313,103),
                   (336,124),(350,153),(356,187),(370,212),(355,209),
                   (341,176),(327,151),(306,138),(280,163),(249,202),
                   (222,232),(216,265),(199,291),(169,278)], .84)
    hair = 1.24 + 1.04*mound(236,163,76,75)
    for i in range(10):
        path = [(143+6*i,209+8*i),(165+7*i+4*np.sin(i*1.8),151+10*i),
                (206+8*i,112+7*i+3*np.sin(i*1.2)),(264+6*i,85+6*i)]
        hair -= (.31 if i%3 else .48)*stroke(path,.77)
    for i in range(3):
        hair -= .38*stroke([(278+5*i,91+11*i),(330-5*i,121+10*i),
                            (352-4*i,174+5*i),(365,210)],.79)
    z += cap*np.maximum(0, hair+.22-z)
    ear = polygon([(187,240),(195,225),(212,221),(226,230),(228,250),
                   (218,268),(205,268),(196,255)], .85)
    z = np.maximum(z, ear*(1.52+.71*mound(206,242,18,23)
                   -.62*stroke([(198,244),(201,235),(213,233),(216,245),(209,253)],1.1)))
    for i in range(4):
        z = np.maximum(z, 2.09*mound(188+(-1)**i*5,268+10*i,13,10))

    # Infant in profile. The sling covers the bottom of the head.
    baby = polygon([(100,327),(103,298),(121,275),(148,265),(177,268),
                    (198,281),(209,301),(211,311),(222,320),(217,326),
                    (220,334),(211,343),(150,371),(118,360)],.87)
    b = .73 + 1.36*mound(150,309,41,39) + 1.08*mound(195,320,19,21)
    for i in range(5):
        b -= .29*stroke([(127+11*i,267),(111+12*i,296),(129+11*i,337)],.74)
    b += .72*mound(214,320,6,5) + .4*mound(178,322,8,10)
    b += .41*mound(201,304,9,5)
    b -= .54*stroke([(192,310),(198,312),(205,310)],.84)
    b -= .31*stroke([(207,331),(218,329)],.76)
    b -= .38*mound(178,323,4,5)
    z = np.maximum(z, b*baby)

    wrap = polygon([(94,353),(152,336),(204,330),(270,308),(294,307),
                    (342,327),(381,358),(405,399),(381,423),(337,446),
                    (291,459),(239,462),(185,451),(130,421),(109,395)],.93)
    cloth = .72 + 1.02*mound(237,382,99,63)
    for path, width in [
        ([(101,353),(163,348),(225,332),(279,313)],1.65),
        ([(104,367),(155,376),(220,354),(287,315)],2.45),
        ([(112,387),(153,410),(215,385),(276,335),(306,321)],2.2),
        ([(154,438),(207,418),(269,360),(319,328)],2.65),
        ([(222,454),(250,410),(289,368),(334,338)],1.8),
        ([(265,456),(291,404),(347,343)],2.55),
        ([(296,459),(326,398),(362,353)],1.3)]:
        cloth += .49*stroke(path,width)
        cloth -= .37*stroke([(x,y+9) for x,y in path],.93)
    for i in range(5):
        cloth -= .31*stroke([(316+9*i,450),(337+10*i,406),(368+7*i,367)],.83)
    return gaussian_filter(z*(1-wrap) + cloth*wrap, 1.35)


def feather(start, tip, radius, bend, height):
    """Cambered vane with a bowed shaft, in reference image coordinates."""
    (ax, ay), (bx, by) = world([start, tip])
    dx, dy = bx-ax, by-ay
    length = np.hypot(dx, dy)
    scale = RADIUS/230
    pad = (radius+abs(bend))*scale
    cols = slice(*AXIS.searchsorted([min(ax,bx)-pad, max(ax,bx)+pad]))
    rows = slice(*AXIS.searchsorted([-max(ay,by)-pad, -min(ay,by)+pad]))
    x, y = X[rows,cols]-ax, Y[rows,cols]-ay
    t = np.clip((x*dx+y*dy)/length**2, 0, 1)
    arch = 4*t*(1-t)
    across = (y*dx-x*dy)/length - bend*scale*arch
    width = radius*scale*(1.22-.45*t)
    dome = np.sqrt(np.maximum(arch-(across/width)**2, 0))
    z = np.zeros_like(X)
    z[rows,cols] = height*dome**.78
    return z


def reverse():
    # Layer the flight feathers, then overlap the roots with shorter coverts.
    z = np.zeros_like(X)
    for i, tip in enumerate([(231,96),(253,83),(280,80),(310,85),
                             (336,95),(349,129),(351,162),(350,193)]):
        root = (277+5*i, 230+8*i)
        z = np.maximum(z, feather(root,tip,11+i*.43,-12+i*2,1.48))
    wing = polygon([(265,306),(267,250),(278,203),(274,166),
                    (302,165),(329,201),(336,243),(333,282),(313,309)],1.25)
    mantle = .84 + 1.09*mound(291,259,24,56)
    for i in range(7):
        y = 176+i*16
        mantle -= .46*stroke([(275,y+10),(300,y+19),(323,y+9),(340,y-7)],.94)
    z = np.maximum(z, mantle*wing)
    for i in range(5):
        z = np.maximum(z, feather((275,285-16*i),(315,252-19*i),11,-6,2.06))

    for i in range(5):
        z = np.maximum(z, feather((301,311+i*3),(381+10*np.sin(i*.8),293+15*i),
                                   10,-2+i,1.41))
    tips = [(86,312),(105,316),(128,322),(153,327),(176,334),
            (200,334),(222,330),(244,321)]
    for i, tip in enumerate(tips):
        z = np.maximum(z, feather((196+14*i,369-5*i),tip,9.8,14-i,1.39))
    lower = polygon([(152,363),(215,351),(270,308),(307,325),(282,352),
                     (231,370),(180,375)],.87)
    underside = 1.12+.71*mound(254,336,49,29)
    for i in range(8):
        underside -= .4*stroke([(170+i*14,341-i*3),(195+i*14,374-i*3)],.91)
    z = np.maximum(z, lower*underside)

    body = polygon([(182,313),(184,301),(198,294),(210,284),(227,283),
                    (246,290),(266,289),(283,278),(305,279),(319,296),
                    (348,308),(349,330),(326,344),(295,341),(267,331),
                    (249,331),(222,316),(211,310),(194,307)],.74)
    breast = (.89 + 1.55*mound(280,310,47,24) + .91*mound(213,298,19,14)
              + .44*stroke([(193,299),(208,294),(220,293)],1.12)
              - .82*mound(208,299,3.9,3.9)
              - .42*stroke([(184,306),(197,303),(203,304)],.71))
    for i in range(3):
        breast -= .4*stroke([(219+i*10,312+i*4),(231+i*10,303+i*3),
                             (231+i*10,284+i*4)],.88)
    for i in range(4):
        breast -= .42*stroke([(272+i*12,289),(289+i*12,307),(315+i*12,315)],.96)
    z = np.maximum(z,body*breast)
    # Seventeen broad stars preserve the ring; pointed ends are supported tips.
    for cx,cy in star_centers():
        pts=[]
        for k in range(10):
            a = np.pi/2 + k*np.pi/5
            r = 9.0 if k%2==0 else 4.7
            pts.append((cx+r*np.cos(a),cy-r*np.sin(a)))
        z = np.maximum(z, .60*polygon(pts,.22))
    return gaussian_filter(z, 1.25)


def star_centers():
    landmarks=[(173,89),(138,108),(110,137),(94,169),(82,208),
               (82,248),(92,285),(385,151),(404,191),(413,238),
               (407,279),(338,371),(306,392),(263,401),(221,401),
               (184,392),(212,78)]
    return [(cx,cy) if cy>=370 else (248.5+.90*(cx-248.5),249+.90*(cy-249))
            for cx,cy in landmarks]


# Original monoline uppercase outlines: a stable font with deliberately open counters.
# Coordinates span x=0..1, y=0..1. Paths are swept with a round 0.75 mm stroke.
GLYPHS = {
 'A': [[(0,0),(.32,1),(.68,1),(1,0)],[(.11,.32),(.89,.32)]],
 'B': [[(0,0),(0,1),(.9,1),(1,.93),(1,.57),(.9,.50),(0,.50)],[(.9,.50),(1,.43),(1,.07),(.9,0),(0,0)]],
 'C': [[(1,.88),(.7,1),(.25,1),(0,.75),(0,.25),(.25,0),(.7,0),(1,.12)]],
 'D': [[(0,0),(0,1),(.55,1),(1,.75),(1,.25),(.55,0),(0,0)]],
 'E': [[(1,1),(0,1),(0,0),(1,0)],[(0,.5),(.8,.5)]],
 'F': [[(0,0),(0,1),(1,1)],[(0,.52),(.85,.52)]],
 'G': [[(1,.98),(.25,1),(0,.75),(0,.25),(.25,0),(1,0),(1,.32),(.55,.32)]],
 'I': [[(.5,0),(.5,1)]],
 'L': [[(0,1),(0,0),(1,0)]],
 'M': [[(0,0),(0,1),(.5,.48),(1,1),(1,0)]],
 'N': [[(0,0),(0,1),(1,0),(1,1)]],
 'O': [[(.25,0),(0,.25),(0,.75),(.25,1),(.75,1),(1,.75),(1,.25),(.75,0),(.25,0)]],
 'P': [[(0,0),(0,1),(.7,1),(1,.78),(1,.62),(.7,.43),(0,.43)]],
 'R': [[(0,0),(0,1),(.9,1),(1,.93),(1,.50),(.9,.43),(0,.43)],[(.55,.43),(1,0)]],
 'S': [[(1,.87),(.73,1),(.25,1),(0,.78),(.05,.61),(.9,.4),(1,.2),(.75,0),(.25,0),(0,.14)]],
 'T': [[(0,1),(1,1)],[(.5,1),(.5,0)]],
 'U': [[(0,1),(0,.22),(.25,0),(.75,0),(1,.22),(1,1)]],
 'V': [[(0,1),(.5,0),(1,1)]],
 'W': [[(0,1),(.2,0),(.5,.59),(.8,0),(1,1)]],
 'Y': [[(0,1),(.5,.5),(1,1)],[(.5,.5),(.5,0)]],
 '0': [[(.25,0),(0,.25),(0,.75),(.25,1),(.75,1),(1,.75),(1,.25),(.75,0),(.25,0)]],
 '2': [[(0,.8),(.25,1),(.75,1),(1,.8),(1,.65),(0,0),(1,0)]],
}


def lettering(side):
    """Return the text height field for one side."""
    im = Image.new('L',(SIZE,SIZE))
    draw = ImageDraw.Draw(im)

    def put(text, center=None, h=2.6, w=1.7, pitch=3.2, radius=None, start=None, end=None, bottom=False):
        advances=np.array([0 if c=='I' else w for c in text])
        positions=np.cumsum(advances)-advances/2+np.arange(len(text))*(pitch-w)
        positions-=(positions[0]-advances[0]/2+positions[-1]+advances[-1]/2)/2
        for i,ch in enumerate(text):
            if ch==' ':
                continue
            if radius is None:
                origin=np.array([center[0]+positions[i],center[1]])
                u,v=np.array([1.,0.]),np.array([0.,1.])
            else:
                a=np.deg2rad(start+(end-start)*i/(len(text)-1))
                origin=radius*np.array([np.cos(a),np.sin(a)])
                u=np.array([-np.sin(a),np.cos(a)]) if bottom else np.array([np.sin(a),-np.cos(a)])
                v=-origin/radius if bottom else origin/radius
            for p in GLYPHS[ch]:
                q=[origin+(x-.5)*w*u+(y-.5)*h*v for x,y in p]
                pixels=[((x+RADIUS)*PPM,(RADIUS-y)*PPM) for x,y in q]
                draw.line(pixels,fill=255,width=15,joint='curve')
                for px,py in pixels:
                    draw.ellipse((px-7,py-7,px+7,py+7),fill=255)
    if side=='obverse':
        put('LIBERTY',h=3.25,w=2.15,radius=25.95,start=139,end=41)
        for word,y in [('IN',11.6),('GOD',7.8),('WE',4),('TRUST',.2)]:
            put(word,(-20.2,y),h=2.34,w=2.38 if word=='WE' else 1.56,pitch=3.7 if word=='WE' else 2.69)
        put('2000',(18.9,-7.2),h=2.8,w=1.68,pitch=3.06)
    else:
        put('UNITED STATES OF AMERICA',h=3.1,w=1.9,radius=25.95,start=182,end=-2)
        put('ONE DOLLAR',h=3.1,w=1.95,radius=25.95,start=224,end=316,bottom=True)
        put('E',(-8.16,9.2),h=2.4,w=1.55)
        put('PLURIBUS',(-8.16,5.3),h=2.45,w=1.41,pitch=2.68)
        put('UNUM',(-8.16,1.4),h=2.45,w=1.46,pitch=2.86)
    inside=np.asarray(im)>0
    # A small edge bevel retains a broad flat crest and open counters.
    d=distance_transform_edt(inside)/PPM
    return .56*gaussian_filter(np.clip(d/.105,0,1), .85)


def surface(side):
    z = obverse() if side=='obverse' else reverse()
    text=lettering(side)
    # Text lives on clean background. Do not blur either it or the finished face.
    z=np.maximum(z,text)
    r=np.hypot(X,Y)
    rim=.96*np.clip((r-28.55)/.35,0,1)-.20*np.clip((r-29.7)/.3,0,1)
    z=np.where(r>28.55,rim,z)
    return BASE+BACKGROUND+z


def sample(field,x,y):
    return map_coordinates(field,[(RADIUS-y)*PPM,(x+RADIUS)*PPM],order=1,mode='nearest')
