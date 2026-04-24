import tkinter as tk
from tkinter import messagebox, ttk
import math

from motor_difuso import (
    REGLAS_FAM,
    TIEMPO_PERDIDO_TOTAL,
    pertenencia_ciclo_lento,
    pertenencia_ciclo_normal,
    pertenencia_ciclo_rapido,
    pertenencia_corta,
    pertenencia_larga,
    pertenencia_media,
    rango_flotante,
    sistema_difuso_semaforo,
)


class InterfazSemaforoDifuso:
    def __init__(self, ventana):
        self.ventana = ventana
        self.ventana.title("Sistema Difuso de Trafico - Chiclayo")
        self.ventana.geometry("980x660")
        self.ventana.minsize(900, 620)

        self.cola_leguia_este_var = tk.StringVar(value="49")
        self.cola_angamos_var = tk.StringVar(value="23")
        self.cola_leguia_oeste_var = tk.StringVar(value="43")

        self.texto_ciclo_centroide = tk.StringVar(value="-")
        self.texto_ciclo_redondeado = tk.StringVar(value="-")
        self.texto_ifr = tk.StringVar(value="-")
        self.texto_estado = tk.StringVar(value="Listo para calcular.")

        # LTI representa el total de tiempo ambar del ciclo completo.
        self.lti_total_ambar = TIEMPO_PERDIDO_TOTAL
        self.cambios_por_ciclo = 2

        self.estado_simulacion = {
            "colas": {"leguia_este": 0, "angamos": 0, "leguia_oeste": 0},
            "colas_simuladas": {"leguia_este": 0.0, "angamos": 0.0, "leguia_oeste": 0.0},
            "acumulado_salida": {"leguia_este": 0.0, "angamos": 0.0, "leguia_oeste": 0.0},
            "vehiculos_movimiento": [],
            "contador_ruta": {"leguia_este": 0, "angamos": 0, "leguia_oeste": 0},
            "carril_verde": "angamos",
            "eje_verde": "horizontal",
            "tiempo_ciclo": 0,
            "tiempos_verde": {"leguia_este": 0, "angamos": 0, "leguia_oeste": 0},
            "segundo_simulado": 0.0,
            "frame": 0,
        }
        self.animacion_activa = False

        self._crear_componentes()

    def _crear_componentes(self):
        contenedor = ttk.Frame(self.ventana, padding=16)
        contenedor.pack(fill="both", expand=True)
        contenedor.columnconfigure(0, weight=1)
        contenedor.columnconfigure(1, weight=2)

        panel_entrada = ttk.LabelFrame(contenedor, text="Entradas", padding=12)
        panel_entrada.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        ttk.Label(panel_entrada, text="Leguia Este:").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Entry(panel_entrada, textvariable=self.cola_leguia_este_var, width=18).grid(row=1, column=0, sticky="w")

        ttk.Label(panel_entrada, text="Angamos:").grid(row=2, column=0, sticky="w", pady=(10, 4))
        ttk.Entry(panel_entrada, textvariable=self.cola_angamos_var, width=18).grid(row=3, column=0, sticky="w")

        ttk.Label(panel_entrada, text="Leguia Oeste:").grid(row=4, column=0, sticky="w", pady=(10, 4))
        ttk.Entry(panel_entrada, textvariable=self.cola_leguia_oeste_var, width=18).grid(row=5, column=0, sticky="w")

        ttk.Button(panel_entrada, text="Calcular", command=self.calcular).grid(row=6, column=0, sticky="ew", pady=(14, 6))
        ttk.Button(panel_entrada, text="Restablecer ejemplo", command=self.restablecer_ejemplo).grid(row=7, column=0, sticky="ew")
        ttk.Button(panel_entrada, text="Paso a paso difuso", command=self.mostrar_paso_a_paso).grid(
            row=8, column=0, sticky="ew", pady=(10, 0)
        )

        panel_salida = ttk.LabelFrame(contenedor, text="Resultados", padding=12)
        panel_salida.grid(row=0, column=1, sticky="nsew")
        panel_salida.columnconfigure(0, weight=1)

        panel_metricas = ttk.Frame(panel_salida)
        panel_metricas.grid(row=0, column=0, sticky="ew")
        panel_metricas.columnconfigure(0, weight=1)
        panel_metricas.columnconfigure(1, weight=1)

        resumen = ttk.Frame(panel_metricas)
        resumen.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        resumen.columnconfigure(1, weight=1)

        ttk.Label(resumen, text="Tiempo de ciclo (centroide):").grid(row=0, column=0, sticky="w")
        ttk.Label(resumen, textvariable=self.texto_ciclo_centroide).grid(row=0, column=1, sticky="w", padx=(6, 0))

        ttk.Label(resumen, text="Tiempo de ciclo (redondeado):").grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Label(resumen, textvariable=self.texto_ciclo_redondeado).grid(row=1, column=1, sticky="w", padx=(6, 0), pady=(6, 0))

        ttk.Label(resumen, text="Relación de flujo de la intersección (IFR):").grid(row=2, column=0, sticky="w", pady=(6, 0))
        ttk.Label(resumen, textvariable=self.texto_ifr).grid(row=2, column=1, sticky="w", padx=(6, 0), pady=(6, 0))

        panel_ratios = ttk.LabelFrame(panel_metricas, text="Flujos y reparto", padding=8)
        panel_ratios.grid(row=0, column=1, sticky="nsew")
        panel_ratios.columnconfigure(0, weight=1)

        self.tabla_ratios = ttk.Treeview(
            panel_ratios,
            columns=("fr", "pr"),
            show="headings",
            height=3,
        )
        self.tabla_ratios.grid(row=0, column=0, sticky="nsew")
        self.tabla_ratios.heading("fr", text="Relación de flujo")
        self.tabla_ratios.heading("pr", text="Proporción de fase")
        self.tabla_ratios.column("fr", width=160, anchor="center")
        self.tabla_ratios.column("pr", width=190, anchor="center")

        self.canvas_verdes = tk.Canvas(panel_salida, width=560, height=220, bg="#f6f7f9", highlightthickness=0)
        self.canvas_verdes.grid(row=1, column=0, sticky="ew", pady=(10, 8))

        panel_simulacion = ttk.LabelFrame(panel_salida, text="Simulacion visual", padding=8)
        panel_simulacion.grid(row=2, column=0, sticky="ew", pady=(6, 8))
        panel_simulacion.columnconfigure(0, weight=1)

        self.canvas_simulacion = tk.Canvas(panel_simulacion, width=640, height=320, bg="#b8b8b8", highlightthickness=0)
        self.canvas_simulacion.grid(row=0, column=0, sticky="ew")

        ttk.Label(
            panel_simulacion,
            text="La cola visual se limita para dibujo, pero conserva el valor real ingresado.",
            foreground="#4f5d75",
        ).grid(row=1, column=0, sticky="w", pady=(6, 0))

        ttk.Label(panel_salida, textvariable=self.texto_estado, foreground="#2a4d69").grid(row=3, column=0, sticky="w")

        self._actualizar_canvas_verdes({"leguia_este": 0, "angamos": 0, "leguia_oeste": 0})
        self._iniciar_animacion()

    def _leer_cola(self, nombre_carril, variable_texto):
        texto = variable_texto.get().strip()
        if texto == "":
            raise ValueError(f"{nombre_carril}: ingresa un valor mayor o igual a 0.")

        try:
            valor = int(texto)
        except ValueError as error:
            raise ValueError(f"{nombre_carril}: solo se aceptan enteros.") from error

        if valor < 0:
            raise ValueError(f"{nombre_carril}: el valor debe ser mayor o igual a 0.")
        return valor

    def _actualizar_canvas_verdes(self, tiempos_verde):
        self.canvas_verdes.delete("all")
        ancho_base = 380
        alto_barra = 32
        separacion = 26
        margen_x = 150
        margen_y = 28
        maximo = max(tiempos_verde.values()) if tiempos_verde else 1
        maximo = max(maximo, 1)

        colores = {
            "leguia_este": "#2a9d8f",
            "angamos": "#f4a261",
            "leguia_oeste": "#264653",
        }
        nombres = {
            "leguia_este": "Leguia Este",
            "angamos": "Angamos",
            "leguia_oeste": "Leguia Oeste",
        }

        for indice, clave in enumerate(["leguia_este", "angamos", "leguia_oeste"]):
            y0 = margen_y + indice * (alto_barra + separacion)
            y1 = y0 + alto_barra
            valor = tiempos_verde.get(clave, 0)
            ancho = int((valor / maximo) * ancho_base)

            self.canvas_verdes.create_text(22, (y0 + y1) / 2, anchor="w", text=nombres[clave], fill="#1f1f1f")
            self.canvas_verdes.create_rectangle(margen_x, y0, margen_x + ancho, y1, fill=colores[clave], width=0)
            self.canvas_verdes.create_text(margen_x + ancho + 10, (y0 + y1) / 2, anchor="w", text=f"{valor} s", fill="#1f1f1f")

    def _iniciar_animacion(self):
        if self.animacion_activa:
            return
        self.animacion_activa = True
        self._animar_simulacion()

    def _actualizar_estado_simulacion(self, cola_leguia_este, cola_angamos, cola_leguia_oeste, tiempos_verde, tiempo_ciclo):
        self.estado_simulacion["colas"] = {
            "leguia_este": cola_leguia_este,
            "angamos": cola_angamos,
            "leguia_oeste": cola_leguia_oeste,
        }
        self.estado_simulacion["colas_simuladas"] = {
            "leguia_este": float(cola_leguia_este),
            "angamos": float(cola_angamos),
            "leguia_oeste": float(cola_leguia_oeste),
        }
        self.estado_simulacion["acumulado_salida"] = {
            "leguia_este": 0.0,
            "angamos": 0.0,
            "leguia_oeste": 0.0,
        }
        self.estado_simulacion["vehiculos_movimiento"] = []
        self.estado_simulacion["contador_ruta"] = {"leguia_este": 0, "angamos": 0, "leguia_oeste": 0}
        self.estado_simulacion["tiempos_verde"] = dict(tiempos_verde)
        self.estado_simulacion["tiempo_ciclo"] = max(0, int(round(tiempo_ciclo)))
        self.estado_simulacion["tiempo_restante_ciclo"] = max(0, int(round(tiempo_ciclo)))
        self.estado_simulacion["segundo_simulado"] = 0.0

        carril_verde = max(tiempos_verde, key=tiempos_verde.get)
        self.estado_simulacion["carril_verde"] = carril_verde
        if tiempos_verde["angamos"] >= max(tiempos_verde["leguia_este"], tiempos_verde["leguia_oeste"]):
            self.estado_simulacion["eje_verde"] = "horizontal"
        else:
            self.estado_simulacion["eje_verde"] = "vertical"

    def _animar_simulacion(self):
        self.estado_simulacion["frame"] += 1
        self.estado_simulacion["segundo_simulado"] += 0.25
        self._actualizar_colas_simuladas(0.25)
        self._actualizar_vehiculos_movimiento(0.25)
        self._dibujar_simulacion()
        self.ventana.after(130, self._animar_simulacion)

    def _actualizar_colas_simuladas(self, dt):
        tiempos_verde = self.estado_simulacion["tiempos_verde"]
        estados, _, _, _ = self._fase_semaforo()
        colas_sim = self.estado_simulacion["colas_simuladas"]
        acumulado = self.estado_simulacion["acumulado_salida"]

        for carril in ["angamos", "leguia_este", "leguia_oeste"]:
            if estados[carril] != "verde":
                continue
            if colas_sim[carril] <= 0:
                continue

            # Tasa de salida proporcional al verde asignado para mantener coherencia.
            tasa_salida = 0.10 + (tiempos_verde.get(carril, 0) / 70.0)
            acumulado[carril] += dt * tasa_salida

            while acumulado[carril] >= 1.0 and colas_sim[carril] > 0:
                colas_sim[carril] -= 1.0
                acumulado[carril] -= 1.0
                self._agregar_vehiculo_movimiento(carril)

    def _siguiente_destino(self, origen):
        contador = self.estado_simulacion["contador_ruta"]
        indice = contador.get(origen, 0)
        bloque = (indice // 2) % 2
        contador[origen] = indice + 1

        if origen == "angamos":
            return "leguia_oeste" if bloque == 0 else "leguia_este"

        if origen == "leguia_este":
            # Alterna 2 de frente (hacia oeste) y 2 girando a Angamos.
            return "leguia_oeste" if bloque == 0 else "angamos"

        # origen == "leguia_oeste"
        # Alterna 2 de frente (hacia este) y 2 girando a Angamos.
        return "leguia_este" if bloque == 0 else "angamos"

    def _agregar_vehiculo_movimiento(self, origen):
        destino = self._siguiente_destino(origen)
        self.estado_simulacion["vehiculos_movimiento"].append(
            {
                "origen": origen,
                "destino": destino,
                "progreso": 0.0,
                "velocidad": 0.34,
            }
        )

    def _actualizar_vehiculos_movimiento(self, dt):
        activos = []
        for vehiculo in self.estado_simulacion["vehiculos_movimiento"]:
            vehiculo["progreso"] += dt * vehiculo["velocidad"]
            if vehiculo["progreso"] < 1.0:
                activos.append(vehiculo)
        self.estado_simulacion["vehiculos_movimiento"] = activos

    def _fase_semaforo(self):
        tiempos_verde = self.estado_simulacion["tiempos_verde"]
        tiempo_ciclo = self.estado_simulacion["tiempo_ciclo"]

        verde_horizontal = int(tiempos_verde.get("angamos", 0))
        verde_vertical = int(max(tiempos_verde.get("leguia_este", 0), tiempos_verde.get("leguia_oeste", 0)))

        if tiempo_ciclo <= 0 or (verde_horizontal == 0 and verde_vertical == 0):
            estados = {"angamos": "verde", "leguia_este": "rojo", "leguia_oeste": "rojo"}
            return estados, 0, "verde_horizontal", 0

        duraciones_ambar = self._duraciones_ambar()
        amarillo_vertical = duraciones_ambar[0]
        amarillo_horizontal = sum(duraciones_ambar[1:]) if len(duraciones_ambar) > 1 else duraciones_ambar[0]

        duracion_total = verde_vertical + amarillo_vertical + verde_horizontal + amarillo_horizontal
        if duracion_total <= 0:
            estados = {"angamos": "verde", "leguia_este": "rojo", "leguia_oeste": "rojo"}
            return estados, 0, "verde_horizontal", 0

        segundo = self.estado_simulacion["segundo_simulado"] % duracion_total
        if segundo < verde_vertical:
            restante = int(math.ceil(verde_vertical - segundo))
            estados = {"angamos": "rojo", "leguia_este": "verde", "leguia_oeste": "verde"}
            return estados, restante, "verde_vertical", verde_vertical

        if segundo < verde_vertical + amarillo_vertical:
            restante = int(math.ceil(verde_vertical + amarillo_vertical - segundo))
            estados = {"angamos": "rojo", "leguia_este": "amarillo", "leguia_oeste": "amarillo"}
            return estados, restante, "amarillo_vertical", amarillo_vertical

        if segundo < verde_vertical + amarillo_vertical + verde_horizontal:
            restante = int(math.ceil(verde_vertical + amarillo_vertical + verde_horizontal - segundo))
            estados = {"angamos": "verde", "leguia_este": "rojo", "leguia_oeste": "rojo"}
            return estados, restante, "verde_horizontal", verde_horizontal

        restante = int(math.ceil(duracion_total - segundo))
        estados = {"angamos": "amarillo", "leguia_este": "rojo", "leguia_oeste": "rojo"}
        return estados, restante, "amarillo_horizontal", amarillo_horizontal

    def _duraciones_ambar(self):
        cambios = max(1, int(self.cambios_por_ciclo))
        total = max(0, int(self.lti_total_ambar))

        base = total // cambios
        resto = total % cambios
        return [base + (1 if indice < resto else 0) for indice in range(cambios)]

    def _velocidad_por_verde(self, tiempo_verde):
        if tiempo_verde <= 0:
            return 1.0
        return min(5.5, 1.0 + (tiempo_verde / 10.0))

    def _onda_verde(self, carril):
        estados, _, _, _ = self._fase_semaforo()
        if estados.get(carril) != "verde":
            return 0.0
        return (math.sin(self.estado_simulacion["segundo_simulado"] * 5.0) + 1.0) * 0.5

    def _punto_ruta(self, origen, destino, progreso, centro_x, centro_y, grosor_via):
        entrada_x = centro_x - grosor_via // 2 - 8
        entrada_y = centro_y - grosor_via // 2 - 8
        salida_y = centro_y + grosor_via // 2 + 8

        # Carriles de referencia para separar entrada/salida y evitar choque visual con colas.
        carril_angamos_entrada_y = centro_y - 10
        carril_angamos_salida_y = centro_y + 8
        carril_vertical_entrada_norte_x = centro_x + 8
        carril_vertical_entrada_sur_x = centro_x - 18
        carril_vertical_salida_norte_x = centro_x - 30
        carril_vertical_salida_sur_x = centro_x + 20

        if origen == "angamos":
            if progreso < 0.45:
                t = progreso / 0.45
                x = int(entrada_x + t * (grosor_via // 2 + 16))
                y = carril_angamos_entrada_y
                return x, y, x + 18, y + 10

            t = (progreso - 0.45) / 0.55
            if destino == "leguia_este":
                # Giro hacia el carril vertical de salida superior (no el de cola de entrada).
                x = carril_vertical_salida_norte_x
                y = int(centro_y - 12 - t * 78)
                return x, y, x + 10, y + 16
            # Giro hacia carril vertical de salida inferior (separado de cola inferior).
            x = carril_vertical_salida_sur_x
            y = int(centro_y + 12 + t * 78)
            return x, y, x + 10, y + 16

        if origen == "leguia_este":
            if destino == "angamos":
                if progreso < 0.45:
                    t = progreso / 0.45
                    x = carril_vertical_entrada_norte_x
                    y = int(entrada_y + t * (grosor_via // 2 + 18))
                    return x, y, x + 10, y + 16
                t = (progreso - 0.45) / 0.55
                x = int(centro_x + 6 - t * 74)
                # Salida a Angamos por carril inferior (no el de cola de Angamos).
                y = carril_angamos_salida_y
                return x, y, x + 18, y + 10

            # Avance de frente por carril vertical de salida inferior.
            x = carril_vertical_salida_sur_x
            y = int(entrada_y + progreso * 150)
            return x, y, x + 10, y + 16

        if origen == "leguia_oeste":
            if destino == "angamos":
                if progreso < 0.45:
                    t = progreso / 0.45
                    x = carril_vertical_entrada_sur_x
                    y = int(salida_y - t * (grosor_via // 2 + 18))
                    return x, y, x + 10, y + 16
                t = (progreso - 0.45) / 0.55
                x = int(centro_x - 14 - t * 74)
                # Salida a Angamos por carril inferior (evita superponer cola de Angamos).
                y = carril_angamos_salida_y
                return x, y, x + 18, y + 10

            # Avance de frente por carril vertical de salida superior.
            x = carril_vertical_salida_norte_x
            y = int(salida_y - progreso * 150)
            return x, y, x + 10, y + 16

        return 0, 0, 0, 0

    def _color_por_ciclo(self):
        tiempo_ciclo = self.estado_simulacion["tiempo_ciclo"]
        if tiempo_ciclo <= 0:
            return "#7f8c8d"
        if tiempo_ciclo <= 70:
            return "#27ae60"
        if tiempo_ciclo <= 85:
            return "#f39c12"
        return "#c0392b"

    def _dibujar_simulacion(self):
        self.canvas_simulacion.delete("all")
        ancho = max(self.canvas_simulacion.winfo_width(), int(self.canvas_simulacion.cget("width")))
        alto = max(self.canvas_simulacion.winfo_height(), int(self.canvas_simulacion.cget("height")))

        colores = {
            "leguia_este": "#e74c3c",
            "angamos": "#00b4d8",
            "leguia_oeste": "#f39c12",
        }

        colas_reales = self.estado_simulacion["colas"]
        colas_sim = self.estado_simulacion["colas_simuladas"]
        cola_angamos_actual = max(0, int(round(colas_sim.get("angamos", 0))))
        cola_leguia_este_actual = max(0, int(round(colas_sim.get("leguia_este", 0))))
        cola_leguia_oeste_actual = max(0, int(round(colas_sim.get("leguia_oeste", 0))))
        descargados_angamos = max(0, colas_reales.get("angamos", 0) - cola_angamos_actual)
        descargados_leguia_este = max(0, colas_reales.get("leguia_este", 0) - cola_leguia_este_actual)
        descargados_leguia_oeste = max(0, colas_reales.get("leguia_oeste", 0) - cola_leguia_oeste_actual)
        estados_semaforo, contador_fase, fase_actual, duracion_fase = self._fase_semaforo()
        tiempos_verde = self.estado_simulacion["tiempos_verde"]
        color_ciclo = self._color_por_ciclo()
        tiempo_ciclo = self.estado_simulacion["tiempo_ciclo"]
        segundo_mod = self.estado_simulacion["segundo_simulado"] % tiempo_ciclo if tiempo_ciclo > 0 else 0.0
        tiempo_restante_ciclo = max(0, int(math.ceil(tiempo_ciclo - segundo_mod))) if tiempo_ciclo > 0 else 0
        self.estado_simulacion["tiempo_restante_ciclo"] = tiempo_restante_ciclo

        centro_x = int(ancho * 0.62)
        centro_y = alto // 2
        grosor_via = 72
        borde_izquierdo_interseccion = centro_x - grosor_via // 2
        borde_superior_interseccion = centro_y - grosor_via // 2
        borde_inferior_interseccion = centro_y + grosor_via // 2

        # Vias principales (interseccion en T)
        self.canvas_simulacion.create_rectangle(
            0,
            centro_y - grosor_via // 2,
            centro_x + grosor_via // 2,
            centro_y + grosor_via // 2,
            fill="#101010",
            width=0,
        )
        self.canvas_simulacion.create_rectangle(centro_x - grosor_via // 2, 0, centro_x + grosor_via // 2, alto, fill="#101010", width=0)

        # Interseccion
        self.canvas_simulacion.create_rectangle(
            centro_x - grosor_via // 2,
            centro_y - grosor_via // 2,
            centro_x + grosor_via // 2,
            centro_y + grosor_via // 2,
            outline=color_ciclo,
            width=3,
        )

        # Lineas discontinuas
        for x in range(12, centro_x + grosor_via // 2, 32):
            self.canvas_simulacion.create_line(x, centro_y, x + 12, centro_y, fill="#f2f2f2", width=3)
        for y in range(12, alto, 32):
            self.canvas_simulacion.create_line(centro_x, y, centro_x, y + 12, fill="#f2f2f2", width=3)

        self.canvas_simulacion.create_text(20, centro_y - 54, text="ANGAMOS", anchor="w", fill="#202020")
        self.canvas_simulacion.create_text(centro_x + 52, 18, text="LEGUIA ESTE", anchor="w", fill="#202020")
        self.canvas_simulacion.create_text(centro_x + 48, alto - 20, text="LEGUIA OESTE", anchor="w", fill="#202020")

        # Panel principal del ciclo para que sea mucho mas visible.
        panel_x0 = 14
        panel_y0 = 10
        panel_x1 = 230
        panel_y1 = 88
        self.canvas_simulacion.create_rectangle(panel_x0, panel_y0, panel_x1, panel_y1, fill="#fef3c7", outline=color_ciclo, width=2)
        self.canvas_simulacion.create_text(panel_x0 + 8, panel_y0 + 12, text="TIEMPO DE CICLO", anchor="w", fill="#7c2d12", font=("Segoe UI", 9, "bold"))
        self.canvas_simulacion.create_text(
            (panel_x0 + panel_x1) // 2,
            panel_y0 + 36,
            text=f"{self.estado_simulacion['tiempo_ciclo']} s",
            fill=color_ciclo,
            font=("Segoe UI", 19, "bold"),
        )
        self.canvas_simulacion.create_text(
            (panel_x0 + panel_x1) // 2,
            panel_y0 + 62,
            text=f"Restante: {tiempo_restante_ciclo} s",
            fill="#1f2937",
            font=("Segoe UI", 10, "bold"),
        )

        self.canvas_simulacion.create_text(
            centro_x + 52,
            centro_y - 18,
            text=f"LTI ambar total: {self.lti_total_ambar}s por ciclo ({self.cambios_por_ciclo} cambios)",
            anchor="w",
            fill="#2c3e50",
        )
        self.canvas_simulacion.create_text(
            centro_x + 52,
            centro_y - 10,
            text=f"Fase: {fase_actual.replace('_', ' ')}",
            anchor="w",
            fill="#2c3e50",
        )

        # Tres semaforos (uno por aproximacion)
        self._dibujar_semaforo(centro_x - 120, centro_y - 108, estados_semaforo["angamos"], "ANG", contador_fase)
        self._dibujar_semaforo(centro_x + 52, 24, estados_semaforo["leguia_este"], "L-E", contador_fase)
        self._dibujar_semaforo(centro_x + 52, alto - 114, estados_semaforo["leguia_oeste"], "L-O", contador_fase)

        # Cola Angamos (horizontal, izquierda -> derecha)
        cola_angamos = min(cola_angamos_actual, 18)
        vel_angamos = self._velocidad_por_verde(tiempos_verde.get("angamos", 0))
        avance_onda_angamos = int(self._onda_verde("angamos") * 4)
        for indice in range(cola_angamos):
            # Todos los vehiculos en cola esperan antes de la linea de pare,
            # fuera del recuadro de interseccion.
            x1 = borde_izquierdo_interseccion - 8 - indice * 24 + (avance_onda_angamos if indice < 2 else 0)
            x0 = x1 - 18
            x1 = x0 + 18
            if x1 < 4:
                continue
            y0 = centro_y - 15
            y1 = y0 + 10
            self.canvas_simulacion.create_rectangle(x0, y0, x1, y1, fill=colores["angamos"], outline="#222", width=1)

        # Cola Leguia Este (vertical arriba -> abajo)
        cola_leguia_este = min(cola_leguia_este_actual, 14)
        vel_leguia_este = self._velocidad_por_verde(tiempos_verde.get("leguia_este", 0))
        avance_leguia_este = int(self._onda_verde("leguia_este") * 4)
        for indice in range(cola_leguia_este):
            y1_base = borde_superior_interseccion - 8 - indice * 22
            y1 = y1_base + (avance_leguia_este if indice < 2 else 0)
            y0 = y1 - 16
            if y1 < 4:
                continue
            if y0 > borde_superior_interseccion - 2 and y1 < borde_superior_interseccion + 26:
                # Evita invadir el cuadro de interseccion.
                continue
            x0 = centro_x + 8
            x1 = x0 + 10
            self.canvas_simulacion.create_rectangle(x0, y0, x1, y1, fill=colores["leguia_este"], outline="#222", width=1)

        # Cola Leguia Oeste (vertical abajo -> arriba)
        cola_leguia_oeste = min(cola_leguia_oeste_actual, 14)
        vel_leguia_oeste = self._velocidad_por_verde(tiempos_verde.get("leguia_oeste", 0))
        avance_leguia_oeste = int(self._onda_verde("leguia_oeste") * 4)
        for indice in range(cola_leguia_oeste):
            y0_base = borde_inferior_interseccion + 8 + indice * 22
            y0 = y0_base - (avance_leguia_oeste if indice < 2 else 0)
            y1 = y0 + 16
            if y0 > alto - 4:
                continue
            if y1 > borde_inferior_interseccion - 2 and y0 < borde_inferior_interseccion + 26:
                # Evita invadir el cuadro de interseccion.
                continue
            x0 = centro_x - 18
            x1 = x0 + 10
            self.canvas_simulacion.create_rectangle(x0, y0, x1, y1, fill=colores["leguia_oeste"], outline="#222", width=1)

        # Vehiculos que ya salieron de la cola y cruzan la interseccion.
        for vehiculo in self.estado_simulacion["vehiculos_movimiento"]:
            x0, y0, x1, y1 = self._punto_ruta(
                vehiculo["origen"],
                vehiculo["destino"],
                vehiculo["progreso"],
                centro_x,
                centro_y,
                grosor_via,
            )
            color = colores.get(vehiculo["origen"], "#777")
            self.canvas_simulacion.create_rectangle(x0, y0, x1, y1, fill=color, outline="#222", width=1)

        self.canvas_simulacion.create_text(
            14,
            alto - 54,
            text=(
                f"Cola Angamos: {cola_angamos_actual} (entrada {colas_reales.get('angamos', 0)}) | "
                f"Descargados: {descargados_angamos} | Velocidad: {vel_angamos:.1f}"
            ),
            anchor="w",
            fill="#202020",
        )
        self.canvas_simulacion.create_text(
            14,
            alto - 36,
            text=(
                f"Cola Leguia Este: {cola_leguia_este_actual} (entrada {colas_reales.get('leguia_este', 0)}) | "
                f"Descargados: {descargados_leguia_este} | Velocidad: {vel_leguia_este:.1f}"
            ),
            anchor="w",
            fill="#202020",
        )
        self.canvas_simulacion.create_text(
            14,
            alto - 18,
            text=(
                f"Cola Leguia Oeste: {cola_leguia_oeste_actual} (entrada {colas_reales.get('leguia_oeste', 0)}) | "
                f"Descargados: {descargados_leguia_oeste} | Velocidad: {vel_leguia_oeste:.1f}"
            ),
            anchor="w",
            fill="#202020",
        )

    def _dibujar_semaforo(self, x, y, estado, etiqueta, contador_fase):
        self.canvas_simulacion.create_rectangle(x, y, x + 34, y + 82, fill="#2d3436", outline="#222")
        colores = {
            "rojo": ("#e74c3c", "#4a4a1f", "#1f7a4c"),
            "amarillo": ("#7d2a1c", "#f1c40f", "#1f7a4c"),
            "verde": ("#7d2a1c", "#4a4a1f", "#2ecc71"),
        }[estado]
        self.canvas_simulacion.create_oval(x + 8, y + 8, x + 26, y + 26, fill=colores[0], outline="")
        self.canvas_simulacion.create_oval(x + 8, y + 32, x + 26, y + 50, fill=colores[1], outline="")
        self.canvas_simulacion.create_oval(x + 8, y + 56, x + 26, y + 74, fill=colores[2], outline="")
        self.canvas_simulacion.create_text(x + 17, y - 8, text=etiqueta, anchor="s", fill="#2c3e50")
        self.canvas_simulacion.create_text(x + 44, y + 40, text=f"{contador_fase}s", anchor="w", fill="#2c3e50")

    def restablecer_ejemplo(self):
        self.cola_leguia_este_var.set("49")
        self.cola_angamos_var.set("23")
        self.cola_leguia_oeste_var.set("43")
        self.texto_estado.set("Valores de ejemplo cargados.")

    def _leer_entradas_actuales(self):
        cola_leguia_este = self._leer_cola("Leguia Este", self.cola_leguia_este_var)
        cola_angamos = self._leer_cola("Angamos", self.cola_angamos_var)
        cola_leguia_oeste = self._leer_cola("Leguia Oeste", self.cola_leguia_oeste_var)
        return cola_leguia_este, cola_angamos, cola_leguia_oeste

    def _convertir_xy(self, x, y, x_min, x_max, y_min, y_max, ancho, alto, margen):
        usable_ancho = ancho - 2 * margen
        usable_alto = alto - 2 * margen
        x_norm = 0.0 if x_max == x_min else (x - x_min) / (x_max - x_min)
        y_norm = 0.0 if y_max == y_min else (y - y_min) / (y_max - y_min)
        px = margen + x_norm * usable_ancho
        py = alto - margen - y_norm * usable_alto
        return px, py

    def _dibujar_ejes(self, canvas, x_min, x_max, ancho, alto, titulo):
        canvas.delete("all")
        margen = 36
        canvas.create_rectangle(margen, margen, ancho - margen, alto - margen, outline="#c4c4c4", width=1)
        canvas.create_text(margen, 16, text=titulo, anchor="w", fill="#1f2937")
        canvas.create_text(margen, alto - margen + 14, text=f"x: {x_min}", anchor="w", fill="#475569")
        canvas.create_text(ancho - margen, alto - margen + 14, text=f"x: {x_max}", anchor="e", fill="#475569")
        canvas.create_text(margen - 10, margen, text="1.0", anchor="e", fill="#475569")
        canvas.create_text(margen - 10, alto - margen, text="0.0", anchor="e", fill="#475569")
        return margen

    def _dibujar_series(self, canvas, x_min, x_max, series, titulo, valor_x=None, puntos=None, anotaciones=None):
        ancho = int(canvas.cget("width"))
        alto = int(canvas.cget("height"))
        margen = self._dibujar_ejes(canvas, x_min, x_max, ancho, alto, titulo)

        for nombre, color, datos in series:
            coords = []
            for x, y in datos:
                px, py = self._convertir_xy(x, y, x_min, x_max, 0.0, 1.0, ancho, alto, margen)
                coords.extend([px, py])
            if len(coords) >= 4:
                canvas.create_line(*coords, fill=color, width=2, smooth=True)
                canvas.create_text(ancho - margen - 4, coords[-1] - 6, text=nombre, anchor="e", fill=color)

        if valor_x is not None:
            x_linea, _ = self._convertir_xy(valor_x, 0, x_min, x_max, 0.0, 1.0, ancho, alto, margen)
            canvas.create_line(x_linea, margen, x_linea, alto - margen, fill="#0f172a", dash=(4, 3), width=1)
            canvas.create_text(x_linea + 4, margen + 6, text=f"x={valor_x}", anchor="nw", fill="#0f172a")

        if puntos:
            for _, color, x, y in puntos:
                px, py = self._convertir_xy(x, y, x_min, x_max, 0.0, 1.0, ancho, alto, margen)
                canvas.create_oval(px - 3, py - 3, px + 3, py + 3, fill=color, outline="")

        if anotaciones:
            for texto, x, y, color in anotaciones:
                px, py = self._convertir_xy(x, y, x_min, x_max, 0.0, 1.0, ancho, alto, margen)
                canvas.create_text(px, py, text=texto, fill=color, font=("Segoe UI", 9, "bold"))

    def _crear_series_entrada(self, valor):
        datos_corta = [(x, pertenencia_corta(x)) for x in range(0, 51)]
        datos_media = [(x, pertenencia_media(x)) for x in range(0, 51)]
        datos_larga = [(x, pertenencia_larga(x)) for x in range(0, 51)]
        puntos = [
            ("Corta", "#ef4444", valor, pertenencia_corta(valor)),
            ("Media", "#f59e0b", valor, pertenencia_media(valor)),
            ("Larga", "#10b981", valor, pertenencia_larga(valor)),
        ]
        series = [
            ("Corta", "#ef4444", datos_corta),
            ("Media", "#f59e0b", datos_media),
            ("Larga", "#10b981", datos_larga),
        ]
        return series, puntos

    def _inferir_tiempo_ciclo_detallado_local(self, cola_leguia_este, cola_angamos, cola_leguia_oeste, paso=0.1):
        pertenencias_leguia_este = {
            "Corta": pertenencia_corta(cola_leguia_este),
            "Media": pertenencia_media(cola_leguia_este),
            "Larga": pertenencia_larga(cola_leguia_este),
        }
        pertenencias_angamos = {
            "Corta": pertenencia_corta(cola_angamos),
            "Media": pertenencia_media(cola_angamos),
            "Larga": pertenencia_larga(cola_angamos),
        }
        pertenencias_leguia_oeste = {
            "Corta": pertenencia_corta(cola_leguia_oeste),
            "Media": pertenencia_media(cola_leguia_oeste),
            "Larga": pertenencia_larga(cola_leguia_oeste),
        }

        dominio_salida = list(rango_flotante(50.0, 100.0, paso))
        salida_agregada = {x: 0.0 for x in dominio_salida}
        etiquetas = ["Corta", "Media", "Larga"]
        reglas_activas = []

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
                    reglas_activas.append(
                        {
                            "antecedente": (etiqueta_este, etiqueta_angamos, etiqueta_oeste),
                            "alfa": alfa_regla,
                            "consecuente": consecuente,
                        }
                    )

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

        reglas_activas.sort(key=lambda regla: regla["alfa"], reverse=True)
        numerador = sum(x * salida_agregada[x] for x in dominio_salida)
        denominador = sum(salida_agregada[x] for x in dominio_salida)
        tiempo_ciclo = numerador / denominador if denominador != 0 else 0.0

        return {
            "entradas": {
                "leguia_este": cola_leguia_este,
                "angamos": cola_angamos,
                "leguia_oeste": cola_leguia_oeste,
            },
            "pertenencias": {
                "leguia_este": pertenencias_leguia_este,
                "angamos": pertenencias_angamos,
                "leguia_oeste": pertenencias_leguia_oeste,
            },
            "dominio_salida": dominio_salida,
            "salida_agregada": salida_agregada,
            "reglas_activas": reglas_activas,
            "numerador": numerador,
            "denominador": denominador,
            "tiempo_ciclo": tiempo_ciclo,
        }

    def mostrar_paso_a_paso(self):
        try:
            cola_leguia_este, cola_angamos, cola_leguia_oeste = self._leer_entradas_actuales()
        except ValueError as error:
            self.texto_estado.set(str(error))
            messagebox.showerror("Entrada invalida", str(error))
            return

        detalle = self._inferir_tiempo_ciclo_detallado_local(cola_leguia_este, cola_angamos, cola_leguia_oeste)

        ventana_detalle = tk.Toplevel(self.ventana)
        ventana_detalle.title("Paso a paso del sistema difuso")
        ventana_detalle.geometry("1080x760")
        ventana_detalle.minsize(980, 680)

        cabecera = ttk.Frame(ventana_detalle, padding=10)
        cabecera.pack(fill="x")
        ttk.Label(cabecera, text="Algoritmo Difuso - MAMDANI", foreground="#b91c1c", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(
            cabecera,
            text="1. Definir: Variables linguisticas de entrada y salida (rangos y funciones de pertenencia).",
        ).pack(anchor="w", pady=(6, 0))
        ttk.Label(
            cabecera,
            text="2. Construir la base de reglas: Reglas que representan la estrategia de control.",
        ).pack(anchor="w")
        ttk.Label(
            cabecera,
            text="3. Fusificar: Evaluar grados de pertenencia para las entradas.",
        ).pack(anchor="w")
        ttk.Label(
            cabecera,
            text="4. Razonamiento: Activar reglas usando inferencia Mamdani (MIN y MAX).",
        ).pack(anchor="w")
        ttk.Label(
            cabecera,
            text="5. Defusificar: Usar el centroide para obtener el tiempo de ciclo crisp.",
        ).pack(anchor="w")
        ttk.Label(
            cabecera,
            text=(
                f"Momento: {detalle['numerador']:.3f} | Area: {detalle['denominador']:.3f} | "
                f"Centroide: {detalle['tiempo_ciclo']:.3f} s"
            ),
        ).pack(anchor="w", pady=(4, 0))

        pestañas = ttk.Notebook(ventana_detalle)
        pestañas.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Fase 1: Definir
        tab_definir = ttk.Frame(pestañas)
        pestañas.add(tab_definir, text="1. Definir")
        tab_definir.columnconfigure(0, weight=1)

        ttk.Label(
            tab_definir,
            text="Variables de entrada (0..50): Corta, Media, Larga | Variable de salida (50..100): Rapido, Normal, Lento",
        ).grid(row=0, column=0, sticky="w", padx=10, pady=(8, 4))

        canvas_def_in = tk.Canvas(tab_definir, width=980, height=220, bg="#f8fafc", highlightthickness=0)
        canvas_def_in.grid(row=1, column=0, sticky="ew", padx=8, pady=(2, 6))
        series_in, _ = self._crear_series_entrada(25)
        self._dibujar_series(
            canvas_def_in,
            0,
            50,
            series_in,
            "Funciones de membresia de ENTRADA",
            anotaciones=[
                ("CORTA", 8, 0.86, "#ef4444"),
                ("MEDIA", 25, 0.94, "#f59e0b"),
                ("LARGA", 42, 0.86, "#10b981"),
            ],
        )

        canvas_def_out = tk.Canvas(tab_definir, width=980, height=220, bg="#f8fafc", highlightthickness=0)
        canvas_def_out.grid(row=2, column=0, sticky="ew", padx=8, pady=(2, 8))
        dominio_base = list(rango_flotante(50.0, 100.0, 0.1))
        series_out = [
            ("Rapido", "#ef4444", [(x, pertenencia_ciclo_rapido(x)) for x in dominio_base]),
            ("Normal", "#f59e0b", [(x, pertenencia_ciclo_normal(x)) for x in dominio_base]),
            ("Lento", "#10b981", [(x, pertenencia_ciclo_lento(x)) for x in dominio_base]),
        ]
        self._dibujar_series(
            canvas_def_out,
            50,
            100,
            series_out,
            "Funciones de membresia de SALIDA",
            anotaciones=[
                ("RAPIDO", 58, 0.86, "#ef4444"),
                ("NORMAL", 75, 0.94, "#f59e0b"),
                ("LENTO", 92, 0.86, "#10b981"),
            ],
        )

        # Fase 2: Construir base de reglas (27)
        tab_base_reglas = ttk.Frame(pestañas)
        pestañas.add(tab_base_reglas, text="2. Base de reglas")
        tab_base_reglas.columnconfigure(0, weight=1)
        tab_base_reglas.rowconfigure(1, weight=1)

        ttk.Label(tab_base_reglas, text="Base completa de 27 reglas (FAM)").grid(row=0, column=0, sticky="w", padx=10, pady=(8, 4))

        columnas_base = ("idx", "leguia_este", "angamos", "leguia_oeste", "salida")
        tabla_base = ttk.Treeview(tab_base_reglas, columns=columnas_base, show="headings", height=20)
        tabla_base.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        tabla_base.heading("idx", text="#")
        tabla_base.heading("leguia_este", text="Leguia Este")
        tabla_base.heading("angamos", text="Angamos")
        tabla_base.heading("leguia_oeste", text="Leguia Oeste")
        tabla_base.heading("salida", text="Salida")
        tabla_base.column("idx", width=50, anchor="center")
        tabla_base.column("leguia_este", width=160, anchor="center")
        tabla_base.column("angamos", width=160, anchor="center")
        tabla_base.column("leguia_oeste", width=160, anchor="center")
        tabla_base.column("salida", width=150, anchor="center")

        reglas_ordenadas = sorted(REGLAS_FAM.items(), key=lambda item: (item[0][0], item[0][1], item[0][2]))
        for indice, (antecedente, salida) in enumerate(reglas_ordenadas, start=1):
            tabla_base.insert("", "end", values=(indice, antecedente[0], antecedente[1], antecedente[2], salida))

        # Fase 3: Fusificar
        tab_fusificar = ttk.Frame(pestañas)
        pestañas.add(tab_fusificar, text="3. Fusificar")
        tab_fusificar.columnconfigure(0, weight=1)
        tab_fusificar.rowconfigure(1, weight=1)

        ttk.Label(
            tab_fusificar,
            text="Grados de pertenencia para los valores ingresados (Corta, Media, Larga)",
        ).grid(row=0, column=0, sticky="w", padx=10, pady=(8, 4))

        columnas_fz = ("variable", "valor", "corta", "media", "larga")
        tabla_fz = ttk.Treeview(tab_fusificar, columns=columnas_fz, show="headings", height=4)
        tabla_fz.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))
        tabla_fz.heading("variable", text="Variable")
        tabla_fz.heading("valor", text="Valor")
        tabla_fz.heading("corta", text="Corta")
        tabla_fz.heading("media", text="Media")
        tabla_fz.heading("larga", text="Larga")
        tabla_fz.column("variable", width=220, anchor="w")
        tabla_fz.column("valor", width=90, anchor="center")
        tabla_fz.column("corta", width=110, anchor="center")
        tabla_fz.column("media", width=110, anchor="center")
        tabla_fz.column("larga", width=110, anchor="center")

        pertenencias = detalle["pertenencias"]
        tabla_fz.insert(
            "",
            "end",
            values=(
                "Leguia Este",
                cola_leguia_este,
                f"{pertenencias['leguia_este']['Corta']:.4f}",
                f"{pertenencias['leguia_este']['Media']:.4f}",
                f"{pertenencias['leguia_este']['Larga']:.4f}",
            ),
        )
        tabla_fz.insert(
            "",
            "end",
            values=(
                "Angamos",
                cola_angamos,
                f"{pertenencias['angamos']['Corta']:.4f}",
                f"{pertenencias['angamos']['Media']:.4f}",
                f"{pertenencias['angamos']['Larga']:.4f}",
            ),
        )
        tabla_fz.insert(
            "",
            "end",
            values=(
                "Leguia Oeste",
                cola_leguia_oeste,
                f"{pertenencias['leguia_oeste']['Corta']:.4f}",
                f"{pertenencias['leguia_oeste']['Media']:.4f}",
                f"{pertenencias['leguia_oeste']['Larga']:.4f}",
            ),
        )

        # Fase 4: Razonamiento
        tab_razonamiento = ttk.Frame(pestañas)
        pestañas.add(tab_razonamiento, text="4. Razonamiento")
        tab_razonamiento.columnconfigure(0, weight=1)
        tab_razonamiento.rowconfigure(1, weight=1)

        ttk.Label(
            tab_razonamiento,
            text="Reglas activadas por inferencia Mamdani (alfa = MIN de antecedentes)",
        ).grid(row=0, column=0, sticky="w", padx=10, pady=(8, 4))

        columnas_act = ("antecedente", "alfa", "consecuente")
        tabla_act = ttk.Treeview(tab_razonamiento, columns=columnas_act, show="headings", height=18)
        tabla_act.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        tabla_act.heading("antecedente", text="Regla (Leg-E, Ang, Leg-O)")
        tabla_act.heading("alfa", text="Activacion alfa")
        tabla_act.heading("consecuente", text="Consecuente")
        tabla_act.column("antecedente", width=420, anchor="w")
        tabla_act.column("alfa", width=160, anchor="center")
        tabla_act.column("consecuente", width=140, anchor="center")

        for regla in detalle["reglas_activas"]:
            ant = regla["antecedente"]
            texto_ant = f"({ant[0]}, {ant[1]}, {ant[2]})"
            tabla_act.insert("", "end", values=(texto_ant, f"{regla['alfa']:.4f}", regla["consecuente"]))

        # Fase 5: Defusificar
        tab_defusificar = ttk.Frame(pestañas)
        pestañas.add(tab_defusificar, text="5. Defusificar")
        tab_defusificar.columnconfigure(0, weight=1)

        canvas_salida = tk.Canvas(tab_defusificar, width=980, height=420, bg="#f8fafc", highlightthickness=0)
        canvas_salida.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 6))

        dominio = detalle["dominio_salida"]
        serie_rapido = [(x, pertenencia_ciclo_rapido(x)) for x in dominio]
        serie_normal = [(x, pertenencia_ciclo_normal(x)) for x in dominio]
        serie_lento = [(x, pertenencia_ciclo_lento(x)) for x in dominio]
        serie_agregada = [(x, detalle["salida_agregada"][x]) for x in dominio]
        series_salida = [
            ("Rapido", "#ef4444", serie_rapido),
            ("Normal", "#f59e0b", serie_normal),
            ("Lento", "#10b981", serie_lento),
            ("Agregada", "#111827", serie_agregada),
        ]
        self._dibujar_series(
            canvas_salida,
            50,
            100,
            series_salida,
            "Salida agregada y centroide (metodo del centro de gravedad)",
            valor_x=round(detalle["tiempo_ciclo"], 3),
            anotaciones=[
                ("RAPIDO", 58, 0.80, "#ef4444"),
                ("NORMAL", 75, 0.88, "#f59e0b"),
                ("LENTO", 92, 0.80, "#10b981"),
                ("AGREGADA", 86, 0.55, "#111827"),
            ],
        )

        ttk.Label(
            tab_defusificar,
            text=(
                "Defusificacion por centroide: z* = Momento / Area. "
                f"z* = {detalle['tiempo_ciclo']:.3f} s"
            ),
        ).grid(row=1, column=0, sticky="w", padx=10, pady=(0, 8))

    def calcular(self):
        try:
            cola_leguia_este, cola_angamos, cola_leguia_oeste = self._leer_entradas_actuales()
        except ValueError as error:
            self.texto_estado.set(str(error))
            messagebox.showerror("Entrada invalida", str(error))
            return

        resultado = sistema_difuso_semaforo(cola_leguia_este, cola_angamos, cola_leguia_oeste)
        self.texto_ciclo_centroide.set(f"{resultado['tiempo_ciclo_centroide']} s")
        self.texto_ciclo_redondeado.set(f"{resultado['tiempo_ciclo_redondeado']} s")
        self.texto_ifr.set(f"{resultado['IFR']:.4f}")

        for item in self.tabla_ratios.get_children():
            self.tabla_ratios.delete(item)

        for carril in ["leguia_este", "angamos", "leguia_oeste"]:
            fr = resultado["FR"][carril]
            pr = resultado["PR"][carril]
            self.tabla_ratios.insert("", "end", values=(f"{carril}: {fr:.4f}", f"{carril}: {pr:.4f}"))

        self._actualizar_estado_simulacion(
            cola_leguia_este,
            cola_angamos,
            cola_leguia_oeste,
            resultado["tiempos_verde"],
            resultado["tiempo_ciclo_redondeado"],
        )
        self._actualizar_canvas_verdes(resultado["tiempos_verde"])
        if max(cola_leguia_este, cola_angamos, cola_leguia_oeste) > 50:
            self.texto_estado.set(
                "Calculo completado. Aviso: valores > 50 se saturan como cola 'Larga' en la fusificacion."
            )
        else:
            self.texto_estado.set("Calculo completado correctamente.")


def iniciar_interfaz():
    ventana = tk.Tk()
    InterfazSemaforoDifuso(ventana)
    ventana.mainloop()
