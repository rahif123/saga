"""Main bareng: suit. Pilihannya dan hitungan menang kalahnya urusan program, jadi dia tidak bisa curang."""
import random
import re

TANGAN = ("batu", "gunting", "kertas")          # tiap tangan mengalahkan yang sesudahnya
JEPANG = {"batu": "グー", "gunting": "チョキ", "kertas": "パー"}
SEBUTAN = {"batu": r"batu|gu+|goo|rock", "gunting": r"gunting|guntin|choki|coki|scissors?", "kertas": r"kertas|kertes|pa+r?|paper"}
AJAKAN = {
    "suit": re.compile(r"\b(?:suit|suwit|suten|sutan|jan\s?ken|batu gunting kertas)\b", re.I),
    "bola": re.compile(r"\b(?:main|lempar|tangkap|kejar|ambil)\w*\b.{0,12}\bbola\b", re.I),
    "tebak": re.compile(r"\b(?:tebak[ -]?tebakan|teka[ -]?teki)\b", re.I),
}
BUKAN = re.compile(r"\b(?:jangan|gausah|nonton|kemarin|tadi|(?:ga|gak|nggak|enggak|tidak) (?:usah|mau|jadi))\b", re.I)


def ajakan(teks):
    """Permainan yang diminta, atau None. Kalimat panjang diserahkan ke Claude: mungkin cuma bercerita soal bola."""
    if len(teks.split()) > 8 or BUKAN.search(teks):
        return None
    return next((k for k, p in AJAKAN.items() if p.search(teks)), None)


def baca_tangan(teks):
    """Tangan yang disebut pengguna; None bila tidak ada atau lebih dari satu."""
    ada = [t for t, p in SEBUTAN.items() if re.search(rf"\b(?:{p})\b", teks, re.I)]
    return ada[0] if len(ada) == 1 and len(teks.split()) <= 5 else None


class Suit:
    SABAR = 25              # detik menunggu pilihanmu

    def __init__(self, acak=random):
        # Tangannya ditentukan sebelum kamu memilih.
        self.tangan = acak.choice(TANGAN)

    def adu(self, kamu):
        """'menang' berarti Tsumii yang menang."""
        beda = (TANGAN.index(kamu) - TANGAN.index(self.tangan)) % 3
        return ("seri", "menang", "kalah")[beda]


def catat_skor(skor, hasil):
    """skor: [kemenanganmu, kemenangan Tsumii, seri]."""
    skor = list(skor) if isinstance(skor, list) and len(skor) == 3 else [0, 0, 0]
    skor[("kalah", "menang", "seri").index(hasil)] += 1
    return skor
