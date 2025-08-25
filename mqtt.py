import paho.mqtt.client as paho
from paho import mqtt
import ssl
import time
import logging
import json

# Configuración básica del logger
logging.basicConfig(
    level=logging.INFO,  # Cambia a ERROR o WARNING para menos salida
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class MQTTClient:
    def __init__(self, client_id="", username="", password="", host="", port=1883):
        self.client = paho.Client(client_id=client_id, userdata=None, protocol=paho.MQTTv5)

        self.client.on_connect = self.on_connect
        self.client.on_publish = self.on_publish
        self.client.on_subscribe = self.on_subscribe
        self.client.on_message = self.on_message

        self.host = host
        self.port = port
        self.result = {"solar":0}   # Inicialmente no hay mensaje
        self.red = {}     # <- para red general
        self.recurso = {}

    def on_connect(self, client, userdata, flags, rc, properties=None):
        logger.info(f"Connected with code {rc}.")

    def on_publish(self, client, userdata, mid, properties=None):
        logger.debug(f"Published: mid={mid}")

    def on_subscribe(self, client, userdata, mid, granted_qos, properties=None):
        logger.info(f"Subscribed: mid={mid}, qos={granted_qos}")

    def on_message(self, client, userdata, msg):
        if msg.topic == "n8n/server":
            try:
                self.result = json.loads(msg.payload.decode())  # Guardar todo el JSON
                logger.info(f"Mensaje recibido: {self.result}")
            except Exception as e:
                logger.error(f"Error al decodificar JSON: {e}")
        elif msg.topic == "n8n/recurso":
            self.recurso = json.loads(msg.payload.decode())
        #elif msg.topic == "Red/Vabc":
            #self.red = json.loads(msg.payload.decode())
    def connect(self,host,port):
        self.client.connect(host, port, 60)

    def publish(self, topic, value):
        self.client.publish(topic, value, qos=0)

    def subscribe(self,topic):
        self.client.subscribe(topic)

    def loop_forever(self):
        self.client.loop_forever()

    def loop_start(self):
        self.client.loop_start()

    def loop_stop(self):
        self.client.loop_stop()
