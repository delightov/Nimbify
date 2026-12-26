# Copyright 2026 Nimbify contributors
# Licensed under the Apache License, Version 2.0 (see LICENSE).
# SPDX-License-Identifier: Apache-2.0
"""
WSGI-точка входа для Vercel.

Vercel собирает всё, что лежит в api/, в serverless-функцию и ищет здесь
переменную `app`. Настоящее приложение — в корневом server.py; здесь мы лишь
импортируем его и передаём наружу, предварительно выставив признак работы
на serverless (см. _VERCEL в server.py: данные переезжают в /tmp).
"""
import os
import sys

os.environ.setdefault('VERCEL', '1')

# Корень репозитория должен быть в sys.path: server.py и rooms.py лежат там,
# а Vercel запускает функцию из папки api/.
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from server import app  # noqa: E402,F401  — Vercel ищет именно `app`
