from __future__ import annotations

from django.conf import settings

DEFAULTS = {
    "ENABLED": True,
    "N_PLUS_ONE_THRESHOLD": 3,
    "SLOW_QUERY_MS": 50.0,
    "MAX_QUERIES": 40,
    "ATTACH_HEADERS": True,
    "IGNORE_PATHS": ("/static/", "/media/", "/favicon.ico"),
}


def get_config(overrides: dict | None = None) -> dict:
    cfg = dict(DEFAULTS)
    django_cfg = getattr(settings, "QUERY_DOCTOR", None)
    if isinstance(django_cfg, dict):
        cfg.update(django_cfg)
    if overrides:
        cfg.update(overrides)
    return cfg
