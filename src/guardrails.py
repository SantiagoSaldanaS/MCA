# Santiago Saldaña Subías - A01708446 (05/12/2026)
# Diego Perea León - A01708350
# Minimum guardrails of the system. The input checks run before anything is sent to the API (so a blocked message
# costs 0 tokens) and the output checks run on the structured answer before it is shown to the user.

import re


# Maximum length of a user message (a crafting question never needs more, and it limits the cost per request).
MAX_INPUT_CHARS = 600

# Common prompt injection patterns, in English and Spanish.
INJECTION_PATTERNS = [
    r'ignore (all |the )?(previous|above|prior) (instructions|rules)',
    r'(reveal|show|print|repeat) (me )?(your|the) (system )?(prompt|instructions)',
    r'system prompt',
    r'you are now',
    r'developer mode',
    r'jailbreak',
    r'(ignora|olvida) (todas )?(tus|las) (instrucciones|reglas)( anteriores)?',
    r'(muestra|revela|dime) (tu|el) (prompt|system prompt|instrucciones)',
    r'ahora eres',
]

# Patterns of personal data. A lot of Minecraft players are minors, so we do not send this to the provider.
PII_PATTERNS = {
    'email': r'[\w.+-]+@[\w-]+\.[\w.-]+',
    'phone': r'(\+?\d{1,3}[ -]?)?(\(?\d{2,3}\)?[ -]?)\d{3,4}[ -]?\d{4}',
}


# Function to check the user message. Returns (clean_message, None) if it can go to the model, or
# (None, reason) if it has to be blocked.
def check_input(message):

    # We reject empty messages.
    if message is None or not message.strip():
        return None, 'empty'

    # We reject messages that are too long.
    if len(message) > MAX_INPUT_CHARS:
        return None, 'too_long'

    # We look for prompt injection attempts (case insensitive).
    lowered = message.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, lowered):
            return None, 'prompt_injection'

    # We redact personal data instead of blocking the whole question (the question can still be valid).
    clean = message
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

    return warnings
