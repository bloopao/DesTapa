# -*- coding: utf-8 -*- 
# app.py - Aplicación Web de Gestión de Inundaciones con Flask y SQLite
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
import os
from datetime import datetime, timedelta
from sqlalchemy import func, select
# --- Configuración de la Aplicación Flask ---
app = Flask(__name__)
# Configuración secreta (¡Cámbiala para producción!)
app.config['SECRET_KEY'] = 'una_clave_secreta_super_segura_123' 
# Configuración de la base de datos SQLite
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inundaciones.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# --- Definición de Modelos de Base de Datos ---

# ELIMINADO: Ya no se necesita el modelo User

class Buzon(db.Model):
    """Modelo para mensajes del buzón/formulario."""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    subject = db.Column(db.String(150), nullable=True)
    message = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=db.func.current_timestamp())

class Alerta(db.Model):
    """Modelo para registrar las alertas de inundación enviadas."""
    id = db.Column(db.Integer, primary_key=True)
    location = db.Column(db.String(200), nullable=True)
    details = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime, default=db.func.current_timestamp())

def verificar_tendencia_inundacion(umbral=3, horas=2):
    """
    Verifica si hay un número de quejas (Buzon) 
    mayor al umbral en las últimas horas.
    """
    tiempo_limite = datetime.now() - timedelta(hours=horas)
    
    conteo = db.session.scalar(
        select(func.count(Buzon.id))
        .where(Buzon.timestamp >= tiempo_limite)
    )

    if conteo >= umbral:
        return True, conteo
    else:
        return False, conteo
# --- Inicialización y Creación de la BD ---
# Función para crear la BD al iniciar la app
def create_db():
    try:
        # Nota: Si el esquema de la BD cambia, 
        # debes eliminar el archivo 'inundaciones.db' y volver a ejecutar la app 
        db.create_all()
        # ELIMINADA la creación del usuario de prueba
    except Exception as e:
        print(f"Error al crear la base de datos: {e}")

# ELIMINADA: La variable para simular el estado de la sesión ya no es necesaria.
# --- Rutas de la Aplicación ---

@app.route('/')
def home():
    """Ruta de la Portada/Home."""
    # 1. EJECUTAR LA LÓGICA DE DETECCIÓN DE TENDENCIA
    # Buscamos 5 o más quejas en las últimas 3 horas (puedes ajustar estos valores)
    umbral = 5
    horas = 3
    alerta_activa, conteo_quejas = verificar_tendencia_inundacion(umbral=umbral, horas=horas)
    
    # --- 2. Lógica para PERSISTIR la Alerta en la BD ---
    
    # Si la tendencia es alta, registramos una Alerta en la tabla 'Alerta'
    if alerta_activa:
        
        # Opcional: Verificamos si ya hay una Alerta registrada hace menos de 30 minutos
        alerta_existente_reciente = db.session.scalar(
            select(Alerta)
            .where(Alerta.timestamp >= datetime.now() - timedelta(minutes=30))
            .order_by(Alerta.timestamp.desc())
        )

        if not alerta_existente_reciente:
            # Crea un nuevo registro si es una nueva "ola" de quejas
            nueva_alerta = Alerta(
                location='Zona de Tendencia Alta AUTOMÁTICA',
                details=f'Alerta: Se detectaron {conteo_quejas} quejas en las últimas {horas} horas.'
            )
            db.session.add(nueva_alerta)
            db.session.commit()
            flash("⚠️ ¡Alerta Automática Activada por Quejas Altas!", 'error')
    
    
    # --- 3. Lógica para MOSTRAR la Alerta en la Página ---
    
    # 3.1. Consulta la ÚLTIMA alerta registrada (manual o automática)
    alerta_reciente = db.session.scalar(
        select(Alerta).order_by(Alerta.timestamp.desc())
    )
    
    # 3.2. Decidimos si la Alerta sigue siendo válida (la "vigencia" de la alerta)
    # Por ejemplo, la alerta se desactiva si tiene más de 4 horas de antigüedad.
    hay_alerta_inundacion = False
    if alerta_reciente and alerta_reciente.timestamp > datetime.now() - timedelta(hours=4):
        hay_alerta_inundacion = True
        
    # 4. Renderiza la plantilla y pasa el estado final
    return render_template('home.html', 
                            title='Inicio', 
                            # ELIMINADO: user_logged_in ya no se envía
                            # Esta variable controla el mensaje de precaución en home.html
                            hay_alerta=hay_alerta_inundacion)

# ELIMINADAS: La ruta /login y la función login()

# ELIMINADA: La ruta /logout y la función logout()

@app.route('/buzon', methods=['GET', 'POST'])
def buzon():
    """Ruta para el Buzón (Formulario de contacto)."""
    if request.method == 'POST':
        try:
            name = request.form['name']
            email = request.form['email']
            subject = request.form['subject']
            message = request.form['message']
            
            # Guardar el mensaje en la base de datos
            new_message = Buzon(name=name, email=email, subject=subject, message=message)
            db.session.add(new_message)
            db.session.commit()
            
            flash('¡Gracias! Tu mensaje ha sido enviado correctamente y será revisado.', 'success')
            return redirect(url_for('buzon'))
        except Exception as e:
            db.session.rollback()
            flash(f'Ocurrió un error al enviar el mensaje: {e}', 'error')
            return redirect(url_for('buzon'))
            
    return render_template('buzon.html', title='Buzón') # ELIMINADO: user_logged_in ya no se envía

@app.route('/alerta', methods=['POST'])
def send_alert():
    """Ruta para enviar una alerta de inundación (simulada)."""
    try:
        location = request.form.get('location', 'Ubicación reportada por el usuario en el home.')
        details = "Alerta manual activada desde la portada de la web."
        
        # Guardar el registro de la alerta en la base de datos
        new_alert = Alerta(location=location, details=details)
        db.session.add(new_alert)
        db.session.commit()
        
        # Flash message para el usuario
        flash('¡Alerta de inundación registrada! El equipo de Protección Civil ha sido notificado.', 'error')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error al registrar la alerta: {e}', 'error')
        
    # Redirigir siempre a la página de inicio
    return redirect(url_for('home'))

# --- NUEVAS RUTAS PARA LA CALCULADORA DE RIESGO ---

@app.route('/riesgo')
def calculadora_riesgo():
    """Ruta para mostrar el formulario de Diagnóstico de Riesgo Rápido."""
    return render_template('riesgo.html', title='Diagnóstico de Riesgo') # ELIMINADO: user_logged_in ya no se envía

@app.route('/diagnostico', methods=['POST'])
def procesar_diagnostico():
    """Ruta para procesar el formulario de diagnóstico y mostrar el resultado."""
    
    # 1. Inicializar el puntaje de riesgo
    riesgo_score = 0
    
    # 2. Obtener las respuestas del formulario
    p1 = request.form.get('p1_nivel') # 'alto' o 'bajo'
    p2 = request.form.get('p2_historial') # 'alto' o 'bajo'
    p3 = request.form.get('p3_mantenimiento') # 'alto' o 'bajo'
    
    # 3. Lógica Sencilla: Sumar puntos por cada respuesta de 'alto riesgo'
    if p1 == 'alto':
        riesgo_score += 2 # Nivel bajo respecto a la calle es el factor más crítico
    
    if p2 == 'alto':
        riesgo_score += 1 # Historial de inundación
        
    if p3 == 'alto':
        riesgo_score += 1 # Mal mantenimiento de coladeras
        
    # 4. Determinar el nivel, el mensaje y las recomendaciones
    if riesgo_score >= 3:
        nivel = 'ALTO'
        color = 'red'
        mensaje = 'Su propiedad presenta varios factores de alto riesgo. Tome medidas preventivas de inmediato.'
        recomendaciones = 'Reportar la coladera tapada al Buzón. Preparar un kit de emergencia.'
    elif riesgo_score >= 1:
        nivel = 'MEDIO'
        color = 'yellow'
        mensaje = 'Existe riesgo por al menos un factor importante. Se recomienda estar atento en temporada de lluvias.'
        recomendaciones = 'Mantener limpio el frente de su casa. Guardar objetos de valor lejos del suelo.'
    else:
        nivel = 'BAJO'
        color = 'green'
        mensaje = 'Su propiedad esta con un minimo de riesgo sin embargo mantente al tanto de lo que sucede'
        recomendaciones = 'Mantengase atento, siga el protocolo de prevención por posibles casos'

# Crear un diccionario para enviar a la plantilla
    resultado_diagnostico = {
        'nivel': nivel,
        'mensaje': mensaje,
        'recomendaciones': recomendaciones,
        'color': color
    }
    
    # Renderiza la misma plantilla, pero enviándole el resultado para que se muestre
    return render_template('riesgo.html', 
                            title='Resultado Diagnóstico', 
                            # ELIMINADO: user_logged_in ya no se envía
                            resultado=resultado_diagnostico)
                            
if __name__ == '__main__':
    # Esto asegura que la base de datos se crea antes de correr la aplicación
    with app.app_context():
        # Nota: Si ya existía el archivo 'inundaciones.db', las tablas User se mantendrán
        # aunque ya no se usen. Para una limpieza total, borra el archivo .db.
        create_db() 
    app.run(debug=True)
