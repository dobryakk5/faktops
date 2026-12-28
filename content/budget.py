"""One persistent RUB ceiling per episode assets folder, including pending jobs."""
import fcntl
import hashlib
import json
import uuid
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
from pathlib import Path


class InsufficientBudget(ValueError):
    pass


def rub(value):
    try:
        n = Decimal(str(value))
    except InvalidOperation:
        raise ValueError("Нужна сумма в рублях") from None
    if not n.is_finite() or n < 0:
        raise ValueError("Некорректная сумма в рублях")
    return n


class Budget:
    def __init__(self, assets, limit):
        self.limit = rub(limit)
        self.path = Path(assets) / ".bettertoken.json"

    @contextmanager
    def locked(self):
        with self.path.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.jobs = json.loads(self.path.read_text()) if self.path.exists() else {}
            yield
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.jobs, indent=2))
            tmp.replace(self.path)

    def committed(self):
        return sum((rub(job.get("net", job["max"])) for job in self.jobs.values()), Decimal(0))

    def submit(self, payload, post):
        key = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        with self.locked():
            if key in self.jobs:
                job = self.jobs[key]
                if not job.get("id"):
                    raise RuntimeError("Статус заказа неизвестен. Резерв сохранён, повторная отправка заблокирована")
                return job["id"]
            if self.limit <= self.committed():
                raise InsufficientBudget("Лимит BetterToken исчерпан")
            quote = post("/videos/quote", {})
            price = rub(quote["max_charge_amount"])
            if quote["currency"] != "RUB" or not price:
                raise ValueError("Некорректная котировка BetterToken")
            if self.committed() + price > self.limit:
                raise InsufficientBudget(f"Заказ на {price} ₽ превышает остаток {self.limit-self.committed()} ₽")
            token = str(uuid.uuid4())
            self.jobs[key] = {"max": str(price), "token": token}
        # Persist the reservation before sending, even if the request times out.
        task_id = post("/videos", {"Idempotency-Key": token})["id"]
        with self.locked():
            self.jobs[key]["id"] = task_id
        return task_id

    def settle(self, task_id, billing):
        if not billing or billing.get("status") != "settled" or billing.get("currency") != "RUB":
            return
        with self.locked():
            for job in self.jobs.values():
                if job.get("id") == task_id:
                    job["net"] = str(rub(billing["net_amount"]))

    def summary(self):
        with self.locked():
            paid = sum((rub(j["net"]) for j in self.jobs.values() if "net" in j), Decimal(0))
            return f"Списано {paid} ₽, в резерве {self.committed()-paid} ₽, лимит {self.limit} ₽"

    def refresh(self, fetch):
        """Reconcile delayed settlements without ever creating another job."""
        if not self.path.exists():
            return
        with self.locked():
            pending = [job["id"] for job in self.jobs.values() if job.get("id") and "net" not in job]
        for task_id in pending:
            self.settle(task_id, fetch(task_id))
