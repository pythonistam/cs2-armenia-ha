"""Константы интеграции CS2 Server Armenia."""

DOMAIN = "cs2_armenia"

# Темы MQTT, которые публикует плагин ArmeniaPanel на сервере CS2.
BASE = "cs2armenia"
TOPIC_ENTITIES = f"{BASE}/entities"        # описание всех сущностей (retained)
TOPIC_STATE = f"{BASE}/state"              # всё состояние одним JSON (retained)
TOPIC_STATUS = f"{BASE}/status"            # online / offline (retained, «последняя воля»)
TOPIC_EVENT = f"{BASE}/event"              # игрок зашёл / вышел
TOPIC_INTEGRATION = f"{BASE}/integration"  # on — интеграция установлена, плагин не создаёт MQTT-сущности
TOPIC_CMD = f"{BASE}/cmd/{{}}"             # команды: cs2armenia/cmd/<key>
ATTR_TOPICS = (f"{BASE}/players", f"{BASE}/top", f"{BASE}/demos")

# Старые сущности MQTT discovery этого же сервера (до установки интеграции).
MQTT_DISCOVERY = "homeassistant/{}/cs2armenia/{}/config"
MQTT_UNIQUE_PREFIX = "cs2armenia_"
MQTT_DEVICE_ID = "cs2_server_armenia"

DEVICE_ID = "cs2_server_armenia"
DEVICE_NAME = "CS2 Server Armenia"

PLATFORMS = ["binary_sensor", "button", "event", "number", "select", "sensor", "switch", "text"]

SIGNAL_UPDATE = "cs2_armenia_update"
SIGNAL_EVENT = "cs2_armenia_event"

# Сколько ждать описание сущностей от сервера при запуске, секунд.
ENTITIES_TIMEOUT = 15
