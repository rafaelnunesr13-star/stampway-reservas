from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import mysql.connector
from flask_cors import CORS
from datetime import datetime, timedelta
import hashlib
from functools import wraps

app = Flask(__name__)
app.secret_key = "stampway2026_segredo_super_seguro"  # Para sessões de login
CORS(app)

# ===========================================
# FUNÇÕES DE BANCO DE DADOS
# ===========================================

def conectar():
    return mysql.connector.connect(
        host="gateway01.us-east-1.prod.aws.tidbcloud.com",
        port=4000,
        user="4QWXUCVb7uKeBeM.root",
        password="sEKmX3k1JnK1eIC5",  # ← SUA SENHA
        database="stampway_reservas"
    )

def criar_banco_completo():
    """CRIA TODAS AS TABELAS AUTOMATICAMENTE"""
    try:
        # Tenta conectar com o banco
        con = mysql.connector.connect(
            host="localhost",
            user="root",
            password="R@fa14Nunes",
            database="reservas_salas"
        )
        cur = con.cursor()
        
        # CRIA TABELA DE USUÁRIOS
        cur.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INT AUTO_INCREMENT PRIMARY KEY,
                email VARCHAR(200) UNIQUE NOT NULL,
                senha VARCHAR(255) NOT NULL,
                nome VARCHAR(200),
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                ultimo_login TIMESTAMP NULL
            )
        """)
        print("✅ Tabela 'usuarios' verificada/criada")
        
        # CRIA TABELA DE RESERVAS (SEM CÓDIGO)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS reservas (
                id INT AUTO_INCREMENT PRIMARY KEY,
                sala VARCHAR(100),
                data DATE,
                hora_inicio TIME,
                hora_fim TIME,
                email VARCHAR(200),
                assunto VARCHAR(200),
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (email) REFERENCES usuarios(email) ON DELETE CASCADE
            )
        """)
        print("✅ Tabela 'reservas' verificada/criada")
        
        con.close()
        print("🎉 Banco de dados PRONTO!")
        return True
        
    except mysql.connector.Error as err:
        if err.errno == 1049:  # Banco não existe
            print("⚠️ Criando banco de dados...")
            con = mysql.connector.connect(
                host="localhost",
                user="root",
                password="R@fa14Nunes"
            )
            cur = con.cursor()
            cur.execute("CREATE DATABASE IF NOT EXISTS reservas_salas")
            con.close()
            return criar_banco_completo()  # Tenta novamente
        else:
            print(f"❌ Erro: {err}")
            return False

# ===========================================
# DECORATOR DE LOGIN (PROTEGE AS ROTAS)
# ===========================================

def login_obrigatorio(f):
    """Força o usuário a estar logado para acessar a página"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'usuario_email' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ===========================================
# ROTAS DE AUTENTICAÇÃO (LOGIN/CADASTRO)
# ===========================================

@app.route("/login", methods=["GET", "POST"])
def login():
    """Página de login e cadastro"""
    if request.method == "POST":
        acao = request.form.get("acao", "login")
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        
        # Criptografa a senha (segurança)
        senha_hash = hashlib.sha256(senha.encode()).hexdigest()
        
        con = conectar()
        cur = con.cursor(dictionary=True)
        
        if acao == "cadastrar":
            # CADASTRO DE NOVO USUÁRIO
            nome = request.form.get("nome", email.split('@')[0])
            
            # ===========================================
            # 🔒 REGRA SECRETA: SÓ EMAIL @stampway.com.br
            # ===========================================
            if not email.endswith("@stampway.com.br"):
                con.close()
                return render_template("login.html", erro="Email inválido!")
            
            # Verifica se email já existe
            cur.execute("SELECT email FROM usuarios WHERE email = %s", (email,))
            if cur.fetchone():
                con.close()
                return render_template("login.html", erro="Email já cadastrado!")
            
            # Insere novo usuário
            cur.execute("""
                INSERT INTO usuarios (email, senha, nome)
                VALUES (%s, %s, %s)
            """, (email, senha_hash, nome))
            con.commit()
            
            # Faz login automático
            session['usuario_email'] = email
            session['usuario_nome'] = nome
            session.permanent = True
            
            con.close()
            return redirect(url_for('index'))
            
        else:
            # LOGIN DE USUÁRIO EXISTENTE
            cur.execute("""
                SELECT email, nome FROM usuarios 
                WHERE email = %s AND senha = %s
            """, (email, senha_hash))
            
            usuario = cur.fetchone()
            
            if usuario:
                # Atualiza último login
                cur.execute("""
                    UPDATE usuarios SET ultimo_login = NOW() 
                    WHERE email = %s
                """, (email,))
                con.commit()
                
                # Cria sessão
                session['usuario_email'] = usuario['email']
                session['usuario_nome'] = usuario['nome']
                session.permanent = True
                session.permanent_session_lifetime = timedelta(hours=8)
                
                con.close()
                return redirect(url_for('index'))
            else:
                con.close()
                return render_template("login.html", erro="Email ou senha inválidos!")
    
    # Se já está logado, vai direto pro calendário
    if 'usuario_email' in session:
        return redirect(url_for('index'))
        
    return render_template("login.html")

@app.route("/logout")
def logout():
    """Faz logout do usuário"""
    session.clear()
    return redirect(url_for('login'))

# ===========================================
# ROTAS PRINCIPAIS (PROTEGIDAS POR LOGIN)
# ===========================================

@app.route("/")
@login_obrigatorio
def index():
    """Página principal do calendário"""
    return render_template("index.html", 
                          usuario_email=session.get('usuario_email'),
                          usuario_nome=session.get('usuario_nome'))

@app.route("/eventos")
@login_obrigatorio
def eventos():
    """Retorna eventos do calendário (COM CORES POR SALA)"""
    try:
        sala_filtro = request.args.get('sala', '')
        
        con = conectar()
        cur = con.cursor(dictionary=True)
        
        # APLICAR FILTRO: se sala_filtro estiver vazio, NÃO mostra NENHUMA reserva
        # Só mostra reservas se uma sala específica for selecionada
        if sala_filtro and sala_filtro != "":
            cur.execute("SELECT * FROM reservas WHERE sala = %s", (sala_filtro,))
            dados = cur.fetchall()
        else:
            # Não mostra nenhuma reserva (array vazio)
            dados = []
            
        con.close()

        # CORES POR SALA (sua escolha)
        cores = {
            "Sala Progressiva": "#F28A1E",  # Laranja
            "Sala War Room": "#1E3A5F",     # Azul Escuro
            "Sala Tandem": "#5F6B3A"        # Verde Musgo
        }

        eventos = []
        for r in dados:
            hora_inicio = str(r["hora_inicio"]).strip()
            hora_fim = str(r["hora_fim"]).strip()
            
            if '.' in hora_inicio:
                hora_inicio = hora_inicio.split('.')[0]
            if '.' in hora_fim:
                hora_fim = hora_fim.split('.')[0]
            
            if len(hora_inicio) == 5:
                hora_inicio = hora_inicio + ":00"
            if len(hora_fim) == 5:
                hora_fim = hora_fim + ":00"
            
            cor_sala = cores.get(r["sala"], "#F28A1E")
            
            eventos.append({
                "id": r["id"],
                "title": r["assunto"],
                "start": f"{r['data']}T{hora_inicio}",
                "end": f"{r['data']}T{hora_fim}",
                "color": cor_sala,
                "extendedProps": {
                    "sala": r["sala"],
                    "data": str(r["data"]),
                    "hora_inicio": hora_inicio[:5],
                    "hora_fim": hora_fim[:5],
                    "email": r["email"]
                }
            })
        
        return jsonify(eventos)
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

@app.route("/reservar", methods=["POST"])
@login_obrigatorio
def reservar():
    """Faz uma nova reserva (usa email do usuário logado)"""
    try:
        sala = request.form["sala"]
        data = request.form["data"]
        inicio = request.form["hora_inicio"]
        fim = request.form["hora_fim"]
        assunto = request.form["assunto"]
        
        # PEGA O EMAIL DO USUÁRIO LOGADO (não vem do formulário)
        email = session.get('usuario_email')
        
        if not email:
            return jsonify({"status": "erro", "mensagem": "Usuário não autenticado!"}), 401
        
        # VALIDAÇÕES
        data_reserva = datetime.strptime(data, '%Y-%m-%d').date()
        hoje = datetime.now().date()
        if data_reserva < hoje:
            return jsonify({"status": "erro", "mensagem": "❌ Não é possível reservar para datas passadas!"}), 400
        
        hora_inicio = datetime.strptime(inicio, '%H:%M').time()
        hora_fim = datetime.strptime(fim, '%H:%M').time()
        if hora_fim <= hora_inicio:
            return jsonify({"status": "erro", "mensagem": "❌ Hora de término deve ser maior que hora de início!"}), 400
        
        # VERIFICA CONFLITOS
        con = conectar()
        cur = con.cursor(dictionary=True)
        
        cur.execute("""
            SELECT * FROM reservas 
            WHERE sala = %s AND data = %s 
            AND (
                (hora_inicio < %s AND hora_fim > %s) OR
                (hora_inicio >= %s AND hora_inicio < %s) OR
                (hora_fim > %s AND hora_fim <= %s)
            )
        """, (sala, data, fim, inicio, inicio, fim, inicio, fim))
        
        conflitos = cur.fetchall()
        
        if conflitos:
            con.close()
            return jsonify({
                "status": "erro", 
                "mensagem": f"❌ Conflito! Sala já reservada neste horário."
            }), 400
        
        # INSERE RESERVA (SEM CÓDIGO)
        cur.execute("""
            INSERT INTO reservas (sala, data, hora_inicio, hora_fim, email, assunto)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (sala, data, inicio, fim, email, assunto))

        con.commit()
        reserva_id = cur.lastrowid
        con.close()
        
        return jsonify({
            "status": "ok",
            "id": reserva_id,
            "mensagem": "✅ Reserva confirmada com sucesso!"
        })
        
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

@app.route("/cancelar", methods=["POST"])
@login_obrigatorio
def cancelar():
    """Cancela uma reserva (só o dono pode cancelar)"""
    try:
        id_reserva = request.form["id"]
        email_usuario = session.get('usuario_email')
        
        con = conectar()
        cur = con.cursor(dictionary=True)
        
        # Busca a reserva
        cur.execute("SELECT * FROM reservas WHERE id = %s", (id_reserva,))
        reserva = cur.fetchone()
        
        if not reserva:
            con.close()
            return jsonify({"status": "erro", "mensagem": "Reserva não encontrada!"}), 404
        
        # VERIFICA SE É O DONO DA RESERVA
        if reserva["email"] != email_usuario:
            con.close()
            return jsonify({
                "status": "erro", 
                "mensagem": "❌ Você só pode cancelar suas próprias reservas!"
            }), 403
        
        # CANCELA
        cur.execute("DELETE FROM reservas WHERE id = %s", (id_reserva,))
        con.commit()
        con.close()
        
        return jsonify({
            "status": "ok",
            "mensagem": "✅ Reserva cancelada com sucesso!"
        })
        
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

@app.route("/editar", methods=["POST"])
@login_obrigatorio
def editar():
    """Edita uma reserva (só o dono pode editar)"""
    try:
        id_reserva = request.form["id"]
        sala = request.form["sala"]
        data = request.form["data"]
        inicio = request.form["hora_inicio"]
        fim = request.form["hora_fim"]
        assunto = request.form["assunto"]
        email_usuario = session.get('usuario_email')
        
        # VALIDAÇÕES
        data_reserva = datetime.strptime(data, '%Y-%m-%d').date()
        hoje = datetime.now().date()
        if data_reserva < hoje:
            return jsonify({"status": "erro", "mensagem": "❌ Não é possível reservar para datas passadas!"}), 400
        
        hora_inicio = datetime.strptime(inicio, '%H:%M').time()
        hora_fim = datetime.strptime(fim, '%H:%M').time()
        if hora_fim <= hora_inicio:
            return jsonify({"status": "erro", "mensagem": "❌ Hora de término deve ser maior que hora de início!"}), 400
        
        con = conectar()
        cur = con.cursor(dictionary=True)
        
        # VERIFICA SE É O DONO
        cur.execute("SELECT email FROM reservas WHERE id = %s", (id_reserva,))
        reserva = cur.fetchone()
        
        if not reserva:
            con.close()
            return jsonify({"status": "erro", "mensagem": "Reserva não encontrada!"}), 404
        
        if reserva["email"] != email_usuario:
            con.close()
            return jsonify({
                "status": "erro", 
                "mensagem": "❌ Você só pode editar suas próprias reservas!"
            }), 403
        
        # VERIFICA CONFLITOS (excluindo a própria)
        cur.execute("""
            SELECT * FROM reservas 
            WHERE sala = %s AND data = %s AND id != %s
            AND (
                (hora_inicio < %s AND hora_fim > %s) OR
                (hora_inicio >= %s AND hora_inicio < %s) OR
                (hora_fim > %s AND hora_fim <= %s)
            )
        """, (sala, data, id_reserva, fim, inicio, inicio, fim, inicio, fim))
        
        conflitos = cur.fetchall()
        
        if conflitos:
            con.close()
            return jsonify({
                "status": "erro", 
                "mensagem": f"❌ Conflito! Sala já reservada neste horário."
            }), 400
        
        # ATUALIZA
        cur.execute("""
            UPDATE reservas
            SET sala=%s, data=%s, hora_inicio=%s, hora_fim=%s, assunto=%s
            WHERE id=%s
        """, (sala, data, inicio, fim, assunto, id_reserva))

        con.commit()
        con.close()

        return jsonify({"status": "ok", "mensagem": "✅ Reserva atualizada com sucesso!"})
        
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

@app.route("/salas")
@login_obrigatorio
def salas():
    """Retorna lista de salas disponíveis"""
    try:
        con = conectar()
        cur = con.cursor()
        cur.execute("SELECT DISTINCT sala FROM reservas ORDER BY sala")
        salas = [row[0] for row in cur.fetchall()]
        con.close()
        
        # Salas padrão (sempre disponíveis)
        salas_padrao = ["Sala Progressiva", "Sala War Room", "Sala Tandem"]
        todas_salas = list(set(salas + salas_padrao))
        
        return jsonify({"salas": sorted(todas_salas)})
    except Exception as e:
        return jsonify({"salas": ["Sala Progressiva", "Sala War Room", "Sala Tandem"]})

@app.route("/minhas_reservas")
@login_obrigatorio
def minhas_reservas():
    """Retorna apenas as reservas do usuário logado"""
    try:
        email = session.get('usuario_email')
        con = conectar()
        cur = con.cursor(dictionary=True)
        cur.execute("""
            SELECT * FROM reservas 
            WHERE email = %s 
            ORDER BY data DESC, hora_inicio DESC
        """, (email,))
        reservas = cur.fetchall()
        con.close()
        return jsonify(reservas)
    except Exception as e:
        return jsonify({"status": "erro", "mensagem": str(e)}), 500

# ===========================================
# INICIAR APLICAÇÃO
# ===========================================

if __name__ == "__main__":
    print("🚀 Iniciando Stampway Reservas...")
    criar_banco_completo()
    app.run(debug=True, host='0.0.0.0', port=5000)  # host='0.0.0.0' permite acesso na rede