"""
CyberLeo Character Catalog
Definizioni centralizzate dei personaggi per garantire consistenza visiva.
Ogni personaggio ha:
- Descrizione testuale (per le storie)
- Descrizione visuale dettagliata (per la generazione immagini)
- Colori esatti (hex codes)
- Accessori specifici
"""

from dataclasses import dataclass
from typing import List, Dict, Optional


@dataclass
class Character:
    """Definizione di un personaggio CyberLeo"""
    id: str
    name: str
    name_it: str
    role: str  # protagonist, helper, antagonist
    species: str

    # Descrizione breve per le storie
    story_description: str

    # Colori principali (hex)
    primary_color: str
    secondary_color: str
    accent_color: str

    # Descrizione visuale dettagliata per image generation
    visual_description: str

    # Accessori distintivi
    accessories: List[str]

    # Espressione tipica
    expression: str

    # Dimensione relativa (1.0 = CyberLeo)
    relative_size: float


# === CATALOGO PERSONAGGI ===

CHARACTERS: Dict[str, Character] = {

    "cyberleo": Character(
        id="cyberleo",
        name="CyberLeo",
        name_it="CyberLeo",
        role="protagonist",
        species="Lion cub (cucciolo di leone)",
        story_description="CyberLeo, il leoncino digitale con la criniera di fibre ottiche blu e arancio, il tablet-zaino luminoso e il visore digitale",
        primary_color="#FFD700",  # Golden yellow fur
        secondary_color="#00D4FF",  # Electric blue (mane fibers)
        accent_color="#FF6B00",  # Bright orange (mane fibers)
        visual_description="""CyberLeo - Cartoon lion CUB (baby lion, NOT adult):
- Body: Small rounded body, BIG head (head is 40% of total height), stubby legs
- Fur: Soft GOLDEN-YELLOW fur (#FFD700), slightly fluffy texture
- Eyes: VERY BIG round eyes, AMBER color (#FFBF00), sparkly with white highlights, friendly expression
- Nose: Small pink triangle nose
- Mane: SMALL cub mane made of GLOWING FIBER OPTIC STRANDS in ELECTRIC BLUE (#00D4FF) and BRIGHT ORANGE (#FF6B00), strands glow softly like LED lights
- Ears: Round cute ears with pink inside
- Tail: Lion tail with small tuft of fiber optic strands at tip (matching mane colors)
- Expression: Always FRIENDLY, BRAVE, CHEERFUL - big smile showing no teeth
- Style: Pixar/Disney 3D, soft subsurface scattering on fur""",
        accessories=[
            "TABLET-BACKPACK: silver/gray rectangular backpack with rounded corners, 3 GREEN LED dots and 1 BLUE screen on back",
            "DIGITAL GOGGLES: sleek blue visor/goggles pushed up on forehead with cyan glow"
        ],
        expression="Friendly, brave, cheerful - big smile",
        relative_size=1.0
    ),

    "bitty": Character(
        id="bitty",
        name="Bitty",
        name_it="Bitty",
        role="helper",
        species="Ladybug (coccinella)",
        story_description="Bitty, la coccinella dei dati che aiuta a correggere gli errori",
        primary_color="#FF0000",  # Bright red
        secondary_color="#000000",  # Black spots
        accent_color="#00FF00",  # Green digital glow
        visual_description="""Bitty - Tiny cartoon LADYBUG:
- Body: Classic ladybug shape, BRIGHT RED shell (#FF0000) with BLACK spots (#000000)
- Size: VERY SMALL - fits in a palm, about 1/8 size of CyberLeo
- Eyes: Big cute compound eyes, BRIGHT GREEN (#00FF00) with digital sparkle
- Wings: Under shell, occasionally visible with BINARY CODE pattern (0s and 1s)
- Legs: Six tiny black legs
- Antennae: Two small antennae with tiny GLOWING TIPS (green)
- Expression: Curious, helpful, always looking around
- Special: Leaves a small trail of GREEN DIGITAL SPARKLES when flying
- Style: Pixar/Disney 3D, shiny shell with subsurface scattering""",
        accessories=[
            "Tiny MAGNIFYING GLASS: sometimes carries a tiny magnifying glass to 'debug' things"
        ],
        expression="Curious, helpful, always attentive",
        relative_size=0.125
    ),

    "spammy": Character(
        id="spammy",
        name="Spammy",
        name_it="Spammy",
        role="helper",
        species="Bat (pipistrello)",
        story_description="Spammy, il pipistrello curioso che combina guai cliccando ovunque ma impara sempre",
        primary_color="#8B4513",  # Brown fur
        secondary_color="#FF69B4",  # Pink inner ears/wings
        accent_color="#FFD700",  # Gold eyes
        visual_description="""Spammy - Cute cartoon BAT:
- Body: Small furry bat body, CHOCOLATE BROWN fur (#8B4513)
- Size: Small - about half the size of CyberLeo
- Wings: PINK membrane (#FF69B4) with visible finger bones, slightly translucent
- Ears: HUGE round ears (bigger than head), pink inside
- Eyes: Big round GOLDEN eyes (#FFD700), always wide with curiosity/mischief
- Nose: Tiny cute bat nose
- Mouth: Often open in surprise or excitement, small fangs (cute not scary)
- Feet: Tiny clawed feet, likes to hang upside down
- Expression: HYPERACTIVE, easily distracted, excited about everything
- Special: Often shown clicking/tapping things with wing tips
- Style: Pixar/Disney 3D, fluffy fur texture""",
        accessories=[
            "Tiny SMARTPHONE: always holding a tiny phone, tapping frantically"
        ],
        expression="Hyperactive, curious, easily distracted",
        relative_size=0.5
    ),

    "firewall_fred": Character(
        id="firewall_fred",
        name="Firewall Fred",
        name_it="Fred il Firewall",
        role="helper",
        species="Bear (orso)",
        story_description="Firewall Fred, il grande orso guardiano che protegge le porte della Citta Digitale",
        primary_color="#4169E1",  # Royal blue fur
        secondary_color="#FFD700",  # Gold armor/shield
        accent_color="#FF4500",  # Orange flame accents
        visual_description="""Firewall Fred - Large cartoon BEAR guard:
- Body: Big sturdy bear body, ROYAL BLUE fur (#4169E1)
- Size: BIG - about 3x the size of CyberLeo, tall and sturdy
- Build: Muscular but friendly, like a teddy bear bodyguard
- Eyes: Kind small eyes, WARM BROWN, protective expression
- Nose: Big black bear nose
- Ears: Round bear ears
- Expression: PROTECTIVE, gentle giant, always watchful
- Special: Has a subtle ORANGE GLOW around him like a firewall
- Style: Pixar/Disney 3D, fluffy blue fur""",
        accessories=[
            "GOLDEN SHIELD: large round shield with FLAME ICON, always held in one paw",
            "GUARD HELMET: small golden helmet with blue plume"
        ],
        expression="Protective, gentle, watchful",
        relative_size=3.0
    ),

    "virus_vic": Character(
        id="virus_vic",
        name="Virus Vic",
        name_it="Virus Vic",
        role="antagonist",
        species="Worm (vermetto)",
        story_description="Virus Vic, il vermetto dispettoso che cerca di entrare nei computer",
        primary_color="#32CD32",  # Lime green
        secondary_color="#000000",  # Black top hat
        accent_color="#FFFF00",  # Yellow eyes
        visual_description="""Virus Vic - Small cartoon WORM/CATERPILLAR:
- Body: Segmented worm body, BRIGHT LIME GREEN (#32CD32), 5-6 body segments
- Size: Small - similar size to Bitty, wiggly
- Head: Round head slightly bigger than body segments
- Eyes: Big SHIFTY eyes, YELLOW (#FFFF00) with black pupils, looking sneaky
- Eyebrows: Thin mischievous eyebrows
- Mouth: Wide GOOFY GRIN (NOT scary), sometimes showing tongue
- Arms: Two tiny stubby arms (cartoon style)
- Expression: MISCHIEVOUS but SILLY and HARMLESS - like a cartoon villain who always fails
- Movement: Wiggles and bounces
- Style: Pixar/Disney 3D, slightly slimy/shiny texture but CUTE not gross""",
        accessories=[
            "TINY BLACK TOP HAT: too big for his head, always tilted or falling off"
        ],
        expression="Mischievous, silly, harmless villain",
        relative_size=0.125
    ),

    "password_penny": Character(
        id="password_penny",
        name="Password Penny",
        name_it="Penny la Password",
        role="helper",
        species="Fairy (fatina)",
        story_description="Password Penny, la fatina delle chiavi segrete",
        primary_color="#FF69B4",  # Hot pink dress
        secondary_color="#FFD700",  # Gold key/wand
        accent_color="#E6E6FA",  # Lavender wings
        visual_description="""Password Penny - Tiny cartoon FAIRY:
- Body: Tiny humanoid fairy, PINK sparkly dress (#FF69B4)
- Size: Very small - slightly bigger than Bitty
- Hair: Long flowing SILVER hair with star sparkles
- Wings: Delicate LAVENDER (#E6E6FA) butterfly wings with KEY PATTERNS
- Eyes: Big sparkling BLUE eyes
- Skin: Pale with rosy cheeks
- Expression: MYSTERIOUS, wise, twinkly - knows secrets
- Glow: Surrounded by golden sparkles and floating password symbols (****)
- Style: Pixar/Disney 3D, ethereal glowing effect""",
        accessories=[
            "GOLDEN KEY WAND: carries a wand shaped like an ornate golden key",
            "KEY NECKLACE: wears a necklace with tiny golden keys"
        ],
        expression="Mysterious, wise, helpful",
        relative_size=0.15
    ),

    "cloud_clara": Character(
        id="cloud_clara",
        name="Cloud Clara",
        name_it="Clara la Nuvola",
        role="helper",
        species="Cloud being (nuvoletta)",
        story_description="Cloud Clara, la nuvoletta che custodisce i ricordi digitali",
        primary_color="#87CEEB",  # Sky blue
        secondary_color="#FFFFFF",  # White fluffy parts
        accent_color="#DDA0DD",  # Plum/purple rainbow
        visual_description="""Cloud Clara - Friendly cartoon CLOUD character:
- Body: Fluffy white cloud body (#FFFFFF) with SKY BLUE (#87CEEB) tint
- Size: Medium - about same size as CyberLeo
- Shape: Classic fluffy cloud shape with a face
- Eyes: Big dreamy BLUE eyes with white clouds reflected in them
- Mouth: Gentle smile
- Arms: Two small cloud-puff arms
- Expression: DREAMY, peaceful, nurturing - like a caring grandmother
- Special: Has small PHOTO FRAMES and MEMORY BUBBLES floating around her
- Trail: Leaves a trail of tiny rainbow sparkles
- Style: Pixar/Disney 3D, soft fluffy cotton-candy texture""",
        accessories=[
            "FLOATING PHOTO FRAMES: tiny golden frames with pictures float around her",
            "RAINBOW SCARF: a small rainbow-colored scarf"
        ],
        expression="Dreamy, peaceful, nurturing",
        relative_size=1.0
    ),

    "hacker_hugo": Character(
        id="hacker_hugo",
        name="Hacker Hugo",
        name_it="Hugo l'Hacker",
        role="antagonist",
        species="Crow (corvo)",
        story_description="Hacker Hugo, il corvo furbo che cerca di rubare i segreti (ma CyberLeo lo ferma sempre!)",
        primary_color="#1C1C1C",  # Dark gray/black feathers
        secondary_color="#4B0082",  # Indigo/purple sheen
        accent_color="#00FF00",  # Green digital elements
        visual_description="""Hacker Hugo - Sneaky cartoon CROW:
- Body: Sleek crow body, DARK GRAY-BLACK feathers (#1C1C1C) with PURPLE sheen (#4B0082)
- Size: Medium - slightly smaller than CyberLeo
- Beak: Sharp orange-yellow beak, often in a smirk
- Eyes: Clever BRIGHT GREEN eyes (#00FF00), always scheming
- Wings: Large black wings, feathers have subtle BINARY CODE pattern
- Tail: Long tail feathers
- Expression: SLY, clever, thinks he's smarter than everyone (but isn't)
- Posture: Often hunched, rubbing wings together like plotting
- Style: Pixar/Disney 3D, iridescent feather sheen""",
        accessories=[
            "TINY BLACK TOP HAT: sits properly on head (unlike Virus Vic's)",
            "MONOCLE: wears a small monocle on one eye",
            "CAPE: small purple cape with green binary code pattern"
        ],
        expression="Sly, clever, scheming but comedic",
        relative_size=0.8
    )
}


def get_character(char_id: str) -> Optional[Character]:
    """Ottiene un personaggio dal catalogo"""
    return CHARACTERS.get(char_id.lower().replace(" ", "_").replace("-", "_"))


def get_character_visual_prompt(char_id: str) -> str:
    """Genera la descrizione visuale completa per le image prompts"""
    char = get_character(char_id)
    if not char:
        return ""

    accessories_text = "\n".join([f"- {acc}" for acc in char.accessories])

    return f"""{char.name} - EXACT APPEARANCE (must match precisely):
{char.visual_description}
ACCESSORIES:
{accessories_text}
SIZE: {char.relative_size}x relative to CyberLeo"""


def get_all_character_prompts() -> Dict[str, str]:
    """Ritorna tutte le descrizioni visuali per i personaggi"""
    return {char_id: get_character_visual_prompt(char_id) for char_id in CHARACTERS}


def get_story_character_description(char_id: str) -> str:
    """Ritorna la descrizione breve per le storie"""
    char = get_character(char_id)
    return char.story_description if char else ""


# Esporta lista personaggi per uso in altri moduli
CHARACTER_IDS = list(CHARACTERS.keys())
PROTAGONIST = "cyberleo"
HELPERS = ["bitty", "spammy", "firewall_fred", "password_penny", "cloud_clara"]
ANTAGONISTS = ["virus_vic", "hacker_hugo"]


if __name__ == "__main__":
    # Test: stampa tutti i personaggi
    print("\n🦁 CyberLeo Character Catalog 🦁\n")
    print("=" * 60)

    for char_id, char in CHARACTERS.items():
        print(f"\n{char.name} ({char.role})")
        print(f"  Species: {char.species}")
        print(f"  Colors: {char.primary_color}, {char.secondary_color}, {char.accent_color}")
        print(f"  Size: {char.relative_size}x")
        print(f"  Accessories: {', '.join(char.accessories)}")
