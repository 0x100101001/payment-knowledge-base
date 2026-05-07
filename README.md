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

## RAG: індексація (`rag write`)

Пакети **`crawler`** і **`rag`** не імпортують один одного; спільний контракт — каталог **`sources/`**.

### Передумови

1. **Ollama** локально (або доступний хост): [ollama-python](https://github.com/ollama/ollama-python) у залежностях.
2. Завантажити моделі (як у `.env.example` за замовчуванням):

```bash
ollama pull nomic-embed-text-v2-moe:latest
ollama pull qwen3:14b
```

3. **Qdrant** (наприклад Docker `localhost:6333`).

4. Скопіюйте **`.env.example`** → **`.env`** і за потреби змініть `OLLAMA_*`, `QDRANT_*`, `RAG_*`.

**Колекції Qdrant вручну створювати не потрібно:** перший запуск `python -m rag write` сам створить **`RAG_QDRANT_COLLECTION`** і **`RAG_QDRANT_STATE_COLLECTION`** з одним безіменним вектором (розмірність береться з першого `embed` у Ollama). Якщо ви вже створили колекції в UI з **іменованими** векторами або іншою розмірністю — видаліть їх у Qdrant і дайте `rag write` створити їх знову, інакше буде помилка «named vectors».

### Що робить `rag write`

- Для кожного **`sources/{resource_id}/`**, де є файл **`LATEST`**, читається актуальна тека знімку **`sources/{resource_id}/{timestamp}/`**.
- Для кожної успішної сторінки з **`run.json`** генерується (якщо ще немає) **`{hash}.thinking.md`** — короткий «thinking»-шар через **чат-модель** Ollama (не використовується як відповідь користувачу, лише для пошуку). Великі `.md` перед thinking **ріжуться** на фрагменти (`RAG_THINKING_MAX_INPUT_CHARS` або `RAG_THINKING_MAX_INPUT_TOKENS` у `.env`, за замовчуванням ≈3000 токенів); для кожного фрагмента окремий виклик моделі, результат склеюється в один `.thinking.md` з розділами `## Thinking source fragment i / n`. Як файл уже є, модель не викликається; примусова перегенерація: **`--force-thinking`**.
- У Qdrant колекція **`RAG_QDRANT_COLLECTION`**: чанки **без overlap** (`RAG_CHUNK_SIZE` символів) з полем **`content_kind`**: `source` (оригінальний `.md`) або `thinking` (вміст `.thinking.md`). У payload також **`filename`**, **`source_crawl_timestamp`**, **`url`**, **`chunk_index`**, **`chunk_count`**, **`text`**, **`indexed_at`**.
- Технічна колекція **`RAG_QDRANT_STATE_COLLECTION`**: одна точка на пару `(resource_id, crawl_timestamp)` — якщо такий знімок уже проіндексовано, ресурс **пропускається** (без дублікатів). Перед повторною індексацією **нового** знімку для ресурсу старі точки цього `resource_id` у основній колекції **видаляються**.

### Команди

```bash
python -m rag write
python -m rag write --resource example_docs
python -m rag write --dry-run
python -m rag write --force-thinking
```

**`--dry-run`** — лише лог кількості чанків по **сирому markdown** (без викликів Ollama/Qdrant і без `thinking`).

### Інтерактивне читання: `rag read`

```bash
python -m rag read
```

Інтерфейс побудовано на **[Rich](https://github.com/Textualize/rich)** у терміналі: панель з кроками **Запит → Уточнення → Thinking → Відповідь**, промпт **`› `**, під час роботи показані спінери **Thinking** (ембедінг, Qdrant, збір контексту та за потреби map-reduce) і **Generating answer** (фінальна модель). Відповідь базується на **Qdrant** (**лише `content_kind=source`**); **`thinking`** бере участь лише у пошуку / ранжуванні.

Конфігурація (див. `.env.example`): **`RAG_READ_TOP_HITS`**, **`RAG_READ_TOP_DOCS`**, **`RAG_READ_MAX_CONTEXT_CHARS`**, **`RAG_READ_CLARIFY_ENABLED`**, **`RAG_READ_CLARIFY_MAX_PROMPTS`**, **`RAG_READ_MAP_REDUCE_ENABLED`**, **`RAG_READ_MAP_DOC_CHARS`**, опційно **`OLLAMA_READ_MODEL`**.

Перед пошуком друкується рядок **«Пошук (ембедінг): …»** з текстом, що йде у векторний запит.

Команди: **`/help`**, **`/exit`**, **`/clear`** (історія в RAM), **`/debug`** (stderr).

## Оновлення Crawl4AI

1. Перевірте актуальну версію на [PyPI](https://pypi.org/project/crawl4ai/).
2. У чистому або поточному venv: `pip install "crawl4ai==<версія>"` і знову згенеруйте lock:

```bash
pip freeze | grep -viE '^(pip|setuptools|wheel)==' > requirements.txt
```

(За потреби відредагуйте коментар на початку `requirements.txt`.)
