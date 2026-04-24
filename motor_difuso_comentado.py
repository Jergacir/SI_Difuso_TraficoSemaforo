# =========================
# CONSTANTES EDITABLES
# =========================
TIEMPO_PERDIDO_TOTAL = 6  # LTI en segundos

FLUJO_SATURACION_LEGUIA_ESTE = 1943   # Capacidad carril Leguia Este
FLUJO_SATURACION_ANGAMOS = 833       # Capacidad carril Angamos
FLUJO_SATURACION_LEGUIA_OESTE = 1943  # Capacidad carril Leguia Oeste

FLUJO_VEHICULAR_LEGUIA_ESTE = 1848    # Flujo real Leguia Este
FLUJO_VEHICULAR_ANGAMOS = 506        # Flujo real Angamos
FLUJO_VEHICULAR_LEGUIA_OESTE = 1866   # Flujo real Leguia Oeste


# =========================
# FUNCIONES DE MEMBRESIA (ENTRADAS)
# Dominio cola: [0, 50] vehiculos
# =========================
def pertenencia_corta(valor):
    """Pertenencia 'Corta': lineal decreciente de 0 a 25."""
    if valor <= 0:
        return 1.0
    if 0 < valor < 25:
        return (25 - valor) / 25
    return 0.0


def pertenencia_media(valor):
    """Pertenencia 'Media': triangular con pico en 25, base [10, 40]."""
    if valor < 10 or valor >= 40:
        return 0.0
    if 10 <= valor <= 25:
        return (valor - 10) / 15
    if 25 < valor < 40:
        return (40 - valor) / 15
    return 0.0


def pertenencia_larga(valor):
    """Pertenencia 'Larga': lineal creciente de 25 a 50."""
    if valor <= 25:
        return 0.0
    if 25 < valor < 50:
        return (valor - 25) / 25
    return 1.0


# =========================
# FUNCIONES DE MEMBRESIA (SALIDA)
# Dominio ciclo: [50, 100] segundos
# =========================
def pertenencia_ciclo_rapido(valor):
    """'Rapido': lineal decreciente de 50 a 75."""
    if valor >= 75:
        return 0.0
    if 50 <= valor < 75:
        return (75 - valor) / 25
    return 0.0


def pertenencia_ciclo_normal(valor):
    """'Normal': triangular con pico en 75, base [60, 90]."""
    if valor < 60 or valor >= 90:
        return 0.0
    if 60 <= valor <= 75:
        return (valor - 60) / 15
    if 75 < valor < 90:
        return (90 - valor) / 15
    return 0.0


def pertenencia_ciclo_lento(valor):
    """'Lento': lineal creciente desde 75 a 100."""
    if valor <= 75:
        return 0.0
    if 75 < valor < 100:
        return (valor - 75) / 25
    return 1.0


# =========================
# FUSIFICACION
# =========================
def fusificar_cola(cola):
    """Devuelve los tres grados de membresia para un valor de cola."""
    return {
        "Corta": pertenencia_corta(cola),
        "Media": pertenencia_media(cola),
        "Larga": pertenencia_larga(cola),
    }


# =========================
# BASE DE REGLAS FAM (27 reglas)
# Clave: (Leguia_Este, Angamos, Leguia_Oeste)
# =========================
REGLAS_FAM = {
    ("Corta", "Corta", "Corta"): "Rapido",
    ("Corta", "Corta", "Media"): "Rapido",
    ("Corta", "Corta", "Larga"): "Normal",

    ("Corta", "Media", "Corta"): "Rapido",
    ("Corta", "Media", "Media"): "Normal",
    ("Corta", "Media", "Larga"): "Normal",

    ("Corta", "Larga", "Corta"): "Normal",
    ("Corta", "Larga", "Media"): "Normal",
    ("Corta", "Larga", "Larga"): "Normal",

    ("Media", "Corta", "Corta"): "Rapido",
    ("Media", "Corta", "Media"): "Normal",
    ("Media", "Corta", "Larga"): "Normal",

    ("Media", "Media", "Corta"): "Normal",
    ("Media", "Media", "Media"): "Normal",
    ("Media", "Media", "Larga"): "Normal",

    ("Media", "Larga", "Corta"): "Normal",
    ("Media", "Larga", "Media"): "Normal",
    ("Media", "Larga", "Larga"): "Lento",

    ("Larga", "Corta", "Corta"): "Normal",
    ("Larga", "Corta", "Media"): "Normal",
    ("Larga", "Corta", "Larga"): "Normal",

    ("Larga", "Media", "Corta"): "Normal",
    ("Larga", "Media", "Media"): "Lento",
    ("Larga", "Media", "Larga"): "Lento",

    ("Larga", "Larga", "Corta"): "Normal",
    ("Larga", "Larga", "Media"): "Lento",
    ("Larga", "Larga", "Larga"): "Lento",
}


def rango_flotante(inicio, fin, paso):
    """Genera una secuencia flotante inclusiva."""
    valor = inicio
    while valor <= fin + 1e-9:
        yield round(valor, 10)
        valor += paso


# =========================
# MOTOR DE INFERENCIA MAMDANI
# Implicacion: MIN | Composicion: MAX | Defuzz: Centroide
# =========================
def inferir_tiempo_ciclo(cola_leguia_este, cola_angamos, cola_leguia_oeste, paso=0.1):
    """
    Ejecuta el FIS Mamdani completo y retorna el tiempo de ciclo por centroide.
    Entradas:
        cola_leguia_este: vehiculos en cola Leguia Este
        cola_angamos: vehiculos en cola Angamos
        cola_leguia_oeste: vehiculos en cola Leguia Oeste
    """
    pertenencias_leguia_este = fusificar_cola(cola_leguia_este)
    pertenencias_angamos = fusificar_cola(cola_angamos)
    pertenencias_leguia_oeste = fusificar_cola(cola_leguia_oeste)

    dominio_salida = list(rango_flotante(50.0, 100.0, paso))
    salida_agregada = {x: 0.0 for x in dominio_salida}
    etiquetas = ["Corta", "Media", "Larga"]

    for etiqueta_este in etiquetas:
        for etiqueta_angamos in etiquetas:
            for etiqueta_oeste in etiquetas:
                alfa_regla = min(
                    pertenencias_leguia_este[etiqueta_este],
                    pertenencias_angamos[etiqueta_angamos],
                    pertenencias_leguia_oeste[etiqueta_oeste],
                )
                if alfa_regla <= 0:
                    continue

                consecuente = REGLAS_FAM[(etiqueta_este, etiqueta_angamos, etiqueta_oeste)]

                for x in dominio_salida:
                    if consecuente == "Rapido":
                        mu_salida = pertenencia_ciclo_rapido(x)
                    elif consecuente == "Normal":
                        mu_salida = pertenencia_ciclo_normal(x)
                    else:
                        mu_salida = pertenencia_ciclo_lento(x)

                    salida_recortada = min(alfa_regla, mu_salida)
                    if salida_recortada > salida_agregada[x]:
                        salida_agregada[x] = salida_recortada

    # El numerador es la integral del momento: ∫ x * μ(x) dx
    numerador = sum(x * salida_agregada[x] for x in dominio_salida)
    # El denominador es la integral del área: ∫ μ(x) dx
    denominador = sum(salida_agregada[x] for x in dominio_salida)
    # Calculamos el centroide
    tiempo_ciclo = numerador / denominador if denominador != 0 else 0.0

    return (
        tiempo_ciclo,
        pertenencias_leguia_este,
        pertenencias_angamos,
        pertenencias_leguia_oeste,
    )


# =========================
# CALCULO DE TIEMPOS VERDES
# FR = Flujo_vehicular / Flujo_saturacion
# IFR = suma de FRs
# PR_i = FR_i / IFR
# Verde_i = (TiempoCiclo - LTI) * PR_i
# =========================
def calcular_tiempos_verde(tiempo_ciclo):
    fr_leguia_este = FLUJO_VEHICULAR_LEGUIA_ESTE / FLUJO_SATURACION_LEGUIA_ESTE
    fr_angamos = FLUJO_VEHICULAR_ANGAMOS / FLUJO_SATURACION_ANGAMOS
    fr_leguia_oeste = FLUJO_VEHICULAR_LEGUIA_OESTE / FLUJO_SATURACION_LEGUIA_OESTE

    ifr_total = fr_leguia_este + fr_angamos + fr_leguia_oeste
    pr_leguia_este = fr_leguia_este / ifr_total
    pr_angamos = fr_angamos / ifr_total
    pr_leguia_oeste = fr_leguia_oeste / ifr_total
    tiempo_efectivo = tiempo_ciclo - TIEMPO_PERDIDO_TOTAL

    return {
        "FR": {
            "leguia_este": fr_leguia_este,
            "angamos": fr_angamos,
            "leguia_oeste": fr_leguia_oeste,
        },
        "IFR": ifr_total,
        "PR": {
            "leguia_este": pr_leguia_este,
            "angamos": pr_angamos,
            "leguia_oeste": pr_leguia_oeste,
        },
        "tiempos_verde": {
            "leguia_este": round(tiempo_efectivo * pr_leguia_este),
            "angamos": round(tiempo_efectivo * pr_angamos),
            "leguia_oeste": round(tiempo_efectivo * pr_leguia_oeste),
        },
    }


def sistema_difuso_semaforo(cola_leguia_este, cola_angamos, cola_leguia_oeste):
    """Retorna ciclo de tiempo total y segundos de verde por carril."""
    (
        tiempo_ciclo,
        pertenencias_leguia_este,
        pertenencias_angamos,
        pertenencias_leguia_oeste,
    ) = inferir_tiempo_ciclo(cola_leguia_este, cola_angamos, cola_leguia_oeste)
    resultado_verdes = calcular_tiempos_verde(tiempo_ciclo)

    return {
        "pertenencias": {
            "leguia_este": pertenencias_leguia_este,
            "angamos": pertenencias_angamos,
            "leguia_oeste": pertenencias_leguia_oeste,
        },
        "tiempo_ciclo_centroide": round(tiempo_ciclo, 3),
        "tiempo_ciclo_redondeado": round(tiempo_ciclo),
        "FR": resultado_verdes["FR"],
        "IFR": round(resultado_verdes["IFR"], 4),
        "PR": resultado_verdes["PR"],
        "tiempos_verde": resultado_verdes["tiempos_verde"],
    }