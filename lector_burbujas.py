import cv2
import numpy as np
import json

def cargar_zonas(path="zonas_entrenadas.json"):
    with open(path, "r") as f:
        return json.load(f)

def extraer_area(imagen, zona):
    x, y, w, h = zona['x'], zona['y'], zona['width'], zona['height']
    return imagen[y:y+h, x:x+w]

def leer_codigo_dni(imagen, zona_codigo):
    area = extraer_area(imagen, zona_codigo)
    gray = cv2.cvtColor(area, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)

    columnas = 8
    filas = 10
    h_celda = area.shape[0] // filas
    w_celda = area.shape[1] // columnas

    codigo = ""

    for col in range(columnas):
        max_area = 0
        fila_marcada = -1

        for row in range(filas):
            x = col * w_celda
            y = row * h_celda
            celda = thresh[y:y+h_celda, x:x+w_celda]
            cantidad_negro = cv2.countNonZero(celda)

            if cantidad_negro > max_area:
                max_area = cantidad_negro
                fila_marcada = row

        if fila_marcada == -1:
            codigo += "?"  # Si no detecta nada
        else:
            codigo += str(fila_marcada)

    return codigo

def leer_tema(imagen, zona_tema):
    area = extraer_area(imagen, zona_tema)
    gray = cv2.cvtColor(area, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)

    filas = 6
    altura_fila = area.shape[0] // filas
    ancho_total = area.shape[1]

    temas = ['A', 'B', 'C', 'D', 'E', 'F']
    tema_detectado = "?"

    max_negros = 0

    for i in range(filas):
        y = i * altura_fila
        celda = thresh[y:y+altura_fila, 0:ancho_total]
        cantidad_negro = cv2.countNonZero(celda)

        if cantidad_negro > max_negros:
            max_negros = cantidad_negro
            tema_detectado = temas[i]

    return tema_detectado

def leer_bloque_respuestas(imagen, zona_bloque, columnas=5):
    area = extraer_area(imagen, zona_bloque)
    gray = cv2.cvtColor(area, cv2.COLOR_BGR2GRAY)

    filas = 10
    h_celda = area.shape[0] // filas
    w_celda = area.shape[1] // columnas

    respuestas = []

    for row in range(filas):
        niveles = []

        for col in range(columnas):
            x = col * w_celda
            y = row * h_celda
            celda = gray[y:y+h_celda, x:x+w_celda]
            promedio = np.mean(celda)  # 0 (negro) a 255 (blanco)
            nivel = int((255 - promedio) / 255 * 10)  # 1 a 10
            niveles.append(nivel)

        # Marcar como válida si solo una burbuja supera nivel 6
        indices_validos = [i for i, nivel in enumerate(niveles) if nivel >= 1]

        if len(indices_validos) == 1:
            letra = chr(65 + indices_validos[0])
        else:
            letra = "?"  # inválido o múltiple

        respuestas.append(letra)

    return respuestas




def leer_todos_los_bloques(imagen, zonas, columnas=5):
    respuestas_por_bloque = {}

    for i in range(1, 11):
        clave = f"bloque_{i}"
        if clave not in zonas:
            print(f"⚠️ Zona '{clave}' no encontrada en zonas_entrenadas.json")
            respuestas_por_bloque[clave] = ["?"] * 10
            continue

        respuestas_bloque = leer_bloque_respuestas(imagen, zonas[clave], columnas)
        respuestas_por_bloque[clave] = respuestas_bloque

    return respuestas_por_bloque

