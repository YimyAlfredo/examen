import cv2
import numpy as np
import os

def es_cuadro_negro(c, gray):
    x, y, w, h = cv2.boundingRect(c)
    if w < 5 or h < 5 or w > 60 or h > 60:
        return False

    aspecto = float(w) / h
    if aspecto < 0.8 or aspecto > 1.2:
        return False

    recorte = gray[y:y+h, x:x+w]
    media_color = np.mean(recorte)

    return media_color < 50  # Muy oscuro

def agrupar_por_columna(puntos, ancho_total):
    izquierda = []
    derecha = []
    for (cx, cy, w, h) in puntos:
        if cx < ancho_total * 0.25:
            izquierda.append((cx, cy, w, h))
        elif cx > ancho_total * 0.75:
            derecha.append((cx, cy, w, h))
    return izquierda, derecha

def validar_y_corregir_columna(col, nombre, debug_img):
    if len(col) == 3:
        col.sort(key=lambda p: p[1])
        return [(p[0], p[1]) for p in col]

    if len(col) == 2:
        col.sort(key=lambda p: p[1])
        print(f"⚠️ Columna '{nombre}' incompleta. Corrigiendo automáticamente...")

        # Interpolamos el punto faltante (entre o fuera)
        y_diff = col[1][1] - col[0][1]
        y_inferido = col[1][1] + y_diff  # asumimos que falta abajo
        x_prom = int(np.mean([p[0] for p in col]))
        col.append((x_prom, y_inferido, col[0][2], col[0][3]))  # agregamos simulado

        # Dibuja punto estimado
        cv2.circle(debug_img, (x_prom, y_inferido), 10, (0, 0, 255), -1)
        print(f"🔧 Punto inferido en columna '{nombre}': ({x_prom}, {y_inferido})")

        col.sort(key=lambda p: p[1])
        return [(p[0], p[1]) for p in col]

    print(f"❌ No se puede corregir columna '{nombre}', tiene {len(col)} cuadros.")
    return None

def procesar_imagen(path_imagen, guardar_como="outputs/cartilla_normalizada.jpg"):
    imagen = cv2.imread(path_imagen)
    if imagen is None:
        print("❌ Imagen no encontrada.")
        return None

    gray = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 100, 255, cv2.THRESH_BINARY_INV)

    contornos, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    posibles_cuadros = []
    imagen_debug = imagen.copy()

    for c in contornos:
        if es_cuadro_negro(c, gray):
            x, y, w, h = cv2.boundingRect(c)
            cx = x + w // 2
            cy = y + h // 2
            posibles_cuadros.append((cx, cy, w, h))
            cv2.rectangle(imagen_debug, (x, y), (x+w, y+h), (0, 255, 0), 2)

    print(f"🔍 Total cuadros detectados: {len(posibles_cuadros)}")

    if len(posibles_cuadros) < 4:
        print("❌ Muy pocos cuadros para continuar.")
        cv2.imwrite("outputs/debug_detectados.jpg", imagen_debug)
        return None

    ancho_total = imagen.shape[1]
    izquierda, derecha = agrupar_por_columna(posibles_cuadros, ancho_total)

    izq_validos = validar_y_corregir_columna(izquierda, "izquierda", imagen_debug)
    der_validos = validar_y_corregir_columna(derecha, "derecha", imagen_debug)

    if izq_validos is None or der_validos is None:
        print("❌ No se pudo validar ambas columnas.")
        cv2.imwrite("outputs/debug_detectados.jpg", imagen_debug)
        return None

    # Construir puntos para transformación
    origen = np.array([
        izq_validos[0],     # top-left
        der_validos[0],     # top-right
        der_validos[2],     # bottom-right
        izq_validos[2]      # bottom-left (real o inferido)
    ], dtype="float32")

    destino = np.array([
        [0, 0],
        [1750 - 1, 0],
        [1750 - 1, 2340 - 1],
        [0, 2340 - 1]
    ], dtype="float32")

    M = cv2.getPerspectiveTransform(origen, destino)
    corregida = cv2.warpPerspective(imagen, M, (1750, 2340))

    os.makedirs(os.path.dirname(guardar_como), exist_ok=True)
    cv2.imwrite(guardar_como, corregida)
    cv2.imwrite("outputs/debug_detectados.jpg", imagen_debug)

    print(f"✅ Cartilla corregida y guardada en: {guardar_como}")
    return guardar_como
