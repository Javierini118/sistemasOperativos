import threading
import time

habitantes = []
modo = 1
frame_contador = 0

zona_nevera_x = 60
zona_nevera_y = 130
zona_nevera_w = 200
zona_nevera_h = 160
error_carrera = False

mutex_banio = threading.Lock()
hilo_mutex_activo = False
banio_ocupado_por = ""
llave_disponible = True

semaforo_comedor = threading.Semaphore(3)
hilo_semaforo_activo = False
sillas_disponibles = 3
ocupantes_comedor = []

lock_cocina = threading.Lock()
lock_cuchillo = threading.Lock()
hilo_deadlock_activo = False
deadlock_detectado = False


class HiloMutex(threading.Thread):
    def run(self):
        global banio_ocupado_por, llave_disponible
        participantes = [habitantes[0], habitantes[1]]
        for h in participantes:
            h["estado"] = "yendo al bano"
        for h in participantes:
            while modo == 2 and (h["x"] != h["objetivo_x"] or h["y"] != h["objetivo_y"]):
                mover_hacia_objetivo(h, 2)
                time.sleep(0.02)
        for h in participantes:
            if modo != 2:
                return
            h["estado"] = "esperando llave"
            with mutex_banio:
                if modo != 2:
                    return
                llave_disponible = False
                banio_ocupado_por = h["nombre"]
                h["tiene_llave"] = True
                h["estado"] = "dentro del bano"
                h["objetivo_x"] = 530
                h["objetivo_y"] = 270
                while modo == 2 and (h["x"] != h["objetivo_x"] or h["y"] != h["objetivo_y"]):
                    mover_hacia_objetivo(h, 2)
                    time.sleep(0.02)
                time.sleep(2)
                h["estado"] = "saliendo del bano"
                h["objetivo_x"] = h["inicio_x"]
                h["objetivo_y"] = h["inicio_y"]
                while modo == 2 and (h["x"] != h["objetivo_x"] or h["y"] != h["objetivo_y"]):
                    mover_hacia_objetivo(h, 2)
                    time.sleep(0.02)
                h["tiene_llave"] = False
                banio_ocupado_por = ""
                llave_disponible = True
                h["estado"] = "ya uso el bano"
        if modo == 2:
            habitantes[2]["estado"] = "observando"
            habitantes[3]["estado"] = "observando"


class HiloSemaforoHabitante(threading.Thread):
    def __init__(self, h, demora):
        threading.Thread.__init__(self)
        self.h = h
        self.demora = demora
        self.daemon = True
    def run(self):
        global sillas_disponibles, ocupantes_comedor
        h = self.h
        time.sleep(self.demora)
        if modo != 3:
            return
        h["estado"] = "yendo al comedor"
        while modo == 3 and (h["x"] != h["objetivo_x"] or h["y"] != h["objetivo_y"]):
            mover_hacia_objetivo(h, 2)
            time.sleep(0.02)
        if modo != 3:
            return
        h["estado"] = "esperando silla"
        semaforo_comedor.acquire()
        if modo != 3:
            semaforo_comedor.release()
            return
        ocupantes_comedor.append(h["nombre"])
        sillas_disponibles = 3 - len(ocupantes_comedor)
        h["estado"] = "sentado en comedor"
        time.sleep(2.5)
        if h["nombre"] in ocupantes_comedor:
            ocupantes_comedor.remove(h["nombre"])
        sillas_disponibles = 3 - len(ocupantes_comedor)
        h["estado"] = "salio del comedor"
        semaforo_comedor.release()


class HiloDeadlockA(threading.Thread):
    def run(self):
        global deadlock_detectado
        h = habitantes[0]
        h["estado"] = "yendo a Cocina"
        while modo == 4 and (h["x"] != h["objetivo_x"] or h["y"] != h["objetivo_y"]):
            mover_hacia_objetivo(h, 2)
            time.sleep(0.02)
        if modo != 4:
            return
        h["estado"] = "tiene Cocina"
        h["tiene_cocina"] = True
        lock_cocina.acquire()
        time.sleep(1)
        h["estado"] = "esperando Cuchillo"
        h["espera"] = "Cuchillo"
        adquirido = lock_cuchillo.acquire(False)
        if not adquirido:
            deadlock_detectado = True
            h["estado"] = "BLOQUEADO"
            while modo == 4:
                time.sleep(0.1)


class HiloDeadlockB(threading.Thread):
    def run(self):
        global deadlock_detectado
        h = habitantes[1]
        h["estado"] = "yendo a Cuchillo"
        while modo == 4 and (h["x"] != h["objetivo_x"] or h["y"] != h["objetivo_y"]):
            mover_hacia_objetivo(h, 2)
            time.sleep(0.02)
        if modo != 4:
            return
        h["estado"] = "tiene Cuchillo"
        h["tiene_cuchillo"] = True
        lock_cuchillo.acquire()
        time.sleep(1)
        h["estado"] = "esperando Cocina"
        h["espera"] = "Cocina"
        adquirido = lock_cocina.acquire(False)
        if not adquirido:
            deadlock_detectado = True
            h["estado"] = "BLOQUEADO"
            while modo == 4:
                time.sleep(0.1)


def setup():
    size(1200, 700)
    iniciar_habitantes_modo_1()


def draw():
    global hilo_mutex_activo, hilo_semaforo_activo, hilo_deadlock_activo
    global frame_contador
    frame_contador += 1
    background(245, 235, 215)
    dibujar_casa()
    dibujar_titulo()
    if modo == 1:
        for h in habitantes:
            mover_habitante_carrera(h)
    elif modo == 2:
        if not hilo_mutex_activo:
            hilo_mutex_activo = True
            HiloMutex().start()
    elif modo == 3:
        if not hilo_semaforo_activo:
            hilo_semaforo_activo = True
            demoras = [0, 0.4, 0.8, 1.2]
            for i, h in enumerate(habitantes):
                HiloSemaforoHabitante(h, demoras[i]).start()
    elif modo == 4:
        if not hilo_deadlock_activo:
            hilo_deadlock_activo = True
            HiloDeadlockA().start()
            HiloDeadlockB().start()
            habitantes[2]["estado"] = "observando deadlock"
            habitantes[3]["estado"] = "observando deadlock"
    for h in habitantes:
        dibujar_habitante(h)
    detectar_carrera()
    dibujar_panel_estados()
    dibujar_leyenda_modo()
    if modo == 1 and error_carrera:
        parpadeo = (frame_contador // 15) % 2 == 0
        if parpadeo:
            fill(255, 0, 0, 200)
            noStroke()
            rect(330, 100, 620, 50, 8)
            fill(255)
            textAlign(CENTER, CENTER)
            textSize(22)
            text("ERROR: Condicion de Carrera detectada!", 640, 125)
            textAlign(LEFT, BASELINE)
    if modo == 4 and deadlock_detectado:
        parpadeo = (frame_contador // 20) % 2 == 0
        if parpadeo:
            fill(180, 0, 0, 210)
            noStroke()
            rect(330, 100, 620, 50, 8)
            fill(255)
            textAlign(CENTER, CENTER)
            textSize(24)
            text("DEADLOCK DETECTADO", 640, 125)
            textAlign(LEFT, BASELINE)


def dibujar_titulo():
    nombres_modo = {
        1: "Modo 1: Condicion de Carrera  (sin sincronizacion)",
        2: "Modo 2: Mutex (threading.Lock)",
        3: "Modo 3: Semaforo (threading.Semaphore(3))",
        4: "Modo 4: Deadlock (espera circular)"
    }
    fill(30, 30, 50)
    noStroke()
    rect(0, 0, width, 95)
    fill(255)
    textSize(18)
    textAlign(LEFT, BASELINE)
    text("Analogia de la Casa - Concurrencia y Sincronizacion", 20, 30)
    fill(200, 100, 40)
    noStroke()
    rect(20, 42, 860, 34, 6)
    fill(255)
    textSize(14)
    textAlign(LEFT, CENTER)
    text(nombres_modo[modo], 30, 59)
    textAlign(LEFT, BASELINE)
    fill(160)
    textSize(11)
    text("Teclas: [1] Carrera   [2] Mutex   [3] Semaforo   [4] Deadlock", 920, 55)


def dibujar_casa():
    fill(252, 245, 228)
    stroke(160, 140, 110)
    strokeWeight(3)
    rect(50, 108, 1140, 540, 4)
    stroke(220, 205, 180)
    strokeWeight(1)
    for yy in range(128, 640, 30):
        line(50, yy, 1190, yy)
    stroke(140, 120, 90)
    strokeWeight(3)
    line(300, 108, 300, 390)
    line(630, 108, 630, 390)
    line(300, 390, 1190, 390)
    dibujar_habitacion_nevera()
    dibujar_habitacion_banio()
    dibujar_habitacion_cocina()
    dibujar_habitacion_cuchillo()
    dibujar_habitacion_comedor()
    fill(235, 225, 200)
    noStroke()
    rect(50, 615, 1140, 85)
    stroke(140, 120, 90)
    strokeWeight(2)
    line(50, 615, 1190, 615)
    fill(100)
    textSize(12)
    textAlign(LEFT, BASELINE)
    text("Zona de inicio", 60, 635)


def dibujar_habitacion_nevera():
    nx = zona_nevera_x
    ny = zona_nevera_y
    nw = zona_nevera_w
    nh = zona_nevera_h
    if modo == 1 and error_carrera:
        parpadeo = (frame_contador // 8) % 2 == 0
        fondo = color(255, 120, 120) if parpadeo else color(255, 200, 200)
    else:
        fondo = color(210, 235, 255)
    fill(fondo)
    stroke(100, 140, 200)
    strokeWeight(2)
    rect(nx, ny, nw, nh, 5)
    fill(30, 60, 140)
    textSize(13)
    textAlign(CENTER, BASELINE)
    text("NEVERA", nx + nw/2, ny + 20)
    fill(80)
    textSize(10)
    text("Recurso compartido", nx + nw/2, ny + 35)
    dibujar_nevera_icono(nx + nw/2 - 20, ny + 55)
    textAlign(LEFT, BASELINE)


def dibujar_nevera_icono(x, y):
    fill(240, 248, 255)
    stroke(80, 120, 180)
    strokeWeight(2)
    rect(x, y, 40, 65, 4)
    line(x, y + 20, x + 40, y + 20)
    fill(160, 180, 220)
    noStroke()
    rect(x + 33, y + 6, 4, 9, 2)
    rect(x + 33, y + 28, 4, 18, 2)


def dibujar_habitacion_banio():
    bx = 320
    by = 128
    bw = 290
    bh = 245
    if banio_ocupado_por != "":
        fondo = color(255, 210, 210)
    else:
        fondo = color(210, 245, 220)
    fill(fondo)
    stroke(80, 160, 100)
    strokeWeight(2)
    rect(bx, by, bw, bh, 5)
    fill(30, 100, 50)
    textSize(13)
    textAlign(CENTER, BASELINE)
    text("BANO", bx + bw/2, by + 20)
    fill(80)
    textSize(10)
    text("Seccion critica - solo 1 habitante", bx + bw/2, by + 35)
    if banio_ocupado_por != "":
        fill(180, 40, 40)
        textSize(11)
        text("Ocupado por: " + banio_ocupado_por, bx + bw/2, by + 52)
    dibujar_sanitario(bx + 55, by + 75)
    dibujar_ducha(bx + 175, by + 75)
    dibujar_llave_mutex(bx - 25, by + 85)
    textAlign(LEFT, BASELINE)


def dibujar_sanitario(x, y):
    fill(230, 245, 255)
    stroke(120, 160, 200)
    strokeWeight(1.5)
    ellipse(x + 16, y + 13, 32, 24)
    rect(x + 2, y + 10, 26, 28, 4)
    fill(180, 210, 240)
    ellipse(x + 15, y + 24, 18, 14)


def dibujar_ducha(x, y):
    fill(200, 210, 230)
    stroke(120, 140, 180)
    strokeWeight(1.5)
    rect(x, y, 46, 55, 4)
    fill(180, 220, 255, 140)
    noStroke()
    rect(x, y, 46, 55, 4)
    stroke(100, 140, 200)
    strokeWeight(1)
    for i in range(4):
        line(x + 5 + i*11, y, x + 5 + i*11, y + 55)


def dibujar_llave_mutex(x, y):
    c = color(80, 200, 100) if llave_disponible else color(220, 80, 60)
    fill(c)
    stroke(50)
    strokeWeight(1.5)
    ellipse(x + 9, y + 9, 16, 16)
    fill(50)
    ellipse(x + 9, y + 9, 7, 7)
    stroke(80)
    strokeWeight(3)
    line(x + 16, y + 9, x + 27, y + 9)
    line(x + 23, y + 9, x + 23, y + 5)
    line(x + 19, y + 9, x + 19, y + 6)
    strokeWeight(1)
    fill(50)
    textSize(9)
    textAlign(CENTER, BASELINE)
    etiqueta = "LIBRE" if llave_disponible else "TOMADA"
    text(etiqueta, x + 10, y + 28)


def dibujar_habitacion_cocina():
    cx = 650
    cy = 128
    cw = 240
    ch = 245
    if modo == 4 and habitantes and habitantes[0]["tiene_cocina"]:
        fondo = color(255, 200, 160)
    else:
        fondo = color(255, 235, 200)
    fill(fondo)
    stroke(180, 120, 50)
    strokeWeight(2)
    rect(cx, cy, cw, ch, 5)
    fill(120, 60, 20)
    textSize(13)
    textAlign(CENTER, BASELINE)
    text("COCINA", cx + cw/2, cy + 20)
    fill(80)
    textSize(10)
    text("Recurso compartido", cx + cw/2, cy + 35)
    dibujar_estufa(cx + 45, cy + 65)
    textAlign(LEFT, BASELINE)


def dibujar_estufa(x, y):
    fill(180, 180, 190)
    stroke(100)
    strokeWeight(1.5)
    rect(x, y, 75, 55, 3)
    for qx, qy in [(x+16, y+16), (x+59, y+16), (x+16, y+44), (x+59, y+44)]:
        fill(60, 60, 70)
        ellipse(qx, qy, 13, 13)
        fill(200, 100, 40)
        ellipse(qx, qy, 7, 7)


def dibujar_habitacion_cuchillo():
    kx = 910
    ky = 128
    kw = 260
    kh = 245
    if modo == 4 and habitantes and habitantes[1]["tiene_cuchillo"]:
        fondo = color(200, 200, 255)
    else:
        fondo = color(225, 225, 255)
    fill(fondo)
    stroke(100, 80, 200)
    strokeWeight(2)
    rect(kx, ky, kw, kh, 5)
    fill(60, 40, 160)
    textSize(13)
    textAlign(CENTER, BASELINE)
    text("CUCHILLO", kx + kw/2, ky + 20)
    fill(80)
    textSize(10)
    text("Recurso compartido", kx + kw/2, ky + 35)
    dibujar_cuchillo_icono(kx + kw/2 - 35, ky + 75)
    textAlign(LEFT, BASELINE)


def dibujar_cuchillo_icono(x, y):
    stroke(160, 160, 180)
    strokeWeight(2)
    fill(200, 200, 220)
    beginShape()
    vertex(x, y + 9)
    vertex(x + 65, y)
    vertex(x + 65, y + 7)
    vertex(x + 9, y + 18)
    endShape(CLOSE)
    fill(120, 70, 40)
    noStroke()
    rect(x - 18, y + 7, 20, 11, 3)
    stroke(240, 240, 255)
    strokeWeight(1)
    line(x + 9, y + 4, x + 55, y + 2)


def dibujar_habitacion_comedor():
    mx = 300
    my = 405
    mw = 890
    mh = 195
    fill(250, 240, 200)
    stroke(160, 130, 60)
    strokeWeight(2)
    rect(mx, my, mw, mh, 5)
    fill(100, 70, 20)
    textSize(13)
    textAlign(CENTER, BASELINE)
    text("COMEDOR", mx + mw/2, my + 20)
    c_sillas = color(40, 160, 80) if sillas_disponibles > 0 else color(200, 40, 40)
    fill(c_sillas)
    textSize(12)
    text("Sillas disponibles: " + str(sillas_disponibles) + " / 3", mx + mw/2, my + 38)
    dibujar_mesa_comedor(mx + mw/2, my + 130)
    textAlign(LEFT, BASELINE)


def dibujar_mesa_comedor(cx, cy):
    fill(180, 130, 70)
    stroke(120, 80, 30)
    strokeWeight(2)
    rect(cx - 85, cy - 28, 170, 56, 6)
    strokeWeight(3)
    line(cx - 75, cy + 28, cx - 75, cy + 46)
    line(cx + 75, cy + 28, cx + 75, cy + 46)
    line(cx - 75, cy - 28, cx - 75, cy - 46)
    line(cx + 75, cy - 28, cx + 75, cy - 46)
    for i, sx in enumerate([cx - 65, cx, cx + 65]):
        ocupada = i >= sillas_disponibles
        dibujar_silla(sx, cy - 65, ocupada)


def dibujar_silla(x, y, ocupada):
    c = color(200, 100, 50) if ocupada else color(220, 180, 120)
    fill(c)
    stroke(100, 60, 20)
    strokeWeight(1.5)
    rect(x - 15, y, 30, 18, 3)
    rect(x - 15, y - 16, 30, 14, 3)
    line(x - 11, y + 18, x - 11, y + 30)
    line(x + 11, y + 18, x + 11, y + 30)


def mover_habitante_carrera(h):
    velocidad = 2
    if h["x"] < h["objetivo_x"]:
        h["x"] = min(h["x"] + velocidad, h["objetivo_x"])
    elif h["x"] > h["objetivo_x"]:
        h["x"] = max(h["x"] - velocidad, h["objetivo_x"])
    if h["y"] < h["objetivo_y"]:
        h["y"] = min(h["y"] + velocidad, h["objetivo_y"])
    elif h["y"] > h["objetivo_y"]:
        h["y"] = max(h["y"] - velocidad, h["objetivo_y"])
    if h["x"] == h["objetivo_x"] and h["y"] == h["objetivo_y"]:
        h["estado"] = "usando la nevera"
    else:
        h["estado"] = "moviendose"


def mover_hacia_objetivo(h, velocidad):
    if h["x"] < h["objetivo_x"]:
        h["x"] += velocidad
        if h["x"] > h["objetivo_x"]:
            h["x"] = h["objetivo_x"]
    elif h["x"] > h["objetivo_x"]:
        h["x"] -= velocidad
        if h["x"] < h["objetivo_x"]:
            h["x"] = h["objetivo_x"]
    if h["y"] < h["objetivo_y"]:
        h["y"] += velocidad
        if h["y"] > h["objetivo_y"]:
            h["y"] = h["objetivo_y"]
    elif h["y"] > h["objetivo_y"]:
        h["y"] -= velocidad
        if h["y"] < h["objetivo_y"]:
            h["y"] = h["objetivo_y"]


def dibujar_habitante(h):
    x = int(h["x"])
    y = int(h["y"])
    r, g, b = h["color"]
    bloqueado = (h["estado"] == "BLOQUEADO")
    noStroke()
    fill(0, 0, 0, 40)
    ellipse(x + 2, y + 36, 28, 9)
    stroke(max(r-40,0), max(g-40,0), max(b-40,0))
    strokeWeight(4)
    line(x - 6, y + 17, x - 9, y + 34)
    line(x + 6, y + 17, x + 9, y + 34)
    fill(r, g, b)
    strokeWeight(1.5)
    stroke(max(r-40,0), max(g-40,0), max(b-40,0))
    rect(x - 11, y - 2, 22, 20, 4)
    stroke(max(r-40,0), max(g-40,0), max(b-40,0))
    strokeWeight(3.5)
    if bloqueado:
        line(x - 11, y + 3, x - 20, y + 13)
        line(x + 11, y + 3, x + 20, y + 13)
    else:
        line(x - 11, y + 3, x - 19, y + 15)
        line(x + 11, y + 3, x + 19, y + 15)
    fill(r, g, b)
    stroke(max(r-40,0), max(g-40,0), max(b-40,0))
    strokeWeight(1.5)
    ellipse(x, y - 11, 24, 24)
    fill(255)
    noStroke()
    ellipse(x - 4, y - 13, 5, 5)
    ellipse(x + 4, y - 13, 5, 5)
    fill(30)
    ellipse(x - 4, y - 12, 3, 3)
    ellipse(x + 4, y - 12, 3, 3)
    stroke(60)
    strokeWeight(1.5)
    noFill()
    if bloqueado:
        arc(x, y - 7, 9, 7, 0, PI)
    else:
        arc(x, y - 7, 9, 7, PI, TWO_PI)
    fill(0)
    noStroke()
    textSize(11)
    textAlign(CENTER, BASELINE)
    text(h["nombre"], x, y - 26)
    if h["tiene_llave"]:
        fill(240, 200, 40)
        stroke(160, 120, 20)
        strokeWeight(1)
        ellipse(x + 15, y - 20, 10, 10)
        strokeWeight(2)
        line(x + 19, y - 20, x + 25, y - 20)
        line(x + 23, y - 20, x + 23, y - 24)
    col_estado = color(200, 40, 40) if bloqueado else color(30, 30, 30)
    fill(col_estado)
    noStroke()
    textSize(10)
    text(h["estado"], x, y + 48)
    if modo == 4:
        fill(60, 60, 180)
        textSize(9)
        if h["tiene_cocina"]:
            text("Tiene: Cocina", x, y + 60)
        if h["tiene_cuchillo"]:
            text("Tiene: Cuchillo", x, y + 60)
        if h["espera"] != "":
            text("Espera: " + h["espera"], x, y + 71)
    textAlign(LEFT, BASELINE)


def detectar_carrera():
    global error_carrera
    if modo != 1:
        error_carrera = False
        return
    contador = 0
    for h in habitantes:
        if (h["x"] > zona_nevera_x and h["x"] < zona_nevera_x + zona_nevera_w and
            h["y"] > zona_nevera_y and h["y"] < zona_nevera_y + zona_nevera_h):
            contador += 1
    error_carrera = (contador >= 2)


def dibujar_panel_estados():
    fill(30, 30, 50)
    noStroke()
    rect(0, 660, width, 40)
    fill(200)
    textSize(11)
    textAlign(LEFT, BASELINE)
    text("HILOS:", 15, 684)
    for i, h in enumerate(habitantes):
        xp = 70 + i * 280
        r, g, b = h["color"]
        fill(r, g, b)
        noStroke()
        rect(xp, 665, 55, 16, 4)
        fill(255)
        textSize(10)
        textAlign(CENTER, CENTER)
        text("Hab. " + h["nombre"], xp + 27, 673)
        es = h["estado"]
        if "BLOQUEADO" in es:
            fill(255, 80, 80)
        elif "dentro" in es or "sentado" in es or "tiene" in es:
            fill(100, 230, 130)
        elif "esperando" in es:
            fill(255, 200, 60)
        else:
            fill(180, 200, 255)
        noStroke()
        rect(xp + 58, 665, 190, 16, 3)
        fill(20)
        textSize(9)
        text(es[:26], xp + 153, 673)
    textAlign(LEFT, BASELINE)


def dibujar_leyenda_modo():
    fill(255, 255, 255, 25)
    noStroke()
    rect(width - 195, 108, 185, 115, 6)
    fill(200)
    textSize(11)
    textAlign(LEFT, BASELINE)
    text("Controles:", width - 185, 127)
    modos_texto = [
        "[1]  Condicion de Carrera",
        "[2]  Mutex (Lock)",
        "[3]  Semaforo",
        "[4]  Deadlock"
    ]
    for i, t in enumerate(modos_texto):
        if (i + 1) == modo:
            fill(120, 200, 255)
        else:
            fill(160)
        text(t, width - 185, 145 + i * 19)
    textAlign(LEFT, BASELINE)


def keyPressed():
    global modo
    global hilo_mutex_activo, hilo_semaforo_activo, hilo_deadlock_activo
    teclas = {'1': 1, '2': 2, '3': 3, '4': 4}
    if key in teclas:
        modo = teclas[key]
        hilo_mutex_activo = False
        hilo_semaforo_activo = False
        hilo_deadlock_activo = False
        inicializadores = {1: iniciar_habitantes_modo_1, 2: iniciar_habitantes_modo_2,
                           3: iniciar_habitantes_modo_3, 4: iniciar_habitantes_modo_4}
        inicializadores[modo]()


def reset_global():
    global banio_ocupado_por, llave_disponible, ocupantes_comedor
    global sillas_disponibles, semaforo_comedor, mutex_banio
    global deadlock_detectado, lock_cocina, lock_cuchillo, error_carrera
    banio_ocupado_por = ""
    llave_disponible = True
    ocupantes_comedor = []
    sillas_disponibles = 3
    error_carrera = False
    deadlock_detectado = False
    semaforo_comedor = threading.Semaphore(3)
    mutex_banio = threading.Lock()
    lock_cocina = threading.Lock()
    lock_cuchillo = threading.Lock()


def habitante_base(nombre, x, y, color_rgb, obj_x, obj_y, estado="listo"):
    return {"nombre": nombre, "x": x, "y": y, "inicio_x": x, "inicio_y": y,
            "color": color_rgb, "objetivo_x": obj_x, "objetivo_y": obj_y,
            "estado": estado, "tiene_llave": False, "tiene_cocina": False,
            "tiene_cuchillo": False, "espera": ""}


def iniciar_habitantes_modo_1():
    global habitantes
    reset_global()
    habitantes = [
        habitante_base("A", 120, 640, (230, 80,  80),  140, 220, "moviendose"),
        habitante_base("B", 240, 655, (70,  130, 230), 175, 245, "moviendose"),
        habitante_base("C", 360, 640, (80,  180, 100), 200, 265, "moviendose"),
        habitante_base("D", 480, 655, (200, 140,  60), 165, 290, "moviendose"),
    ]


def iniciar_habitantes_modo_2():
    global habitantes
    reset_global()
    habitantes = [
        habitante_base("A", 120, 640, (230, 80,  80),  430, 300),
        habitante_base("B", 240, 655, (70,  130, 230), 390, 300),
        habitante_base("C", 360, 640, (80,  180, 100), 360, 640, "observando"),
        habitante_base("D", 480, 655, (200, 140,  60), 480, 655, "observando"),
    ]


def iniciar_habitantes_modo_3():
    global habitantes
    reset_global()
    habitantes = [
        habitante_base("A", 120, 640, (230, 80,  80),  520, 510),
        habitante_base("B", 240, 655, (70,  130, 230), 570, 525),
        habitante_base("C", 360, 640, (80,  180, 100), 620, 510),
        habitante_base("D", 480, 655, (200, 140,  60), 670, 525),
    ]


def iniciar_habitantes_modo_4():
    global habitantes
    reset_global()
    habitantes = [
        habitante_base("A", 120, 640, (230, 80,  80),  760, 255),
        habitante_base("B", 240, 655, (70,  130, 230), 1030, 245),
        habitante_base("C", 360, 640, (80,  180, 100), 360, 640, "observando"),
        habitante_base("D", 480, 655, (200, 140,  60), 480, 655, "observando"),
    ]
