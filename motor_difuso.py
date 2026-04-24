TIEMPO_PERDIDO_TOTAL = 6 

FLUJO_SATURACION_LEGUIA_ESTE = 1943   
FLUJO_SATURACION_ANGAMOS = 833       
FLUJO_SATURACION_LEGUIA_OESTE = 1943  

FLUJO_VEHICULAR_LEGUIA_ESTE = 1848    
FLUJO_VEHICULAR_ANGAMOS = 506        
FLUJO_VEHICULAR_LEGUIA_OESTE = 1866

def pertenencia_corta(valor):
    if valor <= 0:
        return 1.0
    if 0 < valor < 25:
        return (25 - valor) / 25
    return 0.0

def pertenencia_media(valor):
    if valor < 10 or valor >= 40:
        return 0.0
    if 10 <= valor <= 25:
        return (valor - 10) / 15
    if 25 < valor < 40:
        return (40 - valor) / 15
    return 0.0

def pertenencia_larga(valor):
    if valor <= 25:
        return 0.0
    if 25 < valor < 50:
        return (valor - 25) / 25
    return 1.0


def pertenencia_ciclo_rapido(valor):
    if valor >= 75:
        return 0.0
    if 50 <= valor < 75:
        return (75 - valor) / 25
    return 0.0

def pertenencia_ciclo_normal(valor):
    if valor < 60 or valor >= 90:
        return 0.0
    if 60 <= valor <= 75:
        return (valor - 60) / 15
    if 75 < valor < 90:
        return (90 - valor) / 15
    return 0.0


def pertenencia_ciclo_lento(valor):
    if valor <= 75:
        return 0.0
    if 75 < valor < 100:
        return (valor - 75) / 25
    return 1.0

def fusificar_cola(cola):
    return {
        "Corta": pertenencia_corta(cola),
        "Media": pertenencia_media(cola),
        "Larga": pertenencia_larga(cola),
    }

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
    valor = inicio
    while valor <= fin + 1e-9:
        yield round(valor, 10)
        valor += paso

def inferir_tiempo_ciclo(cola_leguia_este, cola_angamos, cola_leguia_oeste, paso=0.1):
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

    numerador = sum(x * salida_agregada[x] for x in dominio_salida)
    denominador = sum(salida_agregada[x] for x in dominio_salida)

    tiempo_ciclo = numerador / denominador if denominador != 0 else 0.0

    return (
        tiempo_ciclo,
        pertenencias_leguia_este,
        pertenencias_angamos,
        pertenencias_leguia_oeste,
    )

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

def iniciar_aplicacion():
    from interfaz import iniciar_interfaz

    iniciar_interfaz()

if __name__ == "__main__":
    iniciar_aplicacion()