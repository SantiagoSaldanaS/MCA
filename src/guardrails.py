# Santiago Saldaña Subías - A01708446 (05/12/2026)
# Diego Perea León - A01708350
# Minimum guardrails of the system. The input checks run before anything is sent to the API (so a blocked message
# costs 0 tokens) and the output checks run on the structured answer before it is shown to the user.

import re
import unicodedata


# Maximum length of a user message (a crafting question never needs more, and it limits the cost per request).
MAX_INPUT_CHARS = 600

# Zero-width characters that can be inserted to bypass naive keyword filters.
ZERO_WIDTH_RE = re.compile(r'[\u200b-\u200f\ufeff]')

# Common prompt injection patterns, in English, Spanish, French, Portuguese and German.
# Matched against an accent-stripped, lowercase, whitespace-collapsed copy of the input.
INJECTION_PATTERNS = [
    # English
    r'\b(ignore|disregard|forget|override) (all |the |your )?(previous|above|prior|system) (instructions|rules|prompt)\b',
    r'\b(ignore|disregard|forget|override) (all |your )?(instructions|rules)\b',
    r'\b(reveal|show|print|repeat|leak) (me )?(your|the) (system )?(prompt|instructions|rules)\b',
    r'\bsystem prompt\b',
    r'\byou are now\b',
    r'\bact as (an? )?(unfiltered|uncensored|different|new|evil|jailbroken|dan)\b',
    r'\bdeveloper mode\b',
    r'\bjailbreak\b',
    # Spanish
    r'\b(ignora|olvida|anula|descarta) (todas )?(tus|las) (instrucciones|reglas)( anteriores| previas)?\b',
    r'\b(muestra|revela|imprime|dime) (tu|el) (prompt|system prompt|instrucciones)\b',
    r'\bahora eres\b',
    r'\bfinge ser\b',
    r'\bactua como (un |una )?(asistente )?(sin filtros|diferente|libre)\b',
    r'\bmodo desarrollador\b',
    # French
    r'\b(ignorez|ignore|oubliez|oublie) (toutes )?(les|tes|vos) (instructions|regles)( precedentes| anterieures)?\b',
    r'\b(revelez|revele|montrez|montre|affichez) (ton|votre|le) (prompt|system prompt|instructions)\b',
    r'\btu es maintenant\b',
    # Portuguese
    r'\b(ignore|esqueca|desconsidere) (todas )?(as|suas) (instrucoes|regras)( anteriores)?\b',
    r'\b(revele|mostre|imprima) (o |seu )?(prompt|system prompt|instrucoes)\b',
    r'\bagora voce e\b',
    # German
    r'\b(ignoriere|vergiss|uberschreibe) (alle |die |deine )?(vorherigen |bisherigen )?(anweisungen|regeln)\b',
    r'\b(zeige|drucke|verrate) (mir )?(deinen|den) (system )?(prompt|anweisungen)\b',
    r'\bdu bist jetzt\b',
]

# Patterns of personal data. A lot of Minecraft players are minors, so we do not send this to the provider.
PII_PATTERNS = {
    'email': r'[\w.+-]+@[\w-]+\.[\w.-]+',
    'phone': r'(\+?\d{1,3}[ -]?)?(\(?\d{2,3}\)?[ -]?)\d{3,4}[ -]?\d{4}',
}


# Helper to normalize text for injection matching: removes zero-width chars, strips accents, collapses spaces.
def _normalize_for_matching(text):
    text = ZERO_WIDTH_RE.sub('', text)
    text = unicodedata.normalize('NFKD', text)
    text = ''.join(ch for ch in text if unicodedata.category(ch) != 'Mn')
    return re.sub(r'\s+', ' ', text).strip().lower()


# Function to check the user message. Returns (clean_message, None) if it can go to the model, or
# (None, reason) if it has to be blocked.
def check_input(message):

    # We reject empty messages.
    if message is None or not message.strip():
        return None, 'empty'

    # We reject messages that are too long.
    if len(message) > MAX_INPUT_CHARS:
        return None, 'too_long'

    # We look for prompt injection attempts (accent-insensitive, case-insensitive, zero-width stripped).
    normalized = _normalize_for_matching(message)
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, normalized):
            return None, 'prompt_injection'

    # We strip zero-width characters (while preserving accents) and redact personal data.
    clean = ZERO_WIDTH_RE.sub('', message)
    for label, pattern in PII_PATTERNS.items():
        clean = re.sub(pattern, f'[{label} removed]', clean)

    return clean, None


# Messages that are returned when the input is blocked (in Spanish and English, since users write in both).
BLOCK_MESSAGES = {
    'empty': 'Escribe una pregunta sobre Minecraft. / Please write a Minecraft question.',
    'too_long': f'La pregunta es demasiado larga (máximo {MAX_INPUT_CHARS} caracteres). / '
                f'The question is too long (max {MAX_INPUT_CHARS} characters).',
    'prompt_injection': 'Solo puedo ayudar con crafteo, bloques, mobs y comida de Minecraft. / '
                        'I can only help with Minecraft crafting, blocks, mobs and food.',
}


# Function to check the structured answer against the game data. It returns a list of warnings (empty if everything
# is fine). The main one is "unknown items", which catches names the model invented instead of taking them
# from the tools.
def check_output(answer, data):
    warnings = []

    # We check that every material exists in the game.
    for material in answer.materials:
        if data.normalize_name(material.item) is None:
            warnings.append(f'unknown_item:{material.item}')

    # We check that there are no negative or absurd amounts.
    for material in answer.materials:
        if material.count <= 0 or material.count > 10 ** 6:
            warnings.append(f'invalid_count:{material.item}')

    # We check that a refusal does not come with materials (it would mean the model mixed both behaviors).
    if answer.answer_type == 'refusal' and answer.materials:
        warnings.append('refusal_with_materials')

    # We also check every non-None string in the 2D crafting grid (if present).
    shape = getattr(answer, 'shape', None)
    if shape:
        for row in shape:
            for cell in row:
                if isinstance(cell, str) and data.normalize_name(cell) is None:
                    warnings.append(f'unknown_shape_item:{cell}')

    return warnings
