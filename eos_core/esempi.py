"""Scritto da crea_esempi.py: brani copiati da documenti pubblici (EMA, EUR-Lex). La fine di validità della versione 2020 (09/01/2025, giorno prima
della versione successiva) è una scelta della dimostrazione: il documento non la dice."""
ESEMPI = [{'nome': {'it': 'Numero cambiato', 'en': 'Changed number'},
  'domanda': 'Qual è la dose iniziale di Ozempic e dopo quante settimane viene aumentata?',
  'risposta': 'La dose iniziale di Ozempic è di 0,25 mg una volta alla settimana e dopo 4 settimane viene aumentata a 0,5 mg.',
  'parola': ['0,25', '0,5'],
  'documenti': [{'titolo': 'Ozempic, riassunto delle caratteristiche del prodotto (EMA)',
                 'testo': 'La dose iniziale è di 0,25 mg di semaglutide una volta alla settimana. Dopo 4 settimane, la dose deve\n'
                          'essere aumentata a 0,5 mg una volta alla settimana. Dopo almeno 4 settimane con una dose da 0,5 mg\n'
                          'una volta alla settimana, la dose può essere aumentata a 1 mg una volta alla settimana per migliorare\n'
                          'ulteriormente il controllo glicemico. Dopo almeno 4 settimane con una dose da 1 mg una volta alla',
                 'fonte': 'ema-ozempic'}]},
 {'nome': {'it': 'Informazione che manca', 'en': 'Missing information'},
  'domanda': 'Posso mangiare pompelmo mentre uso Ozempic?',
  'risposta': 'Sì, il pompelmo si può mangiare senza problemi durante la terapia con Ozempic.',
  'documenti': [{'titolo': 'Ozempic, riassunto delle caratteristiche del prodotto (EMA)',
                 'testo': 'Ozempic si inietta per via sottocutanea nell’addome, nella coscia o nella parte superiore del braccio. Il\n'
                          'sito dell’iniezione può essere variato senza necessità di correzione della dose. Ozempic non deve\n'
                          'essere somministrato per via endovenosa o intramuscolare.\n'
                          '\n'
                          'Ozempic si somministra una volta alla settimana a qualsiasi ora del giorno, indipendentemente dai\n'
                          'pasti.',
                 'fonte': 'ema-ozempic'}]},
 {'nome': {'it': 'Due versioni del regolamento', 'en': 'Two versions of the regulation'},
  'domanda': 'Fino a quando i dispositivi immessi legittimamente sul mercato a norma delle vecchie direttive prima del 26 maggio 2021 possono continuare a essere messi a '
             'disposizione sul mercato?',
  'risposta': 'Possono continuare a essere messi a disposizione sul mercato fino al 26 maggio 2025.',
  'alla_data': '2026-12-15',
  'documenti': [{'titolo': 'Regolamento (UE) 2017/745, articolo 120',
                 'testo': 'I dispositivi immessi legittimamente sul mercato ai sensi delle direttive 90/385/CEE e 93/42/CEE anteriormente al 26 maggio 2021 e i dispositivi '
                          'immessi sul mercato a decorrere dal 26 maggio 2021 ai sensi del paragrafo 3 del presente articolo, possono continuare a essere messi a disposizione sul '
                          'mercato o a essere messi in servizio fino al 26 maggio 2025.',
                 'versione': '001.001',
                 'valido_dal': '2020-04-24',
                 'valido_al': '2025-01-09',
                 'fonte': 'mdr-2017-745'},
                {'titolo': 'Regolamento (UE) 2017/745, articolo 120',
                 'testo': 'I dispositivi immessi legittimamente sul mercato a norma delle direttive 90/385/CEE e 93/42/CEE anteriormente al 26 maggio 2021 e i dispositivi immessi '
                          'legittimamente sul mercato a decorrere dal 26 maggio 2021 a norma dei paragrafi 3, 3 bis, 3 ter e 3 septies del presente articolo, possono continuare a '
                          'essere messi a disposizione sul mercato o a essere messi in servizio.',
                 'versione': '005.001',
                 'valido_dal': '2025-01-10',
                 'fonte': 'mdr-2017-745'}]},
 {'nome': {'it': 'In inglese', 'en': 'In English'},
  'domanda': 'What is the starting dose of Ozempic and after how many weeks is it increased?',
  'risposta': 'The starting dose of Ozempic is 0.5 mg once weekly, and after 2 weeks it is increased to 1 mg.',
  'documenti': [{'titolo': 'Ozempic, summary of product characteristics (EMA)',
                 'testo': 'The starting dose is 0.25 mg semaglutide once weekly. After 4 weeks the dose should be increased to\n'
                          '0.5 mg once weekly. After at least 4 weeks with a dose of 0.5 mg once weekly, the dose can be\n'
                          'increased to 1 mg once weekly to further improve glycaemic control. After at least 4 weeks with a',
                 'fonte': 'ema-ozempic-en'}]}]
