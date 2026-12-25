"""Chibi Tsumii, digambar sebagai garis vektor lewat kode ini, tanpa pembuat gambar AI.

Setiap bagian berdiri sendiri supaya raut dan gerakannya bisa diganti. Jalankan sesudah mengubah gambarnya:
    pip install resvg_py
    python -m alat.gambar_chibi
Hasilnya web/chibi.webp (lembar gambar) dan web/chibi.json (letak tiap bagian).
"""
import io
import json
from pathlib import Path

from PIL import Image

AKAR = Path(__file__).resolve().parent.parent
G="#2b2145"; R,R2,R3="#433f73","#322e5b","#7772b8"; K,K2="#ffe3d3","#f6bfae"; J,J2,J3="#34324a","#26243a","#35a3a0"; P,P2="#fbf8ff","#d6d0ec"
def path(d,isi="none",w=5,garis=G,x=""): return f'<path d="{d}" fill="{isi}" stroke="{garis}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {x}/>'
def g(isi,t): return f'<g transform="{t}">{isi}</g>'
def cermin(d_kiri): return g(d_kiri,"translate(400 0) scale(-1 1)")
def rambut_belakang(ay=0):
    d=f"M200 58C118 56 74 116 76 200C77 262 66 306 {38+ay} 344C62 344 78 338 88 326C88 352 80 372 {62+ay} 390C90 388 108 374 118 354C122 374 120 390 {112+ay} 406C138 398 152 380 158 358L242 358C248 380 262 398 {288+ay} 406C280 390 278 374 282 354C292 374 310 388 {338+ay} 390C320 372 312 352 312 326C322 338 338 344 {362+ay} 344C334 306 323 262 324 200C326 116 282 56 200 58Z"
    dalam=path(f"M118 354C108 310 112 270 122 240M282 354C292 310 288 270 278 240M88 326C94 306 98 290 99 270M312 326C306 306 302 290 301 270",w=3.2)
    return path(d,R2)+dalam
def kaki(x,y,a=0,b=0,jauh=False):
    k=K2 if jauh else K
    betis=path("M-11 28L-10 56L11 56L12 28",k)+path("M-12 48C-14 62 -14 70 -14 74C-14 80 26 80 27 73C27 64 14 62 12 48Z","#4a4668" if jauh else "#5a5580")+path("M-14 74C0 79 14 79 27 73",w=3.4,garis="#fbf8ff" if not jauh else "#bdb6da")
    paha=path("M-12 -8L-11 32C-6 36 8 36 12 32L13 -8Z",k)
    return g(g(betis,f"rotate({b} 0 30)")+paha,f"translate({x} {y}) rotate({a})")
def badan(dx=0):
    s=path("M148 366C146 378 150 392 156 396L196 396L200 386L204 396L244 396C250 392 254 378 252 366Z","#4b4777")
    d=path("M168 280C150 292 142 330 138 368C170 380 230 380 262 368C258 330 250 292 232 280Z",J)
    d+=f'<path d="M150 352C190 364 230 362 260 354L262 368C230 380 170 380 138 368Z" fill="{J2}"/>'
    k=path(f"M{180+dx} 282L{188+dx} 340L{200+dx} 350L{212+dx} 340L{220+dx} 282Z",P,3.4)+path(f"M{196+dx} 296L{204+dx} 296L{208+dx} 326L{200+dx} 336L{192+dx} 326Z","#4b4777",3)
    k+=path(f"M{200+dx} 350L{200+dx} 374",w=3.4)
    kap=path(f"M162 288C168 272 184 268 {200+dx*.5} 288C{216+dx*.5} 268 232 272 238 288C230 306 214 304 {204+dx} 296L{196+dx} 296C186 304 170 306 162 288Z",J3,4)
    return s+d+path("M168 280C150 292 142 330 138 368C170 380 230 380 262 368C258 330 250 292 232 280Z")+k+kap
def lengan(x,y,a=0,jauh=False):
    t=path("M-9 44C-10 56 12 58 11 44Z",K,4)+path("M-13 0C-22 18 -22 36 -17 48C-6 54 10 54 18 48C20 32 16 12 10 -4Z",J2 if jauh else J)+path("M-18 40C-6 47 10 47 19 40",w=4,garis=J3)
    return g(t,f"translate({x} {y}) rotate({a})")
def mata(x,raut,arah,lx=0,ly=0):
    s=arah   # -1 kiri, 1 kanan
    if raut in("tutup","tertawa","tidur"):
        l=-13 if raut=="tertawa" else 9
        return path(f"M{x-22} {208}Q{x} {208+l*2} {x+22} 208",w=6.5)
    atas={"netral":176,"kesal":183,"malu":184,"kaget":170,"senyum":178,"khawatir":178,"ngantuk":197}[raut]; m={"kesal":7*s*-1,"malu":3*s,"netral":-2*s,"khawatir":3*s}.get(raut,0)
    id=f"m{x}{raut}".replace(".","_").replace("-","n"); bentuk=f"M{x-21} {atas+10+m}C{x-14} {atas-3+m} {x+14} {atas-3-m} {x+21} {atas+10-m}C{x+23} 214 {x+13} 232 {x} 232C{x-13} 232 {x-23} 214 {x-21} {atas+10+m}Z"
    ir=13 if raut=="kaget" else 17; ix,iy=x+lx,206+ly
    o=f'<clipPath id="{id}"><path d="{bentuk}"/></clipPath><g clip-path="url(#{id})"><rect x="{x-30}" y="160" width="60" height="80" fill="#fffdfa"/><ellipse cx="{ix}" cy="{iy}" rx="{ir}" ry="{ir*1.5}" fill="#c9761b"/><ellipse cx="{ix}" cy="{iy+11}" rx="{ir*.86}" ry="{ir*.9}" fill="#ffc34a"/><ellipse cx="{ix}" cy="{iy-1}" rx="{ir*.42}" ry="{ir*.72}" fill="#4a2413"/><path d="M{x-30} {atas-8}h60v18q-30 -8 -60 0z" fill="{G}" opacity=".35"/><circle cx="{ix-6}" cy="{iy-11}" r="6" fill="#fff"/><circle cx="{ix+7}" cy="{iy+10}" r="3" fill="#fff"/></g>'
    o+=path(f"M{x-23} {atas+14+m}C{x-14} {atas-4+m} {x+14} {atas-4-m} {x+23} {atas+14-m}",w=8)+path(f"M{x+s*22} {atas+13-m*s}l{s*8} -5",w=5)+path(f"M{x-9} 233Q{x} 236 {x+9} 233",w=3)
    return o
def alis(raut,dx):
    b={"netral":(4,0),"kesal":(11,3),"malu":(-7,-1),"kaget":(-3,-10),"senyum":(-3,-4),"tertawa":(-4,-6),"tutup":(2,0),"tidur":(-4,2),"khawatir":(-12,-2),"ngantuk":(-3,2)}[raut]
    return "".join(path(f"M{200+s*61+dx} {162-b[0]*.5+b[1]}Q{200+s*44+dx} {156+b[1]} {200+s*28+dx} {162+b[0]*.6+b[1]}",w=5) for s in(-1,1))
def mulut(nama):
    if nama == "buka":          # dipakai saat bicara; tingginya diatur oleh keras suara
        return path("M187 242Q200 238 213 242Q212 262 200 262Q188 262 187 242Z", "#a63a4a", 3.8) + '<path d="M193 258Q200 250 207 258Q204 262 200 262Q196 262 193 258Z" fill="#f28b93"/>'
    if nama == "tertawa":
        return path("M185 242Q200 238 215 242Q212 262 200 262Q188 262 185 242Z", "#a63a4a", 3.8) + '<path d="M192 258Q200 250 208 258Q204 262 200 262Q196 262 192 258Z" fill="#f28b93"/>'
    if nama == "kaget":
        return path("M192 243Q200 239 208 243Q208 255 200 255Q192 255 192 243Z", "#a63a4a", 3.8)
    return path({"netral": "M192 247Q200 245 208 248", "kesal": "M190 251Q200 240 210 251", "malu": "M190 247q5 -6 10 0q5 6 10 0", "senyum": "M189 243Q200 254 211 243",
                 "khawatir": "M191 250Q200 242 209 250", "ngantuk": "M193 249Q200 246 207 249", "tidur": "M194 248Q200 245 206 248"}[nama], w=4)


def pipi(raut):
    merah, m = {"malu": .95, "senyum": .55, "tertawa": .6, "kesal": .55}.get(raut, .32), ""
    for s in (-1, 1):
        cx = 200 + s * 55
        m += f'<ellipse cx="{cx}" cy="237" rx="17" ry="9" fill="#ff8f8f" opacity="{merah}"/>'
        if raut in ("malu", "kesal"):
            m += "".join(path(f"M{cx - 8 + i * 8} 241l4 -8", w=2.6, garis="#e0565f") for i in range(3))
    return m


def muka(raut):
    """Pipi, mata, dan alis; digambar di antara kulit wajah dan poni."""
    return pipi(raut) + mata(157, raut, -1) + mata(243, raut, 1) + alis(raut, 0)


WAJAH = path("M108 186C106 126 146 96 200 96C254 96 294 126 292 186C292 232 262 268 200 272C138 268 108 232 108 186Z", K)


def poni():
    m, p = "", 0
    bentuk=f"M200 56C126 54 84 104 86 188C88 226 84 262 74 288C94 280 108 262 112 238C116 214 118 196 122 166C122 176 125 184 131 190C135 174 143 156 154 142C160 158 171 172 186 181C187 164 192 150 201 138C205 152 212 165 223 174C225 160 230 149 237 140C249 154 260 170 268 189C275 182 278 174 279 166C284 196 284 216 288 238C292 262 306 280 326 288C316 262 312 226 314 188C316 104 274 54 200 56Z"
    m+=path(bentuk,R)
    m+=f'<path d="M106 150C112 122 132 104 154 98L150 112L166 100L166 114L184 98C178 120 158 134 148 138L146 128L132 146L130 134Z" fill="{R3}" opacity=".85"/><path d="M294 150C290 130 278 114 262 104L262 116L248 104L246 116C262 128 274 138 280 150L284 138Z" fill="{R3}" opacity=".85"/>'
    m+=path(f"M154 142C157 128 168 104 186 84M201 138C198 122 198 106 206 88M237 140C236 126 230 106 222 92",w=3)
    m+=path("M196 60C176 34 190 8 224 12C242 14 250 26 250 36C238 24 222 22 214 30C208 38 210 50 214 60Z",R,5)
    for i in(0,1): m+=g(path("M-17 0L17 0",w=11)+path("M-17 0L17 0",w=5.5,garis="#fff"),f"translate(258 {118+i*15}) rotate(-24)")
    b="".join(f'<ellipse cx="0" cy="-10" rx="7.5" ry="10" fill="#ff8fb0" stroke="{G}" stroke-width="3.4" transform="rotate({i*72})"/>' for i in range(5))+f'<circle r="5" fill="#ffd45e" stroke="{G}" stroke-width="2.6"/>'
    return m+g(b,f"translate({292} 158) rotate(8)")


def kaki_duduk():
    k = (path("M174 424C146 422 124 426 118 440L148 458C164 453 184 453 200 451L200 424Z", K) + path("M104 440C102 420 116 410 130 414C146 418 152 434 148 448C144 462 106 464 104 440Z", "#5a5580")
         + path("M113 440C112 428 120 421 129 424C139 427 142 436 140 445C137 453 114 454 113 440Z", "#8b84b8", 3))
    return k + cermin(k)


def kucing_dan_lengan():
    kucing = (path("M160 372C152 340 158 330 164 326L178 338C192 334 208 334 222 338L236 326C242 330 248 340 240 372C244 404 156 404 160 372Z", "#efe7ff")
              + path("M176 364q5 -5 10 0M214 364q5 -5 10 0M194 373q3 4 6 0q3 4 6 0", w=3.4) + '<ellipse cx="174" cy="375" rx="6" ry="3.5" fill="#ff8fb0"/><ellipse cx="226" cy="375" rx="6" ry="3.5" fill="#ff8fb0"/>')
    l = g(path("M12 74C22 76 28 66 22 58L8 58Z", K, 4) + path("M-4 -6C-26 14 -28 54 -8 72C0 80 12 80 14 72C18 64 14 56 8 52C2 40 4 22 14 6Z", J) + path("M12 77C20 70 18 58 8 52", w=4.5, garis=J3), "translate(154 306)")
    return kucing + l + cermin(l)


def rambut_rebah():
    k = path("M96 372C70 404 40 432 10 446C28 456 48 456 64 450C58 456 52 460 44 463L200 464L200 340Z", R2) + path("M96 400C88 424 78 440 64 450M112 420C106 440 98 454 88 463", w=3.2)
    return k + cermin(k) + f'<rect x="190" y="352" width="20" height="109" fill="{R2}"/>'


def lengan_rebah():
    k = path("M172 436C186 432 200 438 199 450C198 460 184 463 170 462Z", K, 4) + path("M84 450C80 432 98 420 126 422C150 424 172 430 178 440C182 452 180 460 174 463L104 463C92 463 86 460 84 450Z", J) + path("M174 434C183 442 183 454 175 463", w=4.5, garis=J3)
    return k + cermin(k)


RAUT = ("netral", "kesal", "malu", "senyum", "tertawa", "kaget", "khawatir", "ngantuk")
# nama: (gambar, titik pegangan). Titik pegangan jadi pusat putaran bagian itu.
BAGIAN = {
    "belakang": (rambut_belakang(), (200, 275)), "wajah": (WAJAH, (200, 272)), "poni": (poni(), (200, 272)), "badan": (badan(), (200, 382)),
    "lengan": (lengan(200, 200), (200, 200)), "lengan_jauh": (lengan(200, 200, jauh=True), (200, 200)), "kaki": (kaki(200, 200), (200, 200)), "kaki_jauh": (kaki(200, 200, jauh=True), (200, 200)),
    "kaki_duduk": (kaki_duduk(), (200, 461)), "kucing": (kucing_dan_lengan(), (200, 382)), "rambut_rebah": (rambut_rebah(), (200, 461)), "lengan_rebah": (lengan_rebah(), (200, 461)),
    **{f"muka_{n}": (muka(n), (200, 214)) for n in (*RAUT, "tutup")}, **{f"mulut_{n}": (mulut(n), (200, 243)) for n in (*RAUT, "buka", "tidur")},
}
BIDANG, SKALA = (-30, -10, 460, 500), .8       # bidang gambar tiap bagian, dan piksel per satuan


def susun():
    """Gambar tiap bagian, potong pinggirnya, lalu jejerkan jadi satu lembar."""
    import resvg_py
    jadi, x0, y0 = {}, BIDANG[0], BIDANG[1]
    for nama, (isi, pegang) in BAGIAN.items():
        kode = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {BIDANG[2]} {BIDANG[3]}" width="{BIDANG[2] * SKALA}" height="{BIDANG[3] * SKALA}">{isi}</svg>'
        im = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=kode)))).convert("RGBA")
        a, b, c, d = im.getbbox()
        kotak = (max(0, a - 2), max(0, b - 2), min(im.width, c + 2), min(im.height, d + 2))
        jadi[nama] = im.crop(kotak), kotak, pegang
    lembar, data, x, y, baris = Image.new("RGBA", (1024, 1400)), {}, 4, 4, 0
    for nama, (im, kotak, pegang) in sorted(jadi.items(), key=lambda i: -i[1][0].height):
        if x + im.width + 4 > lembar.width:
            x, y, baris = 4, y + baris + 8, 0
        lembar.paste(im, (x, y))
        data[nama] = [x, y, *im.size, round(kotak[0] / SKALA + x0 - pegang[0], 2), round(kotak[1] / SKALA + y0 - pegang[1], 2)]
        x, baris = x + im.width + 8, max(baris, im.height)
    lembar = lembar.crop((0, 0, lembar.width, y + baris + 4))
    lembar.save(AKAR / "web/chibi.webp", lossless=True, method=6, exact=True)
    (AKAR / "web/chibi.json").write_text("{\n" + ",\n".join(f'  "{n}": {json.dumps(v)}' for n, v in data.items()) + "\n}\n", "utf-8", newline="\n")
    return lembar


if __name__ == "__main__":
    print("lembar", susun().size)
