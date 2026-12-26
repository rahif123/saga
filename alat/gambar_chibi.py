"""Chibi Tsumii bergaya coretan tangan, digambar lewat kode ini tanpa pembuat gambar AI.

Tiap garis adalah sapuan kuas: tebal-tipis, meruncing di ujung, dan sedikit goyang. Semua bagian digambar
tiga kali dengan goyangan berbeda; kalau diputar bergantian, garisnya hidup seperti animasi gambar tangan.
Jalankan sesudah mengubah gambarnya:
    pip install resvg_py
    python -m alat.gambar_chibi
Hasilnya web/chibi.webp (lembar gambar) dan web/chibi.json (letak tiap bagian).
"""
import io
import json
import math
import random
import re
from pathlib import Path

from PIL import Image

AKAR = Path(__file__).resolve().parent.parent
TINTA, RAMBUT, RAMBUT2, KULIT, RONA = "#3b1626", "#625c97", "#4d4780", "#fffaf5", "#ffc9a8"
JAKET, TOSKA, KEMEJA, CELANA, SEPATU = "#454159", "#4fa8a3", "#fffaf5", "#6d6791", "#57507a"
goyangan = 0


# --- kuas --------------------------------------------------------------------
def goyang(x, y):
    """Geseran kecil yang mulus menurut tempat, jadi garis dan warnanya bergoyang bersama."""
    r = random.Random(goyangan * 7919 + 5)
    a, b, c, d = (r.uniform(0, 6.28) for _ in range(4))
    return (x + 1.3 * math.sin(y / 23 + a) + .8 * math.sin(x / 13 + y / 31 + b), y + 1.3 * math.sin(x / 25 + c) + .8 * math.sin(y / 14 - x / 29 + d))


def titik(d):
    """Ubah path SVG (M, L, C, Q dengan koordinat mutlak) menjadi titik-titik rapat."""
    hasil, kini = [], None
    for huruf, angka in re.findall(r"([MLCQ])([^MLCQ]*)", d):
        n = [float(v) for v in re.findall(r"-?\d+\.?\d*", angka)]
        p = list(zip(n[::2], n[1::2]))
        if huruf == "M":
            kini = p[0]
            hasil.append(kini)
            p, huruf = p[1:], "L"
        k = {"L": 1, "Q": 2, "C": 3}[huruf]
        for i in range(0, len(p), k):
            t = [kini, *p[i:i + k]]
            m = max(3, int(sum(math.dist(u, v) for u, v in zip(t, t[1:])) / 3))
            for j in range(1, m + 1):
                q, s = t, j / m
                while len(q) > 1:
                    q = [(u[0] + (v[0] - u[0]) * s, u[1] + (v[1] - u[1]) * s) for u, v in zip(q, q[1:])]
                hasil.append(q[0])
            kini = t[-1]
    return hasil


def isi(d, warna, x=""):
    return f'<path d="M{"L".join(f"{a:.1f} {b:.1f}" for a, b in (goyang(*p) for p in titik(d)))}Z" fill="{warna}" {x}/>'


def kuas(d, tebal=6., awal=.35, akhir=.25, warna=TINTA):
    """Satu sapuan. awal dan akhir: tebal di ujungnya dibanding tengahnya."""
    tebal *= .84
    p = [goyang(*q) for q in titik(d)]
    r = random.Random(f"{d}{goyangan}")
    f1, f2, n, kiri, kanan = r.uniform(0, 6.28), r.uniform(0, 6.28), len(p) - 1, [], []
    for i, (x, y) in enumerate(p):
        (ax, ay), (bx, by) = p[max(0, i - 1)], p[min(n, i + 1)]
        l, s = math.hypot(bx - ax, by - ay) or 1, i / n
        ujung = min(1, awal + (1 - awal) * min(1, s / .22) ** .7, akhir + (1 - akhir) * min(1, (1 - s) / .3) ** .7)
        w = tebal / 2 * ujung * (1 + .13 * math.sin(i / 7 + f1) + .07 * math.sin(i / 3 + f2))
        kiri.append((x - (by - ay) / l * w, y + (bx - ax) / l * w))
        kanan.append((x + (by - ay) / l * w, y - (bx - ax) / l * w))
    bulat = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{tebal / 2 * u * .97:.1f}" fill="{warna}"/>' for (x, y), u in ((p[0], awal), (p[-1], akhir)))
    return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in kiri + kanan[::-1])}Z" fill="{warna}"/>' + bulat


def garis(*d, tebal=6., **k):
    return "".join(kuas(x, tebal, **k) for x in d)


def geser(s, x, y, putar=0, sx=1):
    return f'<g transform="translate({x} {y}) rotate({putar}) scale({sx} 1)">{s}</g>'


def cermin(s):
    return f'<g transform="translate(400 0) scale(-1 1)">{s}</g>'


# --- rambut ------------------------------------------------------------------
def rambut_belakang():
    b = "M104 200C96 262 88 310 62 352C78 350 90 344 100 334C100 352 96 366 88 380C110 372 124 358 132 342C136 356 136 368 132 382C152 370 162 356 168 340L232 340C238 356 248 370 268 382C264 368 264 356 268 342C276 358 290 372 312 380C304 366 300 352 300 334C310 344 322 350 338 352C312 310 304 262 296 200Z"
    return isi(b, RAMBUT2) + garis("M92 262C86 300 78 328 60 353C78 351 90 345 101 332", "M101 330C101 352 96 366 87 381C110 372 124 358 133 340", "M132 338C137 356 136 368 131 383C152 371 163 356 168 340",
                                   "M308 262C314 300 322 328 340 353C322 351 310 345 299 332", "M299 330C299 352 304 366 313 381C290 372 276 358 267 340", "M268 338C263 356 264 368 269 383C248 371 237 356 232 340")


def poni():
    luar = "M204 80C134 74 80 126 74 204C66 210 54 213 42 212C52 222 62 227 73 228C72 262 66 292 50 318C68 314 80 306 90 294C90 312 88 326 82 340C100 330 112 314 116 292C110 268 110 246 116 226C119 208 126 194 136 182C141 200 150 216 166 226C168 208 174 194 184 180C188 204 196 226 214 244C220 222 224 202 226 180C234 196 244 208 258 216C260 204 261 194 262 184C274 196 282 210 285 226C291 246 290 268 284 292C288 314 300 330 318 340C312 326 310 312 310 294C320 306 332 314 350 318C334 292 328 262 327 228C338 227 348 222 358 212C346 213 334 210 326 204C320 126 272 76 204 80Z"
    s = isi(luar, RAMBUT)
    s += garis("M206 80C134 73 79 126 74 206", "M75 203C66 210 54 213 40 212C52 223 62 227 74 227", "M73 226C72 262 66 292 49 319C68 315 80 306 91 292", "M90 290C91 312 88 326 81 341C100 331 113 314 116 291C110 268 110 246 116 226C119 208 126 194 136 180", tebal=6.6)
    s += garis("M200 80C272 74 321 126 326 206", "M325 203C334 210 346 213 360 212C348 223 338 227 326 227", "M327 226C328 262 334 292 351 319C332 315 320 306 309 292", "M310 290C309 312 312 326 319 341C300 331 287 314 284 291C290 268 291 246 285 226C282 210 274 196 261 183", tebal=6.6)
    s += garis("M136 180C141 200 150 216 167 227C168 208 174 194 185 178", "M183 176C188 204 196 226 215 246C221 222 224 202 226 178", "M225 176C234 196 244 208 259 217C261 204 261 194 262 182", tebal=5.6)
    s += garis("M136 184C139 162 147 144 160 128", "M184 182C185 160 190 144 198 130", "M226 182C228 162 226 148 221 134", "M262 186C261 168 256 154 247 142", tebal=4.8, awal=.8, akhir=.12)
    s += garis("M96 214C95 236 96 252 99 268", "M305 214C306 236 305 252 302 268", tebal=4, akhir=.1)
    s += garis("M118 142L128 128", "M140 121L146 114", "M156 112L166 105", "M262 116L254 108", "M282 138L274 126", tebal=8, awal=.9, akhir=.9, warna="#fffaf5")
    antena = "M196 82C188 62 196 42 220 34C240 28 262 34 274 48C254 42 236 44 224 52C212 60 208 70 208 82Z"
    s += isi(antena, RAMBUT) + garis("M196 84C187 62 196 42 220 34C240 28 262 34 276 49", "M275 48C254 41 236 44 224 52C212 60 208 70 209 83", tebal=5.6)
    for i in (0, 1):
        s += geser(kuas("M-17 1L17 -1", 12, .9, .9) + kuas("M-16 1L16 -1", 6, .9, .9, "#fffaf5"), 285 + i * 5, 160 + i * 15, -22)
    kelopak = "".join(f'<g transform="rotate({i * 72 + 8})">' + isi("M0 0C-13 -6 -11 -21 0 -21C11 -21 13 -6 0 0Z", "#f59ab3") + garis("M-1 -2C-13 -7 -11 -21 0 -21C11 -21 13 -7 2 -2", tebal=3.6, awal=.6, akhir=.5) + "</g>" for i in range(5))
    return s + geser(kelopak + '<circle r="4.6" fill="#ffd98a"/>', 318, 192)


# --- wajah -------------------------------------------------------------------
KEPALA = "M102 214C102 160 150 136 200 136C250 136 298 160 298 214C300 262 262 300 200 300C138 300 100 262 102 214Z"


def wajah():
    return isi(KEPALA, KULIT) + garis("M106 244C116 282 152 301 202 300C250 300 286 282 294 244", tebal=5.6, awal=.3, akhir=.3)


def _mata(raut):
    """Mata kiri; yang kanan dicerminkan."""
    iris = lambda y, r=21, t=26: (isi(f"M{149 - r} {y}C{149 - r} {y + t * 1.35} {149 + r} {y + t * 1.35} {149 + r} {y}Z", "#5b2b2e") + isi(f"M{149 - r * .8:.0f} {y + t * .42:.0f}C{149 - r * .66:.0f} {y + t * 1.12:.0f} {149 + r * .66:.0f} {y + t * 1.12:.0f} {149 + r * .8:.0f} {y + t * .42:.0f}Q149 {y + t * .2:.0f} {149 - r * .8:.0f} {y + t * .42:.0f}Z", "#e9a13b")
                                  + kuas(f"M{149 - r} {y + 2}C{149 - r} {y + t * 1.35} {149 + r} {y + t * 1.35} {149 + r} {y + 2}", 4.4, .5, .5))
    if raut == "tertawa":
        return garis("M122 246C134 226 160 226 174 244", tebal=7.5)
    if raut == "pusing":            # pusaran
        p = [(149 + (3 + i * .62) * math.cos(i / 3.1), 236 + (3 + i * .62) * math.sin(i / 3.1)) for i in range(33)]
        return garis("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in p), tebal=5.2, awal=.5, akhir=.6)
    if raut in ("tutup", "elus"):
        return garis("M121 236C134 250 162 250 176 236", tebal=7) + garis("M126 243L118 249", tebal=4)
    if raut == "kaget":
        return isi("M149 206C120 206 118 262 149 262C180 262 178 206 149 206Z", "#ffffff") + garis("M148 206C119 206 118 262 149 262C180 262 179 206 146 206", tebal=5.6, awal=.7, akhir=.7) + isi("M149 224C139 224 138 246 149 246C160 246 159 224 149 224Z", "#5b2b2e")
    if raut == "ngantuk":
        return iris(240, 19, 13) + garis("M117 240C134 236 160 237 179 241", tebal=8.5, awal=.6)
    atas = {"netral": "M115 227C132 220 162 221 181 226", "kesal": "M116 216C136 218 164 226 182 236", "malu": "M116 230C132 221 162 221 180 227", "senyum": "M116 230C130 218 164 217 181 227", "khawatir": "M116 236C134 226 162 220 180 219"}[raut]
    y = {"netral": 225, "kesal": 226, "malu": 226, "senyum": 223, "khawatir": 227}[raut]
    s = iris(y, t=22 if raut in ("kesal", "malu") else 25)
    if raut in ("kesal", "khawatir"):       # kulit menutup bagian iris di atas kelopak yang miring
        s += isi({"kesal": "M116 206L116 216C136 218 164 226 182 236L184 206Z", "khawatir": "M114 206L116 236C134 226 162 220 180 219L182 206Z"}[raut], KULIT)
    s += garis(atas, tebal=9, awal=.55, akhir=.45)
    return s + (garis("M119 230L109 236", tebal=4.6) if raut != "khawatir" else "")


def muka(raut):
    kuat = {"malu": 1, "elus": 1, "senyum": .95, "tertawa": 1, "kesal": .9}.get(raut, .8)
    warna = "#ff9d92" if raut in ("malu", "kesal", "elus") else RONA
    p = isi("M104 262C106 246 146 246 148 264C146 280 106 280 104 262Z", warna, f'opacity="{kuat}"')
    if raut in ("malu", "kesal", "elus"):
        p += garis("M114 268L120 256", "M124 270L130 257", "M134 269L139 258", tebal=3, warna="#c4485a")
    alis = {"kesal": "M126 200C142 202 156 207 168 214", "khawatir": "M124 210C138 202 150 197 164 195", "kaget": "M130 190C142 183 156 183 166 188", "malu": "M126 206C138 199 152 197 164 199", "elus": "M128 210C140 202 152 200 164 203", "pusing": "M124 206C138 198 150 194 164 193"}.get(raut)
    m = p + _mata(raut) + (garis(alis, tebal=4.4) if alis else "")
    return m + cermin(m)


def mulut(nama):
    buka = "M184 268C194 264 208 264 217 268C216 290 208 296 200 296C192 296 185 290 184 268Z"
    if nama in ("buka", "tertawa"):
        return isi(buka, "#b04a55") + isi("M190 288C196 279 206 279 211 288C208 295 204 296 200 296C196 296 193 295 190 288Z", "#f59a94") + garis("M182 268C194 263 208 263 219 268", "M184 268C185 290 192 296 200 296C208 296 216 290 217 268", tebal=4.6, awal=.6, akhir=.6)
    if nama == "kaget":
        return isi("M200 268C191 268 191 286 200 286C209 286 209 268 200 268Z", "#b04a55") + garis("M200 268C190 268 191 286 200 286C209 286 210 268 199 268", tebal=4.4, awal=.7, akhir=.7)
    s = {"netral": ["M190 277C196 273 204 273 211 278"], "kesal": ["M186 283C192 270 208 270 215 283"], "malu": ["M184 276C188 270 193 270 196 276C199 282 204 282 207 276C210 271 214 271 217 276"],
         "senyum": ["M184 272C188 282 197 282 200 274C203 282 212 282 216 272"], "khawatir": ["M188 280C194 272 206 272 212 281"], "ngantuk": ["M192 279C197 276 203 276 208 279"], "tidur": ["M193 279C197 276 203 276 207 279"],
         "elus": ["M184 276C188 270 193 270 196 276C199 282 204 282 207 276C210 271 214 271 217 276"], "pusing": ["M180 278C185 270 190 270 194 278C198 285 202 285 206 278C210 270 215 270 220 278"]}[nama]
    return garis(*s, tebal=4.6, awal=.5, akhir=.4)


# --- badan -------------------------------------------------------------------
def badan():
    s = isi("M160 352C158 366 160 378 166 382L196 383L200 376L204 383L234 382C240 378 242 366 240 352Z", CELANA) + garis("M160 352C157 366 160 378 166 383C178 386 190 385 197 382L200 374L204 382C212 385 224 386 234 383C240 378 243 366 240 352", tebal=5)
    s += isi("M170 290C156 306 150 336 151 362C180 370 220 370 249 362C250 336 244 306 230 290Z", JAKET) + isi("M184 292L192 338L200 345L208 338L216 292Z", KEMEJA) + isi("M196 312L204 312L208 332L200 340L192 332Z", CELANA)
    s += garis("M170 292C156 306 149 336 151 363C180 371 220 371 249 363C251 336 244 306 230 292") + garis("M184 304L192 338L200 346L208 338L216 304", "M200 346L200 366", tebal=4)
    return s + isi("M158 304C166 292 184 296 200 312C216 296 234 292 242 304C238 322 216 322 200 314C184 322 162 322 158 304Z", TOSKA) + garis("M158 304C162 322 184 322 200 313C216 322 238 322 242 304", tebal=5)


def lengan(jauh=False):
    """Bahu di (200, 200), menggantung ke bawah."""
    s = isi("M192 232C190 246 210 246 208 232Z", KULIT) + garis("M192 234C190 247 210 247 208 234", tebal=4.4, awal=.7, akhir=.7)
    return s + isi("M190 196C182 208 180 224 184 236C194 241 208 240 216 234C217 220 214 206 208 194Z", "#383449" if jauh else JAKET) + garis("M190 197C181 208 180 224 184 236", "M184 235C194 241 208 240 216 234", "M209 195C215 206 217 220 216 235", tebal=5) + garis("M187 229C196 234 206 233 214 228", tebal=4, warna=TOSKA)


def kaki(jauh=False):
    """Pinggul di (200, 200); telapak di 237."""
    s = isi("M190 194L191 222L209 222L210 194Z", "#f1d9d3" if jauh else KULIT) + garis("M190 196L191 222", "M210 196L209 222", tebal=4.8, awal=.8, akhir=.8)
    return s + isi("M189 216C187 226 187 233 189 237L216 237C218 226 212 220 210 216Z", "#47416a" if jauh else SEPATU) + garis("M190 215C187 226 187 233 189 237C198 239 208 239 216 237C218 227 213 220 210 215", "M190 216C197 219 204 219 211 216", tebal=5, awal=.6, akhir=.6)


def kaki_duduk():
    k = isi("M178 376C158 376 146 384 142 396L164 407C174 402 188 402 200 402L200 376Z", KULIT) + garis("M178 377C162 377 150 382 146 390", "M160 407C174 401 188 402 200 402", tebal=5)
    k += isi("M132 398C130 382 142 376 152 380C164 384 166 398 162 409L136 409C133 406 132 402 132 398Z", SEPATU) + garis("M136 409C128 392 138 376 152 380C166 384 167 398 162 409C154 411 144 411 135 409", tebal=5, awal=.6, akhir=.6) + garis("M142 400C140 391 146 387 151 389C157 391 157 397 156 401", tebal=3.4)
    return k + cermin(k)


def kucing():
    s = isi("M170 360C162 338 166 326 171 320L183 330C193 326 207 326 217 330L229 320C234 326 238 338 230 360C232 386 168 386 170 360Z", KULIT) + garis("M172 366C162 340 165 326 171 319L184 330C193 326 207 326 216 330L229 319C235 326 238 340 228 366", "M170 360C168 386 232 386 230 360", tebal=5)
    s += garis("M181 352L191 353", "M209 353L219 352", tebal=4.6, awal=.8, akhir=.6) + garis("M195 359C197 363 199 363 200 360C201 363 203 363 205 359", tebal=3.4) + isi("M178 362C179 357 188 357 189 362C188 367 179 367 178 362Z", RONA) + isi("M211 362C212 357 221 357 222 362C221 367 212 367 211 362Z", RONA)
    l = isi("M164 300C148 316 146 346 158 360C168 368 180 366 180 358C180 350 172 348 168 342C164 332 168 318 178 306Z", JAKET) + garis("M163 302C147 316 146 346 158 360C168 368 181 366 180 357C180 350 172 348 168 342", tebal=5) + garis("M171 364C177 360 177 352 171 347", tebal=4, warna=TOSKA)
    return s + l + cermin(l)


def rambut_rebah():
    k = isi("M98 300C80 344 50 380 14 398C32 404 48 404 62 400C58 404 54 407 48 410L200 410L200 290Z", RAMBUT2) + garis("M92 312C76 350 48 382 12 398C32 405 48 404 64 399C59 405 54 408 47 411", "M112 350C106 378 96 396 84 410", tebal=5.6)
    return k + cermin(k)


def lengan_rebah():
    k = isi("M170 384C184 380 198 386 197 398C196 408 184 411 170 410Z", KULIT) + garis("M172 385C186 380 199 386 197 398C196 408 184 411 172 410", tebal=4.6, awal=.6, akhir=.6)
    k += isi("M96 398C92 380 108 370 132 372C152 374 170 378 176 388C180 400 178 408 172 411L112 411C102 411 97 406 96 398Z", JAKET) + garis("M112 411C92 410 88 374 130 372C152 373 170 378 176 388C180 400 178 408 171 411", tebal=5.6, awal=.5, akhir=.5) + garis("M170 382C177 390 177 402 169 409", tebal=4, warna=TOSKA)
    return k + cermin(k)


def bintang():
    p = [(200 + r * math.sin(i * math.pi / 5), 200 - r * math.cos(i * math.pi / 5)) for i in range(11) for r in ((15, 6.5)[i % 2],)]
    d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in p)
    return isi(d, "#ffd45e") + garis(d, tebal=4.2, awal=.8, akhir=.8)


# --- barang untuk kegiatannya; tangannya ikut digambar ---------------------------
def _lengan_depan(tangan):
    """Lengan jaket dari bahu ke depan dada; tangan: kode untuk tangan kirinya."""
    return isi("M164 300C148 314 144 338 152 354C160 366 174 364 178 354C174 346 170 338 170 330C170 320 174 312 180 306Z", JAKET) + garis("M163 302C147 316 144 338 152 354C160 366 175 364 178 354C174 346 170 338 170 330", tebal=5) + garis("M160 360C168 360 175 356 178 350", tebal=4, warna=TOSKA) + tangan


def buku():
    sampul = isi("M200 326C184 316 164 314 144 318L146 368C166 364 184 366 200 376Z", "#d9738a") + garis("M200 326C184 316 164 314 144 318L146 368C166 364 184 366 200 376", tebal=5, awal=.7, akhir=.7) + garis("M190 330C178 324 166 322 154 324", tebal=3, warna="#fffaf5")
    hal = isi("M200 320C184 310 166 308 148 312L146 320C166 316 184 318 200 328Z", "#fffaf5") + garis("M200 320C184 310 166 308 148 312L146 319", tebal=4, awal=.6, akhir=.6)
    jari = isi("M150 352C142 350 138 358 142 364C146 370 156 370 160 364C162 358 158 352 150 352Z", KULIT) + garis("M158 354C146 348 137 356 142 364C147 371 158 370 160 362", tebal=4.4)
    k = isi("M164 300C146 312 138 334 142 352L158 356C160 338 166 320 180 306Z", JAKET) + garis("M163 302C146 314 138 334 142 352", tebal=5) + hal + sampul + jari
    hati = isi("M172 338C166 330 156 338 164 346L172 353L180 346C188 338 178 330 172 338Z", "#ffd98a")
    return k + cermin(k) + hati + garis("M200 322L200 376", tebal=4.6, awal=.8, akhir=.8)


def halaman():
    """Selembar kertas yang sedang dibalik; pegangannya di punggung buku."""
    return isi("M200 322C214 304 232 298 246 302L248 318C232 312 214 316 200 330Z", "#fffaf5") + garis("M200 322C214 304 232 298 246 302L248 318C232 312 214 316 200 330", tebal=4, awal=.6, akhir=.6)


def cangkir():
    s = isi("M172 318L176 350C180 360 220 360 224 350L228 318Z", "#fffaf5") + isi("M172 318C182 310 218 310 228 318C218 326 182 326 172 318Z", "#c98a52")
    s += isi("M174 332L175 341C188 346 212 346 225 341L226 332C212 337 188 337 174 332Z", "#f59ab3")
    s += garis("M172 318L176 350C180 360 220 360 224 350L228 318", "M172 318C182 310 218 310 228 318C218 326 182 326 172 318", tebal=4.8, awal=.7, akhir=.7)
    k = _lengan_depan(isi("M170 334C162 336 162 352 172 354C182 354 184 346 182 340C180 334 176 332 170 334Z", KULIT) + garis("M180 336C166 330 160 346 170 353C180 356 186 346 182 339", tebal=4.4))
    return s + k + cermin(k)


def uap():
    return garis("M190 300C184 290 196 284 190 272", "M208 296C202 286 214 280 208 266", tebal=5, awal=.2, akhir=.1, warna="#b9b2d8")


def pangku():
    """Tangan bertumpu di pangkuan."""
    k = _lengan_depan(isi("M170 352C164 356 166 368 176 370C188 370 190 360 184 354C180 350 174 350 170 352Z", KULIT) + garis("M182 353C170 346 162 360 172 369C184 373 191 362 185 355", tebal=4.4))
    return k + cermin(k)


def kuping():
    """Headphone; dipasang sesudah poni."""
    s = garis("M80 214C74 118 134 66 200 66C266 66 326 118 320 214", tebal=17, awal=.9, akhir=.9) + garis("M80 214C74 118 134 66 200 66C266 66 326 118 320 214", tebal=8, awal=.9, akhir=.9, warna="#8fd6cf")
    b = isi("M70 196C58 200 56 252 70 258C84 264 98 256 98 228C98 200 84 190 70 196Z", TOSKA) + garis("M72 195C57 200 55 252 70 258C85 264 99 256 98 228C98 200 84 190 69 196", tebal=5.6, awal=.7, akhir=.7) + garis("M72 210C68 222 68 234 72 244", tebal=4, warna="#d5f3ef")
    return s + b + cermin(b)


def nada():
    return isi("M188 214C180 212 174 222 182 226C190 229 198 222 196 216Z", "#4fa8a3") + garis("M195 219L200 188C206 196 214 196 216 204", tebal=5, awal=.8, akhir=.3) + garis("M188 214C179 212 174 222 182 226C191 229 198 222 195 216", tebal=4)


def meja():
    """Meja kecil bertaplak, menutupi kakinya."""
    s = isi("M112 372L108 408L120 409L126 374Z", "#b98254") + garis("M112 372L108 408L120 409L126 374", tebal=4.8, awal=.8, akhir=.8)
    s += cermin(s)
    s += isi("M96 358C130 350 270 350 304 358C310 364 310 372 304 376C270 384 130 384 96 376C90 372 90 364 96 358Z", "#d9a06b") + garis("M97 358C130 350 270 350 303 358C311 364 311 372 303 376C270 384 130 384 97 376C89 372 89 364 97 358", tebal=5.4, awal=.8, akhir=.8)
    s += isi("M138 353L262 353L256 380C246 388 238 380 230 384C220 390 210 382 200 386C190 390 180 382 170 385C160 388 152 382 144 380Z", "#f7d9e0") + garis("M139 354L144 380C152 384 160 389 170 385C180 381 190 391 200 386C210 382 220 391 230 384C238 380 246 389 256 380L261 354", tebal=4.2)
    return s


def cangkir_meja():
    s = isi("M272 336L274 356C278 362 294 362 298 356L300 336Z", "#fffaf5") + isi("M272 336C278 331 294 331 300 336C294 341 278 341 272 336Z", "#c98a52")
    return s + garis("M272 336L274 356C278 362 294 362 298 356L300 336", "M272 336C278 331 294 331 300 336C294 341 278 341 272 336", "M300 341C310 340 310 352 299 351", tebal=4, awal=.7, akhir=.7)


def lengan_meja():
    """Lengan terlipat jadi bantal."""
    k = isi("M200 336C176 330 146 332 132 346C126 356 134 366 148 366L200 366Z", JAKET) + garis("M200 336C176 330 146 332 132 346C125 357 134 367 148 366L200 366", tebal=5.4, awal=.5, akhir=.4)
    return k + cermin(k) + isi("M222 340C212 340 208 352 216 358C228 362 240 356 238 348C236 342 230 340 222 340Z", KULIT) + garis("M224 340C211 339 207 352 216 358C228 363 241 356 238 347", "M240 338C246 346 246 356 241 363", tebal=4.4)


def genggam():
    """Jari yang mencengkeram tepi; pegangannya tepat di garis tepi."""
    return isi("M184 196C184 186 216 186 216 196L215 212C212 219 206 217 205 212C203 219 196 219 195 212C193 217 187 218 185 211Z", KULIT) + garis("M184 200C182 185 217 185 216 200L215 211C212 219 206 217 205 211C203 219 196 219 195 211C193 217 187 218 185 211L184 198", tebal=4.6, awal=.7, akhir=.7)


def bola():
    """Bola pantai: tiga belahan warna dan satu tombol di tengah."""
    s = isi("M173 200C173 164 227 164 227 200C227 236 173 236 173 200Z", "#fffaf5")
    s += isi("M200 200C196 186 184 176 178 184C172 192 172 208 178 216C186 214 196 210 200 200Z", TOSKA)
    s += isi("M200 200C212 192 220 182 216 177C206 170 192 172 187 176C188 188 194 196 200 200Z", "#e58aa0") + isi("M200 200C200 212 206 226 212 225C222 220 228 208 226 200C216 196 206 196 200 200Z", "#f0c46a")
    s += garis("M200 200C196 186 188 178 184 177", "M200 200C196 210 186 214 178 216", "M200 200C212 192 218 184 216 178", "M200 200C200 212 204 222 211 226", "M200 200C208 196 218 196 226 200", tebal=3.4, awal=.8, akhir=.5)
    return s + garis("M174 204C171 163 228 162 227 200C227 237 174 237 173 199", tebal=5, awal=.6, akhir=.5) + '<circle cx="200" cy="200" r="4.5" fill="#fffaf5"/>'


RAUT = ("netral", "kesal", "malu", "senyum", "tertawa", "kaget", "khawatir", "ngantuk")
# nama: (fungsi, titik pegangan). Titik pegangan jadi pusat putaran bagian itu.
LEHER, PINGGUL, BAWAH, SENDI = (200, 300), (200, 372), (200, 410), (200, 200)
BAGIAN = {
    "belakang": (rambut_belakang, LEHER), "wajah": (wajah, LEHER), "poni": (poni, LEHER), "badan": (badan, PINGGUL), "kucing": (kucing, PINGGUL),
    "lengan": (lengan, SENDI), "lengan_jauh": (lambda: lengan(True), SENDI), "kaki": (kaki, SENDI), "kaki_jauh": (lambda: kaki(True), SENDI),
    "kaki_duduk": (kaki_duduk, BAWAH), "rambut_rebah": (rambut_rebah, BAWAH), "lengan_rebah": (lengan_rebah, BAWAH), "bintang": (bintang, SENDI),
    "buku": (buku, PINGGUL), "halaman": (halaman, (200, 326)), "cangkir": (cangkir, PINGGUL), "uap": (uap, (200, 300)), "pangku": (pangku, PINGGUL), "kuping": (kuping, LEHER), "nada": (nada, SENDI),
    "meja": (meja, BAWAH), "cangkir_meja": (cangkir_meja, BAWAH), "lengan_meja": (lengan_meja, BAWAH), "genggam": (genggam, SENDI), "bola": (bola, SENDI),
    **{f"muka_{n}": (lambda n=n: muka(n), (200, 240)) for n in (*RAUT, "tutup", "elus", "pusing")}, **{f"mulut_{n}": (lambda n=n: mulut(n), (200, 268)) for n in (*RAUT, "buka", "tidur", "elus", "pusing")},
}
BIDANG, SKALA, VERSI = (0, 10, 400, 420), .95, 3       # bidang gambar tiap bagian, piksel per satuan, banyaknya goyangan


def lukis(kode, l, t, bidang):
    import resvg_py
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(map(str, bidang))}" width="{l}" height="{t}">{kode}</svg>'
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg)))).convert("RGBA")


def susun():
    """Gambar tiap bagian, potong pinggirnya, lalu jejerkan jadi satu lembar. Versi berikutnya persis di bawah versi sebelumnya."""
    global goyangan
    jadi = {}
    for nama, (f, pegang) in BAGIAN.items():
        gambar = []
        for goyangan in range(VERSI):
            gambar.append(lukis(f(), int(BIDANG[2] * SKALA), int(BIDANG[3] * SKALA), BIDANG))
        a, b, c, d = (g(v) for g, v in zip((min, min, max, max), zip(*(im.getbbox() for im in gambar))))
        kotak = max(0, a - 2), max(0, b - 2), min(gambar[0].width, c + 2), min(gambar[0].height, d + 2)
        jadi[nama] = [im.crop(kotak) for im in gambar], kotak, pegang
    lebar, data, letak, x, y, baris = 1400, {}, {}, 4, 4, 0
    for nama, (gambar, kotak, pegang) in sorted(jadi.items(), key=lambda i: -i[1][0][0].height):
        im = gambar[0]
        if x + im.width + 4 > lebar:
            x, y, baris = 4, y + baris + 8, 0
        letak[nama] = x, y
        data[nama] = [x, y, *im.size, round(kotak[0] / SKALA + BIDANG[0] - pegang[0], 2), round(kotak[1] / SKALA + BIDANG[1] - pegang[1], 2)]
        x, baris = x + im.width + 8, max(baris, im.height)
    tinggi = y + baris + 4
    lembar = Image.new("RGBA", (lebar, tinggi * VERSI))
    for nama, (x, y) in letak.items():
        for i, im in enumerate(jadi[nama][0]):
            lembar.paste(im, (x, y + tinggi * i))
    lembar.save(AKAR / "web/chibi.webp", lossless=True, method=6, exact=True)
    isi_json = {"satuan": SKALA, "versi": VERSI, "tinggi_versi": tinggi, "bagian": data}
    (AKAR / "web/chibi.json").write_text(re.sub(r"\n\s+(-?[\d.]+,?)(?=\n)", r" \1", json.dumps(isi_json, indent=1)).replace("\n  ]", " ]") + "\n", "utf-8", newline="\n")
    return lembar


if __name__ == "__main__":
    print("lembar", susun().size)
