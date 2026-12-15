from .util import rng

SETTINGS = [
    {"name": "The Glass Archipelago", "hdri": ["sunset", "dusk", "sky"], "models": ["rock", "statue", "lantern"],
     "palette": {"sky": [0.20, 0.14, 0.30], "ground": [0.10, 0.14, 0.20], "accent": [0.95, 0.55, 0.25]},
     "locations": [("Glass Causeway", "cliff"), ("Shattered Ruins", "ruins"), ("Prism Spire", "citadel")],
     "magic": "Glass-breath", "cost": "each shard of power erases one memory from your reflection",
     "weather": "petals", "vfx": ["magic_circle", "fireflies", "energy_aura"],
     "factions": ["The Prism Wardens", "Gale-Cartographers", "The Shattered Court"],
     "desc": "Floating islands of fused glass above a sea of storm clouds, where reflections live unlived lives."},
    {"name": "Drowned Shrine of Yomi", "hdri": ["night", "moon", "cloud"], "models": ["rock", "lantern", "statue"],
     "palette": {"sky": [0.02, 0.08, 0.14], "ground": [0.06, 0.12, 0.16], "accent": [0.25, 0.85, 0.90]},
     "locations": [("Flooded Torii Gate", "shrine"), ("Salt-Marsh Path", "salt_marsh"), ("Sunken Bell Hall", "ruins")],
     "magic": "Tide-speaking", "cost": "the sea answers but takes one hour of your future",
     "weather": "rain", "vfx": ["magic_circle", "embers", "energy_aura"],
     "factions": ["The Drowned Court", "Salt Order", "Lantern Assembly"],
     "desc": "A drowned shrine where lanterns burn underwater and the tide remembers every name."},
    {"name": "Kurogane Citadel", "hdri": ["sunset", "evening", "cloud"], "models": ["lantern", "statue", "rock"],
     "palette": {"sky": [0.12, 0.08, 0.10], "ground": [0.10, 0.08, 0.08], "accent": [0.95, 0.20, 0.15]},
     "locations": [("Iron Gate Fortress", "castle"), ("Broken Bridge", "bridge"), ("Obsidian Keep", "citadel")],
     "magic": "Iron-oath", "cost": "every oath tightens around the heart and steals one breath",
     "weather": "embers", "vfx": ["embers", "magic_circle", "energy_aura"],
     "factions": ["Kurogane Clan", "The Ash Legion", "Black Crane Society"],
     "desc": "A fortress of black iron built over an old battlefield where banners never stop burning."},
    {"name": "The Lantern Sea", "hdri": ["night", "moon", "star"], "models": ["lantern", "rock", "statue"],
     "palette": {"sky": [0.02, 0.04, 0.12], "ground": [0.08, 0.08, 0.14], "accent": [1.0, 0.75, 0.30]},
     "locations": [("The Great Bell Tower", "bell_tower"), ("Lantern Village", "village"), ("Sea-Cliff Watch", "cliff")],
     "magic": "Lantern-binding", "cost": "each flame lit burns one cherished memory",
     "weather": "fireflies", "vfx": ["fireflies", "magic_circle", "energy_aura"],
     "factions": ["Bell-Wardens", "Lantern Guild", "The Quiet Fleet"],
     "desc": "A night sea dotted with floating lanterns, each one holding a soul that refused to fade."},
    {"name": "Ashen Lotus Court", "hdri": ["sunset", "sky", "cloud"], "models": ["tree", "statue", "rock"],
     "palette": {"sky": [0.18, 0.10, 0.16], "ground": [0.09, 0.11, 0.08], "accent": [0.95, 0.35, 0.55]},
     "locations": [("Lotus Village", "village"), ("Ashen Forest", "forest"), ("Lotus Shrine", "shrine")],
     "magic": "Lotus-flame", "cost": "the flame blooms only by burning years of your life",
     "weather": "petals", "vfx": ["petals", "magic_circle", "energy_aura"],
     "factions": ["Lotus Court", "The Crimson Veil", "Garden Keepers"],
     "desc": "A court where ash-colored lotus flowers bloom only at dusk and whisper names of the dead."},
    {"name": "Clockwork Monastery", "hdri": ["cloud", "sky", "sunset"], "models": ["statue", "lantern", "rock"],
     "palette": {"sky": [0.12, 0.14, 0.16], "ground": [0.12, 0.11, 0.10], "accent": [0.90, 0.65, 0.20]},
     "locations": [("Broken Gear Cloister", "ruins"), ("Clocktower Gate", "castle"), ("Monastery Shrine", "shrine")],
     "magic": "Gear-soul", "cost": "each turn of the inner clock shortens your own lifetime",
     "weather": "sparks", "vfx": ["embers", "magic_circle", "energy_aura"],
     "factions": ["The Clock Monks", "Brass Guild", "Order of the Second Hand"],
     "desc": "A monastery built inside a colossal clock that stopped at the hour of a forgotten betrayal."},
    {"name": "Frost Bell Sanctuary", "hdri": ["night", "snow", "cloud"], "models": ["tree", "rock", "lantern"],
     "palette": {"sky": [0.05, 0.09, 0.16], "ground": [0.16, 0.20, 0.26], "accent": [0.55, 0.85, 1.0]},
     "locations": [("Frozen Bell Tower", "bell_tower"), ("Silver Pine Forest", "forest"), ("Ice Citadel Gate", "castle")],
     "magic": "Frost-vow", "cost": "each vow freezes one feeling you will never feel again",
     "weather": "snow", "vfx": ["fireflies", "magic_circle", "energy_aura"],
     "factions": ["Frost Wardens", "Silver Pines", "Winter Choir"],
     "desc": "A silent sanctuary where the great bell froze mid-ring and never finished its note."},
    {"name": "Scarlet Marsh", "hdri": ["night", "dusk", "cloud"], "models": ["tree", "rock", "statue"],
     "palette": {"sky": [0.08, 0.04, 0.06], "ground": [0.06, 0.09, 0.07], "accent": [0.85, 0.15, 0.25]},
     "locations": [("Blood-Reed Marsh", "salt_marsh"), ("Marsh Ruins", "ruins"), ("Red Grove", "forest")],
     "magic": "Blood-reed", "cost": "the reeds drink a memory for every wound they close",
     "weather": "fireflies", "vfx": ["fireflies", "magic_circle", "energy_aura"],
     "factions": ["Red Reed Cult", "Marsh Wardens", "The Quiet Hunt"],
     "desc": "A crimson marsh where red reeds whisper in the voices of those who drowned there."},
    {"name": "Sky-Castle Aetherfall", "hdri": ["sky", "cloud", "sunset"], "models": ["statue", "rock", "lantern"],
     "palette": {"sky": [0.16, 0.24, 0.38], "ground": [0.14, 0.16, 0.20], "accent": [1.0, 0.80, 0.35]},
     "locations": [("Floating Citadel", "citadel"), ("Cloud Cliff", "cliff"), ("Aether Castle", "castle")],
     "magic": "Wind-weaving", "cost": "every wind woven steals a piece of your weight and place",
     "weather": "petals", "vfx": ["petals", "magic_circle", "energy_aura"],
     "factions": ["Sky Wardens", "Cloud Sailors", "Aether Court"],
     "desc": "A castle drifting above endless clouds, tethered only by chains of woven wind."},
    {"name": "Mirror Forest", "hdri": ["forest", "night", "cloud"], "models": ["tree", "rock", "statue"],
     "palette": {"sky": [0.04, 0.10, 0.10], "ground": [0.06, 0.10, 0.07], "accent": [0.55, 0.95, 0.75]},
     "locations": [("Mirrorwood Path", "forest"), ("Glass Shrine", "shrine"), ("Echo Ruins", "ruins")],
     "magic": "Mirror-step", "cost": "each step through a reflection trades one truth about yourself",
     "weather": "fireflies", "vfx": ["fireflies", "magic_circle", "energy_aura"],
     "factions": ["Mirror Keepers", "The Echoed", "Glass Order"],
     "desc": "A forest where every still puddle shows a version of you that made a different choice."},
]

PROTAGONISTS = [
    {"role": "Wandering Ronin", "names": ["Ren", "Kaelen", "Sora", "Haru", "Ryo"], "epithets": ["the Lantern-Bearer", "of the Hollow Blade", "the Quiet Storm"],
     "fashion": ["haori", "scarf", "arm_guard", "boots"], "weapon": "katana", "hair": "spiky", "height": 1.76, "build": "average",
     "colors": {"top": [0.14, 0.22, 0.50], "bottom": [0.06, 0.06, 0.12], "accent": [0.90, 0.68, 0.22], "hair": [0.07, 0.07, 0.14], "skin": [0.95, 0.82, 0.72]},
     "motivation": "to finish a duel that was never allowed to end", "arc": "learns mercy is not weakness"},
    {"role": "Shrine Maiden", "names": ["Akari", "Mei", "Yuki", "Tsubaki", "Ayame"], "epithets": ["of the Paper Lanterns", "the Last Bell-Keeper", "the River's Daughter"],
     "fashion": ["kimono_sleeves", "ribbon", "shrine_skirt", "sandals"], "weapon": "fan", "hair": "long", "height": 1.63, "build": "slim",
     "colors": {"top": [0.86, 0.86, 0.92], "bottom": [0.62, 0.10, 0.16], "accent": [0.90, 0.25, 0.30], "hair": [0.06, 0.05, 0.08], "skin": [0.97, 0.86, 0.78]},
     "motivation": "to recover a stolen name from a locked shrine", "arc": "discovers her faith was built on a lie"},
    {"role": "Sky Sailor", "names": ["Sora", "Hayate", "Kaito", "Tsubasa", "Renji"], "epithets": ["the Cloud-Runner", "of the Broken Compass", "the Storm Chaser"],
     "fashion": ["scarf", "goggles", "coat", "gloves"], "weapon": "spear", "hair": "wild", "height": 1.78, "build": "average",
     "colors": {"top": [0.20, 0.36, 0.52], "bottom": [0.12, 0.10, 0.08], "accent": [0.90, 0.55, 0.20], "hair": [0.32, 0.18, 0.08], "skin": [0.88, 0.74, 0.60]},
     "motivation": "to chart a sky that keeps rewriting itself", "arc": "finds a home he never had"},
    {"role": "Blind Seer", "names": ["Kohaku", "Shiro", "Nagi", "Iroha", "Sumire"], "epithets": ["who hears the bells", "the Unseen Thread", "of the Quiet Eye"],
     "fashion": ["hooded_cloak", "scarf", "robe", "gloves"], "weapon": "staff", "hair": "long", "height": 1.70, "build": "slim",
     "colors": {"top": [0.25, 0.22, 0.30], "bottom": [0.12, 0.10, 0.16], "accent": [0.80, 0.75, 0.95], "hair": [0.86, 0.86, 0.90], "skin": [0.93, 0.84, 0.78]},
     "motivation": "to prevent a disaster seen only in dreams", "arc": "learns to trust a heart over a vision"},
    {"role": "Exiled Prince", "names": ["Akira", "Haruto", "Takeru", "Subaru", "Itsuki"], "epithets": ["of the Fallen Gate", "the Crimson Exile", "the Unwanted Crown"],
     "fashion": ["armor_plate", "cape", "belt", "boots"], "weapon": "katana", "hair": "bob", "height": 1.80, "build": "broad",
     "colors": {"top": [0.28, 0.10, 0.12], "bottom": [0.08, 0.08, 0.10], "accent": [0.92, 0.76, 0.30], "hair": [0.10, 0.08, 0.12], "skin": [0.92, 0.80, 0.70]},
     "motivation": "to reclaim a throne lost through betrayal", "arc": "chooses his people over his crown"},
    {"role": "Clockmaker's Apprentice", "names": ["Hikaru", "Nao", "Satoshi", "Kohane", "Mika"], "epithets": ["of the Second Hand", "the Brass Tinker", "the Gear-Singer"],
     "fashion": ["coat", "goggles", "gloves", "belt"], "weapon": "gauntlets", "hair": "short", "height": 1.68, "build": "average",
     "colors": {"top": [0.32, 0.22, 0.12], "bottom": [0.10, 0.12, 0.14], "accent": [0.85, 0.65, 0.20], "hair": [0.20, 0.14, 0.08], "skin": [0.94, 0.82, 0.72]},
     "motivation": "to restart a stopped heart made of gears", "arc": "learns time cannot be bought back"},
    {"role": "Dream-Weaver", "names": ["Yume", "Rei", "Kagerou", "Hina", "Towa"], "epithets": ["of the Sleeping City", "the Night Spinner", "the Dream Thief"],
     "fashion": ["robe", "scarf", "ribbon", "gloves"], "weapon": "twin_daggers", "hair": "ponytail", "height": 1.66, "build": "slim",
     "colors": {"top": [0.16, 0.12, 0.32], "bottom": [0.08, 0.06, 0.16], "accent": [0.70, 0.50, 0.95], "hair": [0.18, 0.10, 0.26], "skin": [0.96, 0.85, 0.78]},
     "motivation": "to wake a sleeping town that does not wish to wake", "arc": "learns the waking world is worth the pain"},
    {"role": "Lantern-Keeper", "names": ["Toma", "Rin", "Itsuki", "Yori", "Sayo"], "epithets": ["of the Long Night", "the Flame-Bearer", "the Last Lighthouse"],
     "fashion": ["coat", "scarf", "lantern_chain", "boots"], "weapon": "lantern_chain", "hair": "medium", "height": 1.72, "build": "average",
     "colors": {"top": [0.14, 0.24, 0.28], "bottom": [0.08, 0.08, 0.10], "accent": [1.0, 0.80, 0.35], "hair": [0.08, 0.12, 0.14], "skin": [0.93, 0.82, 0.72]},
     "motivation": "to relight a lantern that has burned out for a thousand nights", "arc": "learns some lights must be let go"},
]

ANTAGONISTS = [
    {"role": "Masked Daimyo", "names": ["Kurogane", "Masayuki", "Rikimaru", "Sōgen"], "epithets": ["the Red Mask", "of the Iron Oath", "the Quiet Warlord"],
     "fashion": ["armor_plate", "cape", "mask", "boots"], "weapon": "katana", "hair": "long", "height": 1.86, "build": "broad",
     "colors": {"top": [0.45, 0.08, 0.10], "bottom": [0.06, 0.06, 0.08], "accent": [0.90, 0.75, 0.25], "hair": [0.05, 0.05, 0.07], "skin": [0.85, 0.74, 0.68]},
     "motivation": "to forge a perfect order from a broken realm"},
    {"role": "Fallen Oracle", "names": ["Yomi", "Kuroha", "Sagiri", "Ruri"], "epithets": ["the Blind Fate", "the Drowned Voice", "the Last Prophet"],
     "fashion": ["robe", "hooded_cloak", "mask", "gloves"], "weapon": "staff", "hair": "long", "height": 1.80, "build": "slim",
     "colors": {"top": [0.16, 0.10, 0.26], "bottom": [0.08, 0.06, 0.12], "accent": [0.65, 0.35, 0.95], "hair": [0.78, 0.76, 0.85], "skin": [0.86, 0.80, 0.80]},
     "motivation": "to force a prophecy to come true so it can finally end"},
    {"role": "Mirror Witch", "names": ["Kagami", "Refle", "Shizuka", "Aoi"], "epithets": ["of the Silver Glass", "the Second Self", "the Echo Queen"],
     "fashion": ["kimono_sleeves", "ribbon", "cloak", "mask"], "weapon": "fan", "hair": "long", "height": 1.74, "build": "slim",
     "colors": {"top": [0.55, 0.55, 0.70], "bottom": [0.10, 0.10, 0.16], "accent": [0.55, 0.95, 0.95], "hair": [0.20, 0.24, 0.30], "skin": [0.96, 0.88, 0.86]},
     "motivation": "to replace every flawed self with a perfect reflection"},
    {"role": "Bell-Wraith", "names": ["Gorou", "Banshō", "Kane", "Tetsu"], "epithets": ["the Unringing", "of the Dead Bell", "the Hollow Choir"],
     "fashion": ["armor_plate", "cloak", "hooded_cloak", "chain"], "weapon": "spear", "hair": "wild", "height": 1.90, "build": "broad",
     "colors": {"top": [0.18, 0.16, 0.20], "bottom": [0.06, 0.06, 0.08], "accent": [0.30, 0.85, 0.90], "hair": [0.10, 0.10, 0.12], "skin": [0.78, 0.76, 0.78]},
     "motivation": "to finish the bell-toll that will wake every forgotten dead"},
    {"role": "Crimson General", "names": ["Akane", "Shura", "Beniko", "Kurenai"], "epithets": ["of the Burning Banner", "the Scarlet Edge", "the Unyielding"],
     "fashion": ["armor_plate", "cape", "gauntlets", "boots"], "weapon": "gauntlets", "hair": "ponytail", "height": 1.84, "build": "broad",
     "colors": {"top": [0.55, 0.06, 0.08], "bottom": [0.08, 0.06, 0.06], "accent": [1.0, 0.50, 0.15], "hair": [0.30, 0.05, 0.06], "skin": [0.90, 0.78, 0.70]},
     "motivation": "to end all wars by winning the final one alone"},
    {"role": "Machine Oracle", "names": ["Orochi", "Kikai", "Zer0", "Hagane"], "epithets": ["of the Brass Eye", "the Clockless God", "the Silent Engine"],
     "fashion": ["cloak", "mask", "armor_plate", "goggles"], "weapon": "staff", "hair": "short", "height": 1.88, "build": "broad",
     "colors": {"top": [0.28, 0.26, 0.22], "bottom": [0.08, 0.08, 0.10], "accent": [0.95, 0.70, 0.20], "hair": [0.40, 0.40, 0.44], "skin": [0.74, 0.72, 0.70]},
     "motivation": "to restart the world-clock and erase the age of humans"},
]

MOTIFS = ["Lantern", "Bell", "Glass Lotus", "Silver Thread", "Red Crane", "Broken Mirror", "Ash Feather", "Clockwork Heart", "Paper Moon", "Salt Crown", "Hollow Star", "Quiet Blade"]
THEMES = ["memory and forgetting", "duty versus love", "silence as truth", "the cost of being remembered", "inherited grief", "the weight of a promise", "freedom through sacrifice", "identity and choice"]
INCITING = [
    "A sealed letter arrives bearing the protagonist's own handwriting, though they have no memory of writing it.",
    "The great bell rings at midnight for the first time in a century — and every mirror in the realm cracks.",
    "A stranger leaves a lantern on the doorstep with the protagonist's true name carved into its frame.",
    "A storm drops a wounded rival at the shrine gates, carrying a map to a place that does not exist.",
    "The sky splits over the old citadel, and a second moon begins to rise inside the scar.",
    "A ghost-ship docks carrying only one passenger — someone the protagonist thought they buried.",
]
TWISTS = [
    "The antagonist is the protagonist's future self, trying to prevent the same mistake.",
    "The realm's guardian deity was never a god — it is the imprisoned memory of the first sacrifice.",
    "The magic system is not a gift; every spell spends a life somewhere the caster cannot see.",
    "The protagonist's memory loss is deliberate — they sealed their own past to keep a monster asleep.",
    "The faction the protagonist serves engineered the original tragedy to keep its power.",
    "The antagonist can only be defeated by the one person who loved them most.",
]
BARGAINS = [
    "The antagonist offers to restore one lost memory in exchange for the protagonist's future.",
    "A forgotten god offers to stop the bell forever, but only if the protagonist never speaks again.",
    "The rival offers to shoulder the fatal cost — for a promise that will bind them both.",
    "An ancient spirit offers the answer to every question, paid in one final sunrise.",
]
DILEMMAS = [
    "To save the realm, the protagonist must surrender the one memory that gives them strength.",
    "The only way to stop the enemy is to become the very thing they fear.",
    "The protagonist can save their loved one, or save the world, but not both.",
    "Sealing the magic forever means letting a thousand innocent souls be forgotten.",
]
RESOLUTIONS = [
    "They refuse the easy path, pay the cost alone, and the world remembers their name for one more season.",
    "They break the cycle by giving up the power rather than letting it consume another soul.",
    "They walk away from the throne, the legend, and the sword — and the realm begins to heal.",
    "They keep the promise even knowing no one will ever believe it was kept.",
]

def _make_title(r, setting, motif, proto, anta):
    p = r.choice([
        f"The {motif} of {setting['name']}",
        f"{motif}, {r.choice(['Ashen','Drowned','Silent','Crimson','Glass'])} {r.choice(['Dawn','Requiem','Blade','Sky'])}",
        f"A {motif} for the {r.choice(['Last','Quiet','Broken','Endless'])} {r.choice(['Tide','Vow','Bell','Gate'])}",
        f"Where the {motif} Remembers",
        f"The {proto['role'].split()[0]} and the {r.choice(['Ashen','Crimson','Hollow','Glass'])} {r.choice(['Choir','Oath','Thread','Moon'])}",
        f"Echoes of the {r.choice(['Unspoken','Unbroken','Sleeping','Silent'])} {r.choice(['Bell','Crown','Path','Flame'])}",
    ])
    return p.title()

def generate_story(seed, label=""):
    r = rng(seed, "story_v3")
    setting = r.choice(SETTINGS)
    proto_a = r.choice(PROTAGONISTS)
    anta_a = r.choice(ANTAGONISTS)
    motif = r.choice(MOTIFS)
    theme = r.choice(THEMES)
    inciting = r.choice(INCITING)
    twist = r.choice(TWISTS)
    bargain = r.choice(BARGAINS)
    dilemma = r.choice(DILEMMAS)
    resolution = r.choice(RESOLUTIONS)
    p_short = r.choice(proto_a["names"])
    p_epithet = r.choice(proto_a["epithets"])
    a_short = r.choice(anta_a["names"])
    a_epithet = r.choice(anta_a["epithets"])
    p_full = f"{p_short} {p_epithet}"
    a_full = f"{a_short} {a_epithet}"
    title = _make_title(r, setting, motif, proto_a, anta_a)
    loc1, loc2, loc3 = setting["locations"]
    proto_cols = dict(proto_a["colors"])
    anta_cols = dict(anta_a["colors"])
    # slight per-seed hue variation via accent blend
    story = {
        "title": title,
        "production_label": label or title,
        "genre": r.choice(["dark fantasy", "mythic adventure", "supernatural mystery", "martial fantasy", "science fantasy", "psychological fantasy"]),
        "theme": theme, "motif": motif,
        "logline": f"In {setting['name']}, {p_full} must stop {a_full} before the {motif.lower()} triggers {r.choice(['a second endless night','the waking of the dead','the collapse of the sky','the erasure of all names'])}.",
        "setting": setting,
        "magic_system": setting["magic"],
        "magic_cost": setting["cost"],
        "protagonist": p_full, "antagonist": a_full,
        "cast": {
            "protagonist": {
                "role": proto_a["role"], "name": p_short, "full_name": p_full,
                "fashion": proto_a["fashion"], "weapon": proto_a["weapon"],
                "hair": proto_a["hair"], "height": proto_a["height"], "build": proto_a["build"],
                "colors": proto_cols, "voice_id": "protagonist",
                "motivation": proto_a["motivation"], "arc": proto_a["arc"],
            },
            "antagonist": {
                "role": anta_a["role"], "name": a_short, "full_name": a_full,
                "fashion": anta_a["fashion"], "weapon": anta_a["weapon"],
                "hair": anta_a["hair"], "height": anta_a["height"], "build": anta_a["build"],
                "colors": anta_cols, "voice_id": "antagonist",
                "motivation": anta_a["motivation"],
            },
        },
        "plot": {"inciting": inciting, "twist": twist, "bargain": bargain, "dilemma": dilemma, "resolution": resolution},
        "acts": {
            "1": f"{inciting} {p_full} travels to {loc1[0]} to find answers.",
            "2": f"At {loc2[0]}, {a_full} reveals the truth: {twist} The bargain offered: {bargain}",
            "3": f"At {loc3[0]}, {p_full} faces the final choice: {dilemma} {resolution}",
        },
    }
    return story

def generate_world(story, seed):
    r = rng(seed, "world_v3")
    s = story["setting"]
    locs = []
    for i, (lname, ltype) in enumerate(s["locations"], 1):
        locs.append({
            "act": i, "name": lname, "type": ltype,
            "hdri_tags": s["hdri"],
            "lighting": ["moonlit", "twilight", "firelit"][(i - 1) % 3],
            "camera_move": ["dolly_in", "pan_left", "orbit"][(i - 1) % 3],
            "weather": s["weather"], "palette": s["palette"],
            "models": s["models"], "vfx": s["vfx"][(i - 1) % len(s["vfx"])],
            "setting_name": s["name"], "desc": s["desc"],
        })
    world = {
        "name": s["name"],
        "setting": s,
        "geography": s["desc"],
        "magic_system": story["magic_system"],
        "magic_cost": story["magic_cost"],
        "factions": s["factions"],
        "history": f"Long before the present age, the people of {s['name']} broke an oath to the {story['motif'].lower()}, and the {story['magic_system']} has remembered it ever since.",
        "locations": locs,
    }
    return world

def generate_characters(story, seed):
    c = story["cast"]
    p, a = c["protagonist"], c["antagonist"]
    chars = [
        {"role": "protagonist", "name": p["name"], "full_name": p["full_name"],
         "colors": p["colors"], "extras": list(dict.fromkeys(p["fashion"] + [p["weapon"]])),
         "fashion": p["fashion"], "weapon": p["weapon"], "hair_style": p["hair"],
         "height": p["height"], "build": p["build"], "voice_id": "protagonist",
         "description": f"{p['role']} — {p['motivation']}", "motivation": p["motivation"], "arc": p["arc"]},
        {"role": "antagonist", "name": a["name"], "full_name": a["full_name"],
         "colors": a["colors"], "extras": list(dict.fromkeys(a["fashion"] + [a["weapon"]])),
         "fashion": a["fashion"], "weapon": a["weapon"], "hair_style": a["hair"],
         "height": a["height"], "build": a["build"], "voice_id": "antagonist",
         "description": f"{a['role']} — {a['motivation']}", "motivation": a["motivation"], "arc": "must be stopped or understood"},
        {"role": "narrator", "name": "The Chronicler", "full_name": "The Chronicler",
         "colors": {"top": [0.30, 0.30, 0.36], "bottom": [0.15, 0.15, 0.20], "accent": [0.60, 0.60, 0.70], "hair": [0.25, 0.22, 0.25], "skin": [0.90, 0.82, 0.76]},
         "extras": [], "fashion": [], "weapon": "", "hair_style": "short", "height": 1.70, "build": "slim",
         "voice_id": "narrator", "description": "The voice that remembers.", "motivation": "", "arc": ""},
    ]
    return chars

def generate_screenplay(story, world, seed):
    r = rng(seed, "screenplay_v3", story["title"])
    p = story["cast"]["protagonist"]
    a = story["cast"]["antagonist"]
    s = story["setting"]
    loc1, loc2, loc3 = [l["name"] for l in world["locations"]]
    magic, cost, theme, motif = story["magic_system"], story["magic_cost"], story["theme"], story["motif"]
    twist, bargain, dilemma, resolution = (story["plot"][k] for k in ("twist", "bargain", "dilemma", "resolution"))
    wname = world["name"]
    pn, an = p["name"], a["name"]

    def pick(lines):
        return r.choice(lines)

    def line(spk, voice, text):
        return {"speaker": spk, "voice_id": voice, "text": text}

    def make_scene(num):
        lines = []
        if num == 1:
            lines.append(line("Narrator", "narrator", pick([
                f"{wname} had been quiet for a hundred years — until the night the {motif.lower()} burned across the sky.",
                f"They say every story in {wname} begins at the hour when the {motif.lower()} wakes.",
                f"At the edge of {loc1}, the air itself seemed to hold its breath.",
            ])))
            dialogue = [
                ("protagonist", pick([
                    f"You called me across {loc1}. I'm here. Speak.",
                    f"Your seal is on the letter I received, {an}. Explain yourself.",
                    f"I didn't walk into {loc1} to trade riddles.",
                ])),
                ("antagonist", pick([
                    f"I called no one. The {magic} called you the moment you crossed the gate.",
                    f"You came because the {motif.lower()} remembers your name — and that is already a problem.",
                    f"Every road in {wname} leads here eventually. Yours simply arrived sooner.",
                ])),
                ("protagonist", pick([
                    f"Then tell me what was taken from {loc1}.",
                    f"I know what the {magic} costs. I've paid part of it already.",
                    f"Don't mistake patience for trust.",
                ])),
                ("antagonist", pick([
                    f"Something was sealed beneath this place. The seal is breaking.",
                    f"The price is simple: {cost}. You will not enjoy learning it.",
                    f"There is a reason the {motif.lower()} appears only when the sky is about to break.",
                ])),
                ("protagonist", pick([
                    f"Then I'll break the seal myself and see the truth.",
                    f"I've faced worse than a warning.",
                    f"And if I refuse to pay your price?",
                ])),
                ("antagonist", pick([
                    f"Then the {magic} will find someone weaker. And it will not ask twice.",
                    f"You mistake the warning for a threat. I am trying to save you a worse ending.",
                    f"Refuse, and {wname} learns what happens when the {motif.lower()} goes unanswered.",
                ])),
            ]
            for voice, text in dialogue:
                spk = pn if voice == "protagonist" else an
                lines.append(line(spk, voice, text))
            lines.append(line("Narrator", "narrator", pick([
                f"Nothing was settled. But the {motif.lower()} had already chosen its witness.",
                f"And so {pn} took the first step toward {loc2}, where the real answer waited.",
                f"The night closed behind them like a held breath.",
            ])))
        elif num == 2:
            lines.append(line("Narrator", "narrator", pick([
                f"Beyond {loc1}, {loc2} unfolded like a wound that refused to close.",
                f"At {loc2}, the truth waited in plain sight — and it looked like {an}.",
                f"The path to {loc2} was quiet, but quiet is never the same as safe.",
            ])))
            dialogue = [
                ("antagonist", pick([
                    f"You wanted the truth. Here it is: {twist}",
                    f"Look around, {pn}. {twist}",
                    f"You've earned the answer. {twist}",
                ])),
                ("protagonist", pick([
                    f"That can't be. I would remember.",
                    f"You expect me to believe that?",
                    f"If that's true, then every choice I've made was made for me.",
                ])),
                ("antagonist", pick([
                    f"That is what the {magic} does. It edits the past so the present can breathe.",
                    f"The {motif.lower()} does not lie. It only shows what we refused to see.",
                    f"Believe what you like. The cost is already {cost}.",
                ])),
                ("protagonist", pick([
                    f"Then there has to be another way.",
                    f"I won't pay that price.",
                    f"What do you want from me?",
                ])),
                ("antagonist", pick([
                    f"{bargain}",
                    f"One choice. {bargain}",
                    f"I am offering you a door. {bargain}",
                ])),
                ("protagonist", pick([
                    f"You think a bargain makes this kindness?",
                    f"I've heard kinder threats.",
                    f"And if I walk away from your door?",
                ])),
                ("antagonist", pick([
                    f"Then the next traveler pays it, and they will not hesitate.",
                    f"Walk away and the {motif.lower()} chooses someone else. Someone worse.",
                    f"Then {wname} burns, and you watch.",
                ])),
            ]
            for voice, text in dialogue:
                spk = pn if voice == "protagonist" else an
                lines.append(line(spk, voice, text))
            lines.append(line("Narrator", "narrator", pick([
                f"Something had shifted. It could not be unshifted.",
                f"And so they left {loc2} for {loc3}, each carrying a different half of the same wound.",
                f"The {motif.lower()} burned brighter. The hour was close.",
            ])))
        else:
            lines.append(line("Narrator", "narrator", pick([
                f"At {loc3}, the sky split along the old scar.",
                f"The final gate of {wname} opened onto {loc3}.",
                f"And so they stood at the edge of everything in {loc3}.",
            ])))
            dialogue = [
                ("protagonist", pick([
                    f"I've made my choice. {dilemma}",
                    f"I know the cost now. I'll pay it myself.",
                    f"You wanted a decision. Here it is.",
                ])),
                ("antagonist", pick([
                    f"You don't know what that means.",
                    f"That choice will cost more than {cost}.",
                    f"You will regret this. {theme.capitalize()} does not forgive.",
                ])),
                ("protagonist", pick([
                    f"Maybe. But I'll be free.",
                    f"I know exactly what it means.",
                    f"Then let the regret be mine.",
                ])),
                ("antagonist", pick([
                    f"Free. Is that what you call this?",
                    f"Then strike. If you can.",
                    f"The {magic} will remember you. That is not a mercy.",
                ])),
                ("protagonist", pick([
                    f"It's what I call choosing.",
                    f"Then remember this.",
                    f"Choose. Or I will.",
                ])),
            ]
            for voice, text in dialogue:
                spk = pn if voice == "protagonist" else an
                lines.append(line(spk, voice, text))
            lines.append(line("Narrator", "narrator", pick([
                f"{resolution}",
                f"The world moved on. It always does. {resolution}",
                f"And in {wname}, the {motif.lower()} was finally answered. {resolution}",
            ])))
        return {"number": num, "location": [loc1, loc2, loc3][num - 1], "lines": lines}

    sp = {"title": story["title"], "scenes": [make_scene(1), make_scene(2), make_scene(3)]}
    return sp

def generate_storyboard(story, world, sp, seed):
    r = rng(seed, "storyboard_v3")
    board = []
    shots_pool = [
        ["wide", "proto", "anta"],
        ["wide", "proto", "anta"],
        ["wide", "proto", "anta", "action"],
    ]
    for i, loc in enumerate(world["locations"]):
        board.append({
            "scene": loc["act"], "location": loc["name"], "env_type": loc["type"],
            "camera_move": loc["camera_move"], "lighting": loc["lighting"],
            "lens": [28, 35, 50][i], "line_count": len(sp["scenes"][i]["lines"]),
            "hdri_tags": loc["hdri_tags"], "palette": loc["palette"],
            "weather": loc["weather"], "models": loc["models"],
            "vfx": loc["vfx"], "setting": story["setting"],
            "shots": shots_pool[i],
        })
    return board

def action_for_scene(scene_num, role):
    if scene_num == 1:
        return "talk"
    if scene_num == 2:
        return "walk" if role == "protagonist" else "cast"
    return "combat" if role == "protagonist" else "cast"


def generate_staging(story, world, sp, seed):
    """Engine 31: fixed safe stage, facing angles, per-shot actor blocking and expressions."""
    staging = []
    for sc in sp["scenes"]:
        num = sc["number"]
        if num == 1:
            proto_pos = (-1.05, 0.0, 0.0); proto_rot = 1.05
            anta_pos = (1.05, 0.0, 0.0); anta_rot = -1.05
            proto_action = "talk"; anta_action = "listen"
            proto_expr = "smile"; anta_expr = "determined"
        elif num == 2:
            proto_pos = (-1.0, 0.0, 0.0); proto_rot = 0.95
            anta_pos = (1.0, 0.0, 0.0); anta_rot = -0.95
            proto_action = "talk_walk"; anta_action = "cast_listen"
            proto_expr = "determined"; anta_expr = "smile"
        else:
            proto_pos = (-1.1, 0.0, 0.0); proto_rot = 1.15
            anta_pos = (1.1, 0.0, 0.0); anta_rot = -1.15
            proto_action = "combat"; anta_action = "cast_combat"
            proto_expr = "angry"; anta_expr = "surprised"
        staging.append({
            "scene": num,
            "actors": {
                "protagonist": {"loc": proto_pos, "rot": proto_rot,
                                "action": proto_action, "expression": proto_expr},
                "antagonist": {"loc": anta_pos, "rot": anta_rot,
                               "action": anta_action, "expression": anta_expr},
            },
            "camera_target_z": 1.15,
        })
    return staging
