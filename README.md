# payment-knowledge-base

Проєкт для побудови бази знань з платіжної тематики. Для збору та обробки веб-контенту використовується [Crawl4AI](https://github.com/unclecode/crawl4ai) — відкритий краулер, зручний для LLM-пайплайнів.

## Вимоги

- Python 3.10–3.13 (узгоджено з [класифікаторами пакета crawl4ai на PyPI](https://pypi.org/project/crawl4ai/))

## Встановлення

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -U pip
pip install -r requirements.txt
```

Файл `requirements.txt` містить повне дерево залежностей із зафіксованими версіями (включно з `crawl4ai==0.8.6`). Це застосунок/скрипти, а не встановлюваний Python-пакет.

### Браузер для Playwright

Crawl4AI покладається на Playwright. Після встановлення залежностей ініціалізуйте браузер (наприклад, Chromium):

```bash
playwright install chromium
```

Документація та приклади: [unclecode/crawl4ai](https://github.com/unclecode/crawl4ai).

## Оновлення Crawl4AI

1. Перевірте актуальну версію на [PyPI](https://pypi.org/project/crawl4ai/).
2. У чистому або поточному venv: `pip install "crawl4ai==<версія>"` і знову згенеруйте lock:

```bash
pip freeze | grep -viE '^(pip|setuptools|wheel)==' > requirements.txt
```

(За потреби відредагуйте коментар на початку `requirements.txt`.)
