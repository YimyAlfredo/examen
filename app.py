#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import json
import uuid
import tempfile
from flask import Flask, request, jsonify, send_file
from werkzeug.utils import secure_filename
from flask_cors import CORS
import cv2

# Importar módulos del proyecto
from procesar_cartilla import procesar_imagen
from lector_burbujas import cargar_zonas, leer_codigo_dni, leer_tema, leer_todos_los_bloques

app = Flask(__name__)
CORS(app)  # Permitir requests desde tu PHP

# Configuración
app.config['SECRET_KEY'] = 'render-secret-2024'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

# Directorios temporales
TEMP_DIR = tempfile.gettempdir()
UPLOAD_FOLDER = os.path.join(TEMP_DIR, 'uploads')
OUTPUTS_FOLDER = os.path.join(TEMP_DIR, 'outputs')

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUTS_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Ruta de salud
@app.route('/health')
def health():
    return jsonify({'status': 'ok'})

# Ruta principal
@app.route('/')
def index():
    return jsonify({
        'message': 'API Lector de Cartillas',
        'status': 'ready',
        'endpoints': [
            'POST /procesar - Procesar imagen',
            'GET /imagen/<session_id> - Ver imagen procesada',
            'POST /entrenar - Guardar zona'
        ]
    })

# Procesar imagen
@app.route('/procesar', methods=['POST'])
def procesar():
    try:
        if 'imagen' not in request.files:
            return jsonify({'error': 'No se envió imagen'}), 400
        
        file = request.files['imagen']
        if file.filename == '' or not allowed_file(file.filename):
            return jsonify({'error': 'Archivo no válido'}), 400
        
        # Generar ID único
        session_id = str(uuid.uuid4())[:8]
        
        # Guardar archivo
        filename = secure_filename(f"{session_id}_{file.filename}")
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        # Procesar imagen
        output_path = os.path.join(OUTPUTS_FOLDER, f"{session_id}_normalizada.jpg")
        resultado = procesar_imagen(filepath, output_path)
        
        if resultado is None:
            return jsonify({'error': 'No se pudo procesar la imagen'}), 400
        
        # Leer datos de la cartilla
        zonas = cargar_zonas()
        imagen = cv2.imread(output_path)
        
        if imagen is None:
            return jsonify({'error': 'Error al cargar imagen procesada'}), 500
        
        # Extraer datos
        dni = "?"
        tema = "?"
        bloques = {}
        
        if "codigo" in zonas:
            dni = leer_codigo_dni(imagen, zonas["codigo"])
        
        if "tema" in zonas:
            tema = leer_tema(imagen, zonas["tema"])
        
        bloques = leer_todos_los_bloques(imagen, zonas)
        
        # Formatear respuestas
        respuestas_ordenadas = []
        total_respondidas = 0
        
        for i in range(1, 11):
            clave = f"bloque_{i}"
            respuestas_bloque = bloques.get(clave, ["?"] * 10)
            respuestas_ordenadas.append({
                'bloque': i,
                'respuestas': respuestas_bloque,
                'preguntas_inicio': ((i-1) * 10) + 1,
                'preguntas_fin': i * 10
            })
            # Contar respondidas
            total_respondidas += sum(1 for r in respuestas_bloque if r != '?')
        
        # Resultado final
        resultado_json = {
            'session_id': session_id,
            'dni': dni,
            'tema': tema,
            'bloques': respuestas_ordenadas,
            'estadisticas': {
                'total_preguntas': 100,
                'respondidas': total_respondidas,
                'sin_responder': 100 - total_respondidas,
                'porcentaje': round((total_respondidas / 100) * 100)
            },
            'imagen_url': f"/imagen/{session_id}"
        }
        
        return jsonify(resultado_json)
        
    except Exception as e:
        return jsonify({'error': f'Error del servidor: {str(e)}'}), 500

# Servir imagen procesada
@app.route('/imagen/<session_id>')
def imagen(session_id):
    try:
        image_path = os.path.join(OUTPUTS_FOLDER, f"{session_id}_normalizada.jpg")
        if os.path.exists(image_path):
            return send_file(image_path, mimetype='image/jpeg')
        else:
            return jsonify({'error': 'Imagen no encontrada'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Entrenar zonas
@app.route('/entrenar', methods=['POST'])
def entrenar():
    try:
        data = request.get_json()
        nombre = data.get('nombre')
        coords = data.get('coords')
        
        if not nombre or not coords:
            return jsonify({'error': 'Faltan datos'}), 400
        
        # Cargar zonas existentes
        try:
            with open('zonas_entrenadas.json', 'r') as f:
                zonas = json.load(f)
        except:
            zonas = {}
        
        # Agregar nueva zona
        zonas[nombre] = coords
        
        # Guardar zonas
        with open('zonas_entrenadas.json', 'w') as f:
            json.dump(zonas, f, indent=2)
        
        return jsonify({
            'status': 'success',
            'message': f"Zona '{nombre}' guardada"
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Obtener zonas
@app.route('/zonas')
def obtener_zonas():
    try:
        with open('zonas_entrenadas.json', 'r') as f:
            zonas = json.load(f)
        return jsonify(zonas)
    except:
        return jsonify({})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)