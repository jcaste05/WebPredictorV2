DEFAULT_CSP = "; ".join(
    [
        "default-src *",
        "script-src * 'unsafe-inline'",
        "style-src * 'unsafe-inline'",
        "img-src * data: blob:",
        "font-src * data:",
    ]
)
