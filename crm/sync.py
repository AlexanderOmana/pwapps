#!/usr/bin/env python3
"""
sync.py — Genera data.js para el CRM escaneando ~/Documentos/Clientes/
Uso: python3 sync.py
"""
import os, re, json, unicodedata
from datetime import datetime

BASE = os.path.expanduser("~/Documentos/Clientes")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.js")

def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def pick(pat, text, flags=re.I):
    m = re.search(pat, text, flags)
    return m.group(1).strip() if m else ""

def detect_vertical(text, name):
    t = (text + " " + name).lower()
    rules = [
        ("barber", "Barbería"), ("peluquer", "Peluquería"), ("estilista", "Estética"),
        ("uñas", "Uñas"), ("nails", "Uñas"), ("brows", "Cejas/Uñas"), ("ceja", "Cejas"),
        ("cosmetolog", "Cosmetología"), ("spa", "Spa"), ("facial", "Estética facial"),
        ("vet", "Veterinaria"), ("mascota", "Veterinaria"), ("pet", "Veterinaria"),
        ("tatu", "Tatuajes"), ("tattoo", "Tatuajes"), ("piercing", "Tatuajes"),
        ("cafe", "Café"), ("coffee", "Café"), ("panader", "Panadería"),
        ("pastel", "Pastelería"), ("flor", "Florería"), ("gym", "Gym"),
        ("boutique", "Boutique"), ("ropa", "Ropa"), ("second hand", "Segunda mano"),
        ("restaur", "Restaurante"), ("taco", "Restaurante"), ("bar ", "Bar"),
        ("dental", "Dental"), ("clínica", "Clínica"), ("clinic", "Clínica"),
        ("fotograf", "Fotografía"), ("foto", "Fotografía"), ("cuarzo", "Accesorios"),
        ("accesor", "Accesorios"), ("salon", "Salón"), ("ink", "Tatuajes"),
    ]
    for kw, v in rules:
        if kw in t:
            return v
    return "Otro"

def parse_contexto(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""

def main():
    prospects = []
    for slug in sorted(os.listdir(BASE)):
        folder = os.path.join(BASE, slug)
        if not os.path.isdir(folder) or slug.startswith("."):
            continue
        ctx_path = os.path.join(folder, "contexto.md")
        ctx = parse_contexto(ctx_path)

        # Nombre: título del md o campo Negocio
        title = ""
        m = re.search(r"^#\s+(.+)", ctx, re.M)
        if m:
            title = m.group(1).strip()
        negocio = pick(r"\*\*Negocio\*\*[:\-]?\s*(.+)", ctx)
        name = negocio.split("—")[0].split("-")[0].strip() or title.split("—")[0].strip() or slug.replace("-", " ").title()

        ciudad = pick(r"\*\*(?:Ciudad|Ubicación|Ciudad)\*\*[:\-]?\s*([^\n]+)", ctx)
        if not ciudad:
            ciudad = pick(r"(?:Ciudad|Ubicación)[:\-]?\s*([^\n|]+)", ctx)

        wa = pick(r"(?:WhatsApp|whatsapp|WA)\*?\*?[:\-]?\s*((?:\+?\d[\d\s\-()]{7,}))", ctx)
        if not wa:
            wa = pick(r"(\+?\d[\d\s\-()]{8,}\d)", ctx)
        wa = re.sub(r"\s+", " ", wa).strip()
        # limpiar falsos positivos: fechas, palabras sueltas
        if not re.search(r"\d{7,}", wa) or re.search(r"20\d\d-\d\d", wa):
            wa = ""

        ig = pick(r"Instagram\*?\*?[:\-]?\s*@?([A-Za-z0-9_.]+)", ctx)
        if not ig or ig.lower() in ("verificar", "instagram.com", "activo", "dm"):
            ig = pick(r"@([A-Za-z0-9_.]{3,})", ctx)
        if ig.lower() in ("verificar", "instagram.com", "activo", "dm"):
            ig = ""

        # Web propia: buscar "NO TIENE"/"SIN web" en contexto
        sin_web = bool(re.search(r"(NO TIENE|SIN web|sin web propia|no tiene web|sin sitio)", ctx, re.I))
        tiene_web = bool(re.search(r"(tiene web|web propia.*sí|ya tiene.*web)", ctx, re.I)) and not sin_web

        rating_m = re.search(r"(\d[.,]\d)\s*[★☆]?\s*/\s*(\d+)", ctx) or re.search(r"(\d[.,]\d)\s*estrellas", ctx)
        rating = rating_m.group(0) if rating_m else ""

        # ¿Tiene demo?
        tiene_demo = os.path.exists(os.path.join(folder, "demo", "index.html"))

        # ¿Tiene pitch/cotización?
        tiene_pitch = os.path.exists(os.path.join(folder, "pitch.md"))
        tiene_cot = os.path.exists(os.path.join(folder, "cotizacion.md"))

        # Última modificación del contexto
        try:
            mtime = os.path.getmtime(ctx_path)
            fecha = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d")
        except Exception:
            fecha = ""

        # Resumen: primera línea de "Brecha digital" o "Hipótesis de dolor"
        resumen = ""
        for sec in ["Brecha digital", "Brecha digital (verificada)", "Hipótesis de dolor"]:
            m2 = re.search(rf"##\s*{re.escape(sec)}\s*\n+(.+?)(?:\n##|\Z)", ctx, re.S)
            if m2:
                resumen = m2.group(1).strip().split("\n")[0][:160]
                break

        prospects.append({
            "slug": slug,
            "nombre": name[:60],
            "ciudad": ciudad.split("\n")[0][:60] if ciudad else "",
            "whatsapp": wa[:30],
            "instagram": ig[:40],
            "sin_web": sin_web,
            "tiene_web": tiene_web,
            "rating": rating[:20],
            "vertical": detect_vertical(ctx, name),
            "tiene_demo": tiene_demo,
            "tiene_pitch": tiene_pitch,
            "tiene_cotizacion": tiene_cot,
            "fecha": fecha,
            "resumen": resumen,
        })

    data = {
        "generado": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "total": len(prospects),
        "prospectos": prospects,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("const CRM_DATA = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
    print(f"✓ {len(prospects)} prospectos → {OUT}")
    # Resumen rápido
    sin = sum(1 for p in prospects if p["sin_web"])
    print(f"  {sin} sin web | {len(prospects)-sin} con web/otro")

if __name__ == "__main__":
    main()
