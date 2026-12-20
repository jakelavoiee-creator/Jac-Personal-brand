import cv2, numpy as np, sys, os
from PIL import Image, ImageDraw, ImageFont

D = os.path.dirname(os.path.abspath(__file__))
BEBAS = f'{D}/fonts/Bebas.ttf'
LOGO_FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

# Old headline block quads: TL, TR, BR, BL (TOO-top / FIVE-bottom, line-2 width)
Q = {
 'IMG_7989': [(834,935),(1262,1050),(1262,1225),(826,1137)],
 'IMG_7992': [(644,1463),(1151,1380),(1154,1549),(656,1642)],
 'IMG_7994': [(529,1060),(1006,1082),(1004,1249),(532,1222)],
 'IMG_7995': [(548,1059),(880,1066),(880,1223),(548,1206)],
 'IMG_7996': [(540,1025),(1049,1070),(1044,1235),(534,1187)],
 'IMG_8003': [(839,1098),(1384,1110),(1377,1299),(849,1292)],
 'IMG_8005': [(694,1081),(1201,1114),(1204,1250),(702,1255)],
 'IMG_8006': [(702,1499),(1252,1488),(1243,1643),(705,1684)],
}
# Visibility clip: keep the side of line (p1->p2) where sign matches 'keep'
CLIP = {
 'IMG_7989': ((1252,990),(1226,1240),'left'),
 'IMG_7995': ((526,1040),(556,1240),'right'),
}

def text_img(txt, font, stroke=0):
    bb = font.getbbox(txt, stroke_width=stroke)
    w, h = bb[2]-bb[0], bb[3]-bb[1]
    im = Image.new('L', (w+4, h+4), 0)
    ImageDraw.Draw(im).text((2-bb[0], 2-bb[1]), txt, font=font, fill=255, stroke_width=stroke, stroke_fill=255)
    return im

def build_canvas(Wc, Hc_block, logo=True):
    """White-on-black print layout. Block spans y in [0,Hc_block]; logo below."""
    ext = int(Wc*0.75)
    M = 400
    can = Image.new('L', (Wc, M+Hc_block+ext), 0)
    # Line B: ONE OF NONE, fills width
    fB = ImageFont.truetype(BEBAS, 400)
    B = text_img('ONE OF NONE', fB, stroke=6)
    B = B.resize((Wc, int(B.height*Wc/B.width)), Image.LANCZOS)
    hB = B.height
    fA = ImageFont.truetype(BEBAS, 200)
    A = text_img('RULE NO. 1, NEVER BE NUMBER 2.', fA, stroke=2)
    wA = int(Wc*0.976); A = A.resize((wA, int(A.height*wA/A.width)), Image.LANCZOS)
    # target proportions from reference: hA=0.37hB, gap=0.29hB (use measured, keep font aspect)
    gap = int(0.29*hB)
    content_h = A.height + gap + hB
    y0 = M + (Hc_block - content_h)//2
    can.paste(A, ((Wc-wA)//2, y0))
    can.paste(B, (0, y0+A.height+gap))
    bottom = y0+content_h
    if logo:
        fL = ImageFont.truetype(LOGO_FONT, 200)
        L = text_img('AURA', fL)
        wL = int(Wc*0.17); L = L.resize((wL, int(L.height*wL/L.width)), Image.LANCZOS)
        can.paste(L, ((Wc-wL)//2, bottom + int(0.62*Wc)))
    return np.asarray(can).astype(np.float32)/255.

def old_print_mask(img, quad, H):
    """Mask of old light print in the region: block + caption below."""
    q = np.array(quad, np.float32)
    TL,TR,BR,BL = q
    down = ((BL-TL)+(BR-TR))/2
    poly = np.array([TL-down*0.25+(TL-TR)*0.06, TR-down*0.25+(TR-TL)*0.12,
                     BR+down*0.75+(TR-TL)*0.12, BL+down*0.75+(TL-TR)*0.06], np.int32)
    roi = np.zeros(img.shape[:2], np.uint8); cv2.fillPoly(roi, [poly], 255)
    L = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)[:,:,0].astype(np.float32)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (45,45))
    bg = cv2.morphologyEx(L, cv2.MORPH_OPEN, k)
    bg = cv2.GaussianBlur(bg, (0,0), 6)
    th = L - bg
    vals = th[roi>0]
    thr = max(9, np.percentile(vals, 99)*0.18)
    m = ((th > thr) & (roi>0)).astype(np.uint8)*255
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2,2),np.uint8))
    return m, roi, bg

def color_field(img, mask, sig):
    f = img.astype(np.float32); w = (mask>0).astype(np.float32)
    num = cv2.GaussianBlur(f*w[...,None], (0,0), sig); den = cv2.GaussianBlur(w, (0,0), sig)
    return num/np.maximum(den[...,None],1e-6), den

def process(name, logo=True, out_dir='out'):
    img = cv2.imread(f'{D}/norm/{name}.jpg')
    H, W = img.shape[:2]
    quad = Q[name]
    m, roi, bg = old_print_mask(img, quad, H)
    # erase old print
    md = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))
    md = cv2.morphologyEx(md, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(21,21)))
    erased = cv2.inpaint(img, md, 11, cv2.INPAINT_TELEA)
    # smooth inpaint seams slightly with fabric-noise-preserving blend
    soft = cv2.GaussianBlur(md.astype(np.float32)/255, (0,0), 2)[...,None]
    bl = cv2.GaussianBlur(erased, (0,0), 2.5)
    erased = (erased*(1-soft*0.5) + bl*(soft*0.5)).astype(np.float32)
    # print colour/brightness field (follows lighting of the original ink)
    core = cv2.erode(m, np.ones((3,3),np.uint8))
    c1, d1 = color_field(img, core, 35)
    c2, d2 = color_field(img, core, 180)
    wmix = np.clip(d1/0.02, 0, 1)[...,None]
    col = c1*wmix + c2*(1-wmix)
    # for the logo region far from the print, scale by local fabric brightness ratio
    # geometry
    q = np.array(quad, np.float32)
    topw = (np.linalg.norm(q[1]-q[0])+np.linalg.norm(q[2]-q[3]))/2
    sideh = (np.linalg.norm(q[3]-q[0])+np.linalg.norm(q[2]-q[1]))/2
    Wc = 2200; Hc = int(Wc*sideh/topw)
    can = build_canvas(Wc, Hc, logo)
    src = np.float32([[0,400],[Wc,400],[Wc,400+Hc],[0,400+Hc]])
    Hm = cv2.getPerspectiveTransform(src, q)
    a = cv2.warpPerspective(can, Hm, (W,H), flags=cv2.INTER_AREA if False else cv2.INTER_LINEAR)
    # supersample-ish AA
    a = cv2.GaussianBlur(a, (0,0), 0.7)
    # distressed print texture: low-freq + crackle noise
    rng = np.random.default_rng(7)
    n1 = cv2.GaussianBlur(rng.random((H,W)).astype(np.float32),(0,0),1.2)
    n2 = cv2.GaussianBlur(rng.random((H,W)).astype(np.float32),(0,0),6)
    n1 = (n1-n1.mean())/n1.std(); n2=(n2-n2.mean())/n2.std()
    tex = np.clip(1 - 0.06*np.abs(n1) - 0.04*n2, 0.7, 1.05)
    a = np.clip(a*tex*0.97, 0, 1)
    if name in CLIP:
        (x1,y1),(x2,y2),keep = CLIP[name]
        yy, xx = np.mgrid[0:H,0:W]
        s = (x2-x1)*(yy-y1) - (y2-y1)*(xx-x1)  # >0 => left of downward line (for x)
        side = (s>0) if keep=='left' else (s<0)
        cm = cv2.GaussianBlur(side.astype(np.float32),(0,0),2.5)
        a *= cm
    # brightness: ink colour field, but keep shading from fabric folds (ratio of local bg to its smooth version)
    Lb = cv2.GaussianBlur(cv2.cvtColor(erased.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32),(0,0),3)
    Ls = cv2.GaussianBlur(Lb,(0,0),40)
    shade = np.clip((Lb+8)/(Ls+8), 0.75, 1.25)[...,None]
    ink = np.clip(col*shade, 0, 255)
    a3 = a[...,None]
    out = erased*(1-a3) + ink*a3
    # match grain
    g = rng.normal(0, 1.6, (H,W,1)).astype(np.float32)
    out = np.clip(out + g*a3, 0, 255).astype(np.uint8)
    os.makedirs(f'{D}/{out_dir}', exist_ok=True)
    cv2.imwrite(f'{D}/{out_dir}/{name}_AURA.jpg', out, [cv2.IMWRITE_JPEG_QUALITY, 95])
    cv2.imwrite(f'{D}/{out_dir}/{name}_mask.png', md)
    cv2.imwrite(f'{D}/{out_dir}/{name}_erased.jpg', erased.astype(np.uint8))
    return out

if __name__ == '__main__':
    names = sys.argv[1:] or list(Q)
    for n in names:
        process(n); print('done', n)
