"""Transform: limpia lo extraído, une la transcripción manual de TT11 y agrega columnas derivadas."""
import re
import pandas as pd

from .catalogs import CATALOGOS

COLOR_RE = r"^(verde|blanco|rojo|azul|amarillo|aqua|rosa|morad[oa]|negro|gris|lila|naranja|coral|menta|turquesa|natural)$"

CATEGORIAS = [
    ("Hidratación", r"eco ?twist|botella|aquavibe|vaso|jarra|termo|tarro|cilindro|sport|tumbler|sip"),
    ("Lunch y para llevar", r"lunch|lonchera|sandwich|sándwich|portavianda|cuadrilunch|godín|escolar|universitario"),
    ("Microondas", r"micro|cristal ?flash|crystalwave"),
    ("Refri y conservación", r"refri|frigo|fresquit|bote|despensa|modular|tazón|tazon|guarda|picadilly|tupper (chile|aguacate|limón|jitomate|cebolla)|panera|servalier"),
    ("Preparación y utensilios", r"cuchillo|pelador|exprim|pinza|picador|rallador|colador|cuela|prensa|burgues|tabla|batidor|espátula|cuchara|chef|turbo|mezcl|salero|molino|dicer|corta"),
    ("Mesa y servir", r"plato|ensaladera|platón|charola|tazoncito|servir|taza"),
    ("Limpieza y hogar", r"limpieza|escurridor|cepillo|cristally|bolsa|jab[oó]n"),
]


def _desduplicar(palabra):
    """Arregla letras repetidas por la tipografía del PDF: 'MMMiiidddeee' -> 'Mide'."""
    for k in (3, 2):
        minimo = k if k == 3 else 2 * k
        if palabra and len(palabra) >= minimo and len(palabra) % k == 0 and all(
            len(set(palabra[i:i + k])) == 1 for i in range(0, len(palabra), k)
        ):
            return palabra[::k]
    return palabra


def limpiar_extraccion(filas):
    out = []
    for r in filas:
        r = dict(r)
        nombre = re.sub(r"\s+(De:|DE:|A:).*$", "", r.get("nombre") or "").strip()
        palabras = [_desduplicar(w) for w in nombre.split()]
        # 'Jarrón Jarrón Universal Universal' -> 'Jarrón Universal'
        if len(palabras) >= 2 and len(palabras) % 2 == 0 and all(palabras[i] == palabras[i + 1] for i in range(0, len(palabras), 2)):
            palabras = palabras[::2]
        nombre = " ".join(palabras)
        nombre = re.split(r"\s+(Mide:|Miden:|Cap\.|Incluye)", nombre)[0].strip()
        revisar = []
        if (not nombre or re.match(COLOR_RE, nombre, re.I)
                or re.match(r"^(\d|X |Incluye|Cada uno|LL[ÉE]VATELOS|EN PAQUETE|y llévate|Mide|aprox|\*)", nombre, re.I)):
            revisar.append("nombre no legible")
            nombre = ""
        elif re.match(r"^(extra grande|grande|mediano|chico|mini|cuadrado|cuarteto|baby disney)$", nombre, re.I):
            revisar.append("nombre posiblemente incompleto")
        if r.get("confianza_precio") == "baja":
            revisar.append("precio parcial")
        r["nombre"] = nombre
        r["revisar"] = "; ".join(revisar)
        r["fuente_lectura"] = "texto"
        r.pop("score_de", None)
        r.pop("score_a", None)
        out.append(r)
    df = pd.DataFrame(out)
    # Variantes de color en la misma página comparten precio
    for col in ["precio_regular", "precio_oferta"]:
        relleno = df.groupby(["catalogo", "pagina", "nombre"])[col].transform(lambda s: s.ffill().bfill())
        m = df[col].isna() & relleno.notna() & (df["nombre"] != "")
        df.loc[m, col] = relleno[m]
        df.loc[m & (df["confianza_precio"] == "baja"), "confianza_precio"] = "media"
    return df


def cargar_transcripcion(path, catalogo="TT11_26"):
    t = pd.read_csv(path, dtype=str).fillna("")
    return pd.DataFrame({
        "catalogo": catalogo,
        "pagina": t.pdf_pagina.astype(int),
        "clave": t.clave,
        "codigo_sap": t.codigo_sap.replace("", None),
        "nombre": t.nombre,
        "color": t.color.replace("", None),
        "medidas": t.medidas,
        "capacidad": t.capacidad,
        "incluye": t.incluye,
        "precio_regular": pd.to_numeric(t.precio_regular, errors="coerce"),
        "precio_oferta": pd.to_numeric(t.precio_oferta, errors="coerce"),
        "confianza_precio": t.legible.map(lambda x: "alta" if x == "si" else "media"),
        "revisar": t.legible.map(lambda x: "" if x == "si" else "clave dudosa"),
        "fuente_lectura": "imagen (transcripción manual)",
    })


def _categoria(nombre, clave):
    s = f"{nombre} {clave}".lower()
    for cat, patron in CATEGORIAS:
        if re.search(patron, s):
            return cat
    return "Otros"


def _es_paquete(nombre, incluye):
    n = (nombre or "").lower()
    return bool(re.search(r"paquete|d[uú]o\b|tr[ií]o\b|\bset\b|\bkit\b|regalo|\(\d+\)", n)) or bool(
        re.search(r"Incluye:.*(,| y |\+)", incluye or ""))


def construir(df):
    df = df.copy()
    df["revisar"] = df["revisar"].fillna("")
    # Nombre faltante: usar el de la misma clave en otra campaña
    buenos = df[(df.nombre != "") & (~df.revisar.str.contains("nombre"))].groupby("clave").nombre.agg(lambda x: x.mode().iloc[0])
    m = (df.nombre == "") & df.clave.isin(buenos.index)
    df.loc[m, "nombre"] = df.loc[m, "clave"].map(buenos)
    df.loc[m, "revisar"] = "nombre tomado de la misma clave en otra campaña"
    # Oferta >= regular indica error de lectura: se descarta el par
    malo = df.precio_oferta.notna() & df.precio_regular.notna() & (df.precio_oferta >= df.precio_regular)
    df.loc[malo, ["precio_regular", "precio_oferta"]] = None
    df.loc[df.confianza_precio == "baja", "confianza_precio"] = "media"
    df.loc[df.precio_regular.isna() & df.precio_oferta.isna(), "confianza_precio"] = "sin precio"
    df["descuento_pct"] = ((1 - df.precio_oferta / df.precio_regular) * 100).round(1)
    df["es_paquete"] = [_es_paquete(n, i) for n, i in zip(df.nombre, df.incluye)]
    df["categoria"] = [_categoria(n, c) for n, c in zip(df.nombre, df.clave)]
    df["campana"] = df.catalogo.map(lambda c: CATALOGOS[c]["campana"])
    df["vigencia_inicio"] = df.catalogo.map(lambda c: CATALOGOS[c]["inicio"])
    df["vigencia_fin"] = df.catalogo.map(lambda c: CATALOGOS[c]["fin"])
    cols = ["catalogo", "campana", "vigencia_inicio", "vigencia_fin", "pagina", "clave", "codigo_sap", "nombre", "color",
            "capacidad", "medidas", "incluye", "es_paquete", "precio_regular", "precio_oferta", "descuento_pct",
            "categoria", "confianza_precio", "revisar", "fuente_lectura"]
    return df[cols].sort_values(["catalogo", "pagina", "clave"]).reset_index(drop=True)
