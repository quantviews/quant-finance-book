# Материалы занятий

## Первое занятие · 5 ноября 2026

- [Презентация HTML: скачать](https://raw.githubusercontent.com/quantviews/quant-finance-book/main/lessons/01-introduction/lecture.html) и открыть сохранённый файл в браузере.
- [Ноутбук практики](01-introduction/practice-01.ipynb).
- [CSV для работы без сети](01-introduction/data/prices_2021_2026.csv): сохранить в папку `data` рядом с ноутбуком.
- [Исходники и инструкция](01-introduction/README.md).

## Второе занятие · 12 ноября 2026 · самостоятельная работа

Очного занятия нет. Тема – финансовые данные: загружаем историю торгов с Московской биржи и проверяем её сами.

- [Ноутбук самостоятельной работы](02-financial-data/practice-02-data.ipynb): открыть в Google Colab или Jupyter, 80 + 80 минут.
- [Описание занятия](02-financial-data/README.md).
- [Сдать работу через Google-форму](https://forms.gle/sP7LxYF9y8hMVgPK7).

## Третье занятие · 19 ноября 2026 · финансовые данные, доходность и риск

Лекция по финансовым данным (главы 2–3), в том числе макроданные из rustata, и по доходности и риску (глава 4). Практика: доходность и риск своей акции из самостоятельной работы 2 в сравнении с индексом MCFTR и денежным рынком.

- [Презентация HTML: скачать](https://raw.githubusercontent.com/quantviews/quant-finance-book/main/lessons/03-returns-risk/lecture.html) и открыть сохранённый файл в браузере.
- [Ноутбук практики](03-returns-risk/practice-03.ipynb).
- [CSV для работы без сети](03-returns-risk/data/prices_2015_2026.csv): сохранить в папку `data` рядом с ноутбуком.
- [Описание занятия и сборка](03-returns-risk/README.md).

## Четвёртое занятие · 26 ноября 2026 · отчётность компаний, RFSD

Лекция по главе 5: бухгалтерская отчётность российских компаний и набор RFSD, parquet, pandas и Polars, ОКВЭД, финансовые коэффициенты и качество данных. Практика: эмитент своей акции в RFSD и класс ОКВЭД по выборке книги. Дома – старт проекта 1 по полному RFSD.

- [Презентация HTML: скачать](https://raw.githubusercontent.com/quantviews/quant-finance-book/main/lessons/04-accounting-data/lecture.html) и открыть сохранённый файл в браузере.
- [Ноутбук практики](04-accounting-data/practice-04.ipynb).
- [CSV эмитентов для работы без сети](04-accounting-data/data/issuers_2018_2025.csv) и [выборка RFSD](https://github.com/quantviews/quant-finance-book/raw/main/data/rfsd_sample.parquet): сохранить в папку `data` рядом с ноутбуком.
- [Описание занятия и сборка](04-accounting-data/README.md).
- [Сдать практику 4 через Google-форму](https://forms.gle/4uMt1qG4CFYB2y7a6).

## Пятое занятие · 4 декабря 2026 · отраслевой анализ

Лекция по главе 6: разложение DuPont, гипербола ROA, рычаг, концентрация (CR5, HHI, кривая Лоренца), лидеры и остальные (критерий Манна – Уитни), сбалансированная панель, структура балансов; проект 1 – из чего состоит работа. Практика: вопрос проекта 1 для своего класса ОКВЭД по выборке книги. Дома – для темы проекта по полному RFSD.

- [Презентация HTML: скачать](https://raw.githubusercontent.com/quantviews/quant-finance-book/main/lessons/05-industry-analysis/lecture.html) и открыть сохранённый файл в браузере.
- [Ноутбук практики](05-industry-analysis/practice-05.ipynb).
- [Выборка RFSD](https://github.com/quantviews/quant-finance-book/raw/main/data/rfsd_sample.parquet): сохранить в папку `data` рядом с ноутбуком.
- [Описание занятия и сборка](05-industry-analysis/README.md).

## Единый стиль презентаций

Все занятия используют `lessons/_shared/hse-lesson.scss`, `fonts.css` и `hse-logo.png`. Правки оформления вносятся только в общие файлы, затем презентации пересобираются.

Основной текст и заголовки: IBM Plex Sans без засечек. Цвет ВШЭ: #102D69. Графики: #34699A, #C8702A, #3F8F5B. Белый фон, тонкие горизонтальные линии, таблицы без сплошной заливки. Вертикальные цветные полосы слева не используются, в том числе в вопросах, цитатах и коде.

Для нового занятия скопируйте `_shared/lesson-template.yml` в его папку как `_quarto.yml`, замените дату в footer и создайте `intro.qmd` с `pagetitle` и `output-file: index.html`. Не копируйте общие стили в папку занятия. Сборка: `quarto render lessons/НОМЕР/intro.qmd`.

После проверки скопируйте `_slides/index.html` в `lecture.html` этой же папки для раздачи через GitHub. HTML включает шрифты и изображения и работает без сети. Внешние ссылки и Google-формы требуют интернета.

Сценарии преподавателя и ответы хранятся вне репозитория и в раздачу не входят.
