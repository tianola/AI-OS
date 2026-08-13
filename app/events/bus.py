import redis
import json
import structlog
from app.config.settings import settings

logger = structlog.get_logger(__name__)

class EventBus:
    def __init__(self):
        self.client = redis.from_url(settings.redis_url, decode_responses=True)
        self.pubsub = self.client.pubsub()

    def publish(self, channel: str, event_type: str, data: dict):
        message = json.dumps({"type": event_type, "data": data})
        logger.info("publishing_event", channel=channel, event_type=event_type)
        self.client.publish(channel, message)

    def subscribe(self, channel: str):
        self.pubsub.subscribe(channel)
        return self.pubsub

event_bus = EventBus()
