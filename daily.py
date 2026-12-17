#!/usr/bin/env python3
"""Actualización diaria: calendario reciente -> ratings pendientes -> Elo + ranking -> docs/ranking.json"""
import os
import subprocess
import sys
import config

def run(*args):
    subprocess.run([sys.executable, "main.py", *args], check=True)

first_run = not os.path.exists(config.DB_PATH)
run("fixtures", *([] if first_run else ["--recent", "7"]))
run("players", "--max", os.getenv("MAX_REQUESTS", "90"))
os.makedirs("docs", exist_ok=True)
run("rank", "--top", "10", "--json", "docs/ranking.json")
