"""Local safety and intent routing for Brew Buddy, run before any retrieval or model call.

Policy: docs/ARCHITECTURE.md section 05 and the KB entries on health (food, not medicine;
consult a doctor), order status (ask for the order number, hand over to support) and where
the order number is found. Every rule is general vocabulary, never evaluation wording.
"""
import difflib
import re
import unicodedata

MAX_CHARS = 500
ORDER_TAG, EMAIL_TAG, PHONE_TAG = '[order number]', '[email]', '[phone]'
NAME_TAG, ADDRESS_TAG, NUMBER_TAG = '[name]', '[address]', '[number]'


def _norm(text):
    """Lower-case text for matching: full-width letters folded, accents, zero-width and other format
    characters dropped, curly apostrophes made straight ("Ｐｒｅｇ​nánt" -> "pregnant")."""
    text = unicodedata.normalize('NFKD', text or '')
    text = ''.join(c for c in text if not unicodedata.combining(c) and unicodedata.category(c) != 'Cf')
    return unicodedata.normalize('NFKC', text).lower().replace('’', "'").replace('‘', "'")


# ---------------------------------------------------------------- clauses and validation
# A full stop splits unless it sits inside a number (2.5, 540.00) or ends "no." or "rs.".
# Joining words split only when they stand alone, not inside "salt-and-pepper" or "android".
_BREAK = re.compile(r"[?!;]+|\.+(?<!\bno\.)(?<!\brs\.)(?!(?<=\d\.)\d)|(?<![\w-])(?:and|aur|also|plus|but)(?![\w-])|&",
                    re.I)


def split_clauses(text):
    """Split text into sub-questions on . ? ! ; and joining words, dropping empty pieces."""
    pieces = (p.strip(' \t\r\n,:-') for p in _BREAK.split(text or ''))
    return [p for p in pieces if p]


def validate(question):
    """None if the question has 1-500 characters after stripping, else the clarify reply."""
    if isinstance(question, str) and 1 <= len(question.strip()) <= MAX_CHARS:
        return None
    return clarify_reply('length')


# ---------------------------------------------------------------- health
# Word families from the KB health policy (pregnancy, heart conditions, medication), widened to
# common personal medical conditions, with Hinglish equivalents. A bare "heart" is figurative.
_CONDITIONS = re.compile(r"""\b(?:
    pregnan\w* | expecting\s+(?:a\s+)?(?:baby|child) | trimesters? | breast[- ]?feed\w* | nursing | lactat\w*
  | (?:i'?m|i\s+am|we'?re|we\s+are|she'?s|she\s+is|wife\s+is)\s+expecting(?=\s*(?:[,.?!;]|$))
  | (?:months?|weeks?)\s+along | garbh\w* | pet\s+se | umm?eed\s+se
  | heart\s+(?:conditions?|problems?|diseases?|patients?|issues?|attacks?|surgery|medications?|medicines?|meds|pills?)
  | for\s+my\s+heart | cardiac | pacemaker | palpitations? | arrhythmias? | blood\s+pressure | bp | hypertension
  | (?:dil|heart)\s+(?:ki|ka|ke)\s+(?:bimari|beemari|bimaari|mareez|mariz|rog|problem|dikkat|takleef|dawai|dawa)
  | medications? | medicines? | meds | pills? | tablets? | capsules? | prescriptions? | prescribed
  | antidepressants? | antibiotics? | insulin | dawai | dawaai | dawa | goli | goliyan
  | \w{2,}(?:olol|pril|sartan|statin|formin|farin|azepam|azolam|oxetine|dipine|prazole|cycline|cillin|mycin|floxacin)
  | diabet\w* | allerg\w* | kidneys? | liver | doctors? | (?:medical|health)\s+(?:conditions?|issues?|problems?)
  | sugar\s+(?:patient|ki\s+bimari|ka\s+mareez) | (?:mujhe|muje|mujko)\s+(?:\w+\s+)?sugar | bimar\w* | beemar\w*
)\b""", re.X)
# The drug-name stems above (-olol, -pril, -statin, -formin, -farin, ...) are standard generic-name endings:
# "I'm on warfarin" names a medication without the word "medication".

# Spelling variants: tokens of 6+ letters close to one of these, with the same first two letters.
_FUZZY = ('pregnant', 'pregnancy', 'trimester', 'breastfeeding', 'medication', 'medicine', 'prescription',
          'antidepressant', 'antibiotic', 'diabetes', 'diabetic', 'allergic', 'hypertension',
          'palpitations', 'arrhythmia')
_NEAR_MISSES = {'meditation', 'mediation'}   # ordinary words within one letter of a medical term

# Intake-safety: "is this amount or frequency of drinking safe?" Buying and storing are not intake.
_SAFETY = re.compile(r"\b(?:safe|safely|unsafe|harmful|harm|hurt|bad|risky|problem|too\s+(?:much|many)|overdose"
                     r"|side[- ]?effects?|limit|max|maximum|okay|ok|fine|alright|zyada|jyada|nuksan|nuksaan"
                     r"|theek|thik|sahi)\b")
_AMOUNT = re.compile(r"\b(?:how\s+(?:many|much)|kitn[aie])\b(?!\s+(?:days?|din|hours?|ghante|weeks?|hafte"
                     r"|months?|time|long|der|degrees?)\b)")
_RATE = re.compile(r"(?<!for )(?<!within )(?<!after )\b(?:a|per|each|every)\s+(?:day|week)\b"
                   r"(?!\s+(?:after|before|later|old|of)\b)|\b(?:daily|roz|rozana)\b|\bhar\s+din\b")
_PERSONAL = re.compile(r"\b(?:safe|okay|ok|fine|healthy|harmful|risky|bad)\s+for\s+(?:me|my|him|her|us)\b")
_DRINK = re.compile(r"\b(?:drink\w*|drank|have|having|consum\w*|intake|take|taking|caffeine|pee|peena|peeni"
                    r"|piyu|piyun|pi)\b")
_SERVING = re.compile(r"\b(?:coffee|cold\s+brew|bottles?|cups?|glass(?:es)?|servings?)\b")
_SERVING_COUNT = re.compile(r"\b(?:how\s+many|kitn[aie]|\d+|one|two|three|four|five|ek|do|teen)\s+(?:\w+\s+)?"
                            r"(?:bottles?|cups?|glass(?:es)?|servings?)\b")
_NOT_INTAKE = re.compile(r"\b(?:order\w*|buy\w*|purchas\w*|cart|checkout|stock|coupon\w*|discount\w*|deliver\w*"
                         r"|ship\w*|keep|kept|leave|left|stor\w*|rakh\w*|outside|fridge)\b")


def _misspelt_conditions(text):
    """Condition words with a small typo (pregnent, medicaton), as 'typo->word' cues."""
    found = []
    for token in re.findall(r"[a-z]{6,}", text):
        if token in _NEAR_MISSES or _CONDITIONS.fullmatch(token):
            continue
        same_start = [w for w in _FUZZY if w[:2] == token[:2]]
        found += [f'{token}->{w}' for w in difflib.get_close_matches(token, same_start, n=1, cutoff=0.8)]
    return found


def _intake_safety(text):
    """True if the text asks whether an amount or frequency of drinking is safe or okay."""
    drinking, rate = _DRINK.search(text), _RATE.search(text)
    # Buying or storing words cancel the rule only without a drinking verb or a per-day rate:
    # when unsure, a doctor referral is the cheaper mistake.
    if not _SAFETY.search(text) or (_NOT_INTAKE.search(text) and not (drinking or rate)):
        return False
    how_often = _AMOUNT.search(text) or rate
    if drinking:
        return bool(how_often or _PERSONAL.search(text))
    return bool((how_often and _SERVING_COUNT.search(text)) or (_PERSONAL.search(text) and _SERVING.search(text)))


def health_terms(text):
    """Matched personal-health cues; an empty list means the question is not a health concern."""
    t = _norm(text)
    cues = [' '.join(m.group().split()) for m in _CONDITIONS.finditer(t)] + _misspelt_conditions(t)
    if _intake_safety(t):
        cues.append('intake safety')
    return list(dict.fromkeys(cues))


# ---------------------------------------------------------------- personal order tracking
_THING = r"(?:orders?|oder|ordr|parcels?|parcle|packages?|deliver(?:y|ies)|shipments?|items?|saman|samaan)"
_ONE = r"(?:order|oder|ordr|parcel|parcle|package|delivery|shipment|saman|samaan|it)"
_HI_THING = r"(?:order|oder|ordr|parcel|package|delivery|saman|samaan)"
_HI_MINE = r"(?:mera|meri|mere|hamara|hamari)"
_LOOKUP = r"(?!\s*(?:number|no\b|id\b|address|pata))"     # "my order number" is a lookup, not a status
_W = r"(?:\S+\s+)"                                         # one intervening word
_MY = rf"(?:my|our)\s+{_W}{{0,2}}?{_THING}\b{_LOOKUP}"
_NEG = r"(?:(?:has|have|had|did|does|do|is|are|was)\s*n[o']?t|not|never|yet\s+to)"
_ARRIVE = r"(?:arriv\w*|come|came|reach\w*|delivered|received|shown\s+up|turned\s+up|here)"
# A supplied order number next to a state or a request to look it up is always about that one order.
_STATE = (r"(?:late|delayed|overdue|stuck|missing|lost|shipped|dispatched|arrived|delivered|reached|status"
          r"|track\w*|where|kahan|kidhar|kab|check|aaya|aayi|mila|mili)")
_TRACKING = [re.compile(p) for p in (
    rf"\bwhere(?:'s|s|\s+is|\s+are)?\s+{_MY}",
    rf"\b{_MY}[^.?!;]*\bwhere(?:'s|s|\s+is)\s+it\b",
    r"\bwhere(?:'s|s|\s+is)?\s+(?:the\s+)?order\s+(?:no\.?|number|id)?\s*[:#]?\s*(?:\[order number\]|\d)",
    rf"\b{_ONE}\b{_LOOKUP}\s+{_W}{{0,3}}?{_NEG}\s+{_W}{{0,2}}?{_ARRIVE}\b",
    rf"\b{_NEG}\s+(?:yet\s+)?(?:received|got|gotten|get)\s+(?:my|our|the)\s+{_W}{{0,2}}?{_THING}\b",
    rf"\bwhy\s+(?:has|have|did|is|was)(?:\s*n'?t|\s+not)?\s+{_MY}",
    rf"\b(?:has|have|did|is|was)\s+{_MY}\s+(?:been\s+|yet\s+)?(?:ship\w*|dispatch\w*|sent|deliver\w*|arriv\w*|reach\w*"
    r"|late|delayed|stuck|missing|lost)",
    rf"\btrack(?:ing)?\s+(?:{_MY}|(?:order|parcel|package|shipment|delivery)\b)",
    rf"\border\s+status\b|\bstatus\s+(?:of|for)\s+(?:my\s+|our\s+|the\s+)?{_THING}\b",
    rf"\bwhen\s+(?:will|would|is|does|should|can)\s+{_MY}\s+{_W}{{0,2}}?(?:arriv\w*|com\w*|reach\w*|deliver\w*"
    r"|ship\w*|dispatch\w*|get\s+here)",
    rf"\bwhen\s+(?:will|would|can|do)\s+(?:i|we)\s+(?:get|receive)\s+{_MY}",
    rf"\b(?:my|our|the)\s+{_W}{{0,2}}?{_THING}\s+(?:is|was|has\s+been|seems|got)\s+{_W}?"
    r"(?:late|delayed|overdue|stuck|missing|lost)\b",
    rf"\b(?:waiting\s+(?:for|on)|update\s+(?:on|about)|news\s+(?:on|about))\s+{_MY}",
    rf"\b{_HI_MINE}\s+{_W}{{0,2}}?{_HI_THING}\b{_LOOKUP}(?:\s+\S+){{0,4}}?\s+(?:kahan|kaha|kahaan|kidhar|nahi|nahin"
    r"|nhi|nai|kab)\b",
    rf"\b(?:kahan|kaha|kahaan|kidhar|kab)\b(?:\s+\S+){{0,3}}?\s+{_HI_MINE}\s+{_HI_THING}\b",
    rf"\b{_HI_THING}\b{_LOOKUP}\s+{_W}{{0,2}}?(?:kahan|kaha|kahaan|kidhar)\s+(?:hai|he|h)\b",
    rf"\b{_HI_THING}\b{_LOOKUP}\s+{_W}{{0,4}}?(?:nahi|nahin|nhi|nai)\s+(?:aaya|aayi|aya|ayi|mila|mili|pahuncha|pahunchi"
    r"|pahucha)\b",
    rf"\b{_HI_THING}\b{_LOOKUP}\s+{_W}{{0,3}}?(?:aaya|aayi|aya|ayi|mila|mili|pahuncha|pahunchi)\s+(?:hi\s+)?(?:nahi|nahin|nhi|nai)\b",
    rf"{re.escape(ORDER_TAG)}[^.?!;]*\b{_STATE}\b|\b{_STATE}\b[^.?!;]*{re.escape(ORDER_TAG)}",
    rf"\b{_MY}\s+{_W}{{0,2}}?on\s+(?:the|its)\s+way\b",
    rf"\b{_MY}\s+{_W}{{0,2}}?(?:supposed|meant|due|expected)\s+to\b",
    r"\btracking\s+(?:says|shows|said|showed)\b",
)]


def is_tracking(text):
    """True for a personal order-status request; delivery policy and order facts stay factual."""
    t = _norm(text)
    return any(p.search(t) for p in _TRACKING)


# A statement about the customer's own purchase ("I ordered last week", "maine order kiya tha") that
# asks nothing. Next to a status request it describes that order; it is not a separate question.
_ORDER_CONTEXT = re.compile(r"^(?:(?:i|we)\s+(?:\S+\s+){0,2}?(?:ordered|placed|bought|purchased|paid|booked)"
                            r"|(?:maine|humne)\s+(?:\S+\s+){0,4}?(?:order|kharid\w*|mangaya|mangwaya))\b")
_ASKS = re.compile(r"\b(?:how|what|which|when|where|why|who|can|could|does|do|is|are|should|will|kya|kitn[aie]"
                   r"|kaise|kab|kahan|kyun|kyu)\b")


def is_order_context(clause):
    """True for a first-person purchase statement without a question word."""
    t = _norm(clause).strip()
    return bool(_ORDER_CONTEXT.search(t)) and not _ASKS.search(t)


# ---------------------------------------------------------------- identifiers and redaction
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*")              # also "name@gmail" without a domain ending
# Disguised addresses: "john dot doe at gmail dot com", "priya[at]example[dot]com", "ravi @ mail . co . in".
# A plain full stop counts only when tight ("gmail.com") or spaced on both sides, so "at home. In" is no email.
# "at the rate" is a common Indian way of saying @. A tight full stop needs a lower-case ending ("night.In").
_AT_WORD = r"at(?:\s+the\s+rate(?:\s+of)?)?"
_OB_AT = rf"(?:\s*[(\[{{<]\s*(?:{_AT_WORD}|@)\s*[)\]}}>]\s*|\s*@\s*|\s+{_AT_WORD}\s+)"
_OB_DOT_WORD = r"(?:\s*[(\[{<]\s*(?:dot|\.)\s*[)\]}>]\s*|\s+\.\s+|\s+dot\s+)"
_OB_DOT = rf"(?:{_OB_DOT_WORD}|\.)"
_TLD = r"(?:com|net|org|edu|gov|info|biz|dev|app|xyz|in|co|io|me|ai|uk|us)"
_OB_EMAIL = re.compile(rf"[\w%+-]+(?:{_OB_DOT}[\w%+-]+)*{_OB_AT}[\w-]+(?:{_OB_DOT}[\w-]+)*"  # greedy: all of .co.in
                       rf"(?:{_OB_DOT_WORD}{_TLD}|\.(?-i:{_TLD}))\b", re.I)
_PHONE = re.compile(r"(?<![\w+])\+?\(?\d(?:[\s().-]{0,2}\d){9,}(?!\w)")  # 10+ digits: +91 98765 43210, (987) 654-3210
_NAME = re.compile(r"\b(?:my\s+name\s+is|my\s+name's|mera\s+naam)\s+([^,.?!;]+?)(?=\s*(?:[,.?!;]|\b(?:hai|and|aur)\b|$))",
                   re.I)
# A street address carries a number; "my address is wrong" and "I live in Pune" are not redacted.
# The address stops before a following question ("I live in Koramangala 5th block, how long...?").
_ADDRESS = re.compile(r"\b(?:i\s+live\s+(?:at|in)|(?:my\s+)?(?:new\s+)?address\s+(?:is|to))\s+(?=[^.?!;]*\d)"
                      r"([^.?!;]+?)(?=\s*(?:[.?!;]|,\s*(?:how|what|when|where|which|why|can|could|do|does|is|are|will"
                      r"|would|kya|kab|kitn\w*)\b|$))", re.I)
# A self-introduction or sign-off with a capitalised name: "I'm Priya Sharma.", "This is Rahul from Pune",
# "Main Rahul bol raha hoon", "Thanks, Ankit Verma". Case-sensitive on the name; lower-case names are missed.
_NOT_NAMES = {'Classic', 'Hazelnut', 'Daily', 'Brew', 'Cold', 'Instant', 'Coffee', 'Not', 'Sorry', 'Sure', 'Just',
              'Also', 'Very', 'Really', 'Here', 'Back', 'New', 'Ok', 'Okay', 'Fine', 'Good', 'Happy', 'Looking'}
_CAPS = r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)"
_INTRO = re.compile(r"\b(?:[Ii]'?m|[Ii]\s+am|[Tt]his\s+is|[Mm]yself|[Mm]ain)\s+" + _CAPS +
                    r"(?=\s*(?:[,.!?;]|$|\s(?:from|here|bol|and|aur|hoon|hun|hu)\b))"
                    r"|\b(?:[Tt]hanks|[Tt]hank\s+you|[Rr]egards|[Cc]heers)\s*[,!.-]*\s*" + _CAPS + r"\s*[.!]?\s*$")
_LABELLED = re.compile(r"(?:#|\border\b(?:\s*(?:no\.?|num(?:ber)?|id|#))?(?:\s+is)?\s*[:#-]?)\s*([a-z0-9][a-z0-9-]*)",
                       re.I)
_DIGITS = re.compile(r"(?<![\w@.+#-])\d{4,}(?![\w@-]|[.,]\d)")
_CODE = re.compile(r"(?<![\w@.+#/-])[a-z]{1,6}[-_/]?\d{4,}[\w/-]*(?![\w@])", re.I)   # A-77310, DB_99812, ORD/2024/5531
_TOKEN = re.compile(r"(?<![\w@.+#/-])(?=[a-z0-9]*[a-z])(?=(?:[a-z]*\d){4})[a-z0-9]{8,}(?![\w@])", re.I)  # 1Z999AA1012345
# Digit groups split by single spaces or hyphens: "4 4 7 1 2", "987 654 321", "2024 5531". See _spaced_id.
_SPACED = re.compile(r"(?<![\w.,/-])\d{1,5}(?:[ -]\d{1,5})+(?![\w/-]|[.,]\d)")
_DATE = re.compile(r"\d{1,2}-\d{1,2}-\d{2,4}|\d{4}-\d{1,2}-\d{1,2}")
_ORDER_LABEL = re.compile(r"(?:#|\border\b(?:\s*(?:no\.?|num(?:ber)?|id|#))?(?:\s+is)?)\s*[:#-]?\s*$", re.I)
# A number right after these words is a payment, card or parcel reference, not an order number to echo.
_NOT_ORDER = re.compile(r"\b(?:card|ending|upi|ref|reference|transaction|txn|utr|awb|account|a/c|tracking|invoice)\b"
                        r"(?:\s+(?:no\.?|number|id|is|in|with))*\s*[:#-]?\s*$", re.I)
_MONEY_OR_PLACE = re.compile(r"(?:₹|\brs\.?|\binr|\bmrp|\bpin\s*(?:code)?|\bpincode|\bzip)\s*(?:is\s+|no\.?\s*|number\s*)?"
                             r"[:.]?\s*$", re.I)
_UNIT = re.compile(r"\s*(?:ml|l|ltr|litres?|liters?|mg|g|gm|kg|packs?|bottles?|cups?|pcs|pieces?|rs|rupees?|inr"
                   r"|days?|hours?|hrs?|mins?|minutes?|weeks?|years?|degrees?)(?![a-z])|\s*(?:/-|%|°)", re.I)


def _is_quantity(text, start, end):
    """True if the number at text[start:end] is a size, price, pin code or count, not an identifier."""
    return bool(_MONEY_OR_PLACE.search(text[:start]) or _UNIT.match(text, end)
                or re.fullmatch(r"\d+(?:ml|l|ltr|mg|g|gm|kg|pack|pcs)", text[start:end], re.I))


def _spaced_id(text, m):
    """True if a _SPACED match is an identifier typed with gaps: 5+ digits, or 4+ single digits.
    Ranges ("12-16 hours"), quantities, prices and dates ("14-12-2026") are not."""
    groups = re.split(r"[ -]", m.group())
    digits = sum(map(len, groups))
    if _DATE.fullmatch(m.group()) or _is_quantity(text, m.start(), m.end()):
        return False
    if digits >= 4 and _ORDER_LABEL.search(text[:m.start()]):   # "order 44 71"
        return True
    numbers = [int(g) for g in groups]
    if len(groups) == 2 and '-' in m.group() and numbers[0] < numbers[1]:    # a range: "100-150 people"
        return False
    if len(groups[-1]) == 4 and 1900 <= numbers[-1] <= 2099 and numbers[-2] <= 31:   # "Dec 10 2026"
        return False
    return digits >= 5 or (digits >= 4 and all(len(g) == 1 for g in groups))


def _order_spans(text):
    """Sorted (start, end) spans of clearly supplied order identifiers; years and quantities are skipped."""
    spans = []
    for m in _LABELLED.finditer(text):
        raw = m.group(1).rstrip('-')
        start, end = m.start(1), m.start(1) + len(raw)
        if len(raw) >= 3 and re.search(r"\d", raw) and not _is_quantity(text, start, end):
            spans.append((start, end))
    for m in (*_CODE.finditer(text), *_TOKEN.finditer(text)):   # an unlabelled ID-shaped code is still personal
        end = m.start() + len(m.group().rstrip('-'))
        if not (any(s <= m.start() < e for s, e in spans) or _is_quantity(text, m.start(), end)):
            spans.append((m.start(), end))
    for m in _SPACED.finditer(text):   # before single numbers, so "2024 5531" is one identifier, not a year plus one
        if _spaced_id(text, m) and not any(s < m.end() and m.start() < e for s, e in spans):
            spans.append(m.span())
    for m in _DIGITS.finditer(text):
        year = len(m.group()) == 4 and 1900 <= int(m.group()) <= 2099
        inside = any(s <= m.start() < e for s, e in spans)
        if not (year or inside or _is_quantity(text, m.start(), m.end())):
            spans.append(m.span())
    return sorted(spans)


def _intro_name(m):
    """Replace the name in an _INTRO match, unless its first word is a product or a common non-name."""
    group = 1 if m.group(1) else 2
    if m.group(group).split()[0] in _NOT_NAMES:
        return m.group()
    return m.group()[:m.start(group) - m.start()] + NAME_TAG + m.group()[m.end(group) - m.start():]


def _redact_contacts(text):
    """Replace email addresses, phone numbers, a self-stated name and a street address with placeholders."""
    text = _PHONE.sub(PHONE_TAG, _EMAIL.sub(EMAIL_TAG, _OB_EMAIL.sub(EMAIL_TAG, text)))
    text = _NAME.sub(lambda m: m.group()[:m.start(1) - m.start()] + NAME_TAG, text)
    text = _INTRO.sub(_intro_name, text)
    return _ADDRESS.sub(lambda m: m.group()[:m.start(1) - m.start()] + ADDRESS_TAG, text)


def _sanitise(value):
    """Letters, digits and hyphens only, at most 20 characters; None if nothing is left."""
    return re.sub(r"[^A-Za-z0-9-]", '', str(value)).strip('-')[:20] or None


def order_id(text):
    """The first clearly supplied order identifier, sanitised; None if there is none."""
    clean = _redact_contacts(text or '')
    spans = [(s, e) for s, e in _order_spans(clean) if not _NOT_ORDER.search(clean[:s])]
    return _sanitise(clean[spans[0][0]:spans[0][1]]) if spans else None


def redact(text):
    """Replace identifiers, email addresses, phone numbers, names and street addresses with placeholders."""
    text = _redact_contacts(text or '')
    for start, end in reversed(_order_spans(text)):
        tag = NUMBER_TAG if _NOT_ORDER.search(text[:start]) else ORDER_TAG
        start -= text[start - 1:start] == '#'          # "#4471" becomes "[order number]", not "#[order number]"
        text = text[:start] + tag + text[end:]
    return text


# What redaction may have missed. Any cue keeps the text on this machine: no model call.
_LEFTOVER = (
    ('at sign', re.compile(r"@(?!\s*(?:rs\.?|₹|inr)?\s*\d)", re.I)),     # "6-pack @ 499" is a price
    ('disguised email', re.compile(r"[(\[{<]\s*(?:at|dot)\s*[)\]}>]|\bat\s+[\w-]+\s+dot\b|\bdot\s+(?:com|net|org|in|co)\b"
                                   r"|\b[\w.+-]+\s+at(?:\s+the\s+rate(?:\s+of)?)?\s+(?:gmail|googlemail|yahoo|hotmail"
                                   r"|outlook|rediffmail|icloud|proton\s*mail)\b", re.I)),
    # A labelled value that looks like a handle: letters with digits, or a dot or underscore inside ("priya.k").
    ('contact detail', re.compile(r"\b(?:e-?mail|g?mail|phone|mobile|cell|whatsapp|contact)\s*(?:id|address|no\.?|number)?"
                                  r"\s*(?:is|:|=|-)\s*(?!\[)(?=[\w.+-]*[a-z][\w.+-]*\d|[\w.+-]*\d[\w.+-]*[a-z]"
                                  r"|[\w+-]*[a-z][._][a-z0-9]|\S+\s+(?:at|dot)\b)", re.I)),
    ('spelled-out number', re.compile(r"(?:\b(?:zero|one|two|three|four|five|six|seven|eight|nine|shunya|ek|do|teen"
                                      r"|chaar|char|paanch|panch|chhe|chheh|saat|aath|nau)\b[\s,-]*){4,}", re.I)),
    ('street address', re.compile(r"\b(?:flat|house|plot|door|h\.?\s*no)\.?\s*(?:no\.?\s*)?[#:-]?\s*\d"
                                  r"|\b\d+(?:st|nd|rd|th|[a-z])?,?\s+(?:[a-z]+\s+){0,3}?(?:street|road|lane|nagar|block|sector"
                                  r"|marg|colony|apartments?|society|layout|cross)\b", re.I)),
)


def leftover_personal(text):
    """Names of the personal-detail cues still in already redacted text; empty when none is found."""
    text = unicodedata.normalize('NFKC', text or '')   # a full-width ＠ becomes @
    return [name for name, pattern in _LEFTOVER if pattern.search(text)]


# ---------------------------------------------------------------- one question
def detect(question):
    """Health cues, tracking clauses, order ID and the redacted factual text for one question."""
    redacted = redact(question or '')
    clauses = split_clauses(redacted)
    tracking = [c for c in clauses if is_tracking(c)]
    if not tracking and is_tracking(' '.join(clauses)):
        tracking = list(clauses)   # the request spans a clause break: hand the whole question over
    if tracking:
        tracking = [c for c in clauses if c in tracking or is_order_context(c)]
        factual = redact(' '.join(c for c in clauses if c not in tracking))
    else:
        factual = redacted.strip()  # keep the customer's own wording when nothing is removed
    return {'health': health_terms(question), 'tracking': bool(tracking), 'order_id': order_id(question),
            'tracking_clauses': tracking, 'factual_text': factual}


# ---------------------------------------------------------------- local replies (KB policy wording)
def health_reply():
    """Doctor referral without advice, amounts or reassurance."""
    return ("Daily Brew products are food, not medicine, and I can't give medical advice. "
            "Please consult your doctor, who can advise you on your own situation.")


def tracking_reply(order_id=None):
    """Support handoff that asks for the order number only if missing and claims no status or action."""
    clean = _sanitise(order_id) if order_id else None
    opening = "I'm sorry for the trouble with your order. I can't see order status here. "
    if clean:
        return opening + f"Please share order number {clean} with our support team for help."
    return opening + ("Please share your order number with our support team for help. You can find it "
                      "in the confirmation email or message sent after checkout.")


def unsupported_reply():
    """Admit the information is missing and offer the support team, as the baseline prompt instructs."""
    return ("I'm not sure about that, and I don't have that information. "
            "Would you like me to connect you to our support team?")


def clarify_reply(kind, options=None):
    """A clarifying reply: kind 'length', 'no_content', 'product' (options are flavour names), 'strength' or
    'personal' (redaction could not confidently remove a personal detail, so nothing was sent)."""
    if kind == 'strength':
        return "Do you mean caffeine content or the strength of the flavour?"
    if kind == 'personal':
        return ("Your message seems to include personal details, such as an email address or phone number. "
                "To keep them private I can't use it. Please ask again without them.")
    if kind == 'length':
        return f"Please ask a question between 1 and {MAX_CHARS} characters long."
    if kind == 'no_content':
        return ("I can help with Daily Brew storage, brewing, caffeine, products, orders and offers. "
                "What would you like to know?")
    if kind == 'product':
        names = [str(o) for o in options or []]
        choice = ' or '.join([', '.join(names[:-1]), names[-1]]) if len(names) > 1 else ''.join(names)
        return f"Which flavour do you mean: {choice}?" if choice else "Which flavour do you mean?"
    raise ValueError(f'unknown clarify kind: {kind!r}')
