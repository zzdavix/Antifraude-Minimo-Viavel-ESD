import redis

from scoring_service.config import settings

redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
