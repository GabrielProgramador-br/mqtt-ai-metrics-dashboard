import json
import sqlite3
from datetime import datetime
from pathlib import Path

import paho.mqtt.client as mqtt
from fastapi import FastAPI
from fastapi.responses import JSONResponse


DB_PATH = Path("/app/dados_metricas_grupo3/dados_metricas_grupo3.db")

MQTT_HOST = "broker_mqtt_grupo3"
MQTT_PORT = 1883
MQTT_TOPIC = "grupo3/modelos/metricas"


app = FastAPI(
    title="API MQTT Métricas de Modelos - Grupo 3",
    description="API para receber métricas de modelos de IA via MQTT e salvar em SQLite.",
    version="1.0.0"
)


def criar_banco_grupo3():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS metricas_modelos_grupo3 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            modelo_ia TEXT NOT NULL,
            cenario TEXT NOT NULL,

            mae REAL,
            rmse REAL,
            mape REAL,
            rrmse REAL,
            bias REAL,

            tempo_inferencia REAL,
            throughput REAL,
            fps REAL,
            memoria REAL,
            parametros INTEGER,
            tempo_treinamento REAL,

            data_recebimento TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def salvar_metricas_grupo3(dados):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO metricas_modelos_grupo3 (
            modelo_ia,
            cenario,
            mae,
            rmse,
            mape,
            rrmse,
            bias,
            tempo_inferencia,
            throughput,
            fps,
            memoria,
            parametros,
            tempo_treinamento,
            data_recebimento
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        dados.get("modelo_ia"),
        dados.get("cenario"),
        dados.get("mae"),
        dados.get("rmse"),
        dados.get("mape"),
        dados.get("rrmse"),
        dados.get("bias"),
        dados.get("tempo_inferencia"),
        dados.get("throughput"),
        dados.get("fps"),
        dados.get("memoria"),
        dados.get("parametros"),
        dados.get("tempo_treinamento"),
        datetime.now().isoformat(timespec="seconds")
    ))

    conn.commit()
    conn.close()


def on_connect_grupo3(client, userdata, flags, reason_code, properties):
    print(f"Conectado ao broker MQTT Grupo 3. Código: {reason_code}")
    client.subscribe(MQTT_TOPIC)
    print(f"Inscrito no tópico: {MQTT_TOPIC}")


def on_message_grupo3(client, userdata, msg):
    try:
        payload = msg.payload.decode("utf-8")
        dados = json.loads(payload)

        campos_obrigatorios = [
            "modelo_ia",
            "cenario",
            "mae",
            "rmse",
            "mape",
            "rrmse",
            "bias",
            "tempo_inferencia",
            "throughput",
            "fps",
            "memoria",
            "parametros",
            "tempo_treinamento"
        ]

        campos_faltando = [
            campo for campo in campos_obrigatorios
            if campo not in dados
        ]

        if campos_faltando:
            print(f"Mensagem ignorada. Campos faltando: {campos_faltando}")
            return

        salvar_metricas_grupo3(dados)

        print(
            f"Métricas salvas | Modelo: {dados.get('modelo_ia')} | Cenário: {dados.get('cenario')}"
        )

    except Exception as erro:
        print(f"Erro ao processar mensagem MQTT: {erro}")


@app.on_event("startup")
def iniciar_api_grupo3():
    criar_banco_grupo3()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect_grupo3
    client.on_message = on_message_grupo3

    client.connect(MQTT_HOST, MQTT_PORT, 60)
    client.loop_start()


@app.get("/")
def home_grupo3():
    return {
        "status": "online",
        "servico": "API MQTT Métricas de Modelos - Grupo 3",
        "topico_mqtt": MQTT_TOPIC
    }


@app.get("/metricas-grupo3")
def listar_metricas_grupo3():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM metricas_modelos_grupo3
        ORDER BY id DESC
    """)

    dados = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return JSONResponse(content=dados)
