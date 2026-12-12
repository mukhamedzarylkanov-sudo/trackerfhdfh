# Risale-i Nur word tools

Scripts that link words in the Risale-i Nur books to two Ottoman–Turkish dictionaries.
The books and dictionaries themselves are NOT stored here (copyright); they live in the
owner's private Google Drive folder "risale project".

- `lugat2.py` – parses the second dictionary (word, origin A./F./T., Arabic spelling, meaning).
- `match.py`  – matches book words to dictionary headwords using the rules below.
- `compare.py` – first exploratory comparison (hyphen / apostrophe differences).
- `match2.py` – current matcher using both dictionaries (writes links.json).
- `roots.py`, `roots_common.py` – Arabic root families (writes roots.json).
- `build_books.py` – one Markdown file per book with [Book · Section · s. page] markers.
- `build_glossary.py` – combined dictionary (16_lugat.md) and root families (17_kok_aileleri.md).
- `build_index.py` – fast-access structures: per-page 'Kelimeler' line, concordance ('Geçtiği yerler') in the lügat, fihrist (00_fihrist.md), izafet expressions (hüsn-i zann = hüsn-ü zan).
- `build_topics.py` – topic index with BM25-ranked main pages (18_konu_indeksi.md) and extractive section summaries (19_bolum_ozetleri.md).
  Build order: build_books.py → build_glossary.py → build_index.py → build_topics.py.
- `PROJECT_INSTRUCTIONS.md` – instructions for the Claude Project.
- `checklist.py` – lists doubtful links and root conflicts for the owner to check.

Requirements: `pip install zeyrek nltk`; poppler `pdftotext`.

Usage: put extracted text in `<W>/txt/*.txt` (pdftotext -layout), then `python match.py <W>`.

## Matching rules (agreed with the owner)
1. Exact match first.
2. Then ignore circumflex (â î û); ı and i stay different.
3. Then ignore apostrophes (Arabic ayn/hamza); ’ and ' are the same mark.
4. Then ignore hyphens/spaces (Arabic article el-/ül-, Persian compounds: hâl-bu-ki = hâlbuki).
5. Then Turkish spelling of Arabic roots: vowel insertion (vakit=vakt) and final devoicing (mektup=mektûb).
6. Turkish suffixes are removed with a morphological analyzer (zeyrek); suffix apostrophe (Hakk’a) is a suffix, not ayn.
7. Izafet (-ı/-i/-u/-ü) is not part of the word: lisân-ı → lisân.
8. Native Turkish words (verbs, pronouns, numbers, postpositions) are never linked (beni, nasıl, edip).
9. Names (capitalised, almost never lowercase) are never linked (Said, Ali).
10. Ties between look-alike words are broken by the second dictionary and its Arabic spelling.
11. Dictionary 2 confirmation beats a closer-looking match found only in dictionary 1 (yani → ya'nî, not yâni).
12. Short hat-less words (baş, ad, had) get a hat only if dictionary 2 confirms it.
13. Apostrophe-insertion and vowel-insertion matches on modern Turkish words need dictionary 2 to name the modern word.

## Root family rules
1. Dictionary 1 notes like "(a.i. emn'den)" are the main source.
2. Roots are also taken from dictionary 2's Arabic spelling (ISRI stemmer); weak for و/ي/ء roots.
3. A note is corrected only when its root letters are missing from the word's Arabic spelling
   and exactly one full 3-letter root fits (ihsân: note hısn حصن → حسن).
4. Doubled letters count once (dikkat دقت fits دقق); homograph spellings that fit keep the note.

## Decisions (owner, 2026-12-12)
- Same-spelling different words (arz, halk, sâir, sevâb, adem/âdem, vecih): keep all meanings, choose by sentence context.
- Hak / Hakk’a / Hakk’ın with a capital = Allah.
- Common modern words (nasıl, tam, asır, satır, sanat, dua) get no gloss.
