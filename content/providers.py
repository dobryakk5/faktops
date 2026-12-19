"""Клиенты Wordstat и текстовой модели."""

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ProviderError(RuntimeError):
    pass


def post_json(url, authorization, payload, provider):
    request = Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode(),
        headers={"Authorization": authorization, "Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=30) as response:
            data = json.load(response)
    except HTTPError as exc:
        with exc:
            raise ProviderError(f"{provider} вернул HTTP {exc.code}") from None
    except (URLError, TimeoutError, OSError):
        raise ProviderError(f"{provider} недоступен по сети") from None
    except (ValueError, UnicodeError):
        raise ProviderError(f"{provider} вернул некорректный JSON") from None
    if not isinstance(data, dict):
        raise ProviderError(f"{provider} вернул неожиданный формат")
    return data


def wordstat_credentials():
    folder = os.getenv("WORDSTAT_FOLDER_ID", "").strip()
    key = os.getenv("WORDSTAT_API_KEY", "").strip()
    token = os.getenv("WORDSTAT_IAM_TOKEN", "").strip()
    if not folder or not (key or token):
        raise ProviderError("Задайте WORDSTAT_FOLDER_ID и WORDSTAT_API_KEY или WORDSTAT_IAM_TOKEN")
    return folder, f"Api-Key {key}" if key else f"Bearer {token}"


def wordstat_top(phrase, regions, folder, authorization):
    response = post_json(
        "https://searchapi.api.cloud.yandex.net/v2/wordstat/topRequests",
        authorization,
        {
            "phrase": phrase,
            "folderId": folder,
            "regions": regions,
            "devices": ["DEVICE_ALL"],
            "numPhrases": "10",
        },
        "Wordstat",
    )
    total = response.get("totalCount")
    if not (type(total) is int or (isinstance(total, str) and total.isascii() and total.isdecimal())):
        raise ProviderError("Wordstat не вернул корректный totalCount")
    if int(total) < 0:
        raise ProviderError("Wordstat вернул отрицательный totalCount")
    return int(total), response


def editorial_proposal(seed, model):
    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise ProviderError("Задайте OPENROUTER_API_KEY для генерации предложений")
    response = post_json(
        "https://openrouter.ai/api/v1/chat/completions",
        f"Bearer {key}",
        {
            "model": model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": (
                    "По публичному брифу предложи смысловые группы, SEO-кластеры с одной "
                    "опорной фразой и сюжеты коротких роликов. Верни JSON с ключами groups, "
                    "clusters, ideas по образцу. Сохрани имена и типы полей, ссылки между ID. "
                    "День публикации от 0 до 6. Пиши по-русски, не выдумывай частотность и факты."
                )},
                {"role": "user", "content": json.dumps(seed, ensure_ascii=False)},
            ],
        },
        "OpenRouter",
    )
    try:
        proposal = json.loads(response["choices"][0]["message"]["content"])
        return {**proposal, "brief": seed["brief"]}
    except (IndexError, KeyError, TypeError, ValueError):
        raise ProviderError("Модель не вернула JSON-предложение нужного формата") from None
