from flask import Flask, render_template, redirect, url_for, request, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, TimeRecord
from datetime import datetime, timedelta

app = Flask(__name__)
app.config['SECRET_KEY'] = 'uma_chave_super_secreta_para_desenvolvimento'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ponto.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = "Por favor, faça login para acessar esta página."
login_manager.login_message_category = "warning"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- ROTAS DE AUTENTICAÇÃO ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        email = request.form.get('email')
        senha = request.form.get('senha')
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.senha_hash, senha):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('Login inválido. Verifique e-mail e senha.', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        nome = request.form.get('nome')
        email = request.form.get('email')
        senha = request.form.get('senha')
        is_admin = True if request.form.get('is_admin') == 'on' else False

        user_exists = User.query.filter_by(email=email).first()
        if user_exists:
            flash('E-mail já cadastrado.', 'danger')
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(senha)
        new_user = User(nome=nome, email=email, senha_hash=hashed_password, is_admin=is_admin)
        db.session.add(new_user)
        db.session.commit()
        flash('Conta criada com sucesso! Faça login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# --- ROTAS PRINCIPAIS ---

@app.route('/', methods=['GET', 'POST'])
@login_required
def index():
    # Pega os registros do usuário no dia atual (ajustado para fuso local simples)
    hoje = datetime.utcnow().date()
    registros_hoje = TimeRecord.query.filter(
        TimeRecord.user_id == current_user.id,
        db.func.date(TimeRecord.timestamp) == hoje
    ).order_by(TimeRecord.timestamp.asc()).all()

    ultimo_registro = registros_hoje[-1] if registros_hoje else None
    estado_atual = "Fora da Empresa"
    if ultimo_registro and ultimo_registro.tipo == 'Entrada':
        estado_atual = "Trabalhando"

    if request.method == 'POST':
        tipo = 'Saída' if estado_atual == "Trabalhando" else 'Entrada'
        novo_registro = TimeRecord(user_id=current_user.id, tipo=tipo)
        db.session.add(novo_registro)
        db.session.commit()
        flash(f'Ponto registrado com sucesso: {tipo}!', 'success')
        return redirect(url_for('index'))

    return render_template('index.html', registros=registros_hoje, estado_atual=estado_atual)

@app.route('/dashboard')
@login_required
def dashboard():
    if not current_user.is_admin:
        flash('Acesso negado. Apenas administradores.', 'danger')
        return redirect(url_for('index'))
    
    todos_registros = TimeRecord.query.join(User).order_by(TimeRecord.timestamp.desc()).all()
    return render_template('dashboard.html', registros=todos_registros)

# --- INICIALIZAÇÃO DO BANCO ---
with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)