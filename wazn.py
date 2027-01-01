#!/usr/bin/env python3
"""wazn: names the metre (بحر) of fully vowelled Arabic verse, and plays or checks its rhythm.

One file, plain Python 3.8+, nothing to install.

  python wazn.py "قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ # بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ"
  python wazn.py -f poem.txt             one line of verse per row, halves parted by # (or * or ...)
  python wazn.py --list                  every metre, in pieces and in feet
  python wazn.py --play الطويل out.wav    write a metre as knocks on wood
  python wazn.py --rhythm الطويل notes.json   check the timing of your own sounds

Codes: 1 = moving letter (حركة), 0 = still letter (سكون).
Pieces: a run of moving letters closed by a still one. 10 = 2 (سبب), 110 = 3 (وتد), 1110 = 4 (فاصلة).
"""
import itertools, json, re, sys, unicodedata

# ---------------------------------------------------------------- the metres
FOOT = {
    '11010': 'فعولن', '1101': 'فعولُ', '110': 'فعَلْ', '1100': 'فعولْ', '10': 'فَعْ',
    '1101010': 'مفاعيلن', '110110': 'مفاعلن', '110101': 'مفاعيلُ',
    '1010110': 'مستفعلن', '101110': 'مفتعلن', '11110': 'فَعِلَتُن', '101010': 'مفعولن',
    '10101100': 'مستفعلانْ', '1101100': 'مفاعلانْ', '1011100': 'مفتعلانْ',
    '10110': 'فاعلن', '1110': 'فعِلن', '1010': 'فعْلن', '101100': 'فاعلانْ', '11100': 'فعِلانْ',
    '1011010': 'فاعلاتن', '111010': 'فعِلاتن', '101101': 'فاعلاتُ', '11101': 'فعِلاتُ',
    '10110100': 'فاعلاتانْ', '11101000': 'فعِلاتانْ',
    '1110110': 'متفاعلن', '11101100': 'متفاعلانْ', '111011010': 'متفاعلاتن', '101011010': 'مستفعلاتن',
    '1101110': 'مفاعلتن', '1010101': 'مفعولاتُ',
}
_MUST = '1010110 110110 101110 11110'          # مستفعلن and its changes
_FAIL = '1011010 111010 101101 11101'          # فاعلاتن
_FAUL = '11010 1101'                           # فعولن
_MAFA = '1101010 110110 110101'                # مفاعيلن
_MUTA = '1110110 1010110 110110! 101110!'      # متفاعلن (! = rare, counts as three changes)
_WAFI = '1101110 1101010'                      # مفاعلتن
_KHAB = '1010110 110110'                       # مستفع لن: its fourth letter stays
_MAFU = '1010101 101101 110101'                # مفعولاتُ
_FA = '10110 1110 1010'                        # فاعلن
# One entry = one shape of a half line; in each foot the plain form comes first, then the changes allowed there.
# The last foot lists the endings used in either half.
METRES = {
    'الطويل': [[_FAUL, _MAFA, _FAUL, '110110 1101010 11010']],
    'المديد': [['1011010 111010 101101', '10110 1110', '1011010 111010 10110 1110 1010 101100']],
    'البسيط': [[_MUST, '10110 1110', _MUST, '1110 1010'],
               [_MUST, '10110 1110', '1010110 110110 101110 101010 10101100 1101100 1011100'],
               [_MUST, '10110 1110', '11010']],
    'الوافر': [[_WAFI, _WAFI, '11010'], [_WAFI, _WAFI]],
    'الكامل': [[_MUTA, _MUTA, '1110110 1010110 110110! 101110! 111010 101010 1110 1010'],
               [_MUTA, '1110110 1010110 110110! 101110! 11101100 10101100 1101100! 111011010 101011010 111010 101010']],
    'الهزج': [['1101010 110101', '1101010 11010']],
    'الرجز': [[_MUST, _MUST, _MUST + ' 101010 11010'], [_MUST, _MUST + ' 101010 11010']],
    'الرمل': [[_FAIL, _FAIL, '10110 1011010 111010 1110 101100 11100'],
              [_FAIL, '1011010 111010 10110100 11101000 10110 1110']],
    'السريع': [[_MUST, _MUST, '10110 1110 1010 101100']],
    'المنسرح': [[_MUST, _MAFU, '101110 101010 1010110']],
    'الخفيف': [[_FAIL, _KHAB, '1011010 111010 101010 10110 1110'], [_FAIL, _KHAB + ' 11010']],
    'المضارع': [['110101 110110', '1011010']],
    'المقتضب': [['101101 110101', '101110']],
    'المجتث': [[_KHAB, '1011010 111010 101010']],
    'المتقارب': [[_FAUL, _FAUL, _FAUL, '11010 110 1100 10'], [_FAUL, _FAUL, '11010 110 10']],
    'المتدارك': [[_FA, _FA, _FA, '10110 1110 1010 101100 11100'], [_FA, _FA, '10110 1110 1010 101100 111010']],
}
# المستطيل comes out of the circle of الطويل, no old verse is known in it. Tried only after the sixteen.
UNUSED = {'المستطيل': [[_MAFA, _FAUL, _MAFA, '11010']]}
ALL = {**METRES, **UNUSED}


def _table(group):
    """{code: {metre: (changes, shape, feet)}} for every half line the metres allow."""
    t = {}
    for name, shapes in group.items():
        for n, shape in enumerate(shapes):
            for pick in itertools.product(*[list(enumerate(f.split())) for f in shape]):
                feet = [f.rstrip('!') for _, f in pick]
                cost = sum(3 if f.endswith('!') else i > 0 for i, f in pick)
                here = t.setdefault(''.join(feet), {}).setdefault(name, {})
                if n not in here or cost < here[n][0]:
                    here[n] = (cost, feet)
    return t


_USED, _RARE = _table(METRES), _table(UNUSED)


def pieces(code):
    """'1101011010' -> [3, 2, 3, 2]. A second still letter at the very end is kept as a 1."""
    return [len(p) for p in re.findall('1*0|1+', code)]


def plain(metre):
    """Plain form of a metre's half line: a list of feet."""
    return [f.split()[0] for f in ALL[_name(metre)][0]]


def _name(s):
    s = ''.join(ch for ch in s if ch not in MARKS and ch != '\u0640').strip().replace('بحر ', '')
    for n in ALL:
        if s in (n, n[2:]):
            return n
    raise ValueError('no such metre: %s. See --list' % s)


# ---------------------------------------------------------------- vowelled text -> sounds
FATHA, DAMMA, KASRA, SHADDA, SUKUN, DAGGER = '\u064e\u064f\u0650\u0651\u0652\u0670'
VOWEL, TANWEEN = {FATHA, DAMMA, KASRA}, set('\u064b\u064c\u064d')
MARKS = VOWEL | TANWEEN | {SHADDA, SUKUN, DAGGER}
SUN = set('تثدذرزسشصضطظلن')
# Words with a long آ that is said and not written: bare word without its prefixes -> the letter it follows
_HIDDEN = [(r'هذا|هذه|هذي|هذان|هذين|هؤلاء|هكذا|ههنا', 0), (r'ذلك|ذلكم|ذلكما|ذلكن', 0), (r'لكن|لكنا|لكنه|لكنها|لكنهم|لكني|لكنني|لكنك|لكنما', 0),
           (r'(ال)?رحمن|(ال)?سموات', -2), (r'(ال)?إله(ي|نا|ه|ها|هم|ك|كم)?', 'ل'), (r'الله|لله|اللهم', -1), (r'أولئك|أولئكم', 'ل')]


def _letters(word):
    out = []
    for ch in word:
        if ch in MARKS:
            if out:
                out[-1][1].add(ch)
        elif 'ء' <= ch <= 'ي' or ch == 'ٱ':
            out.append([ch, set()])
    return out


def _hidden(bare):
    """Index of the letter that is followed by an unwritten long vowel, or None."""
    for cut in range(3):
        if cut and (len(bare) <= cut or bare[cut - 1] not in 'وفبكلأت'):
            break
        w = bare[cut:]
        for pattern, where in _HIDDEN:
            if re.fullmatch(pattern, w):
                if where == -1:
                    return cut + w.index('ه') - 1
                if where == -2:
                    return cut + w.index('م')
                return cut + (w.rindex(where, 0, w.index('ه') if 'ه' in w else None) if isinstance(where, str) else where)
    return None


def _joins(L, i):
    """Is the alif at i a joining one (همزة وصل)? First in the word, or behind a prefix, and before a still letter."""
    (c, m), (d, dm) = L[i], L[i + 1]
    if m & TANWEEN:
        return False
    if i == 0:
        return not (m & VOWEL and dm & VOWEL) or SHADDA in dm
    prefixes = 'وفبكلأت' if d == 'ل' and ''.join(x for x, _ in L[i:]) == 'الله' else 'وفبكلأ'
    if i > 2 or not all(x in prefixes and xm & VOWEL for x, xm in L[:i]):
        return False
    if d == 'ل':                                            # وَالْ، بِالْ، وَالَّذي, but not وَالِد
        return SHADDA in dm or not dm & (VOWEL | {DAGGER}) and (i + 2 < len(L) or SUKUN in dm)
    return i + 2 < len(L) and (SUKUN in dm or d == 'ت' and SHADDA in dm)


def sounds(half):
    """What is heard, letter by letter: [letter, 1 moving / 0 still, word number, what a poet may do: 'drop' it, 'still' it, 'grow' it, or None]."""
    half = unicodedata.normalize('NFKC', half.replace('ﷲ', 'اللَّه')).replace('\u0640', '').replace('آ', 'ءَا').replace('ٱ', 'ا')
    half = re.sub('ءَا(?=\u0670)', 'ءَ', half)
    out = []
    for w, word in enumerate(half.split()):
        L = _letters(word)
        if ''.join(c for c, _ in L) == 'طه':
            L = _letters('طَاهَا')
        n, bare = len(L), ''.join(c for c, _ in L)
        hid = _hidden(bare)
        if hid is not None and re.search('لله(م)?$', bare):
            L[hid][1].update({SHADDA, FATHA})               # الله, however few marks it carries
        if L and not L[0][1] and L[0][0] != 'ا':
            L[0][1].add(FATHA)                              # no word begins with a still letter
        for (c, m), (d, dm) in zip(L, L[1:] if not bare.endswith('وا') else L[1:-1]):
            if not m and c != 'ا' and d in 'اى' and not dm & (VOWEL | {SHADDA}):
                m.add(FATHA)                                # a bare letter before a long alif
        i = 0
        while i < n:
            c, m = L[i]
            after = L[i + 1] if i + 1 < n else None
            if c == 'ا' and after and _joins(L, i):
                if not out:
                    out.append(['ء', 1, w, None])
                elif i == 0 and out[-1][1] == 0:            # two still letters would meet
                    long_vowel = out[-1][0] == 'ا' or out[-1][0] in 'وي~' and out[-1][4:] != ['glide']
                    if long_vowel:
                        out.pop()
                    else:
                        out[-1] = [out[-1][0], 1, w - 1, None]
                i += 1
                if L[i][0] == 'ل' and not L[i][1] & VOWEL and i + 1 < n:
                    d, dm = L[i + 1]
                    if d in SUN and (SHADDA in dm or SUKUN not in L[i][1] and d != 'ل'):
                        dm.add(SHADDA)                      # sun letter: the ل is not heard
                        i += 1
                continue
            if c == 'ا' and m & TANWEEN and i:               # كتاباً, marks on the alif
                out[-1][1] = 1
                out.append(['ن', 0, w, None])
            elif c in 'اى' and not m & VOWEL and i and not (c == 'ى' and SHADDA in m):
                before, bm = L[i - 1]
                silent = bm & TANWEEN or m & TANWEEN or (c == 'ا' and i == n - 1 and before == 'و' and not bm & VOWEL and i > 1) \
                    or bare in ('مائة', 'مائتان', 'مائتين')
                if not silent:
                    out.append(['ا', 0, w, 'drop' if bare == 'أنا' else None])   # poets say أنا short
            elif c == 'و' and i and re.match('أولئك|أول[يو]$|أولات$|أولاء$', bare[i - 1:]) and not m & (VOWEL | {SHADDA}):
                pass                                        # أولئك: the و is only written
            elif c == 'و' and i == n - 1 and not m and bare.endswith('عمرو'):
                pass                                        # عمرو: and here
            else:
                if SHADDA in m:
                    out.append([c, 0, w, None])
                if m & TANWEEN:
                    out += [[c, 1, w, None], ['ن', 0, w, None]]
                elif m & VOWEL or DAGGER in m:
                    out.append([c, 1, w, None])
                elif SHADDA not in m:
                    glide = c in 'وي' and i and FATHA in L[i - 1][1]
                    out.append([c, 0, w, None] + (['glide'] if glide else []))
                elif i < n - 1:
                    out.append([c, 1, w, None])
                if (DAGGER in m or hid == i) and not (after and after[0] in 'اى' and not after[1] & VOWEL):
                    out.append(['ا', 0, w, None])
            i += 1
        if re.fullmatch('[وفل]ه[وي]', bare) and out[-2][0] == 'ه':
            out[-2][3] = 'still'                            # وَهُوَ may be said وَهْوَ
        if re.fullmatch('[وف]?مع', bare):
            out[-1][3] = 'still'                            # and مَعَ may be said مَعْ
        # ـهُ ـهِ are long after a moving letter; so is the م of هُمُ and كُمُ
        if n and len(out) > 1 and L[-1][1] & {DAMMA, KASRA} and SHADDA not in L[-1][1] and out[-2][1] == 1 and (
                L[-1][0] == 'ه' and n > 1 or re.search('(هم|كم|تم)$', bare) and DAMMA in L[-1][1]):
            out.append(['~', 0, w, 'drop'])
        elif n > 2 and L[-1][0] == 'ه' and L[-1][1] & {DAMMA, KASRA} and out[-2][1] == 0 and out[-2][0] in 'اوي':
            out[-1][3] = 'grow'                             # جَفَاهُ may be said جَفَاهُو
    if out and out[-1][1] == 1:
        out.append(['~', 0, out[-1][2], None])             # the last vowel of a half is held
    return out


def code(half):
    """'قِفَا نَبْكِ' -> '110101...' as it is said."""
    return ''.join(str(s[1]) for s in sounds(half))


def readings(half):
    """Every allowed way to say the half line, the usual one first."""
    s = sounds(half)
    opt = [i for i, x in enumerate(s) if x[3] and i < len(s) - 1][:6]
    res = []
    for r in range(len(opt) + 1):
        for pick in itertools.combinations(opt, r):
            c = ''.join({'drop': '', 'still': '0', 'grow': '10'}[x[3]] if i in pick else str(x[1]) for i, x in enumerate(s))
            if c not in res:
                res.append(c)
    return res


# ---------------------------------------------------------------- finding the metre
def _fits(half, table, cut=False):
    """{(metre, shape): (changes, code, feet)}. cut=True: the poem's first moving letter is missing (الخرم)."""
    best = {}
    for c in readings(half):
        if cut:
            c = '1' + c
            if not c.startswith('110'):
                continue
        for name, shapes in table.get(c, {}).items():
            for n, (cost, feet) in shapes.items():
                if (name, n) not in best or cost < best[name, n][0]:
                    best[name, n] = (cost, c, feet)
    return best


def split(line):
    return [h.strip() for h in re.split(r'#|\*|\.\.\.|…|\t| {3,}', line) if _letters(h)]


def _common(fits):
    keys = set.intersection(*map(set, fits)) if fits else set()
    return sorted((sum(f[k][0] for f in fits), list(ALL).index(k[0]), k) for k in keys)


def _as_one(line):
    """Both halves read together, for a word shared between them (البيت المدوّر)."""
    best = {}
    for c in readings(line):
        for i in range(8, len(c) - 7):
            left, right = _USED.get(c[:i], {}), _USED.get(c[i:], {})
            for name in set(left) & set(right):
                for n in set(left[name]) & set(right[name]):
                    (a, feet), (b, more) = left[name][n], right[name][n]
                    if (name, n) not in best or a + b < best[name, n][0]:
                        best[name, n] = (a + b, c, feet + more)
    return best


def verse(line):
    """One line of verse: 'half # half', one half, or a whole line without #. Returns a dict, metres best first."""
    halves, note = split(line), ''
    fits = [_fits(h, _USED) for h in halves]
    found = _common(fits)
    if not found and len(halves) == 2:
        fits = [_fits(h, _USED, not i) for i, h in enumerate(halves)]
        found, note = _common(fits), 'first letter cut (الخرم)'
    if not found and len(halves) == 1:                      # no # given: try every place
        words = halves[0].split()
        tries = []
        for i in range(2, len(words) - 1):
            two = [' '.join(words[:i]), ' '.join(words[i:])]
            f = [_fits(h, _USED) for h in two]
            if _common(f):
                tries.append((_common(f)[0][0], i, two, f))
        if tries:
            _, _, halves, fits = min(tries, key=lambda t: t[:2])
            found, note = _common(fits), 'halves parted by wazn'
    if not found and halves and len(halves) < 3:
        fits = [_as_one(' '.join(halves))]
        found = _common(fits)
        if found:
            halves, note = [' '.join(halves)], 'one word is shared by both halves (مدوّر)'
    if not found:
        fits, note = [_fits(h, _RARE) for h in halves], ''
        found = _common(fits)
    if not found:
        fits = [_fits(h, _USED) for h in halves]
    names, rows = [], []
    for cost, _, (name, n) in found:
        if name not in [x[0] for x in names]:
            names.append((name, cost, n))
    for h, f in zip(halves, fits):
        row = {'text': h, 'code': code(h), 'metres': sorted({k[0] for k in f}, key=list(ALL).index)}
        if names:
            _, row['code'], feet = f[names[0][0], names[0][2]]
            row['feet'] = [FOOT[x] for x in feet]
        row['pieces'] = pieces(row['code'])
        rows.append(row)
    return {'metres': [x[0] for x in names], 'changes': [x[1] for x in names], 'note': note, 'halves': rows,
            'trouble': [_trouble(r['text']) for r in rows if not r['metres']]}


def _trouble(half):
    """Why a half line was not read: missing marks, or the word where it leaves the closest metre."""
    words, s = half.split(), sounds(half)
    c = ''.join(str(x[1]) for x in s)
    bad = []
    for i in range(len(s) - 2):
        if c[i:i + 2] == '00' or c[i:i + 5] == '11111':
            bad.append(words[s[i + (c[i] == '1') * 4][2]] if c[i] == '1' else words[s[i][2]])
    if bad:
        return {'half': half, 'check_marks_on': list(dict.fromkeys(bad))}

    def same(a, b):
        return next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))

    def away(a, b):
        row = list(range(len(b) + 1))
        for i, x in enumerate(a, 1):
            prev, row[0] = row[0], i
            for j, y in enumerate(b, 1):
                prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
        return row[-1]
    near = min(_USED, key=lambda v: (away(c, v), -same(c, v)))
    at = min(same(c, near), len(s) - 1)
    return {'half': half, 'closest': sorted(_USED[near], key=list(ALL).index), 'letters_off': away(c, near), 'leaves_at': words[s[at][2]] if s else ''}


def poem(lines):
    """Several lines of one poem: the metre that fits most lines, with the fewest changes. One 4 settles الكامل against الرجز."""
    res, score = [verse(x) for x in lines if split(x)], {}
    for r in res:
        for name, cost in zip(r['metres'], r['changes']):
            n, c = score.get(name, (0, 0))
            score[name] = (n + 1, c + cost)
    best = sorted(score, key=lambda k: (-score[k][0], score[k][1]))
    return {'metre': best[0] if best else None, 'lines': len(res), 'fit': score[best[0]][0] if best else 0, 'verses': res}


# ---------------------------------------------------------------- rhythm
def check_rhythm(metre, notes, exact=False):
    """Do these sounds keep the metre? notes: [start, end, 's' or 'l'] in seconds, for one half line.
    's' = a short letter, 'l' = the held sound that carries the still letter. Returns a list of faults, empty = it keeps.
    A piece of 3 must last longer than a 2, and a 4 longer than a 3. exact=True also wants true lengths, 2 : 3 : 4."""
    want = pieces(''.join(plain(metre)))
    if not isinstance(notes, list) or not notes or not all(
            isinstance(x, (list, tuple)) and len(x) == 3 and x[2] in ('s', 'l') and all(isinstance(t, (int, float)) for t in x[:2]) for x in notes):
        raise ValueError('notes must look like [[0, 0.2, "s"], [0.2, 0.6, "l"]]')
    got, start, run = [], None, 0
    for a, b, kind in notes:
        start = a if start is None else start
        run += 1
        if kind == 'l':
            got.append((run + 1, start))
            start, run = None, 0
    if run:
        return ['it ends on a short sound']
    if [g[0] for g in got] != want:
        return ['pieces are %s, %s is %s' % ([g[0] for g in got], _name(metre), want)]
    long = [b[1] - a[1] for a, b in zip(got, got[1:])]      # a piece lasts until the next begins
    unit = sorted(l / w for l, w in zip(long, want))[len(long) // 2]
    bad = []
    for i, a in enumerate(long):
        for j, b in enumerate(long):
            if want[i] == want[j] + 1 and a <= 1.15 * b:
                bad.append('piece %d (%d) lasts %.2f s, piece %d (%d) lasts %.2f s' % (i + 1, want[i], a, j + 1, want[j], b))
        if exact and abs(a / unit - want[i]) > .15:
            bad.append('piece %d (%d) lasts %.2f counts' % (i + 1, want[i], a / unit))
    return bad


def timing(metre, unit=.2):
    """The plain half line as sounds: [[start, end, 's' or 'l'], ...], ready for check_rhythm or a game."""
    t, out = 0., []
    for p in pieces(''.join(plain(metre))):
        for k in range(p - 1):
            d = unit if k < p - 2 else 2 * unit
            out.append([round(t, 4), round(t + d, 4), 's' if k < p - 2 else 'l'])
            t += d
    return out


def play(metre, path, unit=.2, halves=2):
    """Writes a WAV of knocks on wood: a light tap for a short letter, a firm knock for the letter that is held,
    a deeper one where it closes a وتد. The silence after a knock is its length."""
    import array, math, random, wave
    rate, rnd, notes = 22050, random.Random(3), timing(metre, unit)
    sizes = pieces(''.join(plain(metre)))
    span = notes[-1][1] + 3 * unit
    y = [0.] * int(rate * (span * halves + .5))

    def knock(at, loud, pitch, fade):
        for i in range(int(.12 * rate)):
            t = i / rate
            wood = sum(v * math.sin(2 * math.pi * pitch * k * t) * math.exp(-t * k / fade) for k, v in ((1, 1), (2.57, .5), (4.3, .25)))
            y[at + i] += loud * (wood + .5 * rnd.uniform(-1, 1) * math.exp(-t / .003))
    for h in range(halves):
        k = 0
        for a, _, kind in notes:
            at = int(rate * (h * span + a))
            if kind == 's':
                knock(at, .3, 620, .012)
            else:
                knock(at, *((1, 210, .028) if sizes[k] == 3 else (.6, 330, .02)))
                k += 1
    top = max(map(abs, y))
    with wave.open(path, 'wb') as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(rate)
        data = array.array('h', [int(26000 * v / top) for v in y])
        if sys.byteorder == 'big':
            data.byteswap()
        f.writeframes(data.tobytes())


# ---------------------------------------------------------------- command line
def _show(r):
    for h in r['halves']:
        print(h['text'])
        print('   ', h['code'], ' ', ' '.join(map(str, h['pieces'])), ' ', ' '.join(h.get('feet', [])))
    if r['metres']:
        print('=>', r['metres'][0], '' if len(r['metres']) == 1 else '(could also be: %s)' % '، '.join(r['metres'][1:]))
    if r['note']:
        print('   note:', r['note'])
    for t in r['trouble']:
        if 'check_marks_on' in t:
            print('!! not read, check the vowel marks on:', '، '.join(t['check_marks_on']))
        else:
            print('!! not read; closest: %s, %d letter(s) off, leaves it at: %s' % ('، '.join(t['closest']), t['letters_off'], t['leaves_at']))
            if t['letters_off'] > 7:
                print('   if this is a whole line, part its halves with #')
    if not r['metres'] and not r['trouble']:
        print('!! the two halves do not share a metre')


def _run(a):
    if not a or a[0] in ('-h', '--help'):
        print(__doc__)
    elif a[0] == '--list':
        for m in ALL:
            f = plain(m)
            print('%-9s %-22s %s' % (m, ' '.join(map(str, pieces(''.join(f)))), ' '.join(FOOT[x] for x in f)))
    elif a[0] == '--play':
        if len(a) != 3:
            raise ValueError('use: --play metre out.wav')
        play(a[1], a[2])
        print('wrote', a[2])
    elif a[0] == '--rhythm':
        rest = [x for x in a[1:] if x != '--exact']
        if len(rest) != 2:
            raise ValueError('use: --rhythm metre notes.json [--exact]')
        with open(rest[1], encoding='utf-8-sig') as f:
            bad = check_rhythm(rest[0], json.load(f), '--exact' in a)
        print('\n'.join(bad) or 'it keeps the metre')
        return bool(bad)
    elif a[0].startswith('-') and a[0] != '-f':
        raise ValueError('unknown option %s. See --help' % a[0])
    else:
        lines = [' '.join(a)]
        if a[0] == '-f':
            if len(a) != 2:
                raise ValueError('use: -f poem.txt')
            with open(a[1], encoding='utf-8-sig') as f:
                lines = f.read().splitlines()
        lines = [x for x in lines if split(x)]
        if not lines:
            raise ValueError('no Arabic verse found')
        p = poem(lines)
        for r in p['verses']:
            _show(r)
        if len(lines) > 1:
            print('\nPoem:', p['metre'] or 'no metre found', '- fits %d of %d lines' % (p['fit'], p['lines']))
        return not p['metre']
    return 0


def main(a):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, 'reconfigure'):
            s.reconfigure(encoding='utf-8')
    try:
        return _run(a)
    except UnicodeDecodeError:
        error = 'the file is not UTF-8 text'
    except json.JSONDecodeError as e:
        error = 'the file is not valid JSON: %s' % e
    except (ValueError, OSError) as e:
        error = e
    print('wazn:', error, file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
