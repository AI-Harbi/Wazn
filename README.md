# وزن · wazn

Finds the metre (بحر) of an Arabic verse in one Python file, no dependencies.

[English](#english) · [العربية](#العربية)

## English

```
$ python wazn.py "قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ # بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ"
قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ
    11010110101011010110110   3 2 3 2 2 3 2 3 3   فعولن مفاعيلن فعولن مفاعلن
بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ
    1101011010101101110110   3 2 3 2 2 3 4 3   فعولن مفاعيلن فعولُ مفاعلن
=> الطويل
```

Copy `wazn.py` and run it with Python 3.8 or newer.

| Command | What it does |
|---|---|
| `python wazn.py "half # half"` | metre of one line (مدوّر lines work too) |
| `python wazn.py -f poem.txt` | metre of a whole poem, one line per row |
| `python wazn.py --list` | the 16 metres, plus المستطيل |
| `python wazn.py --play الطويل out.wav` | writes the metre to a sound file as knocks on wood, no instruments |
| `python wazn.py --rhythm الطويل notes.json` | checks the timing of your own sounds against a metre (`--exact` is stricter) |

### How it counts

Letters are counted as they are pronounced: 1 for a moving letter (حركة), 0 for a still one (سكون). The code is then cut after every 0:

| Piece | Code | Count |
|---|---|---|
| سبب | `10` | 2 |
| وتد | `110` | 3 |
| فاصلة | `1110` | 4 |

`--rhythm` uses the counts as lengths. It takes one half line as a list of `[start, end, "s" or "l"]`, in seconds. `s` is a short letter and `l` is the long sound at the end of a piece. This is one وتد:

```json
[[0, 0.2, "s"], [0.2, 0.6, "l"]]
```

To print a full example: `python -c "import wazn, json; print(json.dumps(wazn.timing('الطويل')))"`.

### From Python

```python
import wazn
wazn.verse("...")["metres"]     # most likely first
wazn.poem(lines)["metre"]       # one metre for the poem
wazn.timing("الكامل")           # input for --rhythm
```

### Accuracy

Tested on 2,160 vowelled lines from [this dataset](https://huggingface.co/datasets/nizarun/Arabic-Poetry-Scansion):

| Result | Lines |
|---|---|
| same metre as the dataset | 2,052 (95%) |
| different metre first | 15 |
| no metre found | 93 |

Many of the failures come from wrong vowel marks or labels in the dataset. Two thirds of the lines were used while fixing bugs; on the remaining third the score is 651 of 684.

The dataset has no الهزج, المضارع, المقتضب, المجتث or المتدارك. `test_wazn.py` has one or two lines of each.

### Limits

- The text must be fully vowelled. If marks are missing you usually get the word to check.
- Use both halves when you can. A single half can match a metre by chance: 59 of 500 halves with shuffled words did, against 4 of 500 full lines. Short lines match by chance more often.
- Some lines fit two metres, often الكامل and الرجز. Both are shown. Run the whole poem to decide.
- Not supported: rare زحافات, المشطور and المنهوك outside الرجز, and شعر التفعيلة.

[pyarud](https://github.com/cnemri/pyarud) is a larger library that also handles rhyme.

Tests: `python test_wazn.py`. If a line comes out wrong, please open an issue with the line and its metre.

## العربية

<div dir="rtl">

أداة لمعرفة بحر البيت الشعري، في ملف بايثون واحد دون مكتبات إضافية.

انسخ الملف <code>wazn.py</code> وشغّله ببايثون 3.8 أو أحدث. افصل بين الشطرين بعلامة <code>#</code>، واكتب البيت مشكولًا شكلًا كاملًا.

</div>

```
python wazn.py "الشطر الأول # الشطر الثاني"
python wazn.py -f poem.txt
python wazn.py --list
python wazn.py --play الطويل out.wav
python wazn.py --rhythm الطويل notes.json
```

<div dir="rtl">

1. بحر بيت واحد.
2. بحر قصيدة كاملة، في كل سطر بيت.
3. قائمة البحور.
4. ملف صوتي للوزن بالطَّرق على الخشب، بلا آلات موسيقية.
5. مقارنة توقيت أصواتك بوزن البحر، وصيغة الملف مشروحة في القسم الإنجليزي.

### طريقة العدّ

تُحسب الحروف كما تُنطق: المتحرك 1 والساكن 0، ثم تُقطع السلسلة بعد كل ساكن:

- السبب: متحرك فساكن، وعدده 2.
- الوتد: متحركان فساكن، وعدده 3.
- الفاصلة: ثلاثة متحركات فساكن، وعددها 4.

### الدقة

جُرّبت الأداة على 2160 بيتًا مشكولًا، فوافقت البحر المسجّل في 2052 بيتًا (95%)، وقدّمت بحرًا آخر في 15 بيتًا، ولم تجد بحرًا لـ93 بيتًا. وليس في هذه الأبيات شيء من الهزج والمضارع والمقتضب والمجتث والمتدارك، ولكل منها بيت أو بيتان في ملف الاختبار.

### الحدود

- يجب أن يكون النص مشكولًا شكلًا كاملًا. وإذا نقص التشكيل ذكرت لك الأداة غالبًا الكلمة التي تحتاج إلى مراجعة.
- اكتب الشطرين معًا إن أمكن، فقد يوافق الشطر الواحد بحرًا بالمصادفة.
- بعض الأبيات تصلح لبحرين، كالكامل والرجز، فيظهر الاثنان. جرّب القصيدة كاملة.
- غير مدعوم: الزحافات النادرة، والمشطور والمنهوك في غير الرجز، وشعر التفعيلة.

إذا أخطأت الأداة في بيت فافتح Issue واكتب البيت وبحره.

</div>

## Licence

MIT
