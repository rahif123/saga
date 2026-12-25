"""Dijalankan Windows saat kamu masuk, kalau "Nyala saat laptop dinyalakan" aktif."""
import os
import sys

os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.argv.append("--awal")

from saga.server import main  # noqa: E402  (folder kerjanya harus benar dulu)

main()
