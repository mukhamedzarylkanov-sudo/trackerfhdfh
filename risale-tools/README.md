# Risale-i Nur word tools

Scripts that link words in the Risale-i Nur books to two Ottoman–Turkish dictionaries.
The books and dictionaries themselves are NOT stored here (copyright); they live in the
owner's private Google Drive folder "risale project".

- `lugat2.py` – parses the second dictionary (word, origin A./F./T., Arabic spelling, meaning).
- `match.py`  – matches book words to dictionary headwords using the rules below.
- `compare.py` – first exploratory comparison (hyphen / apostrophe differences).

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
