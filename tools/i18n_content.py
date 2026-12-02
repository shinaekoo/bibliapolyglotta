# -*- coding: utf-8 -*-
"""한국어로만 적혀 있던 '내용' 자료의 다른 메뉴 언어 번역 — 한 곳에 모아 둔다.

  python3 tools/i18n_content.py      → web/data 의 wh.json · px.json · xref.json 에 번역을 써 넣는다

  WH   세계사 띠 이름 (wh.json 의 id → 언어별 이름). 영어(en)는 wh.json 에 이미 있다.
  PX   인물 덧붙임 설명 (px.json 의 인물 번호 → 언어별 글). people_notes.py --build 도 이것을 쓴다.
  XRN  히브리서의 구약 인용 설명 (build_xref.py 의 한국어 설명 → 언어별 글). build_xref.py 도 이것을 쓴다.
  TXD  도감 풀이 (tx.json 의 표제 — 사람은 'pn:이름' → 언어별 글, 차례는 L9). build_atlas.py 도 이것을 쓴다.
  TXC  도감 그림 설명 (한국어 설명 → 언어별 글, 차례는 L9).
도감의 구절(r)은 한국어 책 약자로 적혀 있어 앱이 메뉴 언어의 약자로 바꿔 보여 준다.

전통적 저자 이름은 짧아서 web/index.html 의 AUL 에 바로 두었다.

한국어 원문을 고치면 여기 번역도 함께 고쳐야 한다. 원문과 번역이 어긋나면(원문이 바뀌어
열쇠가 맞지 않으면) 그 자리는 영어로 대신 보이고, 이 도구가 '번역 없음'으로 알린다.
번역은 사람이 다시 볼 것 — 성경 구절을 인용한 따옴표 안은 그 언어의 낯익은 표현으로 풀었다.
"""
import io, json, os, sys

L8 = ['de', 'fr', 'zh', 'ja', 'es', 'pt', 'it', 'id']
L9 = ['en'] + L8

# ---- 세계사 띠 이름: id → (de, fr, zh, ja, es, pt, it, id) ----
WH = {
 'kr01': ('Jungsteinzeitliche Kulturen', 'Cultures néolithiques', '新石器文化', '新石器文化', 'Culturas neolíticas', 'Culturas neolíticas', 'Culture neolitiche', 'Budaya Neolitikum'),
 'kr02': ('Bronzezeitliche Kulturen', 'Cultures de l’âge du bronze', '青铜器文化', '青銅器文化', 'Culturas de la Edad del Bronce', 'Culturas da Idade do Bronze', 'Culture dell’età del bronzo', 'Budaya Zaman Perunggu'),
 'kr03': ('Gojoseon', 'Gojoseon', '古朝鲜', '古朝鮮', 'Gojoseon', 'Gojoseon', 'Gojoseon', 'Gojoseon'),
 'kr04': ('Wiman-Joseon', 'Joseon de Wiman', '卫满朝鲜', '衛氏朝鮮', 'Joseon de Wiman', 'Joseon de Wiman', 'Joseon di Wiman', 'Joseon Wiman'),
 'kr05': ('Frühe Eisenzeit', 'Premier âge du fer', '早期铁器文化', '初期鉄器文化', 'Primera Edad del Hierro', 'Primeira Idade do Ferro', 'Prima età del ferro', 'Awal Zaman Besi'),
 'kr06': ('Samhan', 'Samhan', '三韩', '三韓', 'Samhan', 'Samhan', 'Samhan', 'Samhan'),
 'kr07': ('Entstehung der Drei Reiche', 'Formation des Trois Royaumes', '三国形成期', '三国形成期', 'Formación de los Tres Reinos', 'Formação dos Três Reinos', 'Formazione dei Tre Regni', 'Pembentukan Tiga Kerajaan'),
 'cn01': ('Xia-Dynastie', 'Dynastie Xia', '夏朝', '夏王朝', 'Dinastía Xia', 'Dinastia Xia', 'Dinastia Xia', 'Dinasti Xia'),
 'cn02': ('Shang-Dynastie', 'Dynastie Shang', '商朝', '殷（商）王朝', 'Dinastía Shang', 'Dinastia Shang', 'Dinastia Shang', 'Dinasti Shang'),
 'cn03': ('Westliche Zhou', 'Zhou occidentaux', '西周', '西周', 'Zhou occidental', 'Zhou ocidental', 'Zhou occidentali', 'Zhou Barat'),
 'cn04': ('Frühlings- und Herbstperiode', 'Période des Printemps et Automnes', '春秋时代', '春秋時代', 'Período de Primaveras y Otoños', 'Período das Primaveras e Outonos', 'Periodo delle Primavere e degli Autunni', 'Zaman Musim Semi dan Gugur'),
 'cn05': ('Zeit der Streitenden Reiche', 'Période des Royaumes combattants', '战国时代', '戦国時代', 'Período de los Reinos Combatientes', 'Período dos Reinos Combatentes', 'Periodo dei Regni Combattenti', 'Zaman Negara-Negara Berperang'),
 'cn06': ('Qin-Dynastie', 'Dynastie Qin', '秦朝', '秦王朝', 'Dinastía Qin', 'Dinastia Qin', 'Dinastia Qin', 'Dinasti Qin'),
 'cn07': ('Westliche Han', 'Han occidentaux', '西汉', '前漢', 'Han occidental', 'Han ocidental', 'Han occidentali', 'Han Barat'),
 'cn08': ('Xin-Dynastie', 'Dynastie Xin', '新朝', '新王朝', 'Dinastía Xin', 'Dinastia Xin', 'Dinastia Xin', 'Dinasti Xin'),
 'cn09': ('Östliche Han', 'Han orientaux', '东汉', '後漢', 'Han oriental', 'Han oriental', 'Han orientali', 'Han Timur'),
 'jp01': ('Jōmon-Zeit', 'Période Jōmon', '绳文时代', '縄文時代', 'Período Jōmon', 'Período Jōmon', 'Periodo Jōmon', 'Zaman Jōmon'),
 'jp02': ('Yayoi-Zeit', 'Période Yayoi', '弥生时代', '弥生時代', 'Período Yayoi', 'Período Yayoi', 'Periodo Yayoi', 'Zaman Yayoi'),
 'in01': ('Späte Induskultur', 'Civilisation de l’Indus tardive', '印度河文明晚期', 'インダス文明後期', 'Civilización del Indo tardía', 'Civilização do Indo tardia', 'Tarda civiltà dell’Indo', 'Peradaban Indus Akhir'),
 'in02': ('Vedische Zeit', 'Période védique', '吠陀时代', 'ヴェーダ時代', 'Período védico', 'Período védico', 'Periodo vedico', 'Zaman Weda'),
 'in03': ('Mahajanapadas', 'Mahajanapadas', '十六大国', '十六大国時代', 'Mahajanapadas', 'Mahajanapadas', 'Mahajanapada', 'Mahajanapada'),
 'in04': ('Nanda-Dynastie', 'Dynastie Nanda', '难陀王朝', 'ナンダ朝', 'Dinastía Nanda', 'Dinastia Nanda', 'Dinastia Nanda', 'Dinasti Nanda'),
 'in05': ('Maurya-Reich', 'Empire maurya', '孔雀帝国', 'マウリヤ朝', 'Imperio Maurya', 'Império Máuria', 'Impero Maurya', 'Kekaisaran Maurya'),
 'in06': ('Shunga-Dynastie', 'Dynastie Shunga', '巽伽王朝', 'シュンガ朝', 'Dinastía Shunga', 'Dinastia Shunga', 'Dinastia Shunga', 'Dinasti Shunga'),
 'in07': ('Kuschana-Reich', 'Empire kouchan', '贵霜帝国', 'クシャーナ朝', 'Imperio kushán', 'Império Cuchana', 'Impero Kushan', 'Kekaisaran Kushan'),
 'eu01': ('Minoische Kultur', 'Civilisation minoenne', '米诺斯文明', 'ミノア文明', 'Civilización minoica', 'Civilização minoica', 'Civiltà minoica', 'Peradaban Minoa'),
 'eu02': ('Mykenische Kultur', 'Civilisation mycénienne', '迈锡尼文明', 'ミケーネ文明', 'Civilización micénica', 'Civilização micênica', 'Civiltà micenea', 'Peradaban Mykenai'),
 'eu03': ('Griechische Dunkle Jahrhunderte', 'Âges obscurs grecs', '希腊黑暗时代', 'ギリシア暗黒時代', 'Edad Oscura griega', 'Idade das Trevas grega', 'Medioevo ellenico', 'Zaman Kegelapan Yunani'),
 'eu04': ('Archaisches Griechenland', 'Grèce archaïque', '希腊古风时期', 'ギリシア・アルカイック期', 'Grecia arcaica', 'Grécia arcaica', 'Grecia arcaica', 'Yunani Arkais'),
 'eu05': ('Klassisches Griechenland', 'Grèce classique', '希腊古典时期', 'ギリシア古典期', 'Grecia clásica', 'Grécia clássica', 'Grecia classica', 'Yunani Klasik'),
 'eu06': ('Hellenismus', 'Période hellénistique', '希腊化时代', 'ヘレニズム時代', 'Período helenístico', 'Período helenístico', 'Età ellenistica', 'Zaman Helenistik'),
 'eu07': ('Römisches Königtum', 'Royauté romaine', '罗马王政', 'ローマ王政', 'Monarquía romana', 'Reino de Roma', 'Regno di Roma', 'Kerajaan Romawi'),
 'eu08': ('Römische Republik', 'République romaine', '罗马共和国', 'ローマ共和政', 'República romana', 'República romana', 'Repubblica romana', 'Republik Romawi'),
 'eu09': ('Römisches Reich', 'Empire romain', '罗马帝国', 'ローマ帝国', 'Imperio romano', 'Império romano', 'Impero romano', 'Kekaisaran Romawi'),
 'me01': ('Altbabylonische Zeit', 'Période paléo-babylonienne', '古巴比伦', '古バビロニア', 'Período paleobabilónico', 'Período paleobabilônico', 'Periodo paleo-babilonese', 'Babilonia Lama'),
 'me02': ('Hethiterreich', 'Royaume hittite', '赫梯王国', 'ヒッタイト王国', 'Reino hitita', 'Reino hitita', 'Regno ittita', 'Kerajaan Het'),
 'me03': ('Mittani-Reich', 'Royaume du Mitanni', '米坦尼王国', 'ミタンニ王国', 'Reino de Mitanni', 'Reino de Mitani', 'Regno di Mitanni', 'Kerajaan Mitanni'),
 'me04': ('Kassitendynastie', 'Dynastie kassite', '加喜特王朝', 'カッシート王朝', 'Dinastía casita', 'Dinastia cassita', 'Dinastia cassita', 'Dinasti Kassit'),
 'me05': ('Mittelassyrische Zeit', 'Période médio-assyrienne', '中亚述时期', '中期アッシリア', 'Período asirio medio', 'Período assírio médio', 'Periodo medio-assiro', 'Asyur Tengah'),
 'me06': ('Neuassyrisches Reich', 'Empire néo-assyrien', '新亚述帝国', '新アッシリア帝国', 'Imperio neoasirio', 'Império neoassírio', 'Impero neo-assiro', 'Kekaisaran Asyur Baru'),
 'me07': ('Neubabylonisches Reich', 'Empire néo-babylonien', '新巴比伦帝国', '新バビロニア帝国', 'Imperio neobabilónico', 'Império neobabilônico', 'Impero neo-babilonese', 'Kekaisaran Babel Baru'),
 'me08': ('Achämenidenreich', 'Empire achéménide', '阿契美尼德波斯', 'アケメネス朝ペルシア', 'Imperio aqueménida', 'Império aquemênida', 'Impero achemenide', 'Kekaisaran Akhemeniyah'),
 'me09': ('Reich Alexanders', 'Empire d’Alexandre', '亚历山大帝国', 'アレクサンドロス帝国', 'Imperio de Alejandro', 'Império de Alexandre', 'Impero di Alessandro', 'Kekaisaran Aleksander'),
 'me10': ('Seleukidenreich', 'Empire séleucide', '塞琉古王朝', 'セレウコス朝', 'Imperio seléucida', 'Império selêucida', 'Impero seleucide', 'Kekaisaran Seleukia'),
 'me11': ('Partherreich', 'Empire parthe', '帕提亚帝国', 'パルティア帝国', 'Imperio parto', 'Império parta', 'Impero partico', 'Kekaisaran Partia'),
 'me12': ('Hasmonäer', 'Dynastie hasmonéenne', '哈斯蒙尼王朝', 'ハスモン朝', 'Dinastía asmonea', 'Dinastia hasmoneia', 'Dinastia asmonea', 'Dinasti Hasmonean'),
 'me13': ('Herodianische Dynastie', 'Dynastie hérodienne', '希律王朝', 'ヘロデ朝', 'Dinastía herodiana', 'Dinastia herodiana', 'Dinastia erodiana', 'Dinasti Herodes'),
 'me14': ('Römisches Judäa', 'Judée romaine', '罗马治下的犹太', 'ローマ領ユダヤ', 'Judea romana', 'Judeia romana', 'Giudea romana', 'Yudea Romawi'),
 'af01': ('Ägyptisches Mittleres Reich', 'Moyen Empire égyptien', '埃及中王国', 'エジプト中王国', 'Imperio Medio de Egipto', 'Império Médio do Egito', 'Medio Regno egizio', 'Kerajaan Tengah Mesir'),
 'af02': ('Zweite Zwischenzeit', 'Deuxième Période intermédiaire', '第二中间期', '第2中間期', 'Segundo Período Intermedio', 'Segundo Período Intermediário', 'Secondo periodo intermedio', 'Periode Peralihan Kedua'),
 'af03': ('Ägyptisches Neues Reich', 'Nouvel Empire égyptien', '埃及新王国', 'エジプト新王国', 'Imperio Nuevo de Egipto', 'Império Novo do Egito', 'Nuovo Regno egizio', 'Kerajaan Baru Mesir'),
 'af04': ('Dritte Zwischenzeit', 'Troisième Période intermédiaire', '第三中间期', '第3中間期', 'Tercer Período Intermedio', 'Terceiro Período Intermediário', 'Terzo periodo intermedio', 'Periode Peralihan Ketiga'),
 'af05': ('Ägyptische Spätzeit', 'Basse Époque égyptienne', '埃及后期王朝', 'エジプト末期王朝', 'Período tardío de Egipto', 'Época Baixa do Egito', 'Periodo tardo egizio', 'Periode Akhir Mesir'),
 'af06': ('Ptolemäerreich', 'Royaume lagide', '托勒密王朝', 'プトレマイオス朝', 'Reino ptolemaico', 'Reino ptolomaico', 'Regno tolemaico', 'Kerajaan Ptolemaik'),
 'af07': ('Römisches Ägypten', 'Égypte romaine', '罗马治下的埃及', 'ローマ領エジプト', 'Egipto romano', 'Egito romano', 'Egitto romano', 'Mesir Romawi'),
 'af08': ('Königreich Kusch', 'Royaume de Koush', '库施王国', 'クシュ王国', 'Reino de Kush', 'Reino de Cuxe', 'Regno di Kush', 'Kerajaan Kush'),
 'af09': ('Karthago', 'Carthage', '迦太基', 'カルタゴ', 'Cartago', 'Cartago', 'Cartagine', 'Kartago'),
 'wa01': ('Nok-Kultur', 'Culture Nok', '诺克文化', 'ノク文化', 'Cultura Nok', 'Cultura Nok', 'Cultura Nok', 'Budaya Nok'),
 'wa02': ('Frühe Ackerbaugemeinschaften im Sahel', 'Premières communautés agricoles du Sahel', '萨赫勒早期农耕社会', 'サヘル地域の初期農耕社会', 'Primeras comunidades agrícolas del Sahel', 'Primeiras comunidades agrícolas do Sahel', 'Prime comunità agricole del Sahel', 'Masyarakat Tani Awal Sahel'),
 'se01': ('Jungsteinzeitliche Ackerbaukulturen', 'Cultures agricoles néolithiques', '新石器农耕文化', '新石器農耕文化', 'Culturas agrícolas neolíticas', 'Culturas agrícolas neolíticas', 'Culture agricole neolitiche', 'Budaya Tani Neolitikum'),
 'se02': ('Bronzezeitliche Kulturen', 'Cultures de l’âge du bronze', '青铜器文化', '青銅器文化', 'Culturas de la Edad del Bronce', 'Culturas da Idade do Bronze', 'Culture dell’età del bronzo', 'Budaya Zaman Perunggu'),
 'se03': ('Đông-Sơn-Kultur', 'Culture de Đông Sơn', '东山文化', 'ドンソン文化', 'Cultura Đông Sơn', 'Cultura Đông Sơn', 'Cultura Đông Sơn', 'Budaya Dong Son'),
 'se04': ('Frühe Seehandelsgesellschaften', 'Premières sociétés de commerce maritime', '早期海上贸易社会', '初期の海上交易社会', 'Primeras sociedades de comercio marítimo', 'Primeiras sociedades de comércio marítimo', 'Prime società di commercio marittimo', 'Masyarakat Dagang Laut Awal'),
 'se05': ('Frühes Funan', 'Fou-nan ancien', '扶南早期', '扶南初期', 'Funan temprano', 'Funan inicial', 'Primo Funan', 'Funan Awal'),
 'am01': ('Olmekische Kultur', 'Civilisation olmèque', '奥尔梅克文明', 'オルメカ文明', 'Civilización olmeca', 'Civilização olmeca', 'Civiltà olmeca', 'Peradaban Olmec'),
 'am02': ('Präklassische Maya', 'Maya préclassique', '前古典期玛雅', 'マヤ先古典期', 'Maya preclásico', 'Maia pré-clássico', 'Maya preclassico', 'Maya Praklasik'),
 'am03': ('Chavín-Kultur', 'Culture Chavín', '查文文化', 'チャビン文化', 'Cultura Chavín', 'Cultura Chavín', 'Cultura Chavín', 'Budaya Chavín'),
 'am04': ('Paracas-Kultur', 'Culture Paracas', '帕拉卡斯文化', 'パラカス文化', 'Cultura Paracas', 'Cultura Paracas', 'Cultura Paracas', 'Budaya Paracas'),
 'am05': ('Frühes Teotihuacán', 'Teotihuacan ancien', '早期特奥蒂瓦坎', '初期テオティワカン', 'Teotihuacan temprano', 'Teotihuacan inicial', 'Prima Teotihuacan', 'Teotihuacan Awal'),
}

# ---- 인물 덧붙임 설명: 인물 번호 → {언어: 글} ----
PX = {
 'G2264G': {
  'en': 'The first king of the Herodian house, made king of Judea by Rome, reigning from 40 to 4 BC. He questioned the Magi about the newborn king and then ordered the children of Bethlehem killed.',
  'de': 'Der erste König aus dem Haus des Herodes, von Rom zum König von Judäa eingesetzt; er regierte von 40 bis 4 v. Chr. Er befragte die Sterndeuter nach dem neugeborenen König und ließ dann die Kinder in Bethlehem töten.',
  'fr': 'Premier roi de la maison d’Hérode, établi roi de Judée par Rome ; il régna de 40 à 4 av. J.-C. Il interrogea les mages sur le roi nouveau-né, puis fit tuer les enfants de Bethléem.',
  'zh': '希律家族的第一位王，由罗马立为犹太王，自公元前40年至前4年在位。他向东方博士打听新生的王，随后下令杀害伯利恒的孩子。',
  'ja': 'ヘロデ家の最初の王。ローマが立てたユダヤの王で、紀元前40年から前4年まで治めた。東方の博士たちに新しく生まれた王のことを尋ね、その後ベツレヘムの子どもたちを殺すよう命じた。',
  'es': 'Primer rey de la casa de Herodes, puesto por Roma como rey de Judea; reinó del 40 al 4 a. C. Interrogó a los magos sobre el rey recién nacido y luego mandó matar a los niños de Belén.',
  'pt': 'Primeiro rei da casa de Herodes, constituído rei da Judeia por Roma; reinou de 40 a 4 a.C. Interrogou os magos sobre o rei recém-nascido e depois mandou matar as crianças de Belém.',
  'it': 'Primo re della casa di Erode, posto da Roma come re di Giudea; regnò dal 40 al 4 a.C. Interrogò i magi sul re appena nato e poi ordinò di uccidere i bambini di Betlemme.',
  'id': 'Raja pertama dari keluarga Herodes, diangkat Roma menjadi raja Yudea; memerintah dari 40 sampai 4 SM. Ia menanyai orang-orang Majus tentang raja yang baru lahir, lalu memerintahkan anak-anak di Betlehem dibunuh.'},
 'G2264H': {
  'en': 'Antipas, son of Herod the Great, tetrarch of Galilee and Perea from 4 BC to AD 39. He had John the Baptist killed and questioned Jesus when Pilate sent him over.',
  'de': 'Antipas, Sohn Herodes’ des Großen, Tetrarch von Galiläa und Peräa von 4 v. Chr. bis 39 n. Chr. Er ließ Johannes den Täufer töten und verhörte Jesus, als Pilatus ihn zu ihm sandte.',
  'fr': 'Antipas, fils d’Hérode le Grand, tétrarque de Galilée et de Pérée de 4 av. J.-C. à 39 apr. J.-C. Il fit mourir Jean-Baptiste et interrogea Jésus lorsque Pilate le lui envoya.',
  'zh': '大希律王的儿子安提帕，自公元前4年至公元39年任加利利和比利亚的分封王。他杀了施洗约翰，并审问了彼拉多送来的耶稣。',
  'ja': '大王ヘロデの子アンティパス。紀元前4年から紀元39年までガリラヤとペレアの国主として治めた。バプテスマのヨハネを殺し、ピラトから送られたイエスを尋問した。',
  'es': 'Antipas, hijo de Herodes el Grande, tetrarca de Galilea y Perea del 4 a. C. al 39 d. C. Hizo matar a Juan el Bautista e interrogó a Jesús cuando Pilato se lo envió.',
  'pt': 'Antipas, filho de Herodes, o Grande, tetrarca da Galileia e da Pereia de 4 a.C. a 39 d.C. Mandou matar João Batista e interrogou Jesus quando Pilatos o enviou a ele.',
  'it': 'Antipa, figlio di Erode il Grande, tetrarca di Galilea e Perea dal 4 a.C. al 39 d.C. Fece uccidere Giovanni Battista e interrogò Gesù quando Pilato glielo mandò.',
  'id': 'Antipas, anak Herodes Agung, raja wilayah Galilea dan Perea dari 4 SM sampai 39 M. Ia membunuh Yohanes Pembaptis dan memeriksa Yesus ketika Pilatus mengirim-Nya kepadanya.'},
 'G2264I': {
  'en': 'Agrippa I, grandson of Herod the Great, ruled Judea and Samaria from AD 41 to 44. He killed James and imprisoned Peter.',
  'de': 'Agrippa I., Enkel Herodes’ des Großen, herrschte von 41 bis 44 n. Chr. über Judäa und Samaria. Er ließ Jakobus töten und Petrus gefangen setzen.',
  'fr': 'Agrippa Ier, petit-fils d’Hérode le Grand, régna sur la Judée et la Samarie de 41 à 44 apr. J.-C. Il fit mourir Jacques et emprisonner Pierre.',
  'zh': '大希律王的孙子亚基帕一世，自公元41年至44年统治犹太和撒玛利亚。他杀了雅各，又把彼得关进监狱。',
  'ja': '大王ヘロデの孫アグリッパ1世。紀元41年から44年までユダヤとサマリアを治めた。ヤコブを殺し、ペテロを捕らえて牢に入れた。',
  'es': 'Agripa I, nieto de Herodes el Grande, gobernó Judea y Samaria del 41 al 44 d. C. Mató a Santiago y encarceló a Pedro.',
  'pt': 'Agripa I, neto de Herodes, o Grande, governou a Judeia e a Samaria de 41 a 44 d.C. Matou Tiago e prendeu Pedro.',
  'it': 'Agrippa I, nipote di Erode il Grande, governò la Giudea e la Samaria dal 41 al 44 d.C. Fece uccidere Giacomo e imprigionare Pietro.',
  'id': 'Agripa I, cucu Herodes Agung, memerintah Yudea dan Samaria dari 41 sampai 44 M. Ia membunuh Yakobus dan memenjarakan Petrus.'},
 'G0067': {
  'en': 'Agrippa II, son of Agrippa I. From about AD 50 he ruled territories centred on Galilee and sided with Rome in the Roman–Jewish War. He heard Paul’s defence.',
  'de': 'Agrippa II., Sohn Agrippas I. Ab etwa 50 n. Chr. herrschte er über Gebiete um Galiläa und stand im Jüdisch-Römischen Krieg auf Roms Seite. Er hörte die Verteidigungsrede des Paulus.',
  'fr': 'Agrippa II, fils d’Agrippa Ier. À partir de 50 apr. J.-C. environ, il régna sur des territoires autour de la Galilée et prit le parti de Rome dans la guerre judéo-romaine. Il entendit la défense de Paul.',
  'zh': '亚基帕一世的儿子亚基帕二世。公元50年以后统治以加利利为中心的部分地区，在罗马—犹太战争中站在罗马一边。他听过保罗的申辩。',
  'ja': 'アグリッパ1世の子アグリッパ2世。紀元50年以降、ガリラヤを中心とする一部の地域を治め、ユダヤ戦争ではローマ側についた。パウロの弁明を聞いた。',
  'es': 'Agripa II, hijo de Agripa I. Desde hacia el 50 d. C. gobernó territorios en torno a Galilea y se puso del lado de Roma en la guerra judeo-romana. Escuchó la defensa de Pablo.',
  'pt': 'Agripa II, filho de Agripa I. A partir de cerca de 50 d.C. governou territórios em torno da Galileia e ficou do lado de Roma na guerra judaico-romana. Ouviu a defesa de Paulo.',
  'it': 'Agrippa II, figlio di Agrippa I. Dal 50 d.C. circa governò territori attorno alla Galilea e si schierò con Roma nella guerra giudaica. Ascoltò la difesa di Paolo.',
  'id': 'Agripa II, anak Agripa I. Sejak sekitar 50 M ia memerintah sebagian wilayah berpusat di Galilea dan berpihak pada Roma dalam Perang Yahudi–Romawi. Ia mendengar pembelaan Paulus.'},
 'G0745': {
  'en': 'Archelaus, son of Herod the Great. He ruled Judea, Samaria and Idumea (4 BC – AD 6) but was banished to Gaul. Joseph feared him and went to Galilee.',
  'de': 'Archelaus, Sohn Herodes’ des Großen. Er herrschte über Judäa, Samaria und Idumäa (4 v. Chr. – 6 n. Chr.), wurde aber nach Gallien verbannt. Josef fürchtete ihn und zog nach Galiläa.',
  'fr': 'Archélaüs, fils d’Hérode le Grand. Il régna sur la Judée, la Samarie et l’Idumée (4 av. – 6 apr. J.-C.), mais fut exilé en Gaule. Joseph le craignit et alla en Galilée.',
  'zh': '大希律王的儿子亚基老。他统治犹太、撒玛利亚和以土买（公元前4年至公元6年），后被流放到高卢。约瑟因怕他而往加利利去。',
  'ja': '大王ヘロデの子アルケラオ。ユダヤ・サマリア・イドマヤを治めたが（紀元前4年〜紀元6年）、ガリアへ追放された。ヨセフは彼を恐れてガリラヤへ行く。',
  'es': 'Arquelao, hijo de Herodes el Grande. Gobernó Judea, Samaria e Idumea (4 a. C. – 6 d. C.), pero fue desterrado a la Galia. José le tuvo miedo y se fue a Galilea.',
  'pt': 'Arquelau, filho de Herodes, o Grande. Governou a Judeia, a Samaria e a Idumeia (4 a.C. – 6 d.C.), mas foi exilado na Gália. José teve medo dele e foi para a Galileia.',
  'it': 'Archelao, figlio di Erode il Grande. Governò Giudea, Samaria e Idumea (4 a.C. – 6 d.C.), ma fu esiliato in Gallia. Giuseppe ebbe paura di lui e andò in Galilea.',
  'id': 'Arkhelaus, anak Herodes Agung. Ia memerintah Yudea, Samaria, dan Idumea (4 SM – 6 M), tetapi dibuang ke Galia. Yusuf takut kepadanya lalu pergi ke Galilea.'},
 'G5376H': {
  'en': 'Philip I, son of Herod the Great and the first husband of Herodias. He is not the apostle Philip or Philip the deacon.',
  'de': 'Philippus I., Sohn Herodes’ des Großen und erster Ehemann der Herodias. Er ist nicht der Apostel Philippus und nicht der Diakon Philippus.',
  'fr': 'Philippe Ier, fils d’Hérode le Grand et premier mari d’Hérodiade. Ce n’est ni l’apôtre Philippe ni le diacre Philippe.',
  'zh': '大希律王的儿子腓力一世，希罗底的第一任丈夫。他与使徒腓力、执事腓利不是同一人。',
  'ja': '大王ヘロデの子フィリポ1世。ヘロデヤの最初の夫。使徒ピリポや執事ピリポとは別人である。',
  'es': 'Filipo I, hijo de Herodes el Grande y primer marido de Herodías. No es el apóstol Felipe ni el diácono Felipe.',
  'pt': 'Filipe I, filho de Herodes, o Grande, e primeiro marido de Herodias. Não é o apóstolo Filipe nem o diácono Filipe.',
  'it': 'Filippo I, figlio di Erode il Grande e primo marito di Erodiade. Non è l’apostolo Filippo né il diacono Filippo.',
  'id': 'Filipus I, anak Herodes Agung dan suami pertama Herodias. Ia bukan Rasul Filipus dan bukan Filipus sang diaken.'},
 'G5376I': {
  'en': 'Philip II, son of Herod the Great, tetrarch of Iturea, Trachonitis and Auranitis from 4 BC to AD 33/34.',
  'de': 'Philippus II., Sohn Herodes’ des Großen, Tetrarch von Ituräa, Trachonitis und Auranitis von 4 v. Chr. bis 33/34 n. Chr.',
  'fr': 'Philippe II, fils d’Hérode le Grand, tétrarque de l’Iturée, de la Trachonitide et de l’Auranitide de 4 av. J.-C. à 33/34 apr. J.-C.',
  'zh': '大希律王的儿子腓力二世，自公元前4年至公元33/34年任以土利亚、特拉可尼和奥兰尼提的分封王。',
  'ja': '大王ヘロデの子フィリポ2世。紀元前4年から紀元33/34年までイツリヤ・テラコニテ・アウラニティスの国主として治めた。',
  'es': 'Filipo II, hijo de Herodes el Grande, tetrarca de Iturea, Traconítide y Auranítide del 4 a. C. al 33/34 d. C.',
  'pt': 'Filipe II, filho de Herodes, o Grande, tetrarca da Itureia, Traconítide e Auranítide de 4 a.C. a 33/34 d.C.',
  'it': 'Filippo II, figlio di Erode il Grande, tetrarca di Iturea, Traconitide e Auranitide dal 4 a.C. al 33/34 d.C.',
  'id': 'Filipus II, anak Herodes Agung, raja wilayah Iturea, Trakhonitis, dan Auranitis dari 4 SM sampai 33/34 M.'},
 'G2266G': {
  'en': 'Granddaughter of Herod the Great and sister of Agrippa I. She married Philip I and then went to Antipas.',
  'de': 'Enkelin Herodes’ des Großen und Schwester Agrippas I. Sie war mit Philippus I. verheiratet und ging dann zu Antipas.',
  'fr': 'Petite-fille d’Hérode le Grand et sœur d’Agrippa Ier. Mariée à Philippe Ier, elle le quitta pour Antipas.',
  'zh': '大希律王的孙女，亚基帕一世的姐妹。她先嫁给腓力一世，后来归了安提帕。',
  'ja': '大王ヘロデの孫娘で、アグリッパ1世の姉妹。フィリポ1世と結婚したのち、アンティパスのもとへ行った。',
  'es': 'Nieta de Herodes el Grande y hermana de Agripa I. Se casó con Filipo I y después se fue con Antipas.',
  'pt': 'Neta de Herodes, o Grande, e irmã de Agripa I. Casou-se com Filipe I e depois foi viver com Antipas.',
  'it': 'Nipote di Erode il Grande e sorella di Agrippa I. Sposò Filippo I e poi passò ad Antipa.',
  'id': 'Cucu perempuan Herodes Agung dan saudari Agripa I. Ia menikah dengan Filipus I, lalu pergi kepada Antipas.'},
 'G0959': {
  'en': 'Daughter of Agrippa I and sister of Agrippa II. She was present when Paul made his defence.',
  'de': 'Tochter Agrippas I. und Schwester Agrippas II. Sie war bei der Verteidigungsrede des Paulus anwesend.',
  'fr': 'Fille d’Agrippa Ier et sœur d’Agrippa II. Elle était présente lorsque Paul présenta sa défense.',
  'zh': '亚基帕一世的女儿，亚基帕二世的姐妹。保罗申辩时她也在场。',
  'ja': 'アグリッパ1世の娘で、アグリッパ2世の姉妹。パウロが弁明した場に居合わせた。',
  'es': 'Hija de Agripa I y hermana de Agripa II. Estuvo presente cuando Pablo hizo su defensa.',
  'pt': 'Filha de Agripa I e irmã de Agripa II. Estava presente quando Paulo fez sua defesa.',
  'it': 'Figlia di Agrippa I e sorella di Agrippa II. Era presente quando Paolo pronunciò la sua difesa.',
  'id': 'Putri Agripa I dan saudari Agripa II. Ia hadir ketika Paulus menyampaikan pembelaannya.'},
 'G1409': {
  'en': 'Daughter of Agrippa I. She married the governor Felix and was with him when Paul spoke to him.',
  'de': 'Tochter Agrippas I. Sie heiratete den Statthalter Felix und war dabei, als Paulus zu ihm sprach.',
  'fr': 'Fille d’Agrippa Ier. Elle épousa le gouverneur Félix et se trouvait avec lui quand Paul lui parla.',
  'zh': '亚基帕一世的女儿，嫁给巡抚腓力斯。保罗对腓力斯讲道时，她也在场。',
  'ja': 'アグリッパ1世の娘。総督フェリクスと結婚し、パウロがフェリクスに語ったときその場にいた。',
  'es': 'Hija de Agripa I. Se casó con el gobernador Félix y estaba con él cuando Pablo le habló.',
  'pt': 'Filha de Agripa I. Casou-se com o governador Félix e estava com ele quando Paulo lhe falou.',
  'it': 'Figlia di Agrippa I. Sposò il governatore Felice ed era con lui quando Paolo gli parlò.',
  'id': 'Putri Agripa I. Ia menikah dengan Gubernur Feliks dan hadir ketika Paulus berbicara kepadanya.'},
}

# ---- 히브리서 구약 인용 설명: 한국어 원문 → {언어: 글} ----
XRN = {
 '히브리어는 "모든 신들아 그를 경배하라". 칠십인역이 "신들"을 "천사들"로 옮겼고 히브리서가 그 쪽을 인용했다. 신명기 32:43 칠십인역에도 같은 구절이 있다.': {
  'en': 'The Hebrew reads “worship him, all you gods”. The Septuagint rendered “gods” as “angels”, and Hebrews quotes that form. The Septuagint of Deuteronomy 32:43 has the same line.',
  'de': 'Im Hebräischen heißt es „betet ihn an, alle Götter“. Die Septuaginta gab „Götter“ mit „Engel“ wieder, und der Hebräerbrief zitiert diese Form. Auch die Septuaginta von Deuteronomium 32,43 hat diesen Satz.',
  'fr': 'L’hébreu porte « prosternez-vous devant lui, vous tous les dieux ». La Septante a rendu « dieux » par « anges », et l’épître aux Hébreux cite cette forme. La Septante de Deutéronome 32,43 a la même phrase.',
  'zh': '希伯来文作“诸神都当拜他”。七十士译本把“诸神”译作“天使”，希伯来书引用的是这一读法。七十士译本申命记32:43也有同样的句子。',
  'ja': 'ヘブライ語は「すべての神々よ、彼を拝め」。七十人訳は「神々」を「御使いたち」と訳し、ヘブル書はそちらを引用した。七十人訳の申命記32:43にも同じ句がある。',
  'es': 'El hebreo dice «adórenlo todos los dioses». La Septuaginta tradujo «dioses» por «ángeles», y Hebreos cita esa forma. La Septuaginta de Deuteronomio 32:43 tiene la misma frase.',
  'pt': 'O hebraico diz “adorem-no todos os deuses”. A Septuaginta traduziu “deuses” por “anjos”, e Hebreus cita essa forma. A Septuaginta de Deuteronômio 32:43 tem a mesma frase.',
  'it': 'L’ebraico dice «prostratevi davanti a lui, voi tutti gli dèi». La Settanta rese «dèi» con «angeli», e la lettera agli Ebrei cita questa forma. Anche la Settanta di Deuteronomio 32,43 ha la stessa frase.',
  'id': 'Bahasa Ibrani berbunyi “sujudlah kepada-Nya, hai semua allah”. Septuaginta menerjemahkan “allah” menjadi “malaikat”, dan Ibrani mengutip bentuk itu. Septuaginta Ulangan 32:43 juga memuat kalimat yang sama.'},
 '히브리어는 "바람을 자기 사자로 삼으시며"로도 읽힌다. 칠십인역은 "자기 천사들을 바람으로 삼으시고"로 읽어 주와 목적어가 뒤바뀐다.': {
  'en': 'The Hebrew can also be read “he makes the winds his messengers”. The Septuagint reads “he makes his angels winds”, so subject and object are swapped.',
  'de': 'Das Hebräische lässt sich auch lesen: „er macht die Winde zu seinen Boten“. Die Septuaginta liest „er macht seine Engel zu Winden“ – Subjekt und Objekt sind vertauscht.',
  'fr': 'L’hébreu peut aussi se lire « il fait des vents ses messagers ». La Septante lit « il fait de ses anges des vents » : sujet et complément sont inversés.',
  'zh': '希伯来文也可读作“以风为他的使者”。七十士译本读作“以他的使者为风”，主语和宾语颠倒了。',
  'ja': 'ヘブライ語は「風をご自分の使いとし」とも読める。七十人訳は「ご自分の御使いたちを風とし」と読み、主語と目的語が入れ替わる。',
  'es': 'El hebreo también puede leerse «hace de los vientos sus mensajeros». La Septuaginta lee «hace a sus ángeles vientos», con sujeto y objeto invertidos.',
  'pt': 'O hebraico também pode ser lido “faz dos ventos seus mensageiros”. A Septuaginta lê “faz de seus anjos ventos”, invertendo sujeito e objeto.',
  'it': 'L’ebraico si può leggere anche «fa dei venti i suoi messaggeri». La Settanta legge «fa dei suoi angeli dei venti»: soggetto e oggetto si scambiano.',
  'id': 'Bahasa Ibrani juga dapat dibaca “Ia menjadikan angin sebagai utusan-Nya”. Septuaginta membaca “Ia menjadikan malaikat-malaikat-Nya angin”, sehingga subjek dan objeknya tertukar.'},
 '칠십인역에는 히브리어에 없는 "주여"가 붙어 있다. 히브리서는 이 호칭을 근거로 이 구절을 아들에게 돌린다.': {
  'en': 'The Septuagint adds “Lord”, which is not in the Hebrew. Hebrews applies the verse to the Son on the strength of this address.',
  'de': 'Die Septuaginta fügt „Herr“ hinzu, das im Hebräischen fehlt. Der Hebräerbrief bezieht den Vers wegen dieser Anrede auf den Sohn.',
  'fr': 'La Septante ajoute « Seigneur », absent de l’hébreu. L’épître aux Hébreux s’appuie sur cette apostrophe pour appliquer le verset au Fils.',
  'zh': '七十士译本有希伯来文没有的“主啊”。希伯来书据这一称呼把这节经文归于子。',
  'ja': '七十人訳には、ヘブライ語にない「主よ」が付いている。ヘブル書はこの呼びかけを根拠に、この句を御子に当てはめる。',
  'es': 'La Septuaginta añade «Señor», que no está en el hebreo. Hebreos aplica el versículo al Hijo apoyándose en ese vocativo.',
  'pt': 'A Septuaginta acrescenta “Senhor”, que não está no hebraico. Hebreus aplica o versículo ao Filho com base nesse vocativo.',
  'it': 'La Settanta aggiunge «Signore», assente nell’ebraico. La lettera agli Ebrei applica il versetto al Figlio in forza di questa invocazione.',
  'id': 'Septuaginta menambahkan “Tuhan”, yang tidak ada dalam bahasa Ibrani. Ibrani menerapkan ayat ini kepada Anak berdasarkan sapaan itu.'},
 '히브리어는 "하나님보다 조금 못하게". 칠십인역이 "천사들보다 조금 못하게"로 옮겼고, 히브리서의 논증이 이 읽기에 기댄다.': {
  'en': 'The Hebrew reads “a little lower than God”. The Septuagint rendered it “a little lower than the angels”, and the argument of Hebrews rests on that reading.',
  'de': 'Im Hebräischen heißt es „wenig niedriger als Gott“. Die Septuaginta übersetzte „wenig niedriger als die Engel“, und die Beweisführung des Hebräerbriefs stützt sich auf diese Lesart.',
  'fr': 'L’hébreu porte « un peu inférieur à Dieu ». La Septante a traduit « un peu inférieur aux anges », et l’argument de l’épître aux Hébreux repose sur cette leçon.',
  'zh': '希伯来文作“比神微小一点”。七十士译本译作“比天使微小一点”，希伯来书的论证正依靠这一读法。',
  'ja': 'ヘブライ語は「神よりわずかに劣るものとし」。七十人訳は「御使いたちよりわずかに劣るものとし」と訳し、ヘブル書の論証はこの読みに拠っている。',
  'es': 'El hebreo dice «un poco menor que Dios». La Septuaginta tradujo «un poco menor que los ángeles», y el argumento de Hebreos se apoya en esa lectura.',
  'pt': 'O hebraico diz “pouco menor do que Deus”. A Septuaginta traduziu “pouco menor do que os anjos”, e o argumento de Hebreus se apoia nessa leitura.',
  'it': 'L’ebraico dice «di poco inferiore a Dio». La Settanta tradusse «di poco inferiore agli angeli», e l’argomentazione di Ebrei si fonda su questa lettura.',
  'id': 'Bahasa Ibrani berbunyi “sedikit lebih rendah daripada Allah”. Septuaginta menerjemahkannya “sedikit lebih rendah daripada malaikat”, dan argumen Ibrani bertumpu pada bacaan itu.'},
 '칠십인역은 "사십 년 동안"을 앞 문장에 붙여 "내 행사를 보았다"와 이었다. 히브리서가 그대로 따른다.': {
  'en': 'The Septuagint attaches “forty years” to the preceding clause, joining it to “saw my works”. Hebrews follows it.',
  'de': 'Die Septuaginta zieht „vierzig Jahre“ zum vorigen Satz und verbindet es mit „sahen meine Werke“. Der Hebräerbrief folgt ihr.',
  'fr': 'La Septante rattache « quarante ans » à la proposition précédente, en le liant à « virent mes œuvres ». L’épître aux Hébreux la suit.',
  'zh': '七十士译本把“四十年”接在前一句，与“看见我的作为”连在一起。希伯来书照样跟从。',
  'ja': '七十人訳は「四十年の間」を前の文に付け、「わたしのわざを見た」とつないだ。ヘブル書もそのとおりに従う。',
  'es': 'La Septuaginta une «cuarenta años» a la frase anterior, junto a «vieron mis obras». Hebreos la sigue.',
  'pt': 'A Septuaginta liga “quarenta anos” à frase anterior, junto a “viram as minhas obras”. Hebreus a segue.',
  'it': 'La Settanta collega «quarant’anni» alla frase precedente, unendolo a «videro le mie opere». La lettera agli Ebrei la segue.',
  'id': 'Septuaginta menggabungkan “empat puluh tahun” ke kalimat sebelumnya, menyambungkannya dengan “melihat perbuatan-perbuatan-Ku”. Ibrani mengikutinya.'},
 '신약에서 가장 긴 구약 인용이다. 칠십인역을 따라 "내가 그들을 돌아보지 아니하였노라"로 읽는다(히브리어는 "내가 그들의 남편이 되었어도").': {
  'en': 'The longest Old Testament quotation in the New Testament. Following the Septuagint, it reads “I disregarded them” (the Hebrew has “though I was a husband to them”).',
  'de': 'Das längste alttestamentliche Zitat im Neuen Testament. Es folgt der Septuaginta und liest „ich kümmerte mich nicht um sie“ (das Hebräische hat „obwohl ich ihr Ehemann war“).',
  'fr': 'La plus longue citation de l’Ancien Testament dans le Nouveau. Suivant la Septante, elle lit « je les ai délaissés » (l’hébreu a « bien que je fusse leur époux »).',
  'zh': '新约中最长的旧约引文。按七十士译本读作“我就不理他们”（希伯来文作“虽然我作他们的丈夫”）。',
  'ja': '新約で最も長い旧約の引用。七十人訳に従って「わたしは彼らを顧みなかった」と読む（ヘブライ語は「わたしは彼らの夫であったのに」）。',
  'es': 'La cita más larga del Antiguo Testamento en el Nuevo. Sigue la Septuaginta y lee «yo me desentendí de ellos» (el hebreo dice «aunque yo fui su marido»).',
  'pt': 'A mais longa citação do Antigo Testamento no Novo. Segue a Septuaginta e lê “eu não me importei com eles” (o hebraico diz “embora eu fosse o marido deles”).',
  'it': 'La più lunga citazione dell’Antico Testamento nel Nuovo. Segue la Settanta e legge «non mi sono più curato di loro» (l’ebraico ha «benché io fossi il loro sposo»).',
  'id': 'Kutipan Perjanjian Lama terpanjang dalam Perjanjian Baru. Mengikuti Septuaginta, bunyinya “Aku tidak lagi memedulikan mereka” (bahasa Ibrani: “walaupun Aku suami mereka”).'},
 '히브리어는 "내 귀를 통하여 주셨으며", 칠십인역은 "내게 몸을 예비하셨도다". 히브리서 10:5-10의 논증 전체가 칠십인역 읽기에 기댄다.': {
  'en': 'The Hebrew has “you have opened my ears”, the Septuagint “a body you have prepared for me”. The whole argument of Hebrews 10:5–10 rests on the Septuagint reading.',
  'de': 'Im Hebräischen steht „Ohren hast du mir aufgetan“, in der Septuaginta „einen Leib hast du mir bereitet“. Die ganze Beweisführung von Hebräer 10,5–10 stützt sich auf die Septuaginta.',
  'fr': 'L’hébreu a « tu m’as ouvert les oreilles », la Septante « tu m’as formé un corps ». Tout l’argument d’Hébreux 10,5-10 repose sur la leçon de la Septante.',
  'zh': '希伯来文作“你已开通我的耳朵”，七十士译本作“你曾给我预备了身体”。希伯来书10:5-10的整个论证都依靠七十士译本的读法。',
  'ja': 'ヘブライ語は「あなたはわたしの耳を開かれた」、七十人訳は「わたしのために体を備えてくださった」。ヘブル書10:5-10の論証全体が七十人訳の読みに拠っている。',
  'es': 'El hebreo dice «me has abierto los oídos»; la Septuaginta, «me preparaste un cuerpo». Todo el argumento de Hebreos 10:5-10 se apoya en la lectura de la Septuaginta.',
  'pt': 'O hebraico diz “abriste os meus ouvidos”; a Septuaginta, “um corpo me preparaste”. Todo o argumento de Hebreus 10:5-10 se apoia na leitura da Septuaginta.',
  'it': 'L’ebraico ha «mi hai aperto gli orecchi», la Settanta «mi hai preparato un corpo». Tutta l’argomentazione di Ebrei 10,5-10 si fonda sulla lettura della Settanta.',
  'id': 'Bahasa Ibrani berbunyi “Engkau telah membuka telingaku”, Septuaginta “Engkau telah menyediakan tubuh bagiku”. Seluruh argumen Ibrani 10:5-10 bertumpu pada bacaan Septuaginta.'},
 '8:8-12에서 인용한 예레미야를 줄여 다시 인용한다.': {
  'en': 'Quotes again, in shortened form, the passage of Jeremiah cited in 8:8–12.',
  'de': 'Zitiert die in 8,8–12 angeführte Jeremia-Stelle noch einmal in gekürzter Form.',
  'fr': 'Cite à nouveau, sous forme abrégée, le passage de Jérémie déjà cité en 8,8-12.',
  'zh': '把8:8-12引用过的耶利米书缩短后再次引用。',
  'ja': '8:8-12で引用したエレミヤ書を、短くしてもう一度引用する。',
  'es': 'Vuelve a citar, abreviado, el pasaje de Jeremías citado en 8:8-12.',
  'pt': 'Cita de novo, de forma abreviada, a passagem de Jeremias citada em 8:8-12.',
  'it': 'Cita di nuovo, in forma abbreviata, il passo di Geremia già citato in 8,8-12.',
  'id': 'Mengutip lagi, secara ringkas, nas Yeremia yang dikutip di 8:8-12.'},
 '"원수 갚는 것이 내게 있으니"는 히브리어와 칠십인역이 다른데, 히브리서는 로마서 12:19와 같은 꼴로 인용한다.': {
  'en': '“Vengeance is mine” differs between the Hebrew and the Septuagint; Hebrews quotes it in the same form as Romans 12:19.',
  'de': '„Die Rache ist mein“ lautet im Hebräischen und in der Septuaginta verschieden; der Hebräerbrief zitiert es in derselben Form wie Römer 12,19.',
  'fr': '« À moi la vengeance » diffère entre l’hébreu et la Septante ; l’épître aux Hébreux le cite sous la même forme que Romains 12,19.',
  'zh': '“伸冤在我”一句，希伯来文和七十士译本不同；希伯来书的引用与罗马书12:19的形式相同。',
  'ja': '「復讐はわたしのすること」は、ヘブライ語と七十人訳で異なる。ヘブル書はローマ12:19と同じ形で引用する。',
  'es': '«Mía es la venganza» difiere entre el hebreo y la Septuaginta; Hebreos lo cita en la misma forma que Romanos 12:19.',
  'pt': '“Minha é a vingança” difere entre o hebraico e a Septuaginta; Hebreus o cita na mesma forma que Romanos 12:19.',
  'it': '«Mia è la vendetta» è diverso nell’ebraico e nella Settanta; la lettera agli Ebrei lo cita nella stessa forma di Romani 12,19.',
  'id': '“Pembalasan adalah hak-Ku” berbeda antara bahasa Ibrani dan Septuaginta; Ibrani mengutipnya dalam bentuk yang sama dengan Roma 12:19.'},
 '칠십인역은 두 행의 차례를 바꾸어 "뒤로 물러가면"을 앞에 둔다. 히브리서가 그 차례를 따른다.': {
  'en': 'The Septuagint reverses the order of the two lines, putting “if he draws back” first. Hebrews follows that order.',
  'de': 'Die Septuaginta vertauscht die beiden Zeilen und stellt „wenn er zurückweicht“ voran. Der Hebräerbrief folgt dieser Reihenfolge.',
  'fr': 'La Septante inverse l’ordre des deux lignes et place « s’il se retire » en premier. L’épître aux Hébreux suit cet ordre.',
  'zh': '七十士译本调换了两行的次序，把“若退后”放在前面。希伯来书依照这个次序。',
  'ja': '七十人訳は二行の順序を入れ替え、「もし退くなら」を前に置く。ヘブル書はその順序に従う。',
  'es': 'La Septuaginta invierte el orden de los dos versos y pone primero «si retrocede». Hebreos sigue ese orden.',
  'pt': 'A Septuaginta inverte a ordem das duas linhas e põe primeiro “se recuar”. Hebreus segue essa ordem.',
  'it': 'La Settanta inverte l’ordine delle due righe e mette per prima «se si tira indietro». La lettera agli Ebrei segue quest’ordine.',
  'id': 'Septuaginta membalik urutan kedua baris dan menaruh “jika ia mundur” lebih dahulu. Ibrani mengikuti urutan itu.'},
 '출애굽기의 명령을 줄여 옮겼다.': {
  'en': 'A shortened rendering of the command in Exodus.',
  'de': 'Das Gebot aus Exodus in verkürzter Form.',
  'fr': 'Reprend sous forme abrégée le commandement de l’Exode.',
  'zh': '把出埃及记的命令缩短转述。',
  'ja': '出エジプト記の命令を短くして伝えている。',
  'es': 'Recoge abreviado el mandato del Éxodo.',
  'pt': 'Retoma de forma abreviada a ordem do Êxodo.',
  'it': 'Riprende in forma abbreviata il comando dell’Esodo.',
  'id': 'Perintah dalam Keluaran dikutip secara ringkas.'},
 '모세의 말을 그대로 옮기지 않고 뜻을 가져왔다. 칠십인역 신명기 9:19의 "내가 두렵다"를 따른다.': {
  'en': 'Not a word-for-word quotation of Moses but its sense, following “I am afraid” in the Septuagint of Deuteronomy 9:19.',
  'de': 'Kein wörtliches Zitat des Mose, sondern dem Sinn nach; es folgt „ich fürchte mich“ aus der Septuaginta von Deuteronomium 9,19.',
  'fr': 'Ce n’est pas une citation littérale de Moïse mais son sens ; elle suit « je suis effrayé » de la Septante de Deutéronome 9,19.',
  'zh': '不是逐字引用摩西的话，而是取其意，依照七十士译本申命记9:19的“我甚恐惧”。',
  'ja': 'モーセの言葉をそのまま引くのではなく意味を取ったもの。七十人訳申命記9:19の「わたしは恐れる」に従う。',
  'es': 'No cita palabra por palabra a Moisés, sino su sentido; sigue el «tengo miedo» de la Septuaginta de Deuteronomio 9:19.',
  'pt': 'Não cita Moisés palavra por palavra, mas o sentido; segue o “tenho medo” da Septuaginta de Deuteronômio 9:19.',
  'it': 'Non cita Mosè alla lettera, ma ne riprende il senso; segue il «ho paura» della Settanta di Deuteronomio 9,19.',
  'id': 'Bukan kutipan kata demi kata dari Musa melainkan maknanya, mengikuti “aku takut” dalam Septuaginta Ulangan 9:19.'},
 '칠십인역을 줄여 "땅만 아니라 하늘도"로 옮겼다.': {
  'en': 'A shortened form of the Septuagint: “not only the earth but also the heaven”.',
  'de': 'Verkürzt nach der Septuaginta: „nicht allein die Erde, sondern auch den Himmel“.',
  'fr': 'Forme abrégée de la Septante : « non seulement la terre, mais aussi le ciel ».',
  'zh': '把七十士译本缩短为“不但震动地，还要震动天”。',
  'ja': '七十人訳を短くして「地だけでなく天も」とした。',
  'es': 'Forma abreviada de la Septuaginta: «no solo la tierra, sino también el cielo».',
  'pt': 'Forma abreviada da Septuaginta: “não só a terra, mas também o céu”.',
  'it': 'Forma abbreviata della Settanta: «non solo la terra, ma anche il cielo».',
  'id': 'Bentuk ringkas dari Septuaginta: “bukan hanya bumi, melainkan juga langit”.'},
 '칠십인역은 "주는 나를 돕는 자시니"로 읽는다(히브리어는 "여호와는 내 편이시라").': {
  'en': 'The Septuagint reads “the Lord is my helper” (the Hebrew has “the LORD is on my side”).',
  'de': 'Die Septuaginta liest „der Herr ist mein Helfer“ (das Hebräische hat „der HERR ist für mich“).',
  'fr': 'La Septante lit « le Seigneur est mon secours » (l’hébreu a « l’Éternel est pour moi »).',
  'zh': '七十士译本读作“主是帮助我的”（希伯来文作“耶和华站在我这边”）。',
  'ja': '七十人訳は「主はわたしを助ける方」と読む（ヘブライ語は「主はわたしの味方」）。',
  'es': 'La Septuaginta lee «el Señor es mi ayudador» (el hebreo dice «el SEÑOR está conmigo»).',
  'pt': 'A Septuaginta lê “o Senhor é o meu ajudador” (o hebraico diz “o SENHOR está comigo”).',
  'it': 'La Settanta legge «il Signore è il mio aiuto» (l’ebraico ha «il SIGNORE è per me»).',
  'id': 'Septuaginta membaca “Tuhan adalah penolongku” (bahasa Ibrani: “TUHAN di pihakku”).'},
}


# ---- 도감 ----
TXD = {
'성막':("The portable sanctuary where Israel worshipped in the wilderness. Its other name, the tent of meeting, means the place where God meets his people.","Das tragbare Heiligtum, in dem Israel in der Wüste Gott anbetete. Sein anderer Name, Stiftshütte bzw. Zelt der Begegnung, bedeutet: der Ort, an dem Gott seinem Volk begegnet.","Le sanctuaire portatif où Israël rendait le culte dans le désert. Son autre nom, la tente de la rencontre, signifie le lieu où Dieu rencontre son peuple.","以色列人在旷野敬拜的可移动的圣所。它的另一个名字“会幕”，意思是神与百姓相会之处。","イスラエルが荒野で礼拝した移動式の聖所。別名の「会見の幕屋」は、神が民と会われる所という意味をもつ。","El santuario portátil donde Israel adoraba en el desierto. Su otro nombre, tienda del encuentro, significa el lugar donde Dios se encuentra con su pueblo.","O santuário portátil onde Israel adorava no deserto. Seu outro nome, tenda do encontro, significa o lugar onde Deus se encontra com o seu povo.","Il santuario portatile in cui Israele adorava nel deserto. L’altro nome, tenda del convegno, significa il luogo dove Dio incontra il suo popolo.","Tempat kudus yang dapat dipindahkan, tempat Israel beribadah di padang gurun. Nama lainnya, Kemah Pertemuan, berarti tempat Allah bertemu umat-Nya."),
'회막문':("The entrance to the tent of meeting, often named as the place where a worshipper brought and presented an offering.","Der Eingang zum Zelt der Begegnung; oft genannt als der Ort, an dem man seine Opfergabe darbrachte.","L’entrée de la tente de la rencontre, souvent mentionnée comme le lieu où l’on présentait son offrande.","会幕的入口，常被提到是献祭的人献上祭物的地方。","会見の幕屋の入口。ささげ物を携えて来た人がそれをささげる場所としてよく言及される。","La entrada de la tienda del encuentro, mencionada a menudo como el lugar donde se presentaba la ofrenda.","A entrada da tenda do encontro, muitas vezes citada como o lugar onde se apresentava a oferta.","L’ingresso della tenda del convegno, spesso indicato come il luogo dove si presentava l’offerta.","Pintu masuk Kemah Pertemuan, sering disebut sebagai tempat orang mempersembahkan korbannya."),
'성소':("The room inside the tabernacle in front of the Most Holy Place, where the lampstand and the table for the bread stood. “Sanctuary” can also mean the whole holy place.","Der Raum im Heiligtum vor dem Allerheiligsten, in dem Leuchter und Schaubrottisch standen. „Heiligtum“ kann auch den ganzen heiligen Ort bezeichnen.","La pièce du tabernacle située devant le lieu très saint, où se trouvaient le chandelier et la table des pains. « Sanctuaire » peut aussi désigner tout le lieu saint.","会幕内、至圣所前面的房间，灯台和摆饼的桌子放在这里。“圣所”有时也指整个圣地。","幕屋の中で至聖所の前にある部屋。燭台とパンを置く机がここにあった。「聖所」は聖なる場所全体を指すこともある。","La sala del tabernáculo delante del Lugar Santísimo, donde estaban el candelabro y la mesa de los panes. «Santuario» también puede referirse a todo el lugar santo.","A sala do tabernáculo diante do Santo dos Santos, onde ficavam o candelabro e a mesa dos pães. “Santuário” também pode indicar todo o lugar santo.","La stanza del tabernacolo davanti al Santo dei Santi, dove stavano il candelabro e la tavola dei pani. «Santuario» può indicare anche l’intero luogo santo.","Ruangan di dalam Kemah Suci di depan Ruang Mahakudus, tempat kaki dian dan meja roti. “Tempat kudus” juga dapat berarti seluruh tempat yang kudus."),
'지성소':("The most holy room behind the veil, where the ark of the covenant and its cover, the mercy seat, were kept.","Der allerheiligste Raum hinter dem Vorhang; dort standen die Bundeslade und ihre Deckplatte, der Gnadenthron.","La pièce la plus sainte, derrière le voile, où se trouvaient l’arche de l’alliance et son couvercle, le propitiatoire.","幔子里面最神圣的房间，放着约柜和它的盖子施恩座。","垂れ幕の内側にある最も聖なる部屋。契約の箱とそのふたである贖いのふたが置かれた。","La sala más santa, tras el velo, donde estaban el arca del pacto y su tapa, el propiciatorio.","A sala mais santa, atrás do véu, onde ficavam a arca da aliança e sua tampa, o propiciatório.","La stanza più santa, dietro il velo, dove si trovavano l’arca dell’alleanza e il suo coperchio, il propiziatorio.","Ruangan paling kudus di balik tabir, tempat tabut perjanjian dan tutupnya, tutup pendamaian."),
'궤':("A box for holding things; its use depends on the context, as with the chest for collecting offerings in Joash’s day. The chest that held the tablets of the covenant is called the ark of the covenant, or the ark of the testimony when the tablets inside are stressed.","Ein Kasten zum Aufbewahren; seine Verwendung hängt vom Zusammenhang ab, etwa der Kasten für die Gaben zur Zeit des Joasch. Die Truhe mit den Bundestafeln heißt Bundeslade, oder Lade des Zeugnisses, wenn die Tafeln darin betont werden.","Un coffre pour ranger des objets ; son usage dépend du contexte, comme le coffre des offrandes au temps de Joas. Le coffre contenant les tables de l’alliance s’appelle l’arche de l’alliance, ou l’arche du témoignage quand on souligne les tables qu’elle renferme.","装东西的箱子，用途随上下文而不同，如约阿施时收集奉献的柜子。存放约版的称为“约柜”，强调里面的法版时称为“法柜”。","物を入れる箱。ヨアシュの時に献金を集めた箱のように、用途は文脈によって異なる。契約の板を納めた箱は「契約の箱」、中のあかしの板を強調するときは「あかしの箱」と呼ぶ。","Una caja para guardar cosas; su uso depende del contexto, como el arca para recoger las ofrendas en tiempos de Joás. La que guardaba las tablas del pacto se llama arca del pacto, o arca del testimonio cuando se destacan las tablas que contenía.","Uma caixa para guardar coisas; o uso depende do contexto, como o cofre das ofertas no tempo de Joás. A que guardava as tábuas da aliança chama-se arca da aliança, ou arca do testemunho quando se destacam as tábuas dentro dela.","Una cassa per custodire oggetti; l’uso dipende dal contesto, come la cassa delle offerte ai tempi di Ioas. Quella che custodiva le tavole dell’alleanza si chiama arca dell’alleanza, o arca della testimonianza quando si sottolineano le tavole al suo interno.","Peti untuk menyimpan barang; kegunaannya bergantung pada konteks, seperti peti untuk mengumpulkan persembahan pada zaman Yoas. Peti tempat loh-loh perjanjian disebut tabut perjanjian, atau tabut hukum bila yang ditekankan loh di dalamnya."),
'속죄소':("The gold cover placed on the ark of the covenant. On the Day of Atonement the high priest sprinkled blood on it and before it.","Die goldene Deckplatte auf der Bundeslade. Am Versöhnungstag sprengte der Hohepriester Blut darauf und davor.","Le couvercle d’or posé sur l’arche de l’alliance. Au jour des expiations, le grand prêtre aspergeait de sang le dessus et le devant.","放在约柜上的金盖。赎罪日，大祭司把血弹在上面和前面。","契約の箱の上に置いた金のふた。贖罪の日に大祭司がその上と前に血を振りかけた。","La cubierta de oro colocada sobre el arca del pacto. En el Día de la Expiación el sumo sacerdote rociaba sangre sobre ella y delante de ella.","A tampa de ouro colocada sobre a arca da aliança. No Dia da Expiação o sumo sacerdote aspergia sangue sobre ela e diante dela.","Il coperchio d’oro posto sull’arca dell’alleanza. Nel giorno dell’espiazione il sommo sacerdote vi aspergeva il sangue sopra e davanti.","Tutup emas yang diletakkan di atas tabut perjanjian. Pada Hari Pendamaian imam besar memercikkan darah di atas dan di depannya."),
'물두멍':("A large basin where the priests washed their hands and feet, set between the tent of meeting and the altar of burnt offering.","Ein großes Becken, in dem die Priester Hände und Füße wuschen; es stand zwischen dem Zelt der Begegnung und dem Brandopferaltar.","Une grande cuve où les prêtres se lavaient les mains et les pieds, placée entre la tente de la rencontre et l’autel des holocaustes.","祭司洗手洗脚用的大盆，放在会幕和燔祭坛之间。","祭司が手と足を洗う大きな洗盤。会見の幕屋と全焼のいけにえの祭壇の間に置いた。","Un gran lavabo donde los sacerdotes se lavaban manos y pies, situado entre la tienda del encuentro y el altar del holocausto.","Uma grande bacia onde os sacerdotes lavavam as mãos e os pés, posta entre a tenda do encontro e o altar do holocausto.","Una grande conca in cui i sacerdoti si lavavano mani e piedi, posta tra la tenda del convegno e l’altare degli olocausti.","Bejana besar tempat para imam membasuh tangan dan kaki, diletakkan di antara Kemah Pertemuan dan mezbah korban bakaran."),
'다윗성':("The stronghold of Zion that David captured and made his home. David brought the ark of the covenant there and placed it in the tent he had prepared.","Die Burg Zion, die David einnahm und zu seinem Wohnsitz machte. Er brachte die Bundeslade dorthin und stellte sie in das Zelt, das er bereitet hatte.","La forteresse de Sion que David prit et dont il fit sa demeure. Il y fit monter l’arche de l’alliance et la plaça dans la tente qu’il avait préparée.","大卫攻取并居住的锡安的保障。大卫把约柜运到这里，安放在预备好的帐幕里。","ダビデが攻め取って住まいとしたシオンの要害。ダビデは契約の箱をここへ運び、用意した天幕の中に置いた。","La fortaleza de Sion que David conquistó e hizo su morada. Allí llevó el arca del pacto y la puso en la tienda que había preparado.","A fortaleza de Sião que Davi conquistou e fez sua morada. Ali levou a arca da aliança e a pôs na tenda que havia preparado.","La rocca di Sion che Davide conquistò e fece sua dimora. Vi portò l’arca dell’alleanza e la pose nella tenda che aveva preparato.","Kubu Sion yang direbut Daud dan dijadikan kediamannya. Daud memindahkan tabut perjanjian ke sana dan menaruhnya di dalam kemah yang telah disiapkannya."),
'성전':("The temple Solomon built in Jerusalem. The priests carried the ark of the covenant up from the City of David and set it in the inner sanctuary.","Der Tempel, den Salomo in Jerusalem baute. Die Priester trugen die Bundeslade aus der Stadt Davids herauf und stellten sie ins Innerste.","Le temple que Salomon bâtit à Jérusalem. Les prêtres y transportèrent l’arche de l’alliance depuis la cité de David et la placèrent dans le sanctuaire intérieur.","所罗门在耶路撒冷建造的圣殿。祭司们从大卫城把约柜抬来，安放在内殿。","ソロモンがエルサレムに建てた神殿。祭司たちがダビデの町から契約の箱をかついで来て、奥の間に置いた。","El templo que Salomón edificó en Jerusalén. Los sacerdotes subieron el arca del pacto desde la ciudad de David y la colocaron en el lugar interior.","O templo que Salomão edificou em Jerusalém. Os sacerdotes levaram a arca da aliança da cidade de Davi e a puseram no santuário interior.","Il tempio che Salomone costruì a Gerusalemme. I sacerdoti vi portarono l’arca dell’alleanza dalla città di Davide e la posero nel santuario interno.","Bait Allah yang dibangun Salomo di Yerusalem. Para imam mengangkut tabut perjanjian dari Kota Daud dan menempatkannya di ruang dalam."),
'제단':("A table for offerings. The altar of burnt offering in the tabernacle court and the incense altar inside the holy place differ in use and position.","Ein Altar für Opfer. Der Brandopferaltar im Vorhof und der Räucheraltar im Heiligtum unterscheiden sich in Gebrauch und Standort.","Un autel pour les offrandes. L’autel des holocaustes, dans le parvis, et l’autel des parfums, dans le lieu saint, diffèrent par leur usage et leur place.","献祭的坛。会幕院子里的燔祭坛和圣所里烧香的香坛，用途和位置都不同。","いけにえをささげる祭壇。幕屋の庭の全焼のいけにえの祭壇と、聖所で香をたいた香の祭壇は、用途も位置も異なる。","Una mesa para las ofrendas. El altar del holocausto, en el atrio, y el altar del incienso, dentro del lugar santo, difieren en uso y lugar.","Uma mesa para as ofertas. O altar do holocausto, no átrio, e o altar do incenso, dentro do lugar santo, diferem em uso e posição.","Una tavola per le offerte. L’altare degli olocausti, nel cortile, e l’altare dei profumi, nel luogo santo, differiscono per uso e posizione.","Meja untuk persembahan. Mezbah korban bakaran di pelataran dan mezbah ukupan di dalam tempat kudus berbeda kegunaan dan letaknya."),
'진설병':("The twelve loaves set out on the table before God, replaced with fresh bread every Sabbath.","Die zwölf Brote, die auf dem Tisch vor Gott aufgelegt und jeden Sabbat durch frische ersetzt wurden.","Les douze pains disposés sur la table devant Dieu, remplacés par des pains frais chaque sabbat.","摆在神面前桌子上的十二个饼，每个安息日换上新饼。","神の前の机に並べておいた十二個のパン。安息日ごとに新しいパンに取り替えた。","Los doce panes puestos sobre la mesa delante de Dios, cambiados por panes frescos cada sábado.","Os doze pães postos sobre a mesa diante de Deus, trocados por pães frescos a cada sábado.","I dodici pani posti sulla tavola davanti a Dio, sostituiti ogni sabato con pani freschi.","Dua belas roti yang diatur di atas meja di hadapan Allah, diganti dengan roti baru setiap hari Sabat."),
'대제사장':("The priest who represented the others. On the Day of Atonement he entered the Most Holy Place to make atonement for the people.","Der Priester, der die übrigen vertrat. Am Versöhnungstag ging er ins Allerheiligste, um für das Volk Sühne zu erwirken.","Le prêtre qui représentait les autres. Au jour des expiations, il entrait dans le lieu très saint pour faire l’expiation pour le peuple.","代表众祭司的人。赎罪日他进入至圣所，为百姓行赎罪的礼。","祭司たちを代表する人。贖罪の日には民のために至聖所に入り、贖いの儀式を担った。","El sacerdote que representaba a los demás. En el Día de la Expiación entraba en el Lugar Santísimo para hacer expiación por el pueblo.","O sacerdote que representava os demais. No Dia da Expiação entrava no Santo dos Santos para fazer expiação pelo povo.","Il sacerdote che rappresentava gli altri. Nel giorno dell’espiazione entrava nel Santo dei Santi per compiere l’espiazione per il popolo.","Imam yang mewakili imam-imam lain. Pada Hari Pendamaian ia masuk ke Ruang Mahakudus untuk mengadakan pendamaian bagi umat."),
'에봇':("A garment in Aaron’s priestly dress, worn over the shoulders and joined to the breastpiece. The text also mentions a linen ephod.","Ein Gewand der priesterlichen Kleidung Aarons, über den Schultern getragen und mit der Brusttasche verbunden. Der Text nennt auch einen leinenen Ephod.","Un vêtement de l’habit sacerdotal d’Aaron, porté sur les épaules et relié au pectoral. Le texte mentionne aussi un éphod de lin.","亚伦祭司服中披在肩上、连着胸牌的衣服。经文中也提到细麻布的以弗得。","アロンの祭司の装束で、肩にかけて胸当てとつなぐ衣。本文には亜麻布のエポデも出てくる。","Una prenda del atuendo sacerdotal de Aarón, llevada sobre los hombros y unida al pectoral. El texto menciona también un efod de lino.","Uma veste do traje sacerdotal de Arão, usada sobre os ombros e ligada ao peitoral. O texto menciona também um éfode de linho.","Un indumento dell’abito sacerdotale di Aronne, portato sulle spalle e unito al pettorale. Il testo menziona anche un efod di lino.","Pakaian dalam busana keimaman Harun yang dikenakan di bahu dan disambungkan dengan tutup dada. Teks juga menyebut efod dari kain lenan."),
'세마포':("Fine cloth woven from flax thread, used for the priests’ garments and the curtains of the tabernacle.","Feines Gewebe aus Flachsfasern, verwendet für die Priestergewänder und die Teppiche des Heiligtums.","Fine étoffe tissée de fil de lin, servant aux vêtements des prêtres et aux tentures du tabernacle.","用亚麻线织成的细布，用来做祭司的衣服和会幕的幔子。","亜麻の糸で織った上等の布。祭司の衣や幕屋の幕を作るのに用いられた。","Tela fina tejida con hilo de lino, usada para las vestiduras de los sacerdotes y las cortinas del tabernáculo.","Tecido fino feito de fio de linho, usado para as vestes dos sacerdotes e as cortinas do tabernáculo.","Tessuto fine di filo di lino, usato per le vesti dei sacerdoti e i teli del tabernacolo.","Kain halus tenunan benang rami, dipakai untuk pakaian imam dan tirai Kemah Suci."),
'비파':("A stringed instrument. In the Psalms it appears alongside the harp; scholars differ on the exact shape of the ancient Israelite instrument.","Ein Saiteninstrument. In den Psalmen erscheint es neben der Harfe; über die genaue Form des altisraelitischen Instruments gibt es verschiedene Ansichten.","Un instrument à cordes. Dans les Psaumes, il apparaît à côté de la harpe ; la forme exacte de l’instrument de l’ancien Israël est discutée.","弹弦的乐器，在诗篇中与琴并列出现。古代以色列这种乐器的确切形状有多种看法。","弦を鳴らして演奏する楽器。詩篇では竪琴と並んで出てくる。古代イスラエルのこの楽器の正確な形には諸説ある。","Un instrumento de cuerda. En los Salmos aparece junto al arpa; hay diversas opiniones sobre la forma exacta del instrumento del antiguo Israel.","Um instrumento de cordas. Nos Salmos aparece ao lado da harpa; há várias opiniões sobre a forma exata do instrumento do antigo Israel.","Uno strumento a corde. Nei Salmi compare accanto all’arpa; sulla forma esatta dello strumento dell’antico Israele ci sono opinioni diverse.","Alat musik petik. Dalam Mazmur ia muncul berdampingan dengan kecapi; bentuk persisnya pada Israel kuno masih diperdebatkan."),
'만나':("The food the Israelites gathered every morning in the wilderness. Each person’s share was one omer a day.","Die Speise, die die Israeliten in der Wüste jeden Morgen sammelten. Jedem stand täglich ein Gomer zu.","La nourriture que les Israélites ramassaient chaque matin dans le désert. La part de chacun était d’un omer par jour.","以色列人在旷野每天早晨收取的食物。每人每天一俄梅珥。","イスラエルの民が荒野で毎朝集めて食べた食物。一人分は一日一オメルだった。","El alimento que los israelitas recogían cada mañana en el desierto. A cada persona le correspondía un gomer al día.","O alimento que os israelitas recolhiam toda manhã no deserto. A porção de cada pessoa era um ômer por dia.","Il cibo che gli Israeliti raccoglievano ogni mattina nel deserto. La parte di ciascuno era un omer al giorno.","Makanan yang dikumpulkan orang Israel setiap pagi di padang gurun. Bagian tiap orang satu gomer sehari."),
'무교':("Bread made without leaven, so it does not rise. In the Exodus story it is the food of the hurried departure from Egypt.","Brot ohne Sauerteig, das nicht aufgeht. In der Auszugsgeschichte ist es die Speise des eiligen Aufbruchs aus Ägypten.","Pain sans levain, qui ne lève pas. Dans le récit de l’Exode, c’est la nourriture du départ précipité d’Égypte.","不放酵、不发起的饼。出埃及的故事中，它是匆忙离开埃及时的食物。","パン種を入れずにふくらませないパン。出エジプトの物語では、急いでエジプトを出るときの食物として出てくる。","Pan hecho sin levadura, que no sube. En el relato del Éxodo es el alimento de la salida apresurada de Egipto.","Pão feito sem fermento, que não cresce. Na narrativa do Êxodo é o alimento da saída apressada do Egito.","Pane fatto senza lievito, che non cresce. Nel racconto dell’Esodo è il cibo della partenza affrettata dall’Egitto.","Roti tanpa ragi yang tidak mengembang. Dalam kisah Keluaran, roti ini menjadi makanan saat bergegas keluar dari Mesir."),
'초막':("A temporary shelter made of branches. At the Feast of Booths people stayed in such shelters to remember life in the wilderness.","Eine vorläufige Hütte aus Zweigen. Am Laubhüttenfest wohnte man in solchen Hütten, um sich an das Leben in der Wüste zu erinnern.","Un abri provisoire fait de branchages. À la fête des Tentes (des Cabanes), on y demeurait pour se souvenir de la vie au désert.","用树枝等搭成的临时住处。住棚节时人们住在其中，记念旷野的生活。","木の枝などで作った仮の住まい。仮庵の祭りにはこうした住まいで過ごし、荒野の生活を記念した。","Un refugio provisional hecho de ramas. En la fiesta de los Tabernáculos se habitaba en ellos para recordar la vida en el desierto.","Um abrigo provisório feito de ramos. Na festa dos Tabernáculos moravam neles para lembrar a vida no deserto.","Un riparo provvisorio fatto di rami. Nella festa delle Capanne vi si abitava per ricordare la vita nel deserto.","Tempat tinggal sementara dari ranting dan dahan. Pada Hari Raya Pondok Daun orang tinggal di dalamnya untuk mengingat kehidupan di padang gurun."),
'역청':("A sticky substance spread on to keep water out. It was used to seal the papyrus basket that held the baby Moses.","Eine klebrige Masse, die aufgestrichen wird, um Wasser abzuhalten. Damit wurde das Binsenkästchen des kleinen Mose abgedichtet.","Une matière gluante enduite pour empêcher l’eau d’entrer. Elle servit à rendre étanche la corbeille de papyrus du petit Moïse.","涂抹以防水渗入的黏稠物质。用来封住装婴孩摩西的蒲草箱。","水が染み込まないように塗るねばねばした材料。赤子モーセを入れたパピルスのかごを封じるのに使われた。","Una sustancia pegajosa que se unta para impedir que entre el agua. Con ella se selló la cesta de juncos del niño Moisés.","Uma substância pegajosa aplicada para impedir a entrada de água. Foi usada para vedar o cesto de junco do menino Moisés.","Una sostanza appiccicosa spalmata per tenere fuori l’acqua. Servì a sigillare il cestello di papiro del piccolo Mosè.","Bahan lengket yang dioleskan untuk menahan air. Dipakai untuk merekatkan peti pandan tempat bayi Musa."),
'침례':("A rite performed with water. The Gospels tell how John baptized Jesus in the Jordan. The Korean Revised Version writes it as 세례.","Ein Ritus mit Wasser. Die Evangelien erzählen, wie Johannes Jesus im Jordan taufte. Die koreanische Bibel schreibt dafür 세례.","Un rite accompli avec de l’eau. Les Évangiles racontent comment Jean baptisa Jésus dans le Jourdain. La Bible coréenne l’écrit 세례.","用水施行的礼仪。福音书记载约翰在约旦河为耶稣施洗。韩文改译本写作“세례”。","水によって行う儀式。福音書は、ヨハネがヨルダン川でイエスに洗礼を授けたことを伝える。韓国語改訳では「세례」と表記する。","Un rito realizado con agua. Los Evangelios cuentan cómo Juan bautizó a Jesús en el Jordán. La Biblia coreana lo escribe 세례.","Um rito realizado com água. Os Evangelhos contam como João batizou Jesus no Jordão. A Bíblia coreana o escreve 세례.","Un rito compiuto con l’acqua. I Vangeli raccontano come Giovanni battezzò Gesù nel Giordano. La Bibbia coreana lo scrive 세례.","Upacara dengan air. Injil menceritakan Yohanes membaptis Yesus di Sungai Yordan. Alkitab Korea menuliskannya 세례."),
'서원':("A promise to God to do something or to give something.","Ein Versprechen an Gott, etwas zu tun oder zu geben.","Une promesse faite à Dieu de faire ou de donner quelque chose.","向神许诺要做某事或献上某物。","神に何かをする、あるいは何かをささげると約束すること。","Una promesa a Dios de hacer o dar algo.","Uma promessa a Deus de fazer ou dar algo.","Una promessa fatta a Dio di fare o di dare qualcosa.","Janji kepada Allah untuk melakukan atau memberikan sesuatu."),
'십일조':("A tenth set apart and given from the harvest, the livestock and the like.","Der zehnte Teil, der von Ernte, Vieh und anderem abgegeben wird.","La dixième part prélevée et donnée sur la récolte, le bétail, etc.","从收成、牲畜等之中分出来献上的十分之一。","収穫や家畜などから十分の一を取り分けてささげる分。","La décima parte que se aparta y se da de la cosecha, el ganado, etc.","A décima parte separada e entregue da colheita, do gado etc.","La decima parte messa da parte e offerta del raccolto, del bestiame e simili.","Sepersepuluh dari hasil panen, ternak, dan lainnya yang dipisahkan dan dipersembahkan."),
'전집물':("An item handed to a creditor as security until a debt was repaid. The law said a poor person’s cloak taken as a pledge must be returned by sunset.","Ein Gegenstand, der dem Gläubiger als Sicherheit bis zur Rückzahlung überlassen wurde. Das Gesetz verlangte, den Mantel eines Armen vor Sonnenuntergang zurückzugeben.","Un objet remis au créancier en gage jusqu’au remboursement. La loi exigeait de rendre avant le coucher du soleil le manteau d’un pauvre pris en gage.","在还清债务前交给债主作抵押的物品。律法规定，穷人当作抵押的外衣要在日落时归还。","借金を返すまで債権者に担保として預けた物。律法は、貧しい人が預けた上着は日没までに返すよう命じた。","Un objeto entregado al acreedor como garantía hasta saldar la deuda. La ley mandaba devolver antes de la puesta del sol el manto que un pobre había dado en prenda.","Um objeto entregue ao credor como garantia até a dívida ser paga. A lei mandava devolver até o pôr do sol o manto que um pobre dera em penhor.","Un oggetto consegnato al creditore come pegno fino al pagamento del debito. La legge ordinava di restituire entro il tramonto il mantello dato in pegno da un povero.","Barang yang diserahkan kepada pemberi pinjaman sebagai jaminan sampai utang dilunasi. Hukum Taurat memerintahkan jubah orang miskin yang dijadikan gadai dikembalikan sebelum matahari terbenam."),
'드라빔':("Images of gods, sometimes kept in the household, as in the story of Rachel taking her father’s teraphim.","Götterbilder, die man auch im Haus aufbewahrte, wie in der Geschichte, in der Rahel die Hausgötter ihres Vaters mitnimmt.","Des images de dieux parfois gardées à la maison, comme dans le récit où Rachel emporte les théraphim de son père.","有时放在家中的神像，如拉结拿走她父亲的家中神像的故事。","家庭で保管されることもあった神像。ラケルが父のテラフィムを持ち去った話に見られる。","Imágenes de dioses que a veces se guardaban en casa, como en el relato en que Raquel se lleva los terafines de su padre.","Imagens de deuses às vezes guardadas em casa, como na história em que Raquel leva os terafins do pai.","Immagini di divinità talvolta custodite in casa, come nel racconto in cui Rachele porta via i terafim del padre.","Patung dewa yang kadang disimpan di rumah, seperti dalam kisah Rahel membawa terafim ayahnya."),
'몰렉':("A name linked with the forbidden rite of offering children. Its image cannot be identified from the text alone.","Ein Name, der mit dem verbotenen Kinderopfer verbunden ist. Seine Gestalt lässt sich allein aus dem Text nicht bestimmen.","Un nom lié au rite interdit d’offrir des enfants. Le texte seul ne permet pas d’en préciser la figure.","与献儿女这种被禁止的祭仪有关的名字。仅凭经文难以确定其形象。","子どもをささげる禁じられた祭儀と関わる名。本文だけではその姿を特定しにくい。","Un nombre ligado al rito prohibido de ofrecer niños. Solo con el texto no se puede precisar su figura.","Um nome ligado ao rito proibido de oferecer crianças. Só pelo texto não se pode precisar sua figura.","Un nome legato al rito proibito di offrire i figli. Dal solo testo non se ne può determinare la figura.","Nama yang berkaitan dengan upacara terlarang mempersembahkan anak. Wujudnya sulit dipastikan dari teks saja."),
'규빗':("A length based on the forearm from elbow to fingertip, usually about 45 cm; Ezekiel’s long cubit adds a handbreadth, about 52 cm.","Ein Längenmaß nach dem Unterarm vom Ellbogen bis zur Fingerspitze, meist etwa 45 cm; die lange Elle bei Ezechiel fügt eine Handbreite hinzu, etwa 52 cm.","Une longueur fondée sur l’avant-bras, du coude au bout des doigts, d’ordinaire environ 45 cm ; la longue coudée d’Ézéchiel ajoute une largeur de main, environ 52 cm.","以手肘到指尖为准的长度，一般约45厘米；以西结的长肘另加一掌宽，约52厘米。","ひじから指先までを基にした長さ。ふつう約45cmで、エゼキエルの長いキュビトは手幅を加えた約52cm。","Una medida basada en el antebrazo, del codo a la punta de los dedos, normalmente unos 45 cm; el codo largo de Ezequiel añade un palmo menor, unos 52 cm.","Uma medida baseada no antebraço, do cotovelo à ponta dos dedos, geralmente cerca de 45 cm; o côvado longo de Ezequiel acrescenta um palmo, cerca de 52 cm.","Una misura basata sull’avambraccio, dal gomito alla punta delle dita, di solito circa 45 cm; il cubito lungo di Ezechiele aggiunge un palmo, circa 52 cm.","Ukuran panjang berdasarkan lengan dari siku sampai ujung jari, biasanya sekitar 45 cm; hasta panjang dalam Yehezkiel ditambah satu telapak tangan, sekitar 52 cm."),
'오멜':("The measure used when gathering manna. One omer is a tenth of an ephah, about 2.2 L.","Das Maß beim Sammeln des Manna. Ein Gomer ist ein Zehntel Efa, etwa 2,2 l.","La mesure utilisée pour ramasser la manne. Un omer vaut un dixième d’épha, environ 2,2 l.","收取吗哪时用的量器单位。1俄梅珥是1伊法的十分之一，约2.2升。","マナを集めるときに使った単位。1オメルは1エパの10分の1で、約2.2L。","La medida usada al recoger el maná. Un gomer es la décima parte de un efa, unos 2,2 l.","A medida usada para recolher o maná. Um ômer é a décima parte de um efa, cerca de 2,2 l.","La misura usata per raccogliere la manna. Un omer è un decimo di efa, circa 2,2 l.","Ukuran yang dipakai saat mengumpulkan manna. Satu gomer adalah sepersepuluh efa, sekitar 2,2 L."),
'에바':("A dry measure for grain and the like, about 22 L. The barley Ruth gleaned is recorded in this unit.","Ein Trockenmaß für Getreide und dergleichen, etwa 22 l. Die Gerste, die Rut auflas, wird in diesem Maß angegeben.","Une mesure de capacité pour les grains, environ 22 l. L’orge glanée par Ruth est comptée dans cette unité.","量谷物等干物的单位，约22升。路得拾取的大麦就以这个单位记载。","穀物など乾いた物を量る単位。約22Lで、ルツが拾った大麦の量がこの単位で記されている。","Una medida para áridos como el grano, unos 22 l. La cebada que espigó Rut se registra en esta unidad.","Uma medida para secos como o grão, cerca de 22 l. A cevada que Rute respigou é registrada nessa unidade.","Una misura per aridi come il grano, circa 22 l. L’orzo spigolato da Rut è indicato in questa unità.","Ukuran untuk benda kering seperti gandum, sekitar 22 L. Jelai yang dipungut Rut dicatat dengan satuan ini."),
'호멜':("A large unit of volume equal to 10 ephahs or 10 baths, about 220 L — a hundred times the similarly named omer.","Ein großes Raummaß, gleich 10 Efa oder 10 Bat, etwa 220 l – das Hundertfache des ähnlich klingenden Gomer.","Une grande mesure de volume valant 10 éphas ou 10 baths, environ 220 l — cent fois l’omer au nom voisin.","相当于10伊法或10罢特的大容量单位，约220升，是名称相近的俄梅珥的100倍。","10エパまたは10バテに当たる大きな容量の単位。約220Lで、名前の似たオメルの100倍。","Una gran medida de volumen igual a 10 efas o 10 batos, unos 220 l: cien veces el gomer, de nombre parecido.","Uma grande medida de volume igual a 10 efas ou 10 batos, cerca de 220 l — cem vezes o ômer, de nome parecido.","Una grande misura di volume pari a 10 efa o 10 bat, circa 220 l: cento volte l’omer, dal nome simile.","Satuan isi besar yang sama dengan 10 efa atau 10 bat, sekitar 220 L — seratus kali gomer yang namanya mirip."),
'밧':("A liquid measure. One bath is about 22 L, and Ezekiel sets the bath and the ephah equal in capacity.","Ein Flüssigkeitsmaß. Ein Bat fasst etwa 22 l; Ezechiel setzt Bat und Efa im Rauminhalt gleich.","Une mesure pour les liquides. Un bath vaut environ 22 l, et Ézéchiel fixe la même capacité au bath et à l’épha.","量液体的单位。1罢特约22升，以西结规定罢特与伊法的容量相同。","液体を量る単位。1バテは約22Lで、エゼキエルはバテとエパの容量を同じと定めている。","Una medida para líquidos. Un bato equivale a unos 22 l, y Ezequiel fija igual capacidad para el bato y el efa.","Uma medida para líquidos. Um bato equivale a cerca de 22 l, e Ezequiel fixa a mesma capacidade para o bato e o efa.","Una misura per liquidi. Un bat vale circa 22 l, ed Ezechiele stabilisce che bat ed efa hanno la stessa capacità.","Ukuran untuk cairan. Satu bat sekitar 22 L, dan Yehezkiel menetapkan isi bat sama dengan efa."),
'힌':("A measure for oil or wine, a sixth of a bath, about 3.6 L.","Ein Maß für Öl oder Wein, ein Sechstel Bat, etwa 3,6 l.","Une mesure pour l’huile ou le vin, un sixième de bath, environ 3,6 l.","量油或酒的单位，是罢特的六分之一，约3.6升。","油やぶどう酒を量る単位。1バテの6分の1で約3.6L。","Una medida para aceite o vino, la sexta parte de un bato, unos 3,6 l.","Uma medida para azeite ou vinho, a sexta parte de um bato, cerca de 3,6 l.","Una misura per olio o vino, un sesto di bat, circa 3,6 l.","Ukuran untuk minyak atau anggur, seperenam bat, sekitar 3,6 L."),
'달란트':("A large money unit in New Testament parables. One talent is 60 minas, about 6,000 days’ wages.","Eine große Geldeinheit in den Gleichnissen des Neuen Testaments. Ein Talent sind 60 Minen, etwa 6.000 Tagelöhne.","Une grande unité monétaire des paraboles du Nouveau Testament. Un talent vaut 60 mines, soit environ 6 000 journées de salaire.","新约比喻中的大货币单位。1他连得是60弥那，约等于6000天的工钱。","新約のたとえに出てくる大きな貨幣単位。1タラントは60ミナで、約6,000日分の賃金に当たる。","Una gran unidad monetaria de las parábolas del Nuevo Testamento. Un talento son 60 minas, unos 6000 jornales.","Uma grande unidade monetária das parábolas do Novo Testamento. Um talento são 60 minas, cerca de 6.000 diárias.","Una grande unità monetaria delle parabole del Nuovo Testamento. Un talento vale 60 mine, circa 6.000 giornate di paga.","Satuan uang besar dalam perumpamaan Perjanjian Baru. Satu talenta sama dengan 60 mina, sekitar upah 6.000 hari."),
'데나리온':("A Roman silver coin; in the parable of the vineyard it is the wage the workers agreed to for a day’s work.","Eine römische Silbermünze; im Gleichnis vom Weinberg der vereinbarte Lohn für einen Tag Arbeit.","Une pièce d’argent romaine ; dans la parabole de la vigne, c’est le salaire convenu pour une journée de travail.","罗马银币。葡萄园的比喻中，工人做一天工说定的工钱。","ローマの銀貨。ぶどう園のたとえで、労働者が一日働いて受け取る約束をした賃金。","Una moneda de plata romana; en la parábola de la viña es el jornal acordado por un día de trabajo.","Uma moeda de prata romana; na parábola da vinha é o salário combinado por um dia de trabalho.","Una moneta d’argento romana; nella parabola della vigna è la paga pattuita per una giornata di lavoro.","Uang perak Romawi; dalam perumpamaan kebun anggur, upah yang disepakati untuk sehari bekerja."),
'드라크마':("A Greek silver coin, roughly a day’s wage in the setting of the Gospels. It appears in the story of the woman who lost a coin.","Eine griechische Silbermünze, im Umfeld der Evangelien etwa ein Tageslohn. Sie kommt in der Geschichte von der Frau vor, die eine Münze verlor.","Une pièce d’argent grecque, à peu près une journée de salaire dans le cadre des Évangiles. Elle figure dans le récit de la femme qui perd une pièce.","希腊银币，在福音书的背景中大约相当于一天的工钱。出现在一个妇人丢失银币的故事里。","ギリシアの銀貨。福音書の背景ではおよそ一日分の賃金に相当する。銀貨をなくした女のたとえに出てくる。","Una moneda de plata griega, aproximadamente un jornal en el contexto de los Evangelios. Aparece en el relato de la mujer que perdió una moneda.","Uma moeda de prata grega, mais ou menos uma diária no contexto dos Evangelhos. Aparece na história da mulher que perdeu uma moeda.","Una moneta d’argento greca, all’incirca una giornata di paga nell’ambiente dei Vangeli. Compare nel racconto della donna che perde una moneta.","Uang perak Yunani, kira-kira upah sehari dalam latar Injil. Muncul dalam kisah perempuan yang kehilangan sebuah dirham."),
'므나':("A New Testament money unit equal to 100 drachmas, about 100 days’ wages.","Eine neutestamentliche Geldeinheit von 100 Drachmen, etwa 100 Tagelöhne.","Une unité monétaire du Nouveau Testament valant 100 drachmes, environ 100 journées de salaire.","新约的货币单位，相当于100德拉克马，约100天的工钱。","新約の貨幣単位で100ドラクメに当たる。1ミナは約100日分の賃金。","Una unidad monetaria del Nuevo Testamento igual a 100 dracmas, unos 100 jornales.","Uma unidade monetária do Novo Testamento igual a 100 dracmas, cerca de 100 diárias.","Un’unità monetaria del Nuovo Testamento pari a 100 dracme, circa 100 giornate di paga.","Satuan uang Perjanjian Baru senilai 100 dirham, sekitar upah 100 hari."),
'앗사리온':("Small change worth a sixteenth of a denarius. Jesus mentions it as the price of two sparrows.","Kleingeld im Wert eines Sechzehntels Denar. Jesus nennt es als Preis für zwei Sperlinge.","Petite monnaie valant un seizième de denier. Jésus la mentionne comme le prix de deux passereaux.","相当于一个银币（得拿利）十六分之一的零钱。耶稣说两只麻雀卖这个价钱。","1デナリの16分の1に当たる小銭。イエスは雀二羽の値段として挙げた。","Calderilla equivalente a la dieciseisava parte de un denario. Jesús la menciona como el precio de dos pajarillos.","Moeda miúda equivalente a um dezesseis avos de denário. Jesus a menciona como o preço de dois pardais.","Spicciolo pari a un sedicesimo di denaro. Gesù lo cita come il prezzo di due passeri.","Uang receh senilai seperenam belas dinar. Yesus menyebutnya sebagai harga dua ekor burung pipit."),
'렙돈':("A tiny coin reckoned at a 128th of a denarius. The widow’s two lepta together make one quadrans.","Eine winzige Münze, gerechnet als ein Hundertachtundzwanzigstel Denar. Die zwei Lepta der Witwe ergeben zusammen einen Quadrans.","Une toute petite pièce comptée pour un cent-vingt-huitième de denier. Les deux leptes de la veuve font ensemble un quadrant.","被视为一个得拿利一百二十八分之一的小钱。寡妇献的两个小钱合起来是一个“大文”。","1デナリの128分の1とみなす小さな硬貨。やもめがささげたレプタ二枚を合わせると1コドラントになる。","Una moneda diminuta, calculada en 1/128 de denario. Las dos blancas de la viuda juntas suman un cuadrante.","Uma moedinha calculada em 1/128 de denário. As duas moedinhas da viúva juntas somam um quadrante.","Una monetina calcolata come 1/128 di denaro. I due spiccioli della vedova insieme fanno un quadrante.","Uang logam kecil yang dihitung 1/128 dinar. Dua peser janda itu bersama-sama sama dengan satu duit."),
'다릭':("A Persian gold coin weighing about 8.4 g. It appears where the returning community gives its offerings.","Eine persische Goldmünze von etwa 8,4 g. Sie kommt vor, wo die heimgekehrte Gemeinde ihre Gaben gibt.","Une pièce d’or perse d’environ 8,4 g. Elle apparaît lorsque la communauté revenue d’exil fait ses offrandes.","波斯金币，每枚约重8.4克。出现在归回群体献上礼物的段落。","ペルシアの金貨。一枚の重さは約8.4g。帰還した共同体がささげ物をする箇所に出てくる。","Una moneda de oro persa de unos 8,4 g. Aparece cuando la comunidad que regresó del exilio entrega sus ofrendas.","Uma moeda de ouro persa de cerca de 8,4 g. Aparece quando a comunidade que voltou do exílio entrega suas ofertas.","Una moneta d’oro persiana di circa 8,4 g. Compare quando la comunità rientrata dall’esilio offre i suoi doni.","Uang emas Persia seberat sekitar 8,4 g. Muncul ketika umat yang pulang dari pembuangan memberikan persembahan."),
'분봉':("The title of a ruler governing a territory under Roman rule. Luke calls Antipas tetrarch of Galilee.","Titel eines Herrschers, der unter römischer Oberhoheit ein Gebiet regierte. Lukas nennt Antipas Tetrarch von Galiläa.","Titre d’un prince gouvernant un territoire sous l’autorité de Rome. Luc appelle Antipas tétrarque de Galilée.","在罗马统治下治理一定地区的君主的称号。路加称安提帕为加利利的分封王。","ローマの支配の下で一定の地域を治めた君主の称号。ルカはアンティパスをガリラヤの国主と呼ぶ。","Título de un gobernante que regía un territorio bajo dominio romano. Lucas llama a Antipas tetrarca de Galilea.","Título de um governante que regia um território sob domínio romano. Lucas chama Antipas de tetrarca da Galileia.","Titolo di un sovrano che governava un territorio sotto il dominio romano. Luca chiama Antipa tetrarca di Galilea.","Gelar penguasa yang memerintah suatu wilayah di bawah kekuasaan Romawi. Lukas menyebut Antipas raja wilayah Galilea."),
'pn:아구스도':("The Roman emperor whom Luke connects with the census decree at the time of Jesus’ birth, commonly called Augustus today.","Der römische Kaiser, den Lukas mit dem Erlass zur Volkszählung um die Geburt Jesu verbindet; heute meist Augustus genannt.","L’empereur romain que Luc relie à l’édit de recensement au temps de la naissance de Jésus ; on l’appelle aujourd’hui Auguste.","路加把耶稣降生时的报名上册命令与他相连的罗马皇帝，今天常称为奥古斯都。","ルカがイエス誕生のころの住民登録の勅令と結びつけるローマ皇帝。今日ではふつうアウグストゥスと呼ばれる。","El emperador romano que Lucas relaciona con el edicto del censo en tiempos del nacimiento de Jesús; hoy se le llama Augusto.","O imperador romano que Lucas liga ao decreto do recenseamento na época do nascimento de Jesus; hoje é chamado de Augusto.","L’imperatore romano che Luca collega all’editto del censimento al tempo della nascita di Gesù; oggi è chiamato Augusto.","Kaisar Romawi yang oleh Lukas dikaitkan dengan perintah sensus pada waktu kelahiran Yesus, kini umumnya disebut Agustus."),
'pn:디베료':("Tiberius, the emperor who succeeded Augustus. Luke begins the story of John the Baptist’s ministry in the fifteenth year of his reign.","Tiberius, der Nachfolger des Augustus. Lukas lässt das Wirken Johannes’ des Täufers im fünfzehnten Jahr seiner Herrschaft beginnen.","Tibère, l’empereur qui succéda à Auguste. Luc fait commencer le ministère de Jean-Baptiste la quinzième année de son règne.","接续奥古斯都的皇帝提庇留。路加从他在位第十五年开始讲述施洗约翰的事工。","アウグストゥスの後を継いだ皇帝ティベリウス。ルカは彼の治世の第十五年からバプテスマのヨハネの働きを語り始める。","Tiberio, el emperador que sucedió a Augusto. Lucas sitúa el comienzo del ministerio de Juan el Bautista en el año quince de su reinado.","Tibério, o imperador que sucedeu a Augusto. Lucas situa o início do ministério de João Batista no décimo quinto ano do seu reinado.","Tiberio, l’imperatore che succedette ad Augusto. Luca fa iniziare il ministero di Giovanni Battista nel quindicesimo anno del suo regno.","Tiberius, kaisar pengganti Agustus. Lukas memulai kisah pelayanan Yohanes Pembaptis pada tahun kelima belas pemerintahannya."),
'pn:헤롯':("The king of Judea who asked the Magi about the newborn king. Matthew goes on to tell of his order to kill the children of Bethlehem.","Der König von Judäa, der die Sterndeuter nach dem neugeborenen König fragte. Matthäus berichtet dann von seinem Befehl, die Kinder in Bethlehem zu töten.","Le roi de Judée qui interrogea les mages sur le roi nouveau-né. Matthieu rapporte ensuite son ordre de tuer les enfants de Bethléem.","向东方博士打听新生之王的犹太王。马太福音接着记载他下令杀害伯利恒的孩子。","東方の博士たちに新しく生まれた王のことを尋ねたユダヤの王。マタイの福音書は続いて、ベツレヘムの子どもたちを殺せという彼の命令を伝える。","El rey de Judea que preguntó a los magos por el rey recién nacido. Mateo cuenta después su orden de matar a los niños de Belén.","O rei da Judeia que perguntou aos magos sobre o rei recém-nascido. Mateus narra em seguida sua ordem de matar as crianças de Belém.","Il re di Giudea che interrogò i magi sul re appena nato. Matteo racconta poi il suo ordine di uccidere i bambini di Betlemme.","Raja Yudea yang bertanya kepada orang Majus tentang raja yang baru lahir. Matius kemudian menceritakan perintahnya membunuh anak-anak di Betlehem."),
'pn:안티파스':("Son of Herod the Great and tetrarch of Galilee. In Luke’s passion narrative he questions Jesus when Pilate sends him over.","Sohn Herodes’ des Großen und Tetrarch von Galiläa. In der Passionsgeschichte des Lukas verhört er Jesus, den Pilatus zu ihm schickt.","Fils d’Hérode le Grand et tétrarque de Galilée. Dans le récit de la passion selon Luc, il interroge Jésus que Pilate lui envoie.","大希律王的儿子，治理加利利的分封王。在路加福音的受难记中，他审问彼拉多送来的耶稣。","大王ヘロデの子で、ガリラヤを治めた国主。ルカの受難物語で、ピラトが送ったイエスを尋問する。","Hijo de Herodes el Grande y tetrarca de Galilea. En el relato de la pasión de Lucas interroga a Jesús cuando Pilato se lo envía.","Filho de Herodes, o Grande, e tetrarca da Galileia. Na narrativa da paixão de Lucas, interroga Jesus quando Pilatos o envia.","Figlio di Erode il Grande e tetrarca di Galilea. Nel racconto della passione di Luca interroga Gesù che Pilato gli manda.","Anak Herodes Agung dan raja wilayah Galilea. Dalam kisah sengsara menurut Lukas, ia memeriksa Yesus yang dikirim Pilatus kepadanya."),
}
TXC = {
'14세기 성경 주석서에 실린 성막 평면도':("Plan of the tabernacle in a 14th-century Bible commentary","Grundriss der Stiftshütte in einem Bibelkommentar des 14. Jahrhunderts","Plan du tabernacle dans un commentaire biblique du XIVe siècle","14世纪圣经注释书中的会幕平面图","14世紀の聖書注解書に載った幕屋の平面図","Plano del tabernáculo en un comentario bíblico del siglo XIV","Planta do tabernáculo num comentário bíblico do século XIV","Pianta del tabernacolo in un commento biblico del XIV secolo","Denah Kemah Suci dalam tafsiran Alkitab abad ke-14"),
'언약궤와 그룹, 아론의 지팡이와 만나 항아리. 존 파인(J. Pine)이 새긴 동판화 (Calmet)':("The ark of the covenant with cherubim, Aaron’s rod and the jar of manna. Copper engraving by John Pine (Calmet)","Bundeslade mit Cherubim, Aarons Stab und dem Mannakrug. Kupferstich von John Pine (Calmet)","L’arche de l’alliance et les chérubins, la verge d’Aaron et le vase de manne. Gravure sur cuivre de John Pine (Calmet)","约柜与基路伯、亚伦的杖和吗哪罐。约翰·派因刻的铜版画（Calmet）","契約の箱とケルビム、アロンの杖とマナの壺。ジョン・パインによる銅版画（Calmet）","El arca del pacto con querubines, la vara de Aarón y la urna del maná. Grabado en cobre de John Pine (Calmet)","A arca da aliança com querubins, a vara de Arão e o vaso de maná. Gravura em cobre de John Pine (Calmet)","L’arca dell’alleanza con i cherubini, la verga di Aronne e il vaso della manna. Incisione su rame di John Pine (Calmet)","Tabut perjanjian dengan kerub, tongkat Harun, dan buli-buli manna. Ukiran tembaga oleh John Pine (Calmet)"),
'고대 이집트의 금속 대야. 씻는 그릇의 비교 유물':("An ancient Egyptian metal basin, an artefact for comparison with the washing basin","Ein altägyptisches Metallbecken als Vergleichsstück zum Waschbecken","Une bassine en métal de l’Égypte ancienne, objet de comparaison pour la cuve","古埃及的金属盆，可与洗濯盆比较的文物","古代エジプトの金属のたらい。洗盤と比べる遺物","Una palangana de metal del antiguo Egipto, pieza de comparación con el lavabo","Uma bacia de metal do antigo Egito, peça de comparação com a pia","Un bacile di metallo dell’antico Egitto, reperto di confronto per la conca","Baskom logam Mesir kuno, benda pembanding untuk bejana pembasuhan"),
'에봇을 입은 아론을 그린 후대 판화':("A later engraving of Aaron wearing the ephod","Ein späterer Stich: Aaron im Ephod","Une gravure plus tardive d’Aaron portant l’éphod","描绘穿以弗得的亚伦的后世版画","エポデを着たアロンを描いた後代の版画","Un grabado posterior de Aarón con el efod","Uma gravura posterior de Arão usando o éfode","Un’incisione più tarda di Aronne con l’efod","Ukiran kemudian yang menggambarkan Harun mengenakan efod"),
'이집트에서 전해진 아마 직물 조각. 세마포의 재료':("A fragment of linen cloth from Egypt — the material of fine linen","Ein Leinenstück aus Ägypten – das Material des feinen Leinens","Un fragment de toile de lin venu d’Égypte, matière du fin lin","来自埃及的亚麻织物碎片，细麻布的材料","エジプトから伝わった亜麻織物の断片。亜麻布の材料","Un fragmento de tela de lino de Egipto, el material del lino fino","Um fragmento de tecido de linho do Egito, o material do linho fino","Un frammento di tessuto di lino dall’Egitto, materia del bisso","Potongan kain lenan dari Mesir, bahan kain lenan halus"),
'광야에서 만나를 거두는 장면을 표현한 그림':("A picture of the gathering of manna in the wilderness","Ein Bild vom Sammeln des Manna in der Wüste","Une image de la récolte de la manne dans le désert","描绘在旷野收取吗哪情景的画","荒野でマナを集める場面を描いた絵","Una imagen de la recogida del maná en el desierto","Uma imagem da colheita do maná no deserto","Un’immagine della raccolta della manna nel deserto","Gambar orang mengumpulkan manna di padang gurun"),
'출애굽 때 반죽을 들고 떠나는 이야기를 다룬 후대 그림':("A later picture of the departure from Egypt with the unleavened dough","Ein späteres Bild vom Aufbruch aus Ägypten mit dem ungesäuerten Teig","Une image plus tardive du départ d’Égypte avec la pâte sans levain","描绘出埃及时带着面团离开的后世图画","出エジプトのときに練り粉を持って出て行く話を描いた後代の絵","Una imagen posterior de la salida de Egipto con la masa sin levadura","Uma imagem posterior da saída do Egito com a massa sem fermento","Un’immagine più tarda della partenza dall’Egitto con la pasta non lievitata","Gambar kemudian tentang keluarnya Israel dari Mesir sambil membawa adonan"),
'고대 이집트의 규빗 자. 팔 길이를 기준으로 한 자':("An ancient Egyptian cubit rod, a measure based on the length of the forearm","Ein altägyptischer Ellenstab, ein Maß nach der Länge des Unterarms","Une règle-coudée de l’Égypte ancienne, mesure fondée sur l’avant-bras","古埃及的肘尺，以前臂长度为准的尺","古代エジプトのキュビト尺。腕の長さを基準にした物差し","Una regla de codo del antiguo Egipto, medida basada en el antebrazo","Uma régua de côvado do antigo Egito, medida baseada no antebraço","Un regolo-cubito dell’antico Egitto, misura basata sull’avambraccio","Tongkat hasta Mesir kuno, ukuran berdasarkan panjang lengan bawah"),
'아구스도의 얼굴을 새긴 은 데나리온. 기원전 29~27년경으로 복음서보다 앞선다':("A silver denarius with the head of Augustus, c. 29–27 BC — earlier than the Gospels","Ein Silberdenar mit dem Kopf des Augustus, um 29–27 v. Chr. – älter als die Evangelien","Un denier d’argent à l’effigie d’Auguste, vers 29-27 av. J.-C., antérieur aux Évangiles","刻有奥古斯都头像的银币得拿利，约公元前29至前27年，早于福音书","アウグストゥスの顔を刻んだ銀のデナリ。紀元前29〜27年ごろで福音書より古い","Un denario de plata con la cabeza de Augusto, h. 29-27 a. C., anterior a los Evangelios","Um denário de prata com a cabeça de Augusto, c. 29–27 a.C., anterior aos Evangelhos","Un denaro d’argento con la testa di Augusto, 29-27 a.C. circa, anteriore ai Vangeli","Dinar perak bergambar kepala Agustus, sekitar 29–27 SM, lebih tua daripada Injil"),
'아폴론의 머리와 리라를 새긴 드라크마':("A drachma bearing the head of Apollo and a lyre","Eine Drachme mit dem Kopf Apollons und einer Leier","Une drachme à la tête d’Apollon et à la lyre","刻有阿波罗头像和里拉琴的德拉克马","アポロンの頭と竪琴を刻んだドラクメ","Una dracma con la cabeza de Apolo y una lira","Uma dracma com a cabeça de Apolo e uma lira","Una dracma con la testa di Apollo e la lira","Dirham bergambar kepala Apolo dan lira"),
'알렉산드로스 얀나이오스 때의 유대 소액 청동화':("A small Jewish bronze coin from the time of Alexander Jannaeus","Eine kleine jüdische Bronzemünze aus der Zeit des Alexander Jannäus","Une petite pièce juive en bronze du temps d’Alexandre Jannée","亚历山大·扬内乌斯时期的犹太小额铜币","アレクサンドロス・ヤンナイオスの時代のユダヤの小額青銅貨","Una pequeña moneda judía de bronce de la época de Alejandro Janeo","Uma pequena moeda judaica de bronze do tempo de Alexandre Janeu","Una piccola moneta giudaica di bronzo del tempo di Alessandro Ianneo","Uang perunggu kecil Yahudi dari zaman Aleksander Yaneus"),
'왕의 모습이 새겨진 페르시아 다릭 금화':("A Persian gold daric showing the king","Ein persischer Golddareikos mit dem Bild des Königs","Une darique d’or perse représentant le roi","刻有王像的波斯达利克金币","王の姿を刻んだペルシアのダリク金貨","Un dárico de oro persa con la figura del rey","Um dárico de ouro persa com a figura do rei","Un darico d’oro persiano con la figura del re","Uang emas darik Persia bergambar raja"),
'오리 모양의 고대 근동 저울추':("An ancient Near Eastern weight in the shape of a duck","Ein altorientalisches Gewicht in Entenform","Un poids du Proche-Orient ancien en forme de canard","鸭子形状的古代近东砝码","鴨の形をした古代近東のおもり","Una pesa del antiguo Oriente Próximo con forma de pato","Um peso do antigo Oriente Próximo em forma de pato","Un peso del Vicino Oriente antico a forma di anatra","Batu timbangan Timur Dekat kuno berbentuk bebek"),
'개구리 모양의 저울추. 고대 근동에서 무게를 재던 유물':("A frog-shaped weight, used for weighing in the ancient Near East","Ein Gewicht in Froschform, mit dem man im Alten Orient wog","Un poids en forme de grenouille, servant à peser au Proche-Orient ancien","青蛙形状的砝码，古代近东称重的文物","蛙の形をしたおもり。古代近東で重さを量った遺物","Una pesa con forma de rana, usada para pesar en el antiguo Oriente Próximo","Um peso em forma de rã, usado para pesar no antigo Oriente Próximo","Un peso a forma di rana, usato per pesare nel Vicino Oriente antico","Batu timbangan berbentuk katak, dipakai untuk menimbang di Timur Dekat kuno"),
'아구스도의 얼굴을 새긴 고대 로마 상아 초상':("An ancient Roman ivory portrait of Augustus","Ein altrömisches Elfenbeinbildnis des Augustus","Un portrait romain antique d’Auguste en ivoire","刻有奥古斯都面容的古罗马象牙肖像","アウグストゥスの顔を刻んだ古代ローマの象牙の肖像","Un retrato romano antiguo de Augusto en marfil","Um retrato romano antigo de Augusto em marfim","Un ritratto romano antico di Augusto in avorio","Potret gading Romawi kuno bergambar Agustus"),
'대리석으로 조각한 아구스도 황제의 얼굴':("The face of the emperor Augustus carved in marble","Das Gesicht des Kaisers Augustus in Marmor","Le visage de l’empereur Auguste sculpté dans le marbre","大理石雕刻的奥古斯都皇帝面容","大理石で彫ったアウグストゥス帝の顔","El rostro del emperador Augusto tallado en mármol","O rosto do imperador Augusto esculpido em mármore","Il volto dell’imperatore Augusto scolpito nel marmo","Wajah Kaisar Agustus yang dipahat dari marmer"),
'디베료 황제를 묘사한 16세기 이탈리아 청동 작품':("A 16th-century Italian bronze depicting the emperor Tiberius","Eine italienische Bronze des 16. Jahrhunderts mit Kaiser Tiberius","Un bronze italien du XVIe siècle représentant l’empereur Tibère","描绘提庇留皇帝的16世纪意大利青铜作品","ティベリウス帝を表した16世紀イタリアの青銅作品","Un bronce italiano del siglo XVI que representa al emperador Tiberio","Um bronze italiano do século XVI que representa o imperador Tibério","Un bronzo italiano del XVI secolo raffigurante l’imperatore Tiberio","Karya perunggu Italia abad ke-16 yang menggambarkan Kaisar Tiberius"),
'헤롯 대왕의 명령에 따른 베들레헴 사건을 그린 후대 회화':("A later painting of the events at Bethlehem ordered by Herod the Great","Ein späteres Gemälde der Ereignisse in Bethlehem auf Befehl Herodes’ des Großen","Une peinture plus tardive des événements de Bethléem ordonnés par Hérode le Grand","描绘大希律王下令造成的伯利恒事件的后世绘画","大王ヘロデの命令によるベツレヘムの出来事を描いた後代の絵画","Una pintura posterior de los sucesos de Belén ordenados por Herodes el Grande","Uma pintura posterior dos acontecimentos de Belém ordenados por Herodes, o Grande","Un dipinto più tardo degli eventi di Betlemme ordinati da Erode il Grande","Lukisan kemudian tentang peristiwa di Betlehem atas perintah Herodes Agung"),
'월계관을 쓴 헤롯 대왕의 조각상을 묘사한 판화':("An engraving of a statue of Herod the Great wearing a laurel wreath","Ein Stich nach einer Statue Herodes’ des Großen mit Lorbeerkranz","Une gravure d’une statue d’Hérode le Grand couronné de lauriers","描绘戴月桂冠的大希律王雕像的版画","月桂冠をかぶった大王ヘロデの像を描いた版画","Un grabado de una estatua de Herodes el Grande con corona de laurel","Uma gravura de uma estátua de Herodes, o Grande, com coroa de louros","Un’incisione di una statua di Erode il Grande con la corona d’alloro","Ukiran patung Herodes Agung bermahkota daun salam"),
'헤롯 안티파스 앞에 선 예수를 표현한 후대 판화':("A later engraving of Jesus standing before Herod Antipas","Ein späterer Stich: Jesus vor Herodes Antipas","Une gravure plus tardive de Jésus devant Hérode Antipas","描绘耶稣站在希律·安提帕面前的后世版画","ヘロデ・アンティパスの前に立つイエスを描いた後代の版画","Un grabado posterior de Jesús ante Herodes Antipas","Uma gravura posterior de Jesus diante de Herodes Antipas","Un’incisione più tarda di Gesù davanti a Erode Antipa","Ukiran kemudian yang menggambarkan Yesus berdiri di hadapan Herodes Antipas"),
}


def tx_apply(d):
    """tx.json 자료에 번역을 붙인다. 풀이는 di, 그림 설명은 ci (둘 다 {언어: 글})."""
    miss = []
    for sec in ('t', 'pn'):
        for k, v in d.get(sec, {}).items():
            key = k if sec == 't' else 'pn:' + k
            if v.get('d'):
                if key in TXD: v['di'] = dict(zip(L9, TXD[key]))
                else: miss.append('도감 ' + key)
            for p in v.get('p', []):
                if p.get('cap') in TXC: p['ci'] = dict(zip(L9, TXC[p['cap']]))
                elif p.get('cap'): miss.append('그림 ' + p['cap'][:20])
    return miss


def main():
    R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web', 'data')
    rd = lambda f: json.load(io.open(os.path.join(R, f), encoding='utf-8'))
    wr = lambda f, d: io.open(os.path.join(R, f), 'w', encoding='utf-8').write(
        json.dumps(d, ensure_ascii=False, separators=(',', ':')))
    miss = []
    # 세계사 띠: n = {언어: 이름} (ko·en 은 원래 있다). 언어 열쇠를 겉에 바로 두면
    # 인도네시아어 'id' 가 시대 번호 'id' 를 덮어쓴다 — 그래서 n 안에 담는다.
    wh = rd('wh.json')
    for x in wh:
        t = WH.get(x['id'])
        if not t:
            miss.append('wh ' + x['id']); continue
        x['n'] = dict(zip(L8, t))
    wr('wh.json', wh)
    # 인물 설명: 'ni' = {언어: 글}
    px = rd('px.json')
    for k, v in px.items():
        if v.get('n'):
            if k in PX: v['ni'] = PX[k]
            else: miss.append('px ' + k)
    wr('px.json', px)
    # 인용 설명: 기록 끝(10번 자리)에 {언어: 글}
    xr = rd('xref.json')
    for q in xr['q']:
        if len(q) > 9 and q[9]:
            t = XRN.get(q[9])
            del q[10:]
            if t: q.append(t)
            else: miss.append('xref ' + q[9][:30])
    wr('xref.json', xr)
    tx = rd('tx.json')
    miss += tx_apply(tx)
    wr('tx.json', tx)
    print(f'세계사 {len(wh)} · 인물 설명 {sum(1 for v in px.values() if v.get("ni"))} · 인용 설명 '
          f'{sum(1 for q in xr["q"] if len(q) > 10)} · 도감 {sum(1 for sec in ("t","pn") for v in tx[sec].values() if v.get("di"))} 에 번역을 넣었습니다')
    for m in miss:
        print('  번역 없음:', m)
    return 1 if miss else 0


if __name__ == '__main__':
    sys.exit(main())
