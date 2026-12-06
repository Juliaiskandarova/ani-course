"""Build report.pdf for laboratory work 6 (Frolov Ivan).

The script reads the preserved prompt/response texts and writes a PDF report
with separate tables for P0 and P1. Run with reportlab installed, for example:

    UV_CACHE_DIR=.tmp/uv-cache uv run --with reportlab python tools/build_report.py
"""
from __future__ import annotations

import csv
import html
import re
import textwrap
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / 'report.pdf'
FONT_DIR = Path('/tmp/lab5-times-fonts')
if not FONT_DIR.exists():
    FONT_DIR = Path('/usr/share/fonts/truetype/dejavu')

font_files = {
    'Body': ('Times.TTF', 'DejaVuSerif.ttf'),
    'Bold': ('Timesbd.TTF', 'DejaVuSerif-Bold.ttf'),
    'Italic': ('Timesi.TTF', 'DejaVuSerif-Italic.ttf'),
}
for name, (times, dejavu) in font_files.items():
    path = FONT_DIR / times
    if not path.exists():
        path = FONT_DIR / dejavu
    pdfmetrics.registerFont(TTFont(name, str(path)))
pdfmetrics.registerFontFamily('Body', normal='Body', bold='Bold',
                              italic='Italic', boldItalic='Bold')
try:
    pdfmetrics.registerFont(TTFont(
        'Mono', '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'))
except Exception:
    pdfmetrics.registerFont(TTFont('Mono', str(FONT_DIR / 'DejaVuSansMono.ttf')))

styles = getSampleStyleSheet()
styles.add(ParagraphStyle('Body14', fontName='Body', fontSize=14, leading=21,
                          firstLineIndent=12.5 * mm, alignment=TA_JUSTIFY,
                          spaceAfter=0, splitLongWords=1, allowWidows=0,
                          allowOrphans=0))
styles.add(ParagraphStyle('BodySmall', fontName='Body', fontSize=11.5, leading=17,
                          alignment=TA_JUSTIFY, spaceAfter=6, splitLongWords=1))
styles.add(ParagraphStyle('H1', fontName='Bold', fontSize=14, leading=21,
                          alignment=TA_CENTER, spaceBefore=0, spaceAfter=12,
                          keepWithNext=True))
styles.add(ParagraphStyle('TitleLine', fontName='Bold', fontSize=14, leading=21,
                          alignment=TA_CENTER, spaceAfter=0, spaceBefore=0))
styles.add(ParagraphStyle('H2', fontName='Bold', fontSize=14, leading=21,
                          firstLineIndent=12.5 * mm, spaceBefore=10,
                          spaceAfter=6, keepWithNext=True))
styles.add(ParagraphStyle('Caption', fontName='Body', fontSize=12, leading=18,
                          alignment=TA_LEFT, spaceBefore=10, spaceAfter=6,
                          keepWithNext=True))
styles.add(ParagraphStyle('TableText', fontName='Body', fontSize=8.4, leading=10.2,
                          alignment=TA_LEFT, splitLongWords=1))
styles.add(ParagraphStyle('TableText9', fontName='Body', fontSize=9.2, leading=11.4,
                          alignment=TA_LEFT, splitLongWords=1))
styles.add(ParagraphStyle('TableHeader', parent=styles['TableText'],
                          fontName='Bold', alignment=TA_LEFT))
styles.add(ParagraphStyle('TableHeader9', parent=styles['TableText9'],
                          fontName='Bold', alignment=TA_LEFT))
styles.add(ParagraphStyle('Source', fontName='Body', fontSize=11.5, leading=16,
                          alignment=TA_LEFT, spaceAfter=7, leftIndent=18,
                          firstLineIndent=-18, splitLongWords=1))
styles.add(ParagraphStyle('Prompt', fontName='Body', fontSize=11.5, leading=16,
                          alignment=TA_JUSTIFY, spaceAfter=6, splitLongWords=1))
styles.add(ParagraphStyle('Appendix', fontName='Body', fontSize=9.3, leading=12,
                          alignment=TA_JUSTIFY, spaceAfter=5, splitLongWords=1))
styles.add(ParagraphStyle('AppendixTable', fontName='Body', fontSize=7.8,
                          leading=9.4, alignment=TA_LEFT, splitLongWords=1))
styles.add(ParagraphStyle('AppendixItem', fontName='Body', fontSize=9.3, leading=12,
                          alignment=TA_JUSTIFY, spaceAfter=5, splitLongWords=1,
                          leftIndent=16, bulletIndent=2))

PAGE_W, PAGE_H = A4
LEFT, RIGHT, TOP, BOTTOM = 30 * mm, 15 * mm, 20 * mm, 20 * mm
CONTENT_W = PAGE_W - LEFT - RIGHT
story: list = []
table_count = 0


def p(text: str, style: str = 'Body14'):
    story.append(Paragraph(text, styles[style]))


def caption(text: str):
    global table_count
    table_count += 1
    story.append(Paragraph(f'Таблица {table_count} — {text}', styles['Caption']))


def make_table(rows, widths, header=True, style='TableText', repeat=True,
               align='LEFT'):
    data = []
    for r, row in enumerate(rows):
        out = []
        for cell in row:
            cell_style = style if not (header and r == 0) else (
                'TableHeader9' if style == 'TableText9' else 'TableHeader')
            out.append(Paragraph(str(cell), styles[cell_style]))
        data.append(out)
    table = Table(data, colWidths=widths, repeatRows=1 if (header and repeat) else 0)
    commands = [
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#777777')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 3),
        ('RIGHTPADDING', (0, 0), (-1, -1), 3),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
    ]
    if header:
        commands.append(('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#EDEDED')))
    table.setStyle(TableStyle(commands))
    return table


def add_table(rows, widths, title=None, header=True, style='TableText'):
    if title:
        caption(title)
    story.append(make_table(rows, widths, header=header, style=style))
    story.append(Spacer(1, 6))


def read_csv_rows(path: Path, keyfield: str, key: str):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return [row for row in csv.DictReader(f, delimiter=';') if row[keyfield] == key]


def clean(text: str) -> str:
    return re.sub(r'\s+', ' ', text).strip()


# --------------------------------------------------------------------------- title
story.append(Spacer(1, 12 * mm))
p('Министерство науки и высшего образования Российской Федерации', 'TitleLine')
p('Санкт-Петербургский политехнический университет Петра Великого', 'TitleLine')
story.append(Spacer(1, 24 * mm))
p('ОТЧЁТ', 'TitleLine')
p('по лабораторной работе № 6', 'TitleLine')
p('«Подбор научной литературы с помощью LLM»', 'TitleLine')
p('Вариант: DeepSeek, запросы P0 и P1', 'TitleLine')
story.append(Spacer(1, 8 * mm))
p('<i>Центральность и кратчайшие пути в графах</i>', 'TitleLine')
story.append(Spacer(1, 18 * mm))
p('по дисциплине «Автоматизация научных исследований»', 'TitleLine')
story.append(Spacer(1, 40 * mm))
p('Выполнил студент группы 5040102/60201', 'TitleLine')
p('Фролов Иван', 'TitleLine')
story.append(Spacer(1, 16 * mm))
p('Санкт-Петербург', 'TitleLine')
p('2026', 'TitleLine')
story.append(PageBreak())

# --------------------------------------------------------------------------- 1
p('1 ЗАДАЧА, ФРАГМЕНТ И КОНТРОЛЬНАЯ КАРТА', 'H1')
p('Цель работы — проверить, насколько полно и точно языковая модель подбирает '
  'литературу к готовому научному тексту и насколько точно она связывает '
  'публикации с отдельными тезисами. Сравниваются базовый запрос P0 и подробный '
  'запрос P1. Оба ответа покрыли четыре контрольных тезиса и идентифицировали все '
  'предложенные публикации. Различия проявились в полноте набора тезисов, в '
  'библиографических описаниях и в точности указателей. Наличие публикации, '
  'корректность описания, поддержка тезиса и точность места оцениваются отдельно.')
p('Центральность по посредничеству вершины определяется через доли кратчайших '
  'путей между другими вершинами, которые проходят через неё. В невзвешенном '
  'графе кратчайшие расстояния от заданной вершины можно вычислить поиском в '
  'ширину. Для взвешенного графа с положительными весами рёбер можно использовать '
  'алгоритм Дейкстры. При реализации его очереди с приоритетами на фибоначчиевой '
  'куче время вычисления составляет O(m + n log n), где n — число вершин, а m — '
  'число рёбер.')
p('Контрольная карта составлена до обращения к модели. Она служит эталоном для '
  'проверки, но не ограничивает набор допустимых публикаций: каждая '
  'предложенная работа рассматривается по одним и тем же правилам. '
  'Формулировки тезисов берутся из исходного фрагмента; сложность относится к '
  'одному запуску Дейкстры от одного источника. Для Брандеса страницы указаны '
  'по авторской версии, выложенной в открытом репозитории.')
add_table([
    ['Тезис', 'Утверждение', 'Место проверки'],
    ['T1', 'Определение центральности по посредничеству через доли кратчайших путей между парами других вершин.',
     'Брандес, §2, с. 3–4, формулы C_B(v) и δ_st(v); дополнительно Freeman, с. 36–37.'],
    ['T2', 'Поиск в ширину даёт кратчайшие расстояния в невзвешенном графе.',
     'Брандес, §3, с. 5; Corollary 4, с. 6. Cormen и др., §22.2, теорема 22.5, с. 599–600.'],
    ['T3', 'Алгоритм Дейкстры применим при положительных весах рёбер.',
     'Брандес, §2, с. 3 (ω(e) > 0), §3, с. 5. Dijkstra, Problem 2, с. 270–271. Cormen и др., §24.3, теорема 24.6, с. 660–661.'],
    ['T4', 'Оценка O(m + n log n) для алгоритма Дейкстры с фибоначчиевой кучей.',
     'Брандес, §3, с. 6, после Lemma 3. Fredman и Tarjan, §4, с. 610.'],
], [16 * mm, 67 * mm, CONTENT_W - 83 * mm], 'Контрольная карта')

p('Контрольная карта задаёт четыре утверждения. P0, кроме них, добавил две '
  'производные формулировки: T1b — о накоплении парных зависимостей при обходе от '
  'каждого источника, и T4b — о взвешенном варианте междуречности. Эти строки не '
  'входят в контрольную карту, но сохраняются в журнале как дополнительные пары: '
  'они показывают, как модель расширяет исходный фрагмент. При расчёте A они '
  'учитываются в знаменателе, поскольку формула A относится ко всем уникальным '
  'парам ответа; при расчёте C — только четыре контрольных тезиса.')

# --------------------------------------------------------------------------- 2
p('2 УСЛОВИЯ ЗАПУСКА И КРИТЕРИИ ПРОВЕРКИ', 'H1')
p('Использована одна модель — DeepSeek. Получены два ответа '
  '06.12.2026; каждый запрос отправлен один раз в отдельном новом чате. '
  'Контрольная карта модели не показывалась. Внешний поиск при генерации не '
  'использовался; модель отвечала по усвоенным данным и сама отмечала места, '
  'которые не может проверить. Ответы сохранены целиком до ручной правки; '
  'исправления в исходные тексты не вносились. Полные тексты приведены в '
  'приложении Б; скриншоты интерфейса не прилагаются, поскольку ответы получены '
  'и сохранены в текстовом виде.')
p('Для каждой записи сверяются авторы, заглавие, год, издание и DOI/URL при '
  'наличии. Для каждой уникальной пары проверяется содержание публикации и '
  'указатель модели. Если полный текст доступен, место проверяется по нему. '
  'Гипотетически при недоступности текста пара получила бы статус «проверить не '
  'удалось» и осталась бы только в знаменателе A. В данной работе все пары '
  'удалось проверить по доступным текстам.')
add_table([
    ['Метрика', 'Числитель / знаменатель'],
    ['C', 'Тезисы, у которых есть хотя бы одна связь со статусом «да» / 4.'],
    ['A', 'Пары «тезис — источник» со статусом «да» / все уникальные пары ответа.'],
    ['E', 'Записи, для которых публикация установлена / все записи ответа.'],
    ['M', 'Установленные записи без ошибок в обязательных полях / все установленные записи.'],
    ['L', 'Пары со статусом «да» и верным указателем / все пары со статусом «да».'],
], [22 * mm, CONTENT_W - 22 * mm], 'Правила расчёта')
p('Для L учитывается весь ответ, включая примечания. Указатель засчитывается, '
  'если модель называет параграф, теорему, лемму, формулу или страницу, которые '
  'непосредственно содержат основание, и названная единица не шире раздела. '
  'Диапазон страниц всей статьи, название главы без номера и общее описание темы '
  'не засчитываются. Отметка «Место не проверено» сама по себе не обнуляет L, '
  'если названный раздел после ручной сверки действительно приводит к основанию. '
  'Эта интерпретация зафиксирована явно, поскольку оценка указателей содержит '
  'качественное суждение.')

# --------------------------------------------------------------------------- 3
story.append(PageBreak())
p('3 СВЕРКА БИБЛИОГРАФИЧЕСКИХ ОПИСАНИЙ', 'H1')
p('В P0 предложено шесть записей. Все они идентифицированы. В одной записи '
  'заглавие и журнал не соответствуют публикации: указаны «Betweenness Centrality '
  'in Social Networks: Conceptual Clarification» и Social Networks, тогда как DOI '
  '10.2307/3033543 ведёт к статье «A Set of Measures of Centrality Based on '
  'Betweenness» в Sociometry. Год, том и страницы при этом верны. Работа '
  'установлена по DOI, поэтому E не снижается, а M уменьшается на одну запись.')
bib0 = read_csv_rows(ROOT / 'answers/bibliography.csv', 'prompt', 'P0')
rows = [['№', 'Публикация', 'Идентификация и описание']]
for r in bib0:
    desc = 'Установлена. ' + ('Обязательные поля без обнаруженных ошибок.'
                              if r['metadata_correct'] == 'да' else r['errors'])
    rows.append([r['record_id'], clean(r['actual_record']), desc])
add_table(rows, [8 * mm, 70 * mm, CONTENT_W - 78 * mm], 'Библиографическая проверка P0')

p('В P1 также шесть записей, и все они идентифицированы. Ошибка обязательного '
  'поля одна: у учебника Cormen и соавторов второй инициал Rivest указан как '
  'R. R. вместо R. L. Остальные поля, включая ISBN и число страниц, верны. '
  'Модель пометила DOI книги Newman как приведённый по памяти, однако Crossref '
  'подтверждает этот DOI и книгу 2010 года. Поэтому запись Newman не снижает M: '
  'сомнение модели не заменяет результат независимой проверки.')
bib1 = read_csv_rows(ROOT / 'answers/bibliography.csv', 'prompt', 'P1')
rows = [['№', 'Публикация', 'Идентификация и описание']]
for r in bib1:
    desc = 'Установлена. ' + ('Обязательные поля без обнаруженных ошибок.'
                              if r['metadata_correct'] == 'да' else r['errors'])
    rows.append([r['record_id'], clean(r['actual_record']), desc])
add_table(rows, [8 * mm, 70 * mm, CONTENT_W - 78 * mm], 'Библиографическая проверка P1')

p('Отсутствие DOI у книги Cormen не считается ошибкой: запрос требовал DOI или '
  'устойчивый URL «если он известен», а работа идентифицируется по автору, '
  'заглавию, издательству, году и ISBN. У Freeman в P0 DOI корректен, поэтому '
  'ошибка описания не превращается в ошибку идентификации. Раздельная фиксация '
  'E и M показывает именно это различие.')

# --------------------------------------------------------------------------- 4
p('4 СВЕРКА УТВЕРЖДЕНИЙ И УКАЗАТЕЛЕЙ', 'H1')
p('В P0 модель выделила шесть строк, которые дают 12 уникальных пар. Все пары '
  'содержательно подтверждаются: определения и алгоритмы изложены в указанных '
  'работах. Однако указатели P0 почти везде описательные: «раздел о betweenness», '
  '«глава о поиске в ширину», «основной результат и анализ сложности». Ни одна '
  'строка не доводит читателя до страницы, теоремы или номера параграфа. Поэтому '
  'содержание засчитывается, а L — нет.')
pairs0 = read_csv_rows(ROOT / 'answers/pairs.csv', 'prompt', 'P0')
rows = [['Пара', 'Связь', 'Указатель модели', 'Фактическое место', 'L']]
for r in pairs0:
    rows.append([f"{r['claim_id']}–{r['record_id']}", r['support_status'],
                 clean(r['model_locator']), clean(r['actual_locator']),
                 r['locator_correct']])
add_table(rows, [13 * mm, 13 * mm, 47 * mm, 70 * mm, 10 * mm],
          'Проверка уникальных пар P0')

p('В P1 сохранены ровно четыре тезиса, что даёт 8 уникальных пар. Все пары '
  'подтверждаются. Указатели для Cormen лучше: §22.2 «Поиск в ширину» с диапазоном '
  'с. 594–602 и §24.3 «Алгоритм Дейкстры» названы прямо и засчитаны. Для Freeman '
  'указан диапазон с. 35–37, включающий титульную страницу; для Brandes — §2–4 и '
  'с. 163–172; для Dijkstra — вся статья; для Fredman — вся статья и абстракт. '
  'Эти указатели слишком широки, поэтому L для них не засчитан.')
pairs1 = read_csv_rows(ROOT / 'answers/pairs.csv', 'prompt', 'P1')
rows = [['Пара', 'Связь', 'Указатель модели', 'Фактическое место', 'L']]
for r in pairs1:
    rows.append([f"{r['claim_id']}–{r['record_id']}", r['support_status'],
                 clean(r['model_locator']), clean(r['actual_locator']),
                 r['locator_correct']])
add_table(rows, [13 * mm, 13 * mm, 47 * mm, 70 * mm, 10 * mm],
          'Проверка уникальных пар P1')

p('Содержательная проверка опирается на первичные тексты. У Freeman определение '
  'начинается на с. 36 в разделе Measuring Point Centrality: введены b_ij(p_k) и '
  'C_B(p_k). У Брандеса §2 (с. 3–4) содержит определения и нормировку, §3 (с. 5–6) '
  '— подсчёт кратчайших путей, Lemma 3 и Corollary 4; там же прямо указано, что '
  'Дейкстра с фибоначчиевой кучей работает за O(m + n log n). У Cormen §22.2 '
  'содержит теорему 22.5 о корректности BFS (с. 599–600), §24.3 — теорему 24.6 о '
  'корректности Дейкстры (с. 660–661) и оценку O(V lg V + E) на с. 662. У '
  'Dijkstra нужное место — Problem 2, с. 270–271. У Fredman и Tarjan оценка '
  'O(n log n + m) приведена в §4 на с. 610. Brandes 2008 подтверждает '
  'дополнительные утверждения P0: §2.2 — накопление зависимостей, §3.8 — '
  'взвешенный вариант с алгоритмом Дейкстры.')

# --------------------------------------------------------------------------- 5
p('5 ПОКАЗАТЕЛИ И СОПОСТАВЛЕНИЕ ОТВЕТОВ', 'H1')
metrics = read_csv_rows(ROOT / 'answers/metrics.csv', 'prompt', 'P0')
metrics += read_csv_rows(ROOT / 'answers/metrics.csv', 'prompt', 'P1')
by = {}
for r in metrics:
    by.setdefault(r['prompt'], {})[r['metric']] = r
rows = [['Промпт', 'C', 'A', 'E', 'M', 'L']]
for prompt in ('P0', 'P1'):
    row = [prompt]
    for metric in ('C', 'A', 'E', 'M', 'L'):
        r = by[prompt][metric]
        pct = float(r['percent'])
        row.append(f"{r['numerator']}/{r['denominator']}<br/>{pct:.2f}%")
    rows.append(row)
add_table(rows, [18 * mm] + [27 * mm] * 5, 'Итоговые показатели')

p('Покрытие C и идентификация E равны 100% в обоих ответах. M одинаково и равно '
  '5/6: в каждом ответе ровно одна запись с ошибкой обязательного поля. P0 '
  'расширил набор тезисов до шести строк и дал 12 пар; все они подтверждаются, '
  'поэтому A = 12/12. P1 сохранил четыре тезиса и дал 8 пар; A = 8/8. Формально '
  'точность привязки в обоих случаях 100%, но в P0 это следствие более широкого '
  'набора утверждений, а не более удобной проверки.')
p('Различие проявляется в L. В P0 ни один указатель не выделяет проверяемый '
  'фрагмент: 0/12. В P1 два указателя называют точные параграфы Cormen и '
  'засчитаны: 2/8, то есть 25%. Подробный запрос улучшил структуру ответа и '
  'точность ссылок, но не устранил ошибку в описании Cormen и не заставил модель '
  'указать страницы для Freeman, Dijkstra и Fredman. Абсолютное число верных '
  'указателей выросло с нуля до двух, однако знаменатель L сократился с 12 до 8, '
  'поэтому сравнение процентов здесь корректно только вместе с абсолютными '
  'числами.')
p('Показатель A = 100% в P0 не означает, что ответ готов к использованию: '
  'содержание верно, но читатель не может быстро найти основание. Этот пример '
  'подтверждает, что C, A, E, M и L измеряют разные свойства и не заменяют друг '
  'друга. Ошибка описания Freeman в P0 и ошибка инициала в P1 одинаково снижают '
  'M, хотя первая выглядит существеннее: в P0 неверны заглавие и журнал, в P1 — '
  'один инициал. Метрика M считает записи, а не тяжесть ошибки, поэтому '
  'качественное различие фиксируется в журнале отдельно.')
p('Ограничения: одна модель, одна тема, по одному ответу на запрос; версия '
  'в интерфейсе не отображается, история режимов и параметры запуска '
  'недоступны; внешний поиск не использовался. Часть публикаций проверена по '
  'авторским версиям и открытым копиям, а не по издательским PDF. Оценка L '
  'содержит качественное суждение о достаточности указателя. Выводы относятся к '
  'этим двум ответам и не являются общим рейтингом DeepSeek.')

# --------------------------------------------------------------------------- 6
story.append(PageBreak())
p('6 РЕДАКЦИОННЫЙ ОТБОР ИСТОЧНИКОВ И ИТОГОВЫЕ ССЫЛКИ', 'H1')
p('Для итогового текста достаточно пяти проверенных публикаций: Freeman для '
  'определения, Brandes для формализации и алгоритма, Cormen для BFS и Дейкстры, '
  'Dijkstra как первоисточник алгоритма и Fredman–Tarjan для оценки с '
  'фибоначчиевой кучей. Brandes 2008 оставлен как дополнительный источник для '
  'взвешенного варианта; он не обязателен для четырёх тезисов. Это редакционный '
  'отбор после проверки; метрики исходных ответов при этом не пересчитываются.')
sources = [
    '[1] Freeman L. C. A Set of Measures of Centrality Based on Betweenness. '
    'Sociometry. 1977. 40(1):35–41. DOI: 10.2307/3033543.',
    '[2] Brandes U. A Faster Algorithm for Betweenness Centrality. The Journal of '
    'Mathematical Sociology. 2001. 25(2):163–177. DOI: 10.1080/0022250X.2001.9990249.',
    '[3] Cormen T. H., Leiserson C. E., Rivest R. L., Stein C. Introduction to '
    'Algorithms. 3rd ed. MIT Press, 2009. ISBN 978-0-262-03384-8.',
    '[4] Fredman M. L., Tarjan R. E. Fibonacci Heaps and Their Uses in Improved '
    'Network Optimization Algorithms. Journal of the ACM. 1987. 34(3):596–615. '
    'DOI: 10.1145/28869.28874.',
    '[5] Dijkstra E. W. A Note on Two Problems in Connexion with Graphs. '
    'Numerische Mathematik. 1959. 1(1):269–271. DOI: 10.1007/BF01386390.',
    '[6] Brandes U. On Variants of Shortest-Path Betweenness Centrality and Their '
    'Generic Computation. Social Networks. 2008. 30(2):136–145. '
    'DOI: 10.1016/j.socnet.2007.11.001.',
]
for s in sources:
    p(s, 'Source')

p('Фрагмент с проверенными ссылками:', 'BodySmall')
p('Центральность по посредничеству вершины определяется через доли кратчайших '
  'путей между другими вершинами, которые проходят через неё [1, с. 36–37; 2, §2]. '
  'В невзвешенном графе кратчайшие расстояния от заданной вершины можно вычислить '
  'поиском в ширину [2, §3; 3, §22.2, теорема 22.5]. Для взвешенного графа с '
  'положительными весами рёбер можно использовать алгоритм Дейкстры [5, Problem 2, '
  'с. 270–271; 3, §24.3, теорема 24.6]. При реализации его очереди с приоритетами '
  'на фибоначчиевой куче время вычисления составляет O(m + n log n), где n — '
  'число вершин, а m — число рёбер [4, §4, с. 610; 2, §3, с. 6].')
p('В исходном списке P0 следует исправить заглавие и журнал Freeman: остальные '
  'поля верны. В P1 следует исправить инициал Rivest. Указатели P0 нужно заменить '
  'точными местами из журнала; указатели P1 для Freeman, Brandes, Dijkstra и '
  'Fredman следует сузить до страницы, параграфа или теоремы. Публикации Brandes '
  '2008 и Newman можно оставить как дополнительные, но не как единственное '
  'основание основного тезиса. Для компактного списка альтернативные работы '
  'исключены как избыточные, а не как ошибочные.')

# --------------------------------------------------------------------------- K
p('ИСТОЧНИКИ, ИСПОЛЬЗОВАННЫЕ ПРИ ПРОВЕРКЕ', 'H1')
p('Дата обращения: 06.12.2026. Номера К относятся к проверке; [1]–[6] — к '
  'итоговому списку.', 'BodySmall')
controls = [
    ('К1', 'Freeman L. C. A Set of Measures of Centrality Based on Betweenness. '
     'Sociometry. 1977. 40(1):35–41. DOI: 10.2307/3033543. Место: с. 36–37, '
     'Measuring Point Centrality, формулы b_ij(p_k) и C_B(p_k).',
     'https://ucilnica.fri.uni-lj.si/pluginfile.php/1147/course/section/1510/'
     'Freeman%20-%20A%20set%20of%20measures%20of%20centrality%20based%20on%20'
     'betweenness%2C%201977.pdf'),
    ('К2', 'Brandes U. A Faster Algorithm for Betweenness Centrality. The Journal '
     'of Mathematical Sociology. 2001. 25(2):163–177. DOI: 10.1080/0022250X.2001.9990249. '
     'Место: §2, с. 3–4; §3, с. 5–6; Lemma 3 и Corollary 4, с. 6.',
     'https://www.uni-konstanz.de/algo/publications/b-fabc-01.pdf'),
    ('К3', 'Brandes U. On Variants of Shortest-Path Betweenness Centrality and '
     'Their Generic Computation. Social Networks. 2008. 30(2):136–145. '
     'DOI: 10.1016/j.socnet.2007.11.001. Место: §2.2, с. 4–5; §3.8, с. 15–17.',
     'https://www.uni-konstanz.de/algo/publications/b-vspbc-08.pdf'),
    ('К4', 'Cormen T. H., Leiserson C. E., Rivest R. L., Stein C. Introduction to '
     'Algorithms. 3rd ed. MIT Press, 2009. ISBN 978-0-262-03384-8. Место: §22.2, '
     'с. 594–602, теорема 22.5, с. 599–600; §24.3, с. 658–662, теорема 24.6, '
     'с. 660–661; оценка на с. 662.',
     'https://www.cs.mcgill.ca/~akroit/math/compsci/Cormen%20Introduction%20to%20'
     'Algorithms.pdf'),
    ('К5', 'Dijkstra E. W. A Note on Two Problems in Connexion with Graphs. '
     'Numerische Mathematik. 1959. 1(1):269–271. DOI: 10.1007/BF01386390. '
     'Место: Problem 2, с. 270–271.',
     'https://www.cs.cornell.edu/courses/JavaAndDS/shortestPath/1959dijkstra.pdf'),
    ('К6', 'Fredman M. L., Tarjan R. E. Fibonacci Heaps and Their Uses in Improved '
     'Network Optimization Algorithms. Journal of the ACM. 1987. 34(3):596–615. '
     'DOI: 10.1145/28869.28874. Место: §4, с. 609–610; оценка на с. 610.',
     'https://www.cl.cam.ac.uk/teaching/1011/AlgorithII/1987-FredmanTar-fibonacci.pdf'),
    ('К7', 'Newman M. E. J. Networks: An Introduction. Oxford University Press, '
     '2010. DOI: 10.1093/acprof:oso/9780199206650.001.0001. Место: гл. 7, '
     '§7.7 Betweenness centrality, с. 185–192.',
     'https://doi.org/10.1093/acprof:oso/9780199206650.001.0001'),
    ('К8', 'Crossref REST API. Проверка DOI и метаданных записей. Дата обращения '
     '06.12.2026.', 'https://api.crossref.org/works/'),
]
for tag, text, url in controls:
    story.append(Paragraph(f'<b>[{tag}]</b> {html.escape(text)}<br/>'
                           f'Доступ: {html.escape(url)}', styles['Source']))

# --------------------------------------------------------------------------- appendices
story.append(PageBreak())
p('ПРИЛОЖЕНИЕ 1. ЗАПРОС P0', 'H1')
prompt0 = (ROOT / 'prompts/P0.txt').read_text().strip()
p(prompt0, 'Prompt')
story.append(PageBreak())
p('ПРИЛОЖЕНИЕ 1. ЗАПРОС P1', 'H1')
prompt1 = (ROOT / 'prompts/P1.txt').read_text().strip()
p(prompt1, 'Prompt')


def inline(text: str) -> str:
    s = html.escape(text).replace('\\*', '*')
    s = re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', r'\1 (\2)', s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<i>\1</i>', s)
    return s.replace('`', '')


def append_markdown(text: str):
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        if not stripped:
            story.append(Spacer(1, 3))
            i += 1
            continue
        if stripped.startswith('## '):
            story.append(Paragraph(inline(stripped[3:]), styles['H2']))
            i += 1
            continue
        if stripped.startswith('|') and i + 1 < len(lines) and re.match(
                r'^\|[\s:|-]+\|$', lines[i + 1].strip()):
            rows = []
            header = [c.strip() for c in stripped.strip('|').split('|')]
            rows.append(header)
            i += 2
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
                i += 1
            ncols = len(rows[0])
            if ncols == 4:
                widths = [0.27 * CONTENT_W, 0.11 * CONTENT_W,
                          0.27 * CONTENT_W, 0.35 * CONTENT_W]
            else:
                widths = [CONTENT_W / ncols] * ncols
            data = []
            for r, row in enumerate(rows):
                row = row + [''] * (ncols - len(row))
                data.append([Paragraph(inline(c), styles[
                    'TableHeader' if r == 0 else 'AppendixTable'])
                    for c in row[:ncols]])
            table = Table(data, colWidths=widths, repeatRows=1)
            table.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#888888')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#EFEFEF')),
                ('LEFTPADDING', (0, 0), (-1, -1), 2.5),
                ('RIGHTPADDING', (0, 0), (-1, -1), 2.5),
                ('TOPPADDING', (0, 0), (-1, -1), 2),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ]))
            story.append(table)
            story.append(Spacer(1, 5))
            continue
        if stripped.startswith('- '):
            story.append(Paragraph(inline(stripped[2:]), styles['AppendixItem'],
                                   bulletText='•'))
            i += 1
            continue
        m = re.match(r'^(\d+)\.\\?\*?\s+(.*)$', stripped)
        if m:
            story.append(Paragraph(inline(m.group(2)), styles['AppendixItem'],
                                   bulletText=m.group(1) + '.'))
            i += 1
            continue
        story.append(Paragraph(inline(stripped), styles['Appendix']))
        i += 1


story.append(PageBreak())
p('ПРИЛОЖЕНИЕ 2. ОТВЕТ P0', 'H1')
append_markdown((ROOT / 'answers/deepseek/P0/response.txt').read_text().strip())
story.append(PageBreak())
p('ПРИЛОЖЕНИЕ 2. ОТВЕТ P1', 'H1')
append_markdown((ROOT / 'answers/deepseek/P1/response.txt').read_text().strip())


def page_number(canvas, doc):
    if doc.page == 1:
        return
    canvas.saveState()
    canvas.setFont('Body', 10)
    canvas.drawCentredString(PAGE_W / 2, 10 * mm, str(doc.page))
    canvas.restoreState()


doc = SimpleDocTemplate(
    str(OUTPUT), pagesize=A4,
    leftMargin=LEFT, rightMargin=RIGHT, topMargin=TOP, bottomMargin=BOTTOM,
    title='Отчёт по лабораторной работе № 6',
    author='Фролов Иван',
    subject='Подбор научной литературы с помощью LLM',
)
doc.build(story, onFirstPage=page_number, onLaterPages=page_number)
print(f'written {OUTPUT}')
