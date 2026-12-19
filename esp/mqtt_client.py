from umqtt.simple import MQTTClient


class MqttPublisher:
    def __init__(self, client_id, host, port=1883, user=None, password=None, keepalive=60):
        self._client = MQTTClient(
            client_id=client_id,
            server=host,
            port=port,
            user=user,
            password=password,
            keepalive=keepalive,
        )
        self._connected = False

    def connect(self):
        if self._connected:
            return
        print("Connecting to MQTT:", self._client.server)
        self._client.connect()
        if self._client.sock is not None:
            self._client.sock.settimeout(10)
        self._connected = True
        print("MQTT connected")

    def disconnect(self):
        if not self._connected:
            return
        try:
            self._client.disconnect()
        except Exception:
            pass
        self._connected = False

    def publish(self, topic, payload):
        if not self._connected:
            self.connect()
        try:
            self._client.publish(topic, payload)
        except OSError:
            self.disconnect()
            self.connect()
            self._client.publish(topic, payload)
