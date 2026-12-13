"""Конвейер FBS. Время в секундах. Очереди без ограничения ёмкости."""
from dataclasses import dataclass
from random import Random
from math import ceil
import simpy

@dataclass
class Message:
    id: int
    timestamp: float
    op: str
    price: float
    fail: bool
    times: tuple


def run(rate=2.0, n=2, seed=42, *, trace=None, stop=1000, warm=100):
    if not (0 < rate and isinstance(n, int) and n > 0 and 0 <= warm < stop):
        raise ValueError('Проверьте интенсивность, число исполнителей и интервал')
    env = simpy.Environment()
    rng = Random(seed)
    c1, c2, c3, c4, err = [simpy.Store(env) for _ in range(5)]
    counts = dict.fromkeys(('arrivals','orders','stock','cancel','errors'), 0)
    delays = []
    state = {'active':0, 'initial':0, 'wip':0, 'last':0, 'queue':0, 'busy':0}
    def integrate():
        # Площадь под ступенчатой функцией до изменения состояния.
        dt = max(0, env.now - max(warm, state['last']))
        state['queue'] += dt * len(c3.items)
        state['busy'] += dt * state['active']
        state['last'] = env.now
    def source():
        i = 0
        while True:
            yield env.timeout(rng.expovariate(rate))
            i += 1
            x = rng.random()
            op = 'cancel' if x < .1 else 'stock' if x < .3 else 'orders'
            # Все случайные признаки заданы до выбора исполнителя.
            m = Message(i, env.now, op, -1 if rng.random()<.05 else 100,
                        rng.random()<.05, (rng.uniform(.005,.015),rng.uniform(.04,.06),rng.expovariate(1)))
            state['wip'] += 1
            counts['arrivals'] += int(env.now >= warm)
            yield c1.put(m)
    def worker(k, channel):
        while True:
            if k == 2: integrate()
            m = yield channel.get()
            if k == 2:
                integrate()
                state['active'] += 1
            yield env.timeout(m.times[k])
            if k == 0:
                dest = err if m.op == 'orders' and m.price <= 0 else c4 if m.op == 'cancel' else c2
            elif k == 1:
                integrate()
                dest = c3 if m.op == 'orders' else c4
            else:
                integrate()
                state['active'] -= 1
                dest = err if m.fail else c4
            yield dest.put(m)
    def sink(channel):
        while True:
            m = yield channel.get()
            state['wip'] -= 1
            if env.now >= warm:
                key = 'errors' if channel is err else m.op
                counts[key] += 1
                if key == 'orders': delays.append(env.now-m.timestamp)
    def monitor():
        while True:
            trace.append((env.now,len(c3.items)))
            yield env.timeout(1)
    env.process(source())
    for k, channel in enumerate((c1,c2,c3)):
        for _ in range(n if k==2 else 1): env.process(worker(k,channel))
    for channel in (c4,err): env.process(sink(channel))
    if trace is not None: env.process(monitor())
    if warm: env.run(until=warm)
    initial = state['wip']
    env.run(until=stop)
    integrate()
    duration = stop-warm
    ok = sum(counts[k] for k in ('orders','stock','cancel'))
    assert initial+counts['arrivals']==ok+counts['errors']+state['wip']
    delays.sort()
    return dict(rate=rate,n=n,seed=seed,**counts,initial=initial,wip=state['wip'],throughput=ok/duration,
                latency=sum(delays)/len(delays) if delays else float('nan'),
                p95=delays[ceil(.95*len(delays))-1] if delays else float('nan'),
                q3=state['queue']/duration,u3=state['busy']/duration/n)
