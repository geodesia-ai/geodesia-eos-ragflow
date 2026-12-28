"""Ready examples for the lab: passages copied from public documents (EMA, EUR-Lex). The end of validity of the 2020 version (09/01/2025, the day before
the next version) is a choice made for the demonstration: the document does not state it."""
OZEMPIC = "Ozempic, summary of product characteristics (EMA)"
DOSE = ("The starting dose is 0.25 mg semaglutide once weekly. After 4 weeks the dose should be increased to\n"
        "0.5 mg once weekly. After at least 4 weeks with a dose of 0.5 mg once weekly, the dose can be\n"
        "increased to 1 mg once weekly to further improve glycaemic control.")
EXAMPLES = [
    {"name": "Changed number", "question": "What is the starting dose of Ozempic and after how many weeks is it increased?",
     "answer": "The starting dose of Ozempic is 0.25 mg once weekly, and after 4 weeks it is increased to 0.5 mg.", "word": ["0.25", "0.5"],
     "documents": [{"title": OZEMPIC, "text": DOSE, "source": "ema-ozempic-en"}]},
    {"name": "Missing information", "question": "Can I eat grapefruit while using Ozempic?", "answer": "Yes, grapefruit can be eaten without problems during treatment with Ozempic.",
     "documents": [{"title": OZEMPIC, "text": DOSE, "source": "ema-ozempic-en"}]},
    {"name": "Two versions of the regulation",
     "question": "Until when may devices lawfully placed on the market under the old directives before 26 May 2021 continue to be made available on the market?",
     "answer": "They may continue to be made available on the market until 26 May 2025.", "as_of": "2026-12-15",
     "documents": [{"title": "Regulation (EU) 2017/745, Article 120", "version": "001.001", "valid_from": "2020-04-24", "valid_to": "2025-01-09", "source": "mdr-2017-745", "text": "Devices lawfully placed on the market pursuant to Directives 90/385/EEC and 93/42/EEC prior to 26 May 2021, and devices placed on the market from 26 May 2021 pursuant to paragraph 3 of this Article, may continue to be made available on the market or put into service until 26 May 2025."},
                   {"title": "Regulation (EU) 2017/745, Article 120", "version": "005.001", "valid_from": "2025-01-10", "source": "mdr-2017-745", "text": "Devices lawfully placed on the market pursuant to Directives 90/385/EEC and 93/42/EEC prior to 26 May 2021, and devices lawfully placed on the market from 26 May 2021 pursuant to paragraphs 3, 3a, 3b and 3f of this Article, may continue to be made available on the market or put into service."}]},
    {"name": "Two wrong figures", "question": "What is the starting dose of Ozempic and after how many weeks is it increased?",
     "answer": "The starting dose of Ozempic is 0.5 mg once weekly, and after 2 weeks it is increased to 1 mg.", "documents": [{"title": OZEMPIC, "text": DOSE, "source": "ema-ozempic-en"}]},
]
