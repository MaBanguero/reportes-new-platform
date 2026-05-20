#!/usr/bin/env python3
"""
Generador de archivo TXF según Resolución 2175 de 2015.
Ministerio de Salud y Protección Social - Colombia.

Uso:
    python main.py --data-dir ./datos --output ./salida.txt
"""

import argparse
import csv
import os
import re
import sys
from collections import defaultdict
from datetime import date, datetime
from typing import Any


# ─── Configuración ───────────────────────────────────────────────────────────

NIT_ENTIDAD = "900146438"
TIPO_ID_ENTIDAD = "NI"
CODIGO_SEDE = "195730719601"

SEXO_MAP = {"F": "M", "M": "H", "FEMENINO": "M", "MASCULINO": "H"}
FINALIDAD_MAP_TIPO3 = "04"  # Finalidad para crecimiento y desarrollo (0-5a)
FINALIDAD_MAP_TIPO4 = "04"  # Finalidad para crecimiento y desarrollo (6-11a)
FINALIDAD_MAP_TIPO5 = "05"  # Finalidad adolescente
FINALIDAD_MAP_TIPO6 = "06"  # Finalidad gestante

# CUPS válidos para control de crecimiento y desarrollo
CUPS_CRECIMIENTO = {"890201", "890203", "890205", "890301", "890305", "890303"}

# CUPS para control prenatal
CUPS_PRENATAL = {
    "890201", "890203", "890205", "890301", "890305", "890303",
    "896001", "896101",
}


# ─── Utilidades ──────────────────────────────────────────────────────────────

def parse_fecha(val: str) -> str | None:
    """Normaliza fecha a formato YYYY-MM-DD."""
    if not val or val.strip() in ("", "0", "N/A", "NA"):
        return None
    val = val.strip()
    # Ya está en formato ISO
    if re.match(r"^\d{4}-\d{2}-\d{2}", val):
        return val[:10]
    # Formato DD/MM/YYYY
    if "/" in val:
        partes = val.split("/")
        if len(partes) == 3:
            return f"{partes[2].zfill(4)}-{partes[1].zfill(2)}-{partes[0].zfill(2)}"
    # Formato DD-MM-YYYY
    if "-" in val and len(val) == 10:
        partes = val.split("-")
        if len(partes[0]) == 2:
            return f"{partes[2]}-{partes[1]}-{partes[0]}"
    return val


def limpiar_id(val: str) -> str:
    """Limpia número de identificación."""
    if not val:
        return ""
    return val.strip().replace(".", "").replace(",", "").replace(" ", "")


def normalizar_cabecera(val: str) -> str:
    """Normaliza nombre de columna: minúsculas, sin acentos, espacios a _."""
    result = val.strip().lower().replace(" ", "_")
    replacements = {
        "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u",
        "ñ": "n",
    }
    for a, b in replacements.items():
        result = result.replace(a, b)
    return result


def normalizar_texto(val: str) -> str:
    """Normaliza texto a mayúsculas sin tildes."""
    if not val:
        return ""
    replacements = {
        "Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U",
        "á": "A", "é": "E", "í": "I", "ó": "O", "ú": "U",
        "Ñ": "Ñ", "ñ": "Ñ",
    }
    result = val.strip().upper()
    for a, b in replacements.items():
        result = result.replace(a, b)
    return result


def fmt_peso(val: Any) -> str:
    """Formatea peso: 2 enteros, 3 decimales."""
    try:
        v = float(str(val).replace(",", "."))
        return f"{v:06.3f}"
    except (ValueError, TypeError):
        return ""


def fmt_talla(val: Any) -> str:
    """Formatea talla: número entero o decimal."""
    try:
        v = float(str(val).replace(",", "."))
        return str(int(v)) if v == int(v) else f"{v:.1f}"
    except (ValueError, TypeError):
        return ""


def mapear_pertenencia(texto: str) -> str:
    """Mapea texto de pertenencia étnica a código numérico.
    1=Indígena, 2=ROM/Gitano, 3=Raizal, 4=Palenquero, 5=Afro, 6=Otra."""
    if not texto:
        return ""
    t = texto.upper().strip()
    if "INDIGENA" in t or "INDÍGENA" in t:
        return "1"
    if "ROM" in t or "GITAN" in t:
        return "2"
    if "RAIZAL" in t:
        return "3"
    if "PALENQUERO" in t or "PALENQUERA" in t:
        return "4"
    if "AFRO" in t or "NEGRA" in t or "NEGRO" in t:
        return "5"
    if "NINGUNO" in t or "SIN" in t or "OTRA" in t or "OTRO" in t:
        return "6"
    return ""


def fmt_hemoglobina(val: Any) -> str:
    """Formatea hemoglobina: 2 enteros, 1 decimal."""
    try:
        v = float(str(val).replace(",", "."))
        return f"{v:04.1f}"
    except (ValueError, TypeError):
        return ""


def calcular_edad(fecha_nac: str, fecha_ref: str | None = None) -> int:
    """Calcula edad en años a partir de fecha de nacimiento."""
    if not fecha_nac:
        return 0
    try:
        nac = datetime.strptime(fecha_nac[:10], "%Y-%m-%d").date()
        ref = datetime.strptime(fecha_ref[:10], "%Y-%m-%d").date() if fecha_ref else date.today()
        return ref.year - nac.year - ((ref.month, ref.day) < (nac.month, nac.day))
    except (ValueError, TypeError):
        return 0


# ─── Parser de archivos de entrada ──────────────────────────────────────────

def parsear_csv(ruta: str, delimitador: str = ",", encoding: str = "utf-8") -> list[dict]:
    """Parsea archivo CSV/TSV a lista de diccionarios."""
    resultados = []
    if not os.path.exists(ruta):
        print(f"  ⚠ Archivo no encontrado: {ruta}")
        return resultados

    with open(ruta, "r", encoding=encoding, errors="replace") as f:
        contenido = f.read()

    # Detectar delimitador si no se especifica
    if delimitador == "auto":
        if contenido.count("\t") > contenido.count(","):
            delimitador = "\t"
        else:
            delimitador = ","
        # Detectar pipe
        if contenido.count("|") > max(contenido.count(","), contenido.count("\t")):
            delimitador = "|"

    lineas = contenido.splitlines()
    if not lineas:
        return resultados

    cabeceras = [normalizar_cabecera(h) for h in lineas[0].split(delimitador)]

    for linea in lineas[1:]:
        if not linea.strip():
            continue
        campos = linea.split(delimitador)
        fila = {}
        for i, h in enumerate(cabeceras):
            fila[h] = campos[i].strip() if i < len(campos) else ""
        resultados.append(fila)

    return resultados


def parsear_txt_tabulado(ruta: str) -> list[dict]:
    """Parsea archivo TXT con cabeceras separadas por tab/espacios."""
    if not os.path.exists(ruta):
        print(f"  ⚠ Archivo no encontrado: {ruta}")
        return []

    with open(ruta, "r", encoding="utf-8", errors="replace") as f:
        lineas = f.read().splitlines()

    if not lineas:
        return []

    # Detectar separador: tab o múltiples espacios
    if "\t" in lineas[0]:
        separador = "\t"
    else:
        separador = None  # Se detectará por fila

    cabeceras_raw = lineas[0]
    if separador:
        cabeceras = [normalizar_cabecera(h) for h in cabeceras_raw.split(separador)]
    else:
        # Dividir por espacios múltiples
        cabeceras = [normalizar_cabecera(h) for h in re.split(r"\s{2,}", cabeceras_raw) if h.strip()]

    resultados = []
    for linea in lineas[1:]:
        if not linea.strip():
            continue
        if separador:
            campos = linea.split(separador)
        else:
            campos = re.split(r"\s{2,}", linea)

        fila = {}
        for i, h in enumerate(cabeceras):
            fila[h] = campos[i].strip() if i < len(campos) else ""
        resultados.append(fila)

    return resultados


# ─── Buscar archivos en directorio ──────────────────────────────────────────

def buscar_archivo(data_dir: str, patron: str) -> str | None:
    """Busca archivo en directorio por patrón."""
    for f in os.listdir(data_dir):
        if patron in f.lower():
            return os.path.join(data_dir, f)
    return None


# ─── Generación de registros Tipo 2 (Recién Nacido) ─────────────────────────

def generar_tipo2(ruaf_data: list[dict], laboratorio: list[dict]) -> list[list[str]]:
    """Genera registros Tipo 2 desde RUAF."""
    registros = []
    consecutivo = 0

    # Índice de laboratorio por documento
    lab_idx = defaultdict(list)
    for lab in laboratorio:
        doc = limpiar_id(lab.get("id", ""))
        if doc:
            lab_idx[doc].append(lab)

    for row in ruaf_data:
        cert_num = row.get("numero_certificado", "").strip()
        # Saltar filas no válidas (footer, mensajes, etc.)
        if not cert_num or not cert_num.isdigit():
            continue
        if len(cert_num) < 10:
            continue

        consecutivo += 1

        sexo = SEXO_MAP.get(row.get("sexo", "").strip().upper(), "")
        fecha_nac = parse_fecha(row.get("fecha_nacimiento", ""))

        # Pertenencia étnica desde RUAF
        pertenencia_texto = (row.get("pertenencia_etnica", "") or "").strip().upper()
        pertenencia = mapear_pertenencia(pertenencia_texto)

        registro = [
            "2",                          # Tipo de registro
            str(consecutivo),             # Consecutivo
            "NV",                         # Tipo ID RN
            cert_num,                     # Nº certificado nacimiento
            fecha_nac or "",              # Fecha nacimiento
            sexo,                         # Sexo
            pertenencia,                  # Pertenencia étnica
            normalizar_texto(row.get("primer_apellido_madre", "")),
            normalizar_texto(row.get("segundo_apellido_madre", "")),
            "hijode" + normalizar_texto(row.get('primer_nombre_madre', '')) if sexo == "H" else "hijade" + normalizar_texto(row.get('primer_nombre_madre', '')),
            normalizar_texto(row.get("segundo_nombre_madre", "")),
            "",  # Tamizaje TSH (se llena desde laboratorio)
            "",  # Fecha tamizaje TSH
        ]
        registros.append(registro)

    return registros


# ─── Generación de registros Tipo 3 (0-5 años) ──────────────────────────────

def generar_tipo3(
    reporte033: list[dict],
    reporte006: list[dict],
    laboratorio: list[dict],
) -> list[list[str]]:
    """Genera registros Tipo 3: atenciones niños 0-5 años."""
    registros = []
    consecutivo = 0

    # Índice de consultas por identificación
    consultas_idx = defaultdict(list)
    for c in reporte006:
        doc = limpiar_id(c.get("identificacion", ""))
        if doc:
            consultas_idx[doc].append(c)

    # Índice de laboratorio
    lab_idx = defaultdict(list)
    for lab in laboratorio:
        doc = limpiar_id(lab.get("id", ""))
        if doc:
            lab_idx[doc].append(lab)

    for row in reporte033:
        # Programa: Primera Infancia = 0-5 años
        programa = (row.get("programa_actual", "") or "").strip().lower()
        if "infancia" not in programa and "primera" not in programa:
            continue

        tipo_doc = row.get("tipo_documento", "").strip().upper()
        identificacion = limpiar_id(row.get("identificacion", ""))
        fecha_nac = parse_fecha(row.get("fechanacimiento", ""))
        sexo = SEXO_MAP.get(row.get("sexo", "").strip().upper(), "")

        # Determinar edad al momento del control
        fecha_control = parse_fecha(row.get("fecha_control", ""))
        edad = calcular_edad(fecha_nac, fecha_control)

        # Filtrar solo 0-5 años
        if edad > 5:
            continue

        nombre1 = normalizar_texto(row.get("nombre1", ""))
        nombre2 = normalizar_texto(row.get("nombre2", ""))
        apellido1 = normalizar_texto(row.get("apellido1", ""))
        apellido2 = normalizar_texto(row.get("apellido2", ""))

        pertenencia = mapear_pertenencia(row.get("etnia", "") or row.get("etnia_id", "") or "") or "5"
        # Buscar consultas asociadas
        consultas = consultas_idx.get(identificacion, [])

        # Peso y talla del seguimiento
        peso = fmt_peso(row.get("peso_seguimiento", "") or row.get("peso", "0"))
        talla = fmt_talla(row.get("talla_seguimiento", "") or row.get("talla", "0"))

        # Fechas de suplementos
        fecha_hierro = parse_fecha(row.get("fecha_hierro", ""))
        fecha_vitamina_a = parse_fecha(row.get("fecha_vitamina_a", ""))

        # Buscar hemoglobina desde laboratorio
        labs = lab_idx.get(identificacion, [])
        fecha_hb = ""
        resultado_hb = ""
        for lab in labs:
            hb = str(lab.get("hemoglobina", "") or "").strip()
            if hb:
                resultado_hb = fmt_hemoglobina(hb)
                # La fecha no está directamente en laboratorio, usar fecha_control
                fecha_hb = fecha_control or ""

        consecutivo += 1
        registro = [
            "3",                          # Tipo
            str(consecutivo),             # Consecutivo
            tipo_doc if tipo_doc in ("RC", "TI", "PA") else "RC",
            identificacion,
            fecha_nac or "",
            sexo,
            pertenencia,
            apellido1,
            apellido2,
            nombre1,
            nombre2,
            fecha_control or "",           # Fecha atención
            "04",                          # Finalidad (crecimiento y desarrollo)
            "890301",                      # CUPS por defecto
            peso,                          # Peso (kg)
            talla,                         # Talla (cm)
            fecha_hierro or "",            # Fecha sulfato ferroso
            fecha_vitamina_a or "",         # Fecha vitamina A
            "",                            # Fecha micronutrientes
            fecha_hb,                      # Fecha toma hemoglobina
            resultado_hb,                  # Resultado hemoglobina
        ]
        registros.append(registro)

    return registros


# ─── Generación de registros Tipo 4 (6-11 años) ──────────────────────────────

def generar_tipo4(
    reporte033: list[dict],
    reporte006: list[dict],
    laboratorio: list[dict],
) -> list[list[str]]:
    """Genera registros Tipo 4: atenciones niños 6-11 años."""
    registros = []
    consecutivo = 0

    consultas_idx = defaultdict(list)
    for c in reporte006:
        doc = limpiar_id(c.get("identificacion", ""))
        if doc:
            consultas_idx[doc].append(c)

    lab_idx = defaultdict(list)
    for lab in laboratorio:
        doc = limpiar_id(lab.get("id", ""))
        if doc:
            lab_idx[doc].append(lab)

    for row in reporte033:
        programa = (row.get("programa_actual", "") or "").strip().lower()
        if "infancia" not in programa and "primera" not in programa:
            continue

        tipo_doc = row.get("tipo_documento", "").strip().upper()
        identificacion = limpiar_id(row.get("identificacion", ""))
        fecha_nac = parse_fecha(row.get("fechanacimiento", ""))
        sexo = SEXO_MAP.get(row.get("sexo", "").strip().upper(), "")

        fecha_control = parse_fecha(row.get("fecha_control", ""))
        edad = calcular_edad(fecha_nac, fecha_control)

        if edad < 6 or edad > 11:
            continue

        nombre1 = normalizar_texto(row.get("nombre1", ""))
        nombre2 = normalizar_texto(row.get("nombre2", ""))
        apellido1 = normalizar_texto(row.get("apellido1", ""))
        apellido2 = normalizar_texto(row.get("apellido2", ""))

        pertenencia = mapear_pertenencia(row.get("etnia", "") or row.get("etnia_id", "") or "") or "5"
        peso = fmt_peso(row.get("peso_seguimiento", "") or row.get("peso", "0"))
        talla = fmt_talla(row.get("talla_seguimiento", "") or row.get("talla", "0"))

        # Buscar hemoglobina desde laboratorio
        labs = lab_idx.get(identificacion, [])
        fecha_hb = ""
        resultado_hb = ""
        for lab in labs:
            hb = str(lab.get("hemoglobina", "") or "").strip()
            if hb:
                resultado_hb = fmt_hemoglobina(hb)
                fecha_hb = fecha_control or ""

        consecutivo += 1
        registro = [
            "4",
            str(consecutivo),
            tipo_doc if tipo_doc in ("RC", "TI", "PA") else "TI",
            identificacion,
            fecha_nac or "",
            sexo,
            pertenencia,
            apellido1,
            apellido2,
            nombre1,
            nombre2,
            fecha_control or "",
            "04",  # Finalidad
            "890301",
            peso,
            talla,
            fecha_hb,
            resultado_hb,
        ]
        registros.append(registro)

    return registros


# ─── Generación de registros Tipo 5 (12-17 años) ─────────────────────────────

def generar_tipo5(
    reporte034: list[dict],
    laboratorio: list[dict],
) -> list[list[str]]:
    """Genera registros Tipo 5: atenciones adolescentes 12-17 años."""
    registros = []
    consecutivo = 0

    lab_idx = defaultdict(list)
    for lab in laboratorio:
        doc = limpiar_id(lab.get("id", ""))
        if doc:
            lab_idx[doc].append(lab)

    for row in reporte034:
        tipo_doc = row.get("tipo_documento", "").strip().upper()
        identificacion = limpiar_id(row.get("identificacion", ""))
        fecha_nac = parse_fecha(row.get("fechanacimiento", ""))
        sexo = SEXO_MAP.get(row.get("sexo", "").strip().upper(), "")

        # La edad está en edad_actual o calcular
        edad = row.get("edad_actual", "")
        if not edad:
            fecha_control = parse_fecha(row.get("control_fecha_ingreso", ""))
            edad = calcular_edad(fecha_nac, fecha_control)
        else:
            try:
                edad = int(float(edad))
            except (ValueError, TypeError):
                continue

        if edad < 12 or edad > 17:
            continue

        nombre1 = normalizar_texto(row.get("primer_nombre", ""))
        nombre2 = normalizar_texto(row.get("segundo_nombre", ""))
        apellido1 = normalizar_texto(row.get("primer_apellido", ""))
        apellido2 = normalizar_texto(row.get("segundo_apellido", ""))

        fecha_control = parse_fecha(row.get("control_fecha_ingreso", "") or
                                     row.get("fecha_ingreso", ""))
        peso = fmt_peso(row.get("control_peso", "") or row.get("peso", "0"))
        talla = fmt_talla(row.get("control_talla", "") or row.get("talla", "0"))

        pertenencia = mapear_pertenencia(row.get("etnia", "") or row.get("etnia_id", "") or "") or "5"

        # Hemoglobina desde el reporte034
        resultado_hb = row.get("resultado_hemoglobina", "").strip()
        fecha_hb = parse_fecha(row.get("fecha_hemoglobina", ""))

        # O desde laboratorio
        if not resultado_hb:
            labs = lab_idx.get(identificacion, [])
            for lab in labs:
                hb = str(lab.get("hemoglobina", "") or "").strip()
                if hb:
                    resultado_hb = fmt_hemoglobina(hb)
                    fecha_hb = fecha_control

        tipo_doc_salida = tipo_doc if tipo_doc in ("RC", "TI", "CC", "CE", "PA") else "TI"

        consecutivo += 1
        registro = [
            "5",
            str(consecutivo),
            tipo_doc_salida,
            identificacion,
            fecha_nac or "",
            sexo,
            pertenencia,
            apellido1,
            apellido2,
            nombre1,
            nombre2,
            fecha_control or "",
            "05",  # Finalidad adolescente
            "890301",
            peso,
            talla,
            fecha_hb or "",
            resultado_hb,
        ]
        registros.append(registro)

    return registros


# ─── Generación de registros Tipo 6 (Gestantes) ──────────────────────────────

def generar_tipo6(
    reporte031: list[dict],
    laboratorio: list[dict],
) -> list[list[str]]:
    """Genera registros Tipo 6: atenciones a mujeres gestantes."""
    registros = []
    consecutivo = 0

    lab_idx = defaultdict(list)
    for lab in laboratorio:
        doc = limpiar_id(lab.get("id", ""))
        if doc:
            lab_idx[doc].append(lab)

    for row in reporte031:
        tipo_doc = row.get("tipo_documento", "").strip().upper()
        identificacion = limpiar_id(row.get("identificacion", ""))
        if not identificacion:
            continue

        nombre1 = normalizar_texto(row.get("primer_nombre", ""))
        nombre2 = normalizar_texto(row.get("segundo_nombre", ""))
        apellido1 = normalizar_texto(row.get("primer_apellido", ""))
        apellido2 = normalizar_texto(row.get("segundo_apellido", ""))
        fecha_nac = parse_fecha(row.get("fechanacimiento", ""))
        pertenencia = mapear_pertenencia(row.get("etnia", "") or row.get("etnia_id", "") or "") or "5"

        edad_gestacional = row.get("edad_gestacional_ingreso", "").strip()
        fecha_ingreso = parse_fecha(row.get("fecha_ingreso", ""))

        # Suplementos
        acido_folico = parse_fecha(row.get("acido_folico", ""))
        sulfato_ferroso = parse_fecha(row.get("sulfato_ferroso", ""))
        calcio = parse_fecha(row.get("calcio", ""))

        # Laboratorios - Hepatitis B (HBsAg)
        fecha_hbsag = parse_fecha(row.get("i_hbsag", "") or
                                   row.get("i_hbsagfecha", ""))
        resultado_hbsag = row.get("i_hbsag", "").strip()

        # Serología sífilis (VDRL)
        fecha_vdrl = parse_fecha(row.get("i_vdrl", "") or
                                  row.get("i_vdrlfecha", ""))
        resultado_vdrl = row.get("i_vdrl", "").strip()

        # Asesoría pre-test VIH
        # No hay campo directo, usamos i_vih o similar
        # Buscar en laboratorio
        labs = lab_idx.get(identificacion, [])

        # VIH
        fecha_vih = parse_fecha(row.get("i_vih", "") or
                                 row.get("i_vihfecha", ""))
        resultado_vih_elisa = row.get("i_vih", "").strip()

        # Hemoglobina
        i_hemoglobina = row.get("i_hemoglobina", "").strip()
        fecha_hemoglobina = parse_fecha(row.get("i_hemoglobinafecha", ""))
        if not i_hemoglobina:
            # Intentar iii_hemoglobina (último control)
            i_hemoglobina = row.get("iii_hemoglobina", "").strip()
            fecha_hemoglobina = parse_fecha(row.get("iii_hemoglobinafecha", ""))

        resultado_hb = ""
        if i_hemoglobina:
            if "reactivo" in i_hemoglobina.lower() or "negativo" in i_hemoglobina.lower():
                resultado_hb = "1" if "reactivo" in i_hemoglobina.lower() else "2"
            else:
                resultado_hb = fmt_hemoglobina(i_hemoglobina)

        # Consejería lactancia materna
        fecha_consejeria = parse_fecha(row.get("educacion_lactanciamaterna", ""))

        tipo_doc_salida = tipo_doc if tipo_doc in ("RC", "TI", "CC", "CE", "PA") else "CC"

        consecutivo += 1
        registro = [
            "6",
            str(consecutivo),
            tipo_doc_salida,
            identificacion,
            apellido1,
            apellido2,
            nombre1,
            nombre2,
            fecha_nac or "",
            edad_gestacional,
            pertenencia,
            fecha_ingreso or "",           # Fecha atención
            "06",                          # Finalidad control prenatal
            "890301",                      # CUPS
            acido_folico or "",
            sulfato_ferroso or "",
            calcio or "",
            fecha_hbsag or "",             # Fecha antígeno Hepatitis B
            resultado_hbsag,               # Resultado Hepatitis B
            fecha_vdrl or "",              # Fecha serología sífilis
            resultado_vdrl,                # Resultado sífilis
            fecha_ingreso or "",           # Fecha asesoría pre-test VIH
            fecha_vih or "",               # Fecha toma ELISA VIH
            resultado_vih_elisa,           # Resultado ELISA VIH
            fecha_hemoglobina or "",       # Fecha toma hemoglobina
            resultado_hb,                  # Resultado hemoglobina
            fecha_consejeria or "",        # Fecha consejería lactancia
        ]
        registros.append(registro)

    return registros


# ─── Generación de registros Tipo 7 (Parto) ──────────────────────────────────

def generar_tipo7(reporte031: list[dict]) -> list[list[str]]:
    """Genera registros Tipo 7: atenciones de parto."""
    registros = []
    consecutivo = 0

    for row in reporte031:
        fecha_parto = parse_fecha(row.get("fecha_parto", ""))
        if not fecha_parto:
            continue

        tipo_doc = row.get("tipo_documento", "").strip().upper()
        identificacion = limpiar_id(row.get("identificacion", ""))
        if not identificacion:
            continue

        nombre1 = normalizar_texto(row.get("primer_nombre", ""))
        nombre2 = normalizar_texto(row.get("segundo_nombre", ""))
        apellido1 = normalizar_texto(row.get("primer_apellido", ""))
        apellido2 = normalizar_texto(row.get("segundo_apellido", ""))
        pertenencia = mapear_pertenencia(row.get("etnia", "") or row.get("etnia_id", "") or "") or "5"

        # Determinar valores de sífilis y VIH para parto
        # Usar resultados disponibles
        vdrl_rapido = row.get("i_vdrl_rapido", "").strip()
        fecha_vdrl = parse_fecha(row.get("i_vdrlfecha", ""))

        # Asesoría pre-test VIH
        asesoria_vih = "1" if row.get("i_vih_rapido", "").strip() else "2"
        fecha_asesoria_vih = parse_fecha(row.get("i_vih_rapidofecha", ""))
        if not fecha_asesoria_vih:
            fecha_asesoria_vih = parse_fecha(row.get("i_vihfecha", ""))

        # Prueba rápida VIH
        vih_rapido = row.get("i_vih_rapido", "").strip()
        # Si tiene dato, asumimos SI se tomó
        toma_vih = "1" if vih_rapido else "2"
        fecha_vih = parse_fecha(row.get("i_vih_rapidofecha", ""))
        if not fecha_vih:
            fecha_vih = fecha_parto

        resultado_vih = ""
        if vih_rapido:
            vih_lower = vih_rapido.lower()
            if "negativo" in vih_lower or "no reactivo" in vih_lower:
                resultado_vih = "2"  # Negativo
            elif "positivo" in vih_lower or "reactivo" in vih_lower:
                resultado_vih = "1"  # Positivo

        # Anticonceptivo post-evento obstétrico
        metodo_planificacion = row.get("metodo_planificacion_tomado", "").strip()
        anticonceptivo = "1" if metodo_planificacion and metodo_planificacion not in ("NO", "NINGUNO") else "2"
        fecha_anticonceptivo = fecha_parto if anticonceptivo == "1" else ""

        tipo_doc_salida = tipo_doc if tipo_doc in ("TI", "CC", "CE", "PA") else "CC"

        consecutivo += 1
        registro = [
            "7",
            str(consecutivo),
            tipo_doc_salida,
            identificacion,
            apellido1,
            apellido2,
            nombre1,
            nombre2,
            pertenencia,
            fecha_parto,                   # Fecha atención parto
            "07",                          # Finalidad parto
            "890301",                      # CUPS
            "1" if vdrl_rapido else "2",   # Toma prueba rápida sífilis
            fecha_vdrl or "",              # Fecha prueba rápida sífilis
            vdrl_rapido if vdrl_rapido else "",  # Resultado serología sífilis
            asesoria_vih,                  # Asesoría pre-test VIH
            fecha_asesoria_vih or "",
            toma_vih,                      # Toma prueba rápida VIH
            fecha_vih or "",
            resultado_vih,                 # Resultado prueba VIH
            anticonceptivo,                # Suministro anticonceptivo post-evento
            fecha_anticonceptivo,
        ]
        registros.append(registro)

    return registros


# ─── Generador del archivo de salida ─────────────────────────────────────────

def generar_archivo(
    registros_tipo: dict[int, list[list[str]]],
    fecha_corte: str,
    nombre_archivo: str,
    ruta_salida: str,
) -> str:
    """Genera el archivo TXF en el formato de la Resolución 2175."""
    total_detalle = sum(len(r) for t, r in registros_tipo.items() if t > 1)

    # Registro de control (Tipo 1)
    registro_control = [
        "1",
        TIPO_ID_ENTIDAD,
        NIT_ENTIDAD,
        CODIGO_SEDE,
        f"{fecha_corte[:7]}-01",          # Fecha inicio del periodo
        fecha_corte,                       # Fecha fin del periodo
        str(total_detalle),
    ]

    # Construir todas las lineas
    lineas = []
    lineas.append("|".join(registro_control))

    for tipo in sorted(registros_tipo.keys()):
        if tipo == 1:
            continue
        for registro in registros_tipo[tipo]:
            lineas.append("|".join(registro))

    contenido = "\n".join(lineas)

    # Construir nombre de archivo estándar
    # REC165ATGE[AAAAMMDD]NI[NIT].TXT
    fecha_compacta = fecha_corte.replace("-", "")
    nombre_estandar = f"REC165ATGE{fecha_compacta}NI{NIT_ENTIDAD}.TXT"

    ruta_final = os.path.join(ruta_salida, nombre_estandar) if os.path.isdir(ruta_salida) else ruta_salida

    with open(ruta_final, "w", encoding="utf-8") as f:
        f.write(contenido)
        f.write("\n")

    return ruta_final, contenido


# ─── Punto de entrada principal ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Generador de archivo TXF según Resolución 2175 de 2015"
    )
    parser.add_argument(
        "--data-dir",
        required=True,
        help="Directorio con los archivos fuente",
    )
    parser.add_argument(
        "--output",
        default="./",
        help="Ruta de salida (archivo o directorio)",
    )
    parser.add_argument(
        "--fecha-corte",
        default="",
        help="Fecha de corte YYYY-MM-DD (se detecta automáticamente si no se especifica)",
    )
    parser.add_argument(
        "--codigo-sede",
        default=CODIGO_SEDE,
        help="Código de habilitación de la sede",
    )

    args = parser.parse_args()
    data_dir = args.data_dir
    output = args.output

    print("=" * 60)
    print(" Generador de Reporte - Resolución 2175 de 2015")
    print("=" * 60)
    print(f"\n📂 Buscando archivos en: {data_dir}")

    # ── Buscar archivos ──────────────────────────────────────────────────────
    archivos = {}

    ruta = buscar_archivo(data_dir, "reporte006")
    if ruta:
        archivos["reporte006"] = ruta
        print(f"  ✅ Reporte 006: {os.path.basename(ruta)}")

    ruta = buscar_archivo(data_dir, "reporte033")
    if ruta:
        archivos["reporte033"] = ruta
        print(f"  ✅ Reporte 033: {os.path.basename(ruta)}")

    ruta = buscar_archivo(data_dir, "reporte034")
    if ruta:
        archivos["reporte034"] = ruta
        print(f"  ✅ Reporte 034: {os.path.basename(ruta)}")

    ruta = buscar_archivo(data_dir, "reporte_031")
    if ruta:
        archivos["reporte031"] = ruta
        print(f"  ✅ Reporte 031: {os.path.basename(ruta)}")

    ruta = buscar_archivo(data_dir, "ruaf")
    if ruta:
        archivos["ruaf"] = ruta
        print(f"  ✅ RUAF: {os.path.basename(ruta)}")

    ruta = buscar_archivo(data_dir, "laboratorio")
    if ruta:
        archivos["laboratorio"] = ruta
        print(f"  ✅ Laboratorio: {os.path.basename(ruta)}")

    if not archivos:
        print("\n❌ No se encontraron archivos fuente en el directorio.")
        sys.exit(1)

    # ── Parsea archivos ──────────────────────────────────────────────────────
    print("\n📖 Leyendo archivos...")

    data_reporte006 = parsear_csv(archivos.get("reporte006", ""), delimitador=",")
    print(f"  📄 Reporte 006: {len(data_reporte006)} registros")

    data_reporte031 = parsear_txt_tabulado(archivos.get("reporte031", ""))
    if not data_reporte031:
        data_reporte031 = parsear_csv(archivos.get("reporte031", ""), delimitador="\t")
    print(f"  📄 Reporte 031: {len(data_reporte031)} registros")

    data_reporte033 = parsear_txt_tabulado(archivos.get("reporte033", ""))
    if not data_reporte033:
        data_reporte033 = parsear_csv(archivos.get("reporte033", ""), delimitador="\t")
    print(f"  📄 Reporte 033: {len(data_reporte033)} registros")

    data_reporte034 = parsear_txt_tabulado(archivos.get("reporte034", ""))
    if not data_reporte034:
        data_reporte034 = parsear_csv(archivos.get("reporte034", ""), delimitador="\t")
    print(f"  📄 Reporte 034: {len(data_reporte034)} registros")

    data_ruaf = parsear_csv(archivos.get("ruaf", ""), delimitador="\t", encoding="iso-8859-1")
    print(f"  📄 RUAF: {len(data_ruaf)} registros")

    data_laboratorio = parsear_csv(archivos.get("laboratorio", ""), delimitador=",")
    print(f"  📄 Laboratorio: {len(data_laboratorio)} registros")

    # ── Detectar fecha de corte ──────────────────────────────────────────────
    fecha_corte = args.fecha_corte
    fecha_inicio = None
    if not fecha_corte:
        # Buscar el rango en nombres de archivo (formato: YYYY-MM-DD_YYYY-MM-DD)
        for nombre_archivo in [os.path.basename(p) for p in archivos.values()]:
            # Buscar rango YYYY-MM-DD_YYYY-MM-DD
            match = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})", nombre_archivo)
            if match:
                fecha_inicio = match.group(1)
                fecha_corte = match.group(2)
                break
        if not fecha_corte:
            # Fallback: buscar primera fecha
            for nombre_archivo in [os.path.basename(p) for p in archivos.values()]:
                match = re.search(r"(\d{4}-\d{2}-\d{2})", nombre_archivo)
                if match:
                    fecha_corte = match.group(1)
                    break
        if not fecha_corte:
            fecha_corte = date.today().strftime("%Y-%m-%d")
    if not fecha_inicio:
        # Calcular inicio del mes a partir de fecha_corte
        anio, mes = fecha_corte[:7].split("-")
        fecha_inicio = f"{anio}-{mes}-01"
    print(f"\n📅 Periodo: {fecha_inicio} a {fecha_corte}")

    # ── Generar registros ────────────────────────────────────────────────────
    print("\n🔄 Generando registros...")

    registros_tipo = {}

    print("  📝 Tipo 2 (Recién nacido)...", end=" ")
    r2 = generar_tipo2(data_ruaf, data_laboratorio)
    registros_tipo[2] = r2
    print(f"{len(r2)} registros")

    print("  📝 Tipo 3 (0-5 años)...", end=" ")
    r3 = generar_tipo3(data_reporte033, data_reporte006, data_laboratorio)
    registros_tipo[3] = r3
    print(f"{len(r3)} registros")

    print("  📝 Tipo 4 (6-11 años)...", end=" ")
    r4 = generar_tipo4(data_reporte033, data_reporte006, data_laboratorio)
    registros_tipo[4] = r4
    print(f"{len(r4)} registros")

    print("  📝 Tipo 5 (12-17 años)...", end=" ")
    r5 = generar_tipo5(data_reporte034, data_laboratorio)
    registros_tipo[5] = r5
    print(f"{len(r5)} registros")

    print("  📝 Tipo 6 (Gestantes)...", end=" ")
    r6 = generar_tipo6(data_reporte031, data_laboratorio)
    registros_tipo[6] = r6
    print(f"{len(r6)} registros")

    print("  📝 Tipo 7 (Parto)...", end=" ")
    r7 = generar_tipo7(data_reporte031)
    registros_tipo[7] = r7
    print(f"{len(r7)} registros")

    # ── Generar archivo ──────────────────────────────────────────────────────
    print(f"\n💾 Generando archivo de salida...")
    ruta_final, contenido = generar_archivo(registros_tipo, fecha_corte, "", output)
    # Ajustar fecha_inicio en el control
    # Reemplazar primera línea con la fecha correcta
    lineas = contenido.split("\n")
    partes = lineas[0].split("|")
    partes[4] = fecha_inicio  # fecha inicio
    partes[5] = fecha_corte    # fecha fin
    lineas[0] = "|".join(partes)
    contenido_actualizado = "\n".join(lineas)
    with open(ruta_final, "w", encoding="utf-8") as f:
        f.write(contenido_actualizado)
        f.write("\n")

    total_registros = sum(len(r) for r in registros_tipo.values())
    print(f"\n✅ Archivo generado: {ruta_final}")
    print(f"   Total registros de detalle: {total_registros}")
    print(f"   Tamaño: {len(contenido.encode('utf-8'))} bytes")
    print("\n¡Listo! 🎉")


if __name__ == "__main__":
    main()
