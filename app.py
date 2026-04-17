# ============================================================
# BACK-END FLASK - PORTO PONTA DA MADEIRA
# Sistema de Roteirização e Rastreamento de Veículos
# ============================================================


from flask import Flask, jsonify, request
from flask_cors import CORS
from database import init_bd, get_connection, PONTOS_PORTO
import math
import random
from datetime import datetime


app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)


# ────────────────────────────────────────────
# UTILITÁRIOS
# ────────────────────────────────────────────


def mover_para_destino(lat, lon, dest_lat, dest_lon, velocidade=0.0003):
    """Move gradualmente o veículo em direção ao destino."""
    dlat = dest_lat - lat
    dlon = dest_lon - lon
    dist = math.sqrt(dlat**2 + dlon**2)
    if dist < 0.0002:  # chegou
        return dest_lat, dest_lon, True
    ratio = velocidade / dist
    novo_lat = lat + dlat * ratio
    novo_lon = lon + dlon * ratio
    return novo_lat, novo_lon, False




# ────────────────────────────────────────────
# ROTAS DE PÁGINAS
# ────────────────────────────────────────────


@app.route('/')
def index():
    return app.send_static_file('index.html')


@app.route('/status')
def status():
    return jsonify({
        "status": "online",
        "sistema": "Porto Ponta da Madeira - Rastreamento",
        "versao": "2.0.0",
        "mensagem": "Sistema de roteirização ativo!"
    })




# ────────────────────────────────────────────
# ROTAS: PONTOS DO PORTO
# ────────────────────────────────────────────


@app.route('/pontos', methods=['GET'])
def listar_pontos():
    """Retorna todos os pontos operacionais do porto."""
    pontos = [{"nome": k, **v} for k, v in PONTOS_PORTO.items()]
    return jsonify(pontos)




# ────────────────────────────────────────────
# ROTAS: VEÍCULOS
# ────────────────────────────────────────────


@app.route('/veiculos', methods=['GET'])
def listar_veiculos():
    """Lista todos os veículos com posição e status atual."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM veiculos ORDER BY id')
    veiculos = [dict(v) for v in cursor.fetchall()]
    conn.close()
    return jsonify(veiculos)




@app.route('/veiculos/<int:vid>', methods=['GET'])
def get_veiculo(vid):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM veiculos WHERE id = ?', (vid,))
    v = cursor.fetchone()
    conn.close()
    if not v:
        return jsonify({"erro": "Veículo não encontrado"}), 404
    return jsonify(dict(v))




@app.route('/veiculos/<int:vid>/missao', methods=['POST'])
def atribuir_missao(vid):
    try:
        dados = request.get_json()


        if not dados:
            return jsonify({"erro": "JSON inválido"}), 400


        destino_nome = dados.get('destino_nome')
        carga = dados.get('carga', '')


        if not destino_nome:
            return jsonify({"erro": "Destino não informado"}), 400


        if destino_nome not in PONTOS_PORTO:
            return jsonify({"erro": f"Destino '{destino_nome}' não existe"}), 400


        conn = get_connection()
        cursor = conn.cursor()


        # 🔥 BUSCA O DESTINO CORRETO
        ponto_destino = PONTOS_PORTO[destino_nome]
        destino_lat = ponto_destino['lat']
        destino_lon = ponto_destino['lon']


        cursor.execute('''
    UPDATE veiculos SET
        status = 'Em missão',
        carga = ?,
        destino_nome = ?,
        destino_lat = ?,
        destino_lon = ?,
        direcao = 'Indo',
        atualizado_em = datetime('now','localtime')
    WHERE id = ?
''', (
    carga,
    destino_nome,
    PONTOS_PORTO[destino_nome]['lat'],  # 🔥 FORÇA DIRETO
    PONTOS_PORTO[destino_nome]['lon'],  # 🔥 FORÇA DIRETO
    vid
))


        # inserir missão
        cursor.execute('''
            INSERT INTO missoes (
                veiculo_id, origem_nome, destino_nome, carga, status
            ) VALUES (?, ?, ?, ?, 'Em andamento')
        ''', (vid, "Origem", destino_nome, carga))


        conn.commit()
        conn.close()


        return jsonify({
            "sucesso": True,
            "mensagem": f"Missão atribuída para {destino_nome}",
            "veiculo": vid
        })


    except Exception as e:
        print("ERRO MISSÃO:", e)
        return jsonify({"erro": "Erro interno ao atribuir missão"}), 500


@app.route('/veiculos/<int:vid>/disponivel', methods=['POST'])
def marcar_disponivel(vid):
    """Marca veículo como disponível (terminou missão)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE veiculos SET
            status = 'Disponível',
            carga = '',
            destino_nome = '',
            direcao = 'Indo',
            atualizado_em = datetime('now','localtime')
        WHERE id = ?
    ''', (vid,))
    # Fecha missão aberta
    cursor.execute('''
        UPDATE missoes SET status = 'Concluída', concluido_em = datetime('now','localtime')
        WHERE veiculo_id = ? AND status = 'Em andamento'
    ''', (vid,))
    conn.commit()
    conn.close()
    return jsonify({"sucesso": True, "mensagem": "Veículo disponível"})




@app.route('/veiculos/<int:vid>/gps', methods=['POST'])
def atualizar_gps(vid):
    """
    Atualiza posição GPS do veículo (chamado pelo simulador ou dispositivo real).
    Body JSON: { lat, lon }
    """
    dados = request.get_json()
    lat = dados.get('lat')
    lon = dados.get('lon')
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE veiculos SET lat = ?, lon = ?, atualizado_em = datetime('now','localtime')
        WHERE id = ?
    ''', (lat, lon, vid))
    conn.commit()
    conn.close()
    return jsonify({"sucesso": True})




@app.route('/simular', methods=['POST'])
def simular_movimento():
    """
    Simula movimento de todos os veículos em missão em direção ao destino.
    Chame periodicamente do frontend (a cada 2-3 segundos).
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM veiculos WHERE status LIKE '%miss%'")
    veiculos = [dict(v) for v in cursor.fetchall()]


    atualizados = []
    for v in veiculos:
        novo_lat, novo_lon, chegou = mover_para_destino(
            v['lat'], v['lon'], v['destino_lat'], v['destino_lon']
        )


        if chegou:
            # Chegou ao destino - marca como voltando ou disponível
            cursor.execute('''
                UPDATE veiculos SET
                    lat = ?, lon = ?,
                    direcao = 'Chegou',
                    atualizado_em = datetime('now','localtime')
                WHERE id = ?
            ''', (novo_lat, novo_lon, v['id']))
        else:
            cursor.execute('''
                UPDATE veiculos SET lat = ?, lon = ?,
                    atualizado_em = datetime('now','localtime')
                WHERE id = ?
            ''', (novo_lat, novo_lon, v['id']))


        atualizados.append(v['id'])


    conn.commit()
    conn.close()
    return jsonify({"simulados": atualizados})




# ────────────────────────────────────────────
# ROTAS: MISSÕES
# ────────────────────────────────────────────


@app.route('/missoes', methods=['GET'])
def listar_missoes():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT m.*, v.placa, v.motorista, v.tipo
        FROM missoes m
        JOIN veiculos v ON m.veiculo_id = v.id
        ORDER BY m.id DESC LIMIT 50
    ''')
    missoes = [dict(m) for m in cursor.fetchall()]
    conn.close()
    return jsonify(missoes)




# ────────────────────────────────────────────
# ROTAS: ORDENS DE PRODUÇÃO (original)
# ────────────────────────────────────────────


@app.route('/ordens', methods=['GET'])
def listar_ordens():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM ordens ORDER BY id DESC')
    ordens = [dict(o) for o in cursor.fetchall()]
    conn.close()
    return jsonify(ordens)


@app.route('/ordens', methods=['POST'])
def criar_ordem():
    dados = request.get_json()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO ordens (produto, quantidade) VALUES (?, ?)',
        (dados['produto'], dados['quantidade'])
    )
    conn.commit()
    novo_id = cursor.lastrowid
    conn.close()
    return jsonify({"id": novo_id, "mensagem": "Ordem criada"}), 201




# ────────────────────────────────────────────
# PONTO DE ENTRADA
# ────────────────────────────────────────────


if __name__ == '__main__':
    init_bd()
    app.run(debug=True, host='0.0.0.0', port=5000)



