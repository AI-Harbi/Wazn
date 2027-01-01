"""python test_wazn.py : one known line for every metre, and the traps."""
import os, tempfile, unittest, wave
import wazn

LINES = {
    'الطويل': 'قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ # بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ',
    'المديد': 'يَا لَبَكْرٍ أَنْشِرُوا لِي كُلَيْبًا # يَا لَبَكْرٍ أَيْنَ أَيْنَ الْفِرَارُ',
    'البسيط': 'السَّيْفُ أَصْدَقُ أَنْبَاءً مِنَ الْكُتُبِ # فِي حَدِّهِ الْحَدُّ بَيْنَ الْجِدِّ وَاللَّعِبِ',
    'الوافر': 'سَلُوا قَلْبِي غَدَاةَ سَلَا وَثَابَا # لَعَلَّ عَلَى الْجَمَالِ لَهُ عِتَابَا',
    'الكامل': 'وَإِذَا صَحَوْتُ فَمَا أُقَصِّرُ عَنْ نَدًى # وَكَمَا عَلِمْتِ شَمَائِلِي وَتَكَرُّمِي',
    'الهزج': 'صَفَحْنَا عَنْ بَنِي ذُهْلٍ # وَقُلْنَا الْقَوْمُ إِخْوَانُ',
    'الرجز': 'الشِّعْرُ صَعْبٌ وَطَوِيلٌ سُلَّمُهْ # إِذَا ارْتَقَى فِيهِ الَّذِي لَا يَعْلَمُهْ',
    'الرمل': 'لَا تَقُلْ أَصْلِي وَفَصْلِي أَبَدًا # إِنَّمَا أَصْلُ الْفَتَى مَا قَدْ حَصَلْ',
    'السريع': 'إِنَّ الثَّمَانِينَ وَبُلِّغْتَهَا # قَدْ أَحْوَجَتْ سَمْعِي إِلَى تَرْجُمَانْ',
    'المنسرح': 'إِنَّ ابْنَ زَيْدٍ لَا زَالَ مُسْتَعْمِلًا # لِلْخَيْرِ يُفْشِي فِي مِصْرِهِ الْعُرُفَا',
    'الخفيف': 'غَيْرُ مُجْدٍ فِي مِلَّتِي وَاعْتِقَادِي # نَوْحُ بَاكٍ وَلَا تَرَنُّمُ شَادِ',
    'المضارع': 'دَعَانِي إِلَى سُعَادٍ # دَوَاعِي هَوَى سُعَادِ',
    'المقتضب': 'أَقْبَلَتْ فَلَاحَ لَهَا # عَارِضَانِ كَالسَّبَجِ',
    'المجتث': 'الْبَطْنُ مِنْهَا خَمِيصٌ # وَالْوَجْهُ مِثْلُ الْهِلَالِ',
    'المتقارب': 'فَأَمَّا تَمِيمٌ تَمِيمُ بْنُ مُرٍّ # فَأَلْفَاهُمُ الْقَوْمُ رَوْبَى نِيَامَا',
    'المتدارك': 'يَا لَيْلُ الصَّبُّ مَتَى غَدُهُ # أَقِيَامُ السَّاعَةِ مَوْعِدُهُ',
    'المستطيل': 'لَقَدْ هَاجَ اشْتِيَاقِي غَرِيرُ الطَّرْفِ أَحْوَرْ # أُدِيرَ الصُّدْغُ مِنْهُ عَلَى مِسْكٍ وَعَنْبَرْ',
}


class Test(unittest.TestCase):
    def test_every_metre(self):
        self.assertEqual(set(LINES), set(wazn.ALL))
        for name, line in LINES.items():
            with self.subTest(name):
                self.assertEqual(wazn.verse(line)['metres'][0], name)

    def test_as_it_is_said(self):
        for text, code in {'الشَّمْسُ': '101010', 'وَالْقَمَرُ': '101110', 'هَذَا': '1010', 'ذَلِكَ': '10110', 'عَمْرٌو': '1010',
                           'قَالُوا': '1010', 'كِتَابًا': '11010', 'فِي الْبَيْتِ': '101010', 'اللهُ': '101010',
                           'تَاللَّهِ': '101010', 'لَكِنَّمَا': '1010110', 'ذَلِكُمَا': '101110', 'السَّمَوَاتِ': '10110' + '1010', 'طَهَ': '1010'}.items():
            with self.subTest(text):
                self.assertEqual(wazn.code(text), code)

    def test_hard_lines(self):
        for line, name in {
                'خَفِّفِ الْوَطْءَ مَا أَظُنُّ أَدِيمَ الْأَرْضِ إِلَّا مِنْ هَذِهِ الْأَجْسَادِ': 'الخفيف',      # one word in both halves
                'مُضْنَاكَ جَفَاهُ مَرْقَدُهُ # وَبَكَاهُ وَرَحَّمَ عُوَّدُهُ': 'المتدارك',                   # جَفَاهُو
                'وَلَوْ عَلِقْتَ بِسَلْمَى # عَلِمْتَ أَنْ سَتَمُوتُ': 'المجتث',
                LINES['الطويل'].replace('#', ' '): 'الطويل'}.items():                                   # halves not parted
            with self.subTest(line):
                self.assertEqual(wazn.verse(line)['metres'][:1], [name])

    def test_mistakes_get_a_message(self):
        import contextlib, io
        for a in (['-f'], ['-f', 'no-such-file'], ['-f', '.'], ['--play', 'foo', 'x.wav'], ['--rhythm', 'الطويل'], ['--lst'], ['hello'], ['']):
            with self.subTest(a), contextlib.redirect_stderr(io.StringIO()) as e:
                self.assertEqual(wazn.main(a), 2)
                self.assertTrue(e.getvalue().startswith('wazn: '))
        self.assertRaises(ValueError, wazn.check_rhythm, 'الطويل', 5)
        self.assertEqual(wazn.plain('الطَّوِيل'), wazn.plain('الطويل'))

    def test_poem_settles_kamil_against_rajaz(self):
        like_rajaz = 'يَا دَارَ عَبْلَةَ بِالْجِوَاءِ تَكَلَّمِي # وَعِمِي صَبَاحًا دَارَ عَبْلَةَ وَاسْلَمِي'
        self.assertEqual(wazn.poem(['إِنْ يُلْحَقُوا أَكْرُرْ وَإِنْ يُسْتَلْحَمُوا # أَشْدُدْ وَإِنْ يُلْفَوْا بِضَنْكٍ أَنْزِلِ', like_rajaz])['metre'], 'الكامل')

    def test_says_where_it_breaks(self):
        r = wazn.verse('قِفَا نَبْكِ مِنْ ذِكْرَى صَدِيقٍ كَرِيمٍ وَمَنْزِلِ')
        self.assertFalse(r['metres'])
        self.assertIn('الطويل', r['trouble'][0]['closest'])
        self.assertTrue(wazn.verse('قفا نبك من ذكرى حبيب ومنزل')['trouble'][0]['check_marks_on'])
        self.assertFalse(wazn.verse('')['metres'])

    def test_rhythm(self):
        for m in wazn.ALL:
            t = wazn.timing(m)
            self.assertEqual(wazn.check_rhythm(m, t, exact=True), [])
        self.assertTrue(wazn.check_rhythm('الطويل', [[0, 1, 's']]))
        slow = [[a, b, k] for a, b, k in wazn.timing('الطويل')]
        for n in slow[3:]:
            n[0] += .5; n[1] += .5                          # the second piece is dragged
        self.assertTrue(wazn.check_rhythm('الطويل', slow))

    def test_play(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'a.wav')
            wazn.play('الهزج', p, halves=1)
            with wave.open(p) as f:
                self.assertGreater(f.getnframes(), 22050)


if __name__ == '__main__':
    unittest.main()
