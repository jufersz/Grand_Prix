# Porto Ponta da Madeira — Sistema de Roteirização Operacional

## Como rodar

1. Instale as dependências:
```
pip install -r requirements.txt
```

2. Inicie o servidor:
```
python app.py
```

3. Acesse no navegador:
```
http://localhost:5000
```

## Estrutura

```
porto_rastreamento/
├── app.py          → Backend Flask (API REST)
├── database.py     → Banco de dados SQLite
├── requirements.txt
└── static/
    └── index.html  → Frontend completo (mapa + dashboard)
```

## API REST

| Método | URL                              | Descrição                    |
|--------|----------------------------------|------------------------------|
| GET    | /veiculos                        | Lista todos os veículos       |
| POST   | /veiculos/<id>/missao            | Atribui missão ao veículo     |
| POST   | /veiculos/<id>/disponivel        | Marca veículo disponível      |
| POST   | /veiculos/<id>/gps               | Atualiza posição GPS          |
| POST   | /simular                         | Simula movimento (demo)       |
| GET    | /pontos                          | Lista pontos do porto         |
| GET    | /missoes                         | Histórico de missões          |
| GET    | /ordens                          | Ordens de produção (original) |

## Funcionalidades

- ✅ Mapa real com OpenStreetMap (sem API key)
- ✅ Rastreamento em tempo real de veículos
- ✅ Atribuição de missões com destino e carga
- ✅ Status: Disponível / Em missão / Chegou
- ✅ Linha de rota no mapa (veículo → destino)
- ✅ Simulação de movimento
- ✅ Histórico de missões
- ✅ Pontos fixos do porto no mapa
- ✅ Modo demo (funciona sem servidor)
- ✅ Compatível com GPS real via POST /gps
