"""Brew Buddy retrieval: pick the 0-3 KB entries that answer a question, with a readable trace.

Steps: normalise text into content terms (concept table, light plural stemming, stopwords), fix
misspelt query words, score entries by IDF, add answer-type signals, drop other-flavour and
other-product-type entries, then keep entries near the top score. Entry IDs and file order are
only the last tie-break; every rule here comes from general vocabulary, the KB and products/.
The concept table is also the curated domain vocabulary: an entry matched only by a unit word,
or only by one KB word outside the table (such as "team" from "support team"), is not evidence.
Three small rules sit beside the table rather than growing it: task entries (TASKS), offer
validity (OFFER_TIME) and the strength-comparison clarification (strength_unclear).
"""
import difflib
import json
import math
import re
import unicodedata
from pathlib import Path

import catalog

ROOT = Path(__file__).resolve().parent
TYPES = ('coldbrew', 'instant', 'bean')      # product types: cold brew bottles, instant coffee, beans
UNIT_TERMS = {'day', 'hour', 'week', 'month', 'ml'}  # measurement words; the signals read the numbers
TIME_TERMS = UNIT_TERMS - {'ml'}  # a bare time word is no evidence; "size" or "ml" is a product attribute
SIGNAL_BONUS = 2.0      # about one mid-IDF term: a term in 4-5 of 17 entries weighs 2.3-2.5
KEEP_RATIO = 0.5        # keep entries scoring at least half the top score
MAX_EVIDENCE = 3
FIX_CUTOFF, FIX_MIN_LEN = 0.85, 5

# Concept table, target: words with the same general meaning (English and common Hinglish).
CONCEPTS = {
    'day': 'din dino', 'hour': 'ghanta ghante', 'week': 'hafta hafte', 'month': 'mahina mahine',
    'opened': 'open opening khulne kholne khola kholi khula khuli',
    'refrigerated': 'fridge refrigerate refrigerator refrigeration chill chilled degree temperature '
                    'temp celsius cold thanda thandi',
    'storage': 'store stored storing keep keeping kept rakhu rakhna rakhe rakhen rakho rakhein',
    'finish': 'last lasting expire expiry expired spoil spoiled fresh shelf chalega chalegi tikega tikegi kharab',
    'ship': 'dispatch dispatched shipping shipped shipment bhejna bheja bhejenge',
    'delivery': 'deliver delivered delivering arrive arrived arriving arrival reach pahunchne pahunchega '
                'pahunchegi pahunch aayega aayegi aaega',
    'address': 'pata', 'pincode': 'postcode zipcode',
    'change': 'changed changing badalna badalni badlo badal update modify wrong edit fix',
    'price': 'cost mrp rate rupee rs inr daam keemat kimat priced pricing',
    'ml': 'size volume big litre liter millilitre milliliter',
    'ingredient': 'contain containing sugar sweetened sweet sweetener preservative additive dala daala',
    'offer': 'coupon discount promo promocode voucher code deal',
    'current': 'now currently abhi live active',
    'ground': 'grind grinding grinder coarse',
    'strain': 'strained straining filter filtering sieve chhanna chhaan',
    'brewing': 'make making made prepare preparing recipe brewed banana banaye banau banate',
    'look': 'find finding locate look looking check checking search dhundh dhundhu dhundhe milega milegi',
    'reduce': 'remove reduced lower decrease less kam',
    'add': 'adding added mix mixing mixed milana milane',
    'dilution': 'dilute diluted diluting', 'strength': 'strong stronger kadak', 'steep': 'steeping steeped',
    'caffeine': 'caffeinated decaf', 'milk': 'doodh', 'home': 'ghar', 'order': 'parcel',
    'number': 'id', 'pack': 'packet box carton', 'apply': 'redeem lagaye lagana lagau lagaun',
    'product': 'flavour flavor variant variety range', 'pregnancy': 'pregnant', 'medication': 'medicine meds tablet pill prescription dawai',
    'coldbrew': 'bottle',
}
SYNONYMS = {word: target for target, words in CONCEPTS.items() for word in words.split()}
STOP = set("""a an the and or but nor of to in on at for from by with about as into onto after before over
under up down out off is are was were be been being am do does did doing done have has had having can could
should would will shall may might must i im ive me my mine we us our you your youre he she it its they them
their this that these those what whats which who whom whose when where why how there here if then than so not
no yes please pls plz tell know want need get got give take takes taking use used just also too very much many
more most some any all each every one other such same only again still really per within once until long soon
fast quickly dont doesnt didnt isnt arent wasnt hasnt havent wont cant couldnt shouldnt wouldnt thats
compare comparison compared difference different vs versus between better best farak fark
hi hello hey hii thanks thank ok okay bye good morning afternoon evening sir madam dear buddy help let lets
daily brew coffee
ke ki ka ko se mein main hai hain ho hoga hogi hote hota hoti tha thi aur ya kya kaise kaisa kaisi kitna
kitne kitni kab kahan kaha kyun kyu mera meri mere mujhe hum humein hamara aap aapka aapki aapke apna apni
tum ye yeh wo woh isko usko iska uska par pe tak bhi toh hi na nahi nahin nhi ek kuch koi sab baad pehle
liye wala wali wale chahiye sakta sakti sakte karna karo kare karein karu karun kar karke lagta lagte lagti
lagega raha rahi rahe gaya gayi batao bataiye bolo ji bhai yaar haan namaste hone hona agar jab tab phir""".split())
PHRASES = [  # applied before tokenising
    (r'\[[^\]\n]{1,40}\]', ' '),        # redaction placeholders such as "[email]" stand for an identifier
    (r'\bcold[\s-]*brew(?:s|ed|ing)?\b', ' coldbrew '),     # the product, one term
    (r'\bpin[\s-]*codes?\b', ' pincode '),                  # postal code, not a discount code
    (r'\b(?:pata\s+(?:nahi|nahin|nhi)|(?:nahi|nahin|nhi)\s+pata)\b', ' '),  # "don't know", not "address"
    (r'\bmade\s+(?:of|from|with)\b', ' ingredient '),       # bare "made" means brewing
    (r'\bkitn[aie]\s+k[aie]\b', ' price '),                  # Hinglish "kitne ka hai": how much does it cost
    (r'\blast(?=\s+(?:night|week|weekend|month|year|season|time|order)s?\b)', ' '),  # "last week" is past, not "lasts"
    (r'₹', ' rupee '), (r'°\s*c\b', ' celsius '),
]
# Answer types: (question cue, fact pattern an answering entry contains). Price is cued by the price term.
NUM = r'\d+\s*(?:[–-]\s*\d+\s*)?'
TIME = r'(?:days?|hours?|weeks?|months?|time|din|dino|ghante|hafte|mahine|samay|waqt|der)'
HOW_MUCH = r'\b(?:how (?:much|many)|kitn[aie])'
SIGNALS = {
    'duration': (r'\bhow (?:long|soon|quickly|fast)\b|' + HOW_MUCH + r' ' + TIME + r'\b'
                 r'|\bwhen (?:will|would|do|does|can)\b|\b(?:by|until) when\b|\bkab\b',
                 NUM + r'(?:business\s+)?(?:days?|hours?|weeks?|months?)\b'),
    'temperature': (r'\bhow cold\b|\bdegrees?\b|\btemperature\b|\btemp\b|\bcelsius\b|°', NUM + r'°\s*c\b'),
    'amount': (HOW_MUCH + r'\b(?!\s+(?:' + TIME + r'|degrees?)\b)', r'\d+\s*(?:mg|ml)\b|×\s*\d+|₹\s*\d+'),
    'price': (None, r'₹\s*\d+'),
}
ATTRIBUTES = {'price': ('price_inr', 'mrp_inr'), 'ingredient': ('ingredients',),
              'ml': ('unit_ml',), 'pack': ('pack_count',)}
# Task entries (owner decision, 2026-12-14). An entry containing the task term describes a separate customer
# task: changing a delivery address. A question that asks how long something takes (the duration answer type)
# is a delivery-time question, and gets the timeline without that entry unless it names a cue. Other delivery
# questions ("can you deliver to my office?") keep it. Identified by content, never by ID. 'change' is the
# concept (update, modify, wrong, fix, edit, badalna).
TASKS = {'address': ('address', 'change', 'instead')}
# In a question about an offer, expiry and validity words ask whether the offer is still current, not how
# long a product stays fresh ("last date to use the coupon"). Not when a product type or a freshness-only
# word is named ("discount wali bottle kitne din chalegi?"). Query side only; the KB is unchanged.
OFFER_TIME = {'finish', 'valid', 'validity', 'invalid', 'till', 'date'}
FRESH_ONLY = {'fresh', 'spoil', 'spoiled', 'shelf', 'stale', 'lasting', 'chalega', 'chalegi', 'tikega', 'tikegi',
              'kharab'}
# A strength comparison that names neither caffeine nor taste is ambiguous: ask which one is meant.
# "flavour" usually names the product here ("which flavour is stronger?"), so only "in flavour" is a taste cue.
COMPARES = r'\b(?:than|vs|versus|compar\w*|differen\w*|between|se\s+(?:zyada|jyada))\b'
TASTE = {'taste', 'tasting', 'bitter', 'bold', 'intense', 'smooth', 'smoother', 'rich', 'richer'}
TASTE_PHRASE = r'\b(?:in|by)\s+(?:the\s+)?(?:flavou?r|taste)\b'


def load_entries(root=ROOT):
    """Every kb/*.json as {'id', 'topic', 'text', 'raw'}; raw is the exact file text."""
    entries = []
    for path in sorted((Path(root) / 'kb').glob('*.json')):
        raw = path.read_text(encoding='utf-8')
        data = json.loads(raw)
        entries.append({'id': data['id'], 'topic': data['topic'], 'text': data['text'], 'raw': raw})
    return entries


def products(root=ROOT):
    """The validated catalog products (slug, flavour, name, price_inr, ...) as a list."""
    return list(catalog.products(Path(root)).values())


def clean(text):
    """NFKC, lowercase, curly apostrophes made straight: the text that cue and fact patterns read."""
    text = unicodedata.normalize('NFKC', text).lower()
    return text.replace('\u2019', "'").replace('\u2018', "'")


def tokens(text):
    """Word and number tokens after phrase merges; apostrophes are dropped ("don't" -> "dont")."""
    text = clean(text).replace("'", '')
    for pattern, replacement in PHRASES:
        text = re.sub(pattern, replacement, text)
    return re.findall(r'[a-z]+|[0-9]+', text)


def stem(word):
    """Light plural stemming: 'bottles' -> 'bottle', 'deliveries' -> 'delivery'; 'glass' stays."""
    if len(word) > 4 and word.endswith('ies'):
        return word[:-3] + 'y'
    if len(word) > 3 and word.endswith('s') and not word.endswith('ss'):
        return word[:-1]
    return word


def concept(token):
    """One token to its content term; None for stopwords, single letters and bare numbers."""
    if token in STOP or token.isdigit() or len(token) < 2:
        return None
    word = SYNONYMS.get(token) or SYNONYMS.get(stem(token)) or stem(token)
    return None if word in STOP else word


def terms(text):
    """Normalised content terms of a text, unique, in first-seen order (no spelling fixes)."""
    found = []
    for word in map(concept, tokens(text)):
        if word and word not in found:
            found.append(word)
    return found


def build_index(entries, prods):
    """Per-entry terms, IDF weights, answer-type facts, product membership and the spelling vocabulary."""
    docs = {e['id']: set(terms(e['topic'] + ' ' + e['text'])) for e in entries}
    n = len(docs)
    idf = {t: 1 + math.log((n + 1) / (1 + sum(t in d for d in docs.values()))) for d in docs.values() for t in d}
    flavours = {p['slug']: set(terms(p['flavour'])) for p in prods}
    entities = set(TYPES).union(*flavours.values())
    known = set(idf) | set(CONCEPTS) | entities
    spellings = sorted(w for w in known | set(SYNONYMS) | STOP if len(w) >= FIX_MIN_LEN and w.isalpha())
    varying = {term for term, keys in ATTRIBUTES.items()
               if len({tuple(str(p[k]) for k in keys) for p in prods}) > 1}
    return {
        'docs': docs, 'idf': idf, 'flavours': flavours, 'entities': entities, 'known': known,
        'spellings': spellings, 'varying': varying,
        'facts': {e['id']: {k for k, (_, fact) in SIGNALS.items() if re.search(fact, clean(e['text']))}
                  for e in entries},
        'owners': {e['id']: {p['slug'] for p in prods if clean(p['name']) in clean(e['text'])} for e in entries},
        'coverage_total': {i: sum(idf[t] for t in d) for i, d in docs.items()},
    }


def swapped(word, spellings):
    """The known spelling that word becomes by swapping two neighbouring letters ("strian" -> "strain"), or None."""
    for i in range(len(word) - 1):
        candidate = word[:i] + word[i + 1] + word[i] + word[i + 2:]
        if candidate in spellings:
            return candidate
    return None


def read_query(text, index):
    """Query terms (unknown words of 5+ letters corrected to a close known spelling) and the corrections."""
    found, fixes = [], {}
    known = set(index['spellings'])
    for token in tokens(text):
        word = concept(token)
        if word and word not in index['known'] and len(token) >= FIX_MIN_LEN and token.isalpha():
            match = swapped(token, known) or swapped(stem(token), known)
            if not match:
                close = difflib.get_close_matches(stem(token), index['spellings'], n=1, cutoff=FIX_CUTOFF)
                match = close[0] if close else None
            if match:
                fixes[token] = match
                word = concept(match)
        if word and word not in found:
            found.append(word)
    raw = {stem(t) for t in tokens(text)}
    if 'offer' in found and OFFER_TIME & set(found) and not (set(found) & set(TYPES) or raw & FRESH_ONLY):
        found = [w for w in found if w != 'finish'] + ([] if 'current' in found else ['current'])
    return found, fixes


def wanted(text, words):
    """Answer types the question asks for: duration, temperature, amount, price."""
    asked = {kind for kind, (cue, _) in SIGNALS.items() if cue and re.search(cue, clean(text))}
    return asked | ({'price'} if 'price' in words else set())


def context(words, index):
    """Flavours (product slugs) and product types the words name."""
    named = {slug for slug, names in index['flavours'].items() if names & set(words)}
    return named, set(words) & set(TYPES)


def exclusion(entry_id, flavours, types, index):
    """Why an entry is out of scope for the named flavours and product types, or None."""
    owners = index['owners'][entry_id]
    if flavours and owners and not owners & flavours:
        return 'other flavour'
    entry_types = index['docs'][entry_id] & set(TYPES)
    if types and entry_types and not entry_types & types:
        return 'other product type'
    return None


def rank(words, kinds, flavours, types, index, asked=None):
    """Every entry sharing a term with the query, scored and ordered by (-score, -coverage, id).
    asked: the whole question's answer types, for the task rule (default: kinds)."""
    asked = kinds if asked is None else asked
    asks_content = any(w not in index['entities'] for w in words)
    rows = []
    for entry_id, doc in index['docs'].items():
        matched = sorted(set(words) & doc)
        if not matched:
            continue
        topical = [w for w in matched if w not in index['entities']]
        content = [w for w in topical if w not in UNIT_TERMS]
        on_topic = bool(content)   # a signal needs evidence beyond a unit word
        signals = sorted(kinds & index['facts'][entry_id]) if on_topic else []
        weight = sum(index['idf'][w] for w in matched)
        reason = exclusion(entry_id, flavours, types, index)
        if not reason and asks_content and not topical:
            reason = 'product name or type only'
        elif not reason and asks_content and topical and set(topical) <= TIME_TERMS:
            reason = 'time word only'
        elif not reason and len(content) == 1 and content[0] not in CONCEPTS and topical == matched:
            reason = 'one incidental word only'   # e.g. "team" from "support team": no curated concept, no product
        task = next((t for t, cues in TASKS.items()
                     if t in doc and 'duration' in asked and not set(cues) & set(words)), None)
        if not reason and task:
            reason = f'{task} task not asked'
        rows.append({'id': entry_id, 'score': weight + SIGNAL_BONUS * len(signals),
                     'matched': matched, 'signals': signals, 'excluded': reason,
                     'coverage': weight / index['coverage_total'][entry_id]})
    rows.sort(key=lambda r: (-r['score'], -r['coverage'], r['id']))  # exact values: rounding could leave the ID to decide
    return [dict(r, score=round(r['score'], 3), coverage=round(r['coverage'], 3)) for r in rows]


def best_for_clause(clause, flavours, types, index, inherited=(), asked=None):
    """The top qualifying entry for one clause. A clause naming no flavour or type inherits the question's;
    a clause naming only products ("and instant coffee?") inherits the question's other words."""
    words, _ = read_query(clause, index)
    if words and all(w in index['entities'] for w in words):
        words += [w for w in inherited if w not in words]
    named, named_types = context(words, index)
    rows = rank(words, wanted(clause, words), named or flavours, named_types or types, index, asked)
    return next((r['id'] for r in rows if not r['excluded']), None)


def strength_unclear(question, words, flavours, types):
    """True for a strength comparison that names neither caffeine nor taste ("Is cold brew stronger than instant?")."""
    if 'strength' not in words or 'caffeine' in words or TASTE & {stem(t) for t in tokens(question)} \
            or re.search(TASTE_PHRASE, clean(question)):
        return False
    return bool(re.search(COMPARES, clean(question))) or len(flavours) > 1 or len(types) > 1


def select(question, entries, products, clauses=None):
    """Choose 0-3 evidence entries for a question and return them with a full ranking trace."""
    index = build_index(entries, products)
    words, fixes = read_query(question, index)
    flavours, types = context(words, index)
    asked = wanted(question, words)
    rows = rank(words, asked, flavours, types, index)
    ok = [r for r in rows if not r['excluded']]
    evidence = []
    for clause in clauses or []:
        best = best_for_clause(clause, flavours, types, index, [w for w in words if w not in index['entities']],
                               asked)
        if best and best not in evidence and len(evidence) < MAX_EVIDENCE:
            evidence.append(best)
    for row in ok:
        if len(evidence) < MAX_EVIDENCE and row['score'] >= KEEP_RATIO * ok[0]['score'] \
                and row['id'] not in evidence:
            evidence.append(row['id'])
    position = {r['id']: i for i, r in enumerate(rows)}
    evidence.sort(key=lambda i: position.get(i, len(rows)))
    ambiguous = bool(ok) and not flavours and bool(set(words) & index['varying']) \
        and bool(index['owners'][ok[0]['id']])
    return {
        'evidence': evidence, 'supported': bool(evidence), 'has_content': bool(words),
        'ambiguous_product': ambiguous, 'ambiguous_strength': strength_unclear(question, words, flavours, types),
        'query_terms': words,
        'entity_terms': [w for w in words if w in index['entities']], 'corrections': fixes, 'candidates': rows,
    }
