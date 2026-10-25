from contextlib import _AsyncGeneratorContextManager

from taskiq import InMemoryBroker, SimpleRetryMiddleware, TaskiqEvents, TaskiqState
from taskiq_redis import RedisStreamBroker

from app.core.lifespan import lifespan
from app.core.settings import settings

broker: InMemoryBroker | RedisStreamBroker

if settings.test:
    broker = InMemoryBroker(await_inplace=True)
else:
    broker = RedisStreamBroker(settings.redis.url).with_middlewares(
        SimpleRetryMiddleware(default_retry_count=3)
    )
lifespan_broker: _AsyncGeneratorContextManager[None, None] = lifespan()


@broker.on_event(TaskiqEvents.WORKER_STARTUP)
async def startup(state: TaskiqState) -> None:
    await lifespan_broker.__aenter__()


@broker.on_event(TaskiqEvents.WORKER_SHUTDOWN)
async def shutdown(state: TaskiqState) -> None:
    await lifespan_broker.__aexit__(None, None, None)
