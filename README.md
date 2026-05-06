# payment-knowledge-base

Проєкт для побудови бази знань з платіжної тематики. Для збору веб-документації використовується [Crawl4AI](https://github.com/unclecode/crawl4ai). Окремо закладено пакет **`rag`** для майбутньої індексації та інтерактивної консолі.

## Вимоги

- Python 3.10–3.13 (узгоджено з [класифікаторами пакета crawl4ai на PyPI](https://pypi.org/project/crawl4ai/))

## Встановлення

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -U pip
pip install -r requirements.txt
```

Файл `requirements.txt` містить повне дерево залежностей із зафіксованими версіями (включно з `crawl4ai==0.8.6`).

### Браузер для Playwright

```bash
playwright install chromium
```

Документація Crawl4AI: [unclecode/crawl4ai](https://github.com/unclecode/crawl4ai).

## Конфігурація краулера

1. Скопіюйте `.env.example` у `.env` і за потреби змініть **`CRAWL_DELAY_SECONDS`** (секунди паузи між сторінками в межах одного ресурсу; після останньої URL паузи немає).
2. Опис джерел — у [`sources/sources.yaml`](sources/sources.yaml): ключ **`resources`**, для кожного ресурсу — **`urls`** (список рядків). Ідентифікатор ресурсу — ключ у `resources` або поле **`id`** у списку записів (лише `a-z`, `A-Z`, `0-9`, `_`, `-`).

Підтримується також **`sources.json`** з тією ж структурою; шлях передається через **`--sources`**.

## Запуск краулера

З кореня репозиторію (`cwd` = цей каталог):

```bash
python -m crawler --resource example_docs
python -m crawler --all
python -m crawler --resource my_id --fail-fast
```

Результати: **`sources/{resource_id}/{timestamp}/`** — markdown на сторінку (імена файлів з хешу URL) та **`run.json`**. Файл **`sources/{resource_id}/LATEST`** містить один рядок — ім’я теки останнього успішного прогону (хоча б одна сторінка зібрана успішно). Якщо всі сторінки невдалі, **`LATEST`** не оновлюється, процес завершується з кодом **1**.

## Майбутній RAG (заглушки)

```bash
python -m rag write   # індексація md — пізніше
python -m rag read    # інтерактивна консоль — пізніше
```

Пакети **`crawler`** і **`rag`** не імпортують один одного; спільні дані — файли під **`sources/`**.

## Оновлення Crawl4AI

1. Перевірте актуальну версію на [PyPI](https://pypi.org/project/crawl4ai/).
2. У чистому або поточному venv: `pip install "crawl4ai==<версія>"` і знову згенеруйте lock:

```bash
pip freeze | grep -viE '^(pip|setuptools|wheel)==' > requirements.txt
```

(За потреби відредагуйте коментар на початку `requirements.txt`.)
