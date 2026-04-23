import tkinter as tk
from tkinter import messagebox, ttk
import math

from motor_difuso import sistema_difuso_semaforo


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

        self.fraccion_amarillo = 0.08
        self.amarillo_minimo = 2

        self.estado_simulacion = {
            "colas": {"leguia_este": 0, "angamos": 0, "leguia_oeste": 0},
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

        panel_salida = ttk.LabelFrame(contenedor, text="Resultados", padding=12)
        panel_salida.grid(row=0, column=1, sticky="nsew")
        panel_salida.columnconfigure(0, weight=1)

        resumen = ttk.Frame(panel_salida)
        resumen.grid(row=0, column=0, sticky="ew")
        resumen.columnconfigure(1, weight=1)

        ttk.Label(resumen, text="Tiempo de ciclo (centroide):").grid(row=0, column=0, sticky="w")
        ttk.Label(resumen, textvariable=self.texto_ciclo_centroide).grid(row=0, column=1, sticky="w", padx=(6, 0))

        ttk.Label(resumen, text="Tiempo de ciclo (redondeado):").grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Label(resumen, textvariable=self.texto_ciclo_redondeado).grid(row=1, column=1, sticky="w", padx=(6, 0), pady=(6, 0))

        ttk.Label(resumen, text="IFR total:").grid(row=2, column=0, sticky="w", pady=(6, 0))
        ttk.Label(resumen, textvariable=self.texto_ifr).grid(row=2, column=1, sticky="w", padx=(6, 0), pady=(6, 0))

        self.tabla_ratios = ttk.Treeview(
            panel_salida,
            columns=("fr", "pr"),
            show="headings",
            height=4,
        )
        self.tabla_ratios.grid(row=1, column=0, sticky="nsew", pady=(14, 8))
        self.tabla_ratios.heading("fr", text="FR")
        self.tabla_ratios.heading("pr", text="PR")
        self.tabla_ratios.column("fr", width=140, anchor="center")
        self.tabla_ratios.column("pr", width=140, anchor="center")

        self.canvas_verdes = tk.Canvas(panel_salida, width=560, height=220, bg="#f6f7f9", highlightthickness=0)
        self.canvas_verdes.grid(row=2, column=0, sticky="ew", pady=(8, 8))

        panel_simulacion = ttk.LabelFrame(panel_salida, text="Simulacion visual", padding=8)
        panel_simulacion.grid(row=3, column=0, sticky="ew", pady=(6, 8))
        panel_simulacion.columnconfigure(0, weight=1)

        self.canvas_simulacion = tk.Canvas(panel_simulacion, width=640, height=320, bg="#b8b8b8", highlightthickness=0)
        self.canvas_simulacion.grid(row=0, column=0, sticky="ew")

        ttk.Label(
            panel_simulacion,
            text="La cola visual se limita para dibujo, pero conserva el valor real ingresado.",
            foreground="#4f5d75",
        ).grid(row=1, column=0, sticky="w", pady=(6, 0))

        ttk.Label(panel_salida, textvariable=self.texto_estado, foreground="#2a4d69").grid(row=4, column=0, sticky="w")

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
        self.estado_simulacion["tiempos_verde"] = dict(tiempos_verde)
        self.estado_simulacion["tiempo_ciclo"] = max(0, int(round(tiempo_ciclo)))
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
        self._dibujar_simulacion()
        self.ventana.after(130, self._animar_simulacion)

    def _fase_semaforo(self):
        tiempos_verde = self.estado_simulacion["tiempos_verde"]
        tiempo_ciclo = self.estado_simulacion["tiempo_ciclo"]

        verde_horizontal = int(tiempos_verde.get("angamos", 0))
        verde_vertical = int(max(tiempos_verde.get("leguia_este", 0), tiempos_verde.get("leguia_oeste", 0)))

        if tiempo_ciclo <= 0 or (verde_horizontal == 0 and verde_vertical == 0):
            estados = {"angamos": "verde", "leguia_este": "rojo", "leguia_oeste": "rojo"}
            return estados, 0

        amarillo = max(self.amarillo_minimo, int(round(tiempo_ciclo * self.fraccion_amarillo)))
        duracion_total = verde_horizontal + amarillo + verde_vertical + amarillo
        if duracion_total <= 0:
            estados = {"angamos": "verde", "leguia_este": "rojo", "leguia_oeste": "rojo"}
            return estados, 0

        segundo = self.estado_simulacion["segundo_simulado"] % duracion_total
        if segundo < verde_horizontal:
            restante = int(math.ceil(verde_horizontal - segundo))
            estados = {"angamos": "verde", "leguia_este": "rojo", "leguia_oeste": "rojo"}
            return estados, restante
        if segundo < verde_horizontal + amarillo:
            restante = int(math.ceil(verde_horizontal + amarillo - segundo))
            estados = {"angamos": "amarillo", "leguia_este": "rojo", "leguia_oeste": "rojo"}
            return estados, restante
        if segundo < verde_horizontal + amarillo + verde_vertical:
            restante = int(math.ceil(verde_horizontal + amarillo + verde_vertical - segundo))
            estados = {"angamos": "rojo", "leguia_este": "verde", "leguia_oeste": "verde"}
            return estados, restante

        restante = int(math.ceil(duracion_total - segundo))
        estados = {"angamos": "rojo", "leguia_este": "amarillo", "leguia_oeste": "amarillo"}
        return estados, restante

    def _velocidad_por_verde(self, tiempo_verde):
        if tiempo_verde <= 0:
            return 1.0
        return min(5.5, 1.0 + (tiempo_verde / 10.0))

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

        colas = self.estado_simulacion["colas"]
        estados_semaforo, contador_fase = self._fase_semaforo()
        tiempos_verde = self.estado_simulacion["tiempos_verde"]
        color_ciclo = self._color_por_ciclo()
        fase = self.estado_simulacion["frame"] % 6

        centro_x = int(ancho * 0.62)
        centro_y = alto // 2
        grosor_via = 72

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
        self.canvas_simulacion.create_text(centro_x + 52, centro_y - 54, text="Interseccion T", anchor="w", fill="#202020")
        self.canvas_simulacion.create_text(
            centro_x + 52,
            centro_y - 34,
            text=f"Ciclo actual: {self.estado_simulacion['tiempo_ciclo']} s",
            anchor="w",
            fill=color_ciclo,
        )
        self.canvas_simulacion.create_text(
            centro_x + 52,
            centro_y - 18,
            text=f"Amarillo: {int(round(self.fraccion_amarillo * 100))}% del ciclo (min {self.amarillo_minimo}s)",
            anchor="w",
            fill="#2c3e50",
        )

        # Tres semaforos (uno por aproximacion)
        self._dibujar_semaforo(22, centro_y - 108, estados_semaforo["angamos"], "ANG", contador_fase)
        self._dibujar_semaforo(centro_x + 52, 24, estados_semaforo["leguia_este"], "L-E", contador_fase)
        self._dibujar_semaforo(centro_x + 52, alto - 114, estados_semaforo["leguia_oeste"], "L-O", contador_fase)

        # Cola Angamos (horizontal, izquierda -> derecha)
        cola_angamos = min(colas.get("angamos", 0), 18)
        vel_angamos = self._velocidad_por_verde(tiempos_verde.get("angamos", 0))
        for indice in range(cola_angamos):
            avance = int(fase * vel_angamos) if estados_semaforo["angamos"] == "verde" and indice < 3 else 0
            x0 = centro_x - 32 - indice * 24 + avance
            x1 = x0 + 18
            if x1 < 4:
                continue
            y0 = centro_y - 15
            y1 = y0 + 10
            self.canvas_simulacion.create_rectangle(x0, y0, x1, y1, fill=colores["angamos"], outline="#222", width=1)

        # Cola Leguia Este (vertical arriba -> abajo)
        cola_leguia_este = min(colas.get("leguia_este", 0), 14)
        vel_leguia_este = self._velocidad_por_verde(tiempos_verde.get("leguia_este", 0))
        for indice in range(cola_leguia_este):
            avance = int(fase * vel_leguia_este) if estados_semaforo["leguia_este"] == "verde" and indice < 3 else 0
            y0 = centro_y - 32 - indice * 22 + avance
            y1 = y0 + 16
            if y1 < 4:
                continue
            x0 = centro_x + 8
            x1 = x0 + 10
            self.canvas_simulacion.create_rectangle(x0, y0, x1, y1, fill=colores["leguia_este"], outline="#222", width=1)

        # Cola Leguia Oeste (vertical abajo -> arriba)
        cola_leguia_oeste = min(colas.get("leguia_oeste", 0), 14)
        vel_leguia_oeste = self._velocidad_por_verde(tiempos_verde.get("leguia_oeste", 0))
        for indice in range(cola_leguia_oeste):
            avance = -int(fase * vel_leguia_oeste) if estados_semaforo["leguia_oeste"] == "verde" and indice < 3 else 0
            y1 = centro_y + 32 + indice * 22 + avance
            y0 = y1 - 16
            if y0 > alto - 4:
                continue
            x0 = centro_x - 18
            x1 = x0 + 10
            self.canvas_simulacion.create_rectangle(x0, y0, x1, y1, fill=colores["leguia_oeste"], outline="#222", width=1)

        self.canvas_simulacion.create_text(
            14,
            alto - 54,
            text=f"Cola Angamos: {colas.get('angamos', 0)} | Velocidad: {vel_angamos:.1f}",
            anchor="w",
            fill="#202020",
        )
        self.canvas_simulacion.create_text(
            14,
            alto - 36,
            text=f"Cola Leguia Este: {colas.get('leguia_este', 0)} | Velocidad: {vel_leguia_este:.1f}",
            anchor="w",
            fill="#202020",
        )
        self.canvas_simulacion.create_text(
            14,
            alto - 18,
            text=f"Cola Leguia Oeste: {colas.get('leguia_oeste', 0)} | Velocidad: {vel_leguia_oeste:.1f}",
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

    def calcular(self):
        try:
            cola_leguia_este = self._leer_cola("Leguia Este", self.cola_leguia_este_var)
            cola_angamos = self._leer_cola("Angamos", self.cola_angamos_var)
            cola_leguia_oeste = self._leer_cola("Leguia Oeste", self.cola_leguia_oeste_var)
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
