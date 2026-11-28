"""Build a true Spanish mirror of every English SPYA page.

Keeps the same HTML structure, imagery, contact addresses and external links.
The curated translations are stored in data/spanish-*.json.
"""
import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "pages"
DEST = ROOT / "dist"
DICTIONARIES = (
    "spanish-core.json",
    "spanish-community.json",
    "spanish-sports-a.json",
    "spanish-sports-b.json",
)
TRANSLATIONS = {}
for filename in DICTIONARIES:
    item = json.loads((ROOT / "data" / filename).read_text(encoding="utf-8"))
    TRANSLATIONS.update(item)

ENGLISH_PAGES = sorted(p for p in SOURCE.glob("*.html") if p.name != "es.html")
SPANISH_DIR = DEST / "es"
SPANISH_DIR.mkdir(parents=True, exist_ok=True)

EMAIL_RE = re.compile(r"^[\w.+-]+@[\w.-]+\.\w+$")
NAME_EXCEPTIONS = {
    "SPYA", "English", "Español", "Instagram", "Facebook",
    "Bulls", "Dolphins", "Venom", "Wolverines", "Fluffy Unicorns", "Eagles",
    "David Kentner", "Jonas Toliver", "Bret Spangler", "Krissi Godusky",
    "Grasshopper", "Mini-Scoopers", "Senior Legion", "Lacrosse",
    "Allentown, PA 18069", "360 Grange Road", "360 Grange Road · Allentown, PA 18069", "SPYA.org",
}
missing = set()


def translated_text(match):
    raw = match.group(1)
    stripped = raw.strip()
    if not stripped:
        return match.group(0)
    phrase = html.unescape(stripped)
    if phrase in TRANSLATIONS:
        replacement = TRANSLATIONS[phrase]
    elif EMAIL_RE.fullmatch(phrase) or phrase in NAME_EXCEPTIONS:
        replacement = phrase
    elif re.fullmatch(r"[\d\s.,()·/–-]+", phrase):
        replacement = phrase
    elif re.fullmatch(r"\d+U(?:\s*\([^)]*\))?(?:\s*·.*)?", phrase):
        replacement = phrase
    else:
        missing.add(phrase)
        return match.group(0)
    begin = raw[:len(raw) - len(raw.lstrip())]
    end = raw[len(raw.rstrip()):]
    return ">" + begin + html.escape(replacement, quote=False) + end + "<"


def translate_attributes(document):
    # Metadata, accessibility and search are translated without modifying URLs.
    document = document.replace('lang="en"', 'lang="es"', 1)
    document = re.sub(
        r'(<meta name="description" content=")[^"]*(")',
        r'\1Sitio de deportes juveniles SPYA: información para familias, programas e inscripciones.\2',
        document,
        count=1,
    )
    document = document.replace('placeholder="Sport or season"', 'placeholder="Deporte o temporada"')
    document = document.replace('aria-label="Main Navigation"', 'aria-label="Navegación principal"')
    document = document.replace('aria-label="SPYA Home"', 'aria-label="Inicio de SPYA"')
    document = document.replace('aria-label="Website language"', 'aria-label="Idioma del sitio"')
    document = document.replace('aria-label="English, original page"', 'aria-label="Ver esta página en inglés"')
    document = document.replace('aria-label="Guía de SPYA en español"', 'aria-label="Español, idioma actual"')
    document = re.sub(
        r'data-sport="([^"]+)"',
        lambda m: 'data-sport="' + html.escape(
            (m.group(1)
                .replace("Baseball", "Béisbol")
                .replace("Basketball", "Baloncesto")
                .replace("Field Hockey", "Hockey sobre césped")
                .replace("Football", "Fútbol americano")
                .replace("Cheer", "Animación deportiva")
                .replace("Soccer", "Fútbol")
                .replace("Softball", "Sóftbol")
                .replace("Spring", "Primavera")
                .replace("Summer", "Verano")
                .replace("Winter", "Invierno")
                .replace("Fall", "Otoño")), quote=True) + '"',
        document,
    )
    alt_translations = {
        "South Parkland’s 2023 Senior Legion championship team": "Equipo campeón Senior Legion de South Parkland en 2023",
        "SPYA Spring 2026 NFL Flag champions": "Equipo campeón de fútbol bandera NFL de SPYA, primavera de 2026",
        "SPYA 7/8 team — 2022 Lehigh Valley Box League champions": "Equipo de lacrosse 7/8 de SPYA, campeón de la liga de Lehigh Valley en 2022",
        "SPYA Eagles ticket raffle flyer. Two winners receive four tickets each in Section 107, Row 17. Drawing November 8. Consult TeamSnap for full entry terms.": "Folleto del sorteo de entradas de los Eagles de SPYA. Dos ganadores recibirán cuatro entradas cada uno, sección 107, fila 17. Sorteo el 8 de noviembre. Consulta las condiciones en TeamSnap.",
        "Baseball program sponsor logo published by SPYA": "Logotipo de patrocinador del programa de béisbol publicado por SPYA",
        "SPYA’s published map of softball fields at Springhouse Middle School": "Mapa de los campos de sóftbol de SPYA en Springhouse Middle School",
        "Bulls — Spring 2026 15U Champions": "Bulls, campeones 15U de primavera de 2026",
        "Dolphins — Spring 2026 13U (A) Champions": "Dolphins, campeones 13U (A) de primavera de 2026",
        "Venom — Spring 2026 13U (B) Champions": "Venom, campeones 13U (B) de primavera de 2026",
        "Wolverines — Spring 2026 11U Champions": "Wolverines, campeones 11U de primavera de 2026",
        "Venom — Spring 2026 9U Champions": "Venom, campeones 9U de primavera de 2026",
        "Fluffy Unicorns — Spring 2026 7U (A) Champions": "Fluffy Unicorns, campeones 7U (A) de primavera de 2026",
        "Eagles — Spring 2026 7U (B) Champions": "Eagles, campeones 7U (B) de primavera de 2026",
    }
    for en, es in alt_translations.items():
        document = document.replace('alt="' + en + '"', 'alt="' + es + '"')
    return document


def translate_page(source):
    page = source.name
    en = source.read_text(encoding="utf-8")
    # Translate text, retaining identical tag structure and image placements.
    # Preserve inline CSS/JS verbatim; only translate user-visible text nodes.
    fragments = re.split(r"(<(?:style|script)\b[^>]*>[\s\S]*?<\/(?:style|script)>)", en, flags=re.IGNORECASE)
    es = "".join(fragment if re.match(r"<(?:style|script)\b", fragment, re.IGNORECASE) else re.sub(r">([^<>]+)<", translated_text, fragment) for fragment in fragments)
    es = translate_attributes(es)

    # Same page in English/Spanish, never a third-party proxy and never a detour.
    switch = (
        '<div class="language-switch" role="group" aria-label="Idioma del sitio">'
        '<a class="language-link" href="../' + page + '" lang="en" '
        'aria-label="Ver esta página en inglés">English</a>'
        '<a class="language-link is-current" href="' + page + '" lang="es" '
        'aria-current="page" aria-label="Español, idioma actual">Español</a>'
        '</div>'
    )
    es, count = re.subn(
        r'<div class="language-switch"[^>]*>.*?</div>',
        lambda _: switch,
        es,
        count=1,
        flags=re.DOTALL,
    )
    if count != 1:
        raise RuntimeError(f"{page}: missing language switch")
    # Every internal page link remains the same filename within es/.
    # Shared static assets are located one directory above.
    es = re.sub(
        r'((?:href|src)=")(assets/|css/|js/)',
        r'\1../\2',
        es,
    )
    # Protect against browser-cached styles/JS after changing localization.
    es = es.replace('css/styles.css?v=update13', 'css/styles.css?v=update15')
    es = es.replace('css/styles.css?v=update14', 'css/styles.css?v=update15')
    es = es.replace('aria-current="true" lang="en"', 'lang="en"')
    (SPANISH_DIR / page).write_text(es, encoding="utf-8")

    # Keep the original English file but change only the target of its Spanish
    # language link in the staged version of the site.
    original_in_dist = DEST / page
    staged = original_in_dist.read_text(encoding="utf-8")
    staged, updated = re.subn(
        r'(<a class="language-link" href=")es\.html(?:#[^"]*)?(" lang="es")',
        lambda m: m.group(1) + "es/" + page + m.group(2),
        staged,
        count=1,
    )
    if updated != 1:
        raise RuntimeError(f"{page}: could not update Spanish switch")
    original_in_dist.write_text(staged, encoding="utf-8")
    return en, es


for source in ENGLISH_PAGES:
    original, rendered = translate_page(source)
    # All existing mailto targets and external registration destinations must remain.
    for pattern, label in (
        (r'mailto:[^"\s<>]+', "email"),
        (r'https?://[^"\s<>]+', "external URL"),
    ):
        en_urls = sorted(re.findall(pattern, original))
        es_urls = sorted(re.findall(pattern, rendered))
        if en_urls != es_urls:
            raise RuntimeError(f"{source.name}: {label} target changed in Spanish copy")

if missing:
    print("Untranslated visible text:")
    for item in sorted(missing):
        print(" -", item)
    raise SystemExit("Spanish content incomplete. Add text to data/spanish-*.json.")

# Backward-compatible redirect for old bookmarks to the original guide.
redirect = '''<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="0;url=es/index.html">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SPYA en español</title>
<link rel="canonical" href="es/index.html"></head>
<body><h1>SPYA en español</h1><p>La página en español se ha trasladado.
<a href="es/index.html">Abrir SPYA en español</a>.</p></body></html>'''
(DEST / "es.html").write_text(redirect, encoding="utf-8")
print(f"PASS: generated {len(ENGLISH_PAGES)} Spanish mirrors with matching media and contact URLs.")
