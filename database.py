# ============================================================
# BANCO DE DADOS - PORTO PONTA DA MADEIRA
# Sistema de Roteirização e Rastreamento de Veículos
# ============================================================


import sqlite3
import json


BD_ARQUIVO = 'porto.bd'


# Coordenadas reais do Porto Ponta da Madeira (São Luís - MA)
# Área operacional: pontos estratégicos do porto
PONTOS_PORTO = {
    "Terminal Principal":   {"lat": -2.5297, "lon": -44.3028},
    "Pátio de Minério A":   {"lat": -2.5315, "lon": -44.3052},
    "Pátio de Minério B":   {"lat": -2.5280, "lon": -44.3010},
    "Píer 1":               {"lat": -2.5340, "lon": -44.3070},
    "Píer 2":               {"lat": -2.5355, "lon": -44.3085},
    "Oficina de Manutenção":{"lat": -2.5265, "lon": -44.2995},
    "Portaria Principal":   {"lat": -2.5250, "lon": -44.2980},
    "Base de Combustível":  {"lat": -2.5305, "lon": -44.3040},
    "Centro de Controle":   {"lat": -2.5270, "lon": -44.3015},
    "Armazém Logístico":    {"lat": -2.5288, "lon": -44.3025},
}


def get_connection():
    conn = sqlite3.connect(BD_ARQUIVO)
    conn.row_factory = sqlite3.Row
    return conn


def init_bd():
    conn = get_connection()
    cursor = conn.cursor()


    # --- Tabela original: ordens de produção ---
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ordens (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            produto      TEXT    NOT NULL,
            quantidade   INTEGER NOT NULL,
            status       TEXT    DEFAULT 'Pendente',
            criado_em    TEXT    DEFAULT (datetime('now','localtime'))
        )
    ''')


    # --- Tabela: veículos operacionais ---
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS veiculos (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            placa        TEXT    NOT NULL UNIQUE,
            tipo         TEXT    NOT NULL,
            motorista    TEXT    NOT NULL,
            status       TEXT    DEFAULT 'Disponível',
            carga        TEXT    DEFAULT '',
            lat          REAL    DEFAULT -2.5270,
            lon          REAL    DEFAULT -44.3015,
            destino_nome TEXT    DEFAULT '',
            destino_lat  REAL    DEFAULT -2.5270,
            destino_lon  REAL    DEFAULT -44.3015,
            direcao      TEXT    DEFAULT 'Indo',
            atualizado_em TEXT   DEFAULT (datetime('now','localtime'))
        )
    ''')


    # --- Tabela: missões/ordens de deslocamento ---
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS missoes (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            veiculo_id    INTEGER NOT NULL,
            origem_nome   TEXT    NOT NULL,
            destino_nome  TEXT    NOT NULL,
            carga         TEXT    DEFAULT '',
            status        TEXT    DEFAULT 'Em andamento',
            criado_em     TEXT    DEFAULT (datetime('now','localtime')),
            concluido_em  TEXT    DEFAULT NULL,
            FOREIGN KEY (veiculo_id) REFERENCES veiculos(id)
        )
    ''')


    # Inserir veículos de exemplo se a tabela estiver vazia
    cursor.execute('SELECT COUNT(*) as total FROM veiculos')
    if cursor.fetchone()['total'] == 0:
        veiculos_iniciais = [
            ('VLC-0001', 'Caminhão Pesado',  'João Silva',   -2.5297, -44.3028),
            ('VLC-0002', 'Caminhão Médio',   'Carlos Souza', -2.5315, -44.3052),
            ('VLC-0003', 'Pickup Operacional','Ana Santos',  -2.5265, -44.2995),
            ('VLC-0004', 'Caminhão Pesado',  'Pedro Lima',   -2.5340, -44.3070),
            ('VLC-0005', 'Van de Equipe',    'Marcos Reis',  -2.5250, -44.2980),
        ]
        cursor.executemany('''
            INSERT INTO veiculos (placa, tipo, motorista, lat, lon)
            VALUES (?, ?, ?, ?, ?)
        ''', veiculos_iniciais)


    conn.commit()
    conn.close()
    print("✅ Banco de Dados Porto inicializado com sucesso!")


if __name__ == '__main__':
    init_bd()



