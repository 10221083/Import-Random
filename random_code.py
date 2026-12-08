import random
import time

FLOORS = 10

# --- ANSI COLOR SETTINGS ---
C = {
    "R": "\033[31m",       # Red (Damage, Enemies)
    "G": "\033[32m",       # Green (Player, Healing)
    "Y": "\033[33m",       # Yellow (Perks, Actions, Special)
    "B": "\033[34m",       # Blue (Brace, Guard)
    "M": "\033[35m",       # Magenta (Bosses)
    "C": "\033[36m",       # Cyan (Combos, Dice, UI Layout)
    "W": "\033[37m",       # White
    "BOLD": "\033[1m",    # Bold Text Modifier
    "END": "\033[0m"       # Reset Formatting
}

# Global flag to track speedrun preference
SPEED_RUN = False

def color(text, color_code):
    return f"{color_code}{text}{C['END']}"

def say(t, d=0.3):
    print(t)
    # If speed run mode is active, skip the sleep delays entirely
    if not SPEED_RUN:
        time.sleep(d)

def ask(prompt, valid):
    while True:
        a = input(prompt).strip().lower()
        if a in valid:
            return a
        print(color("  -> ", C["R"]) + "/".join(valid))

def bar(cur, mx, fill_color, n=10):
    f = max(0, round(n * cur / mx))
    filled_part = color("#" * f, fill_color)
    empty_part = color("." * (n - f), C["W"])
    return f"[{filled_part}{empty_part}]"

def heal(p, n):
    p["hp"] = min(p["max"], p["hp"] + n)

# ---------------------------------------------------------------- player perks
def inc(key, n):
    def f(p):
        p[key] += n
    return f

def nothing(p):
    pass

def iron_heart(p):
    p["max"] += 8
    heal(p, 8)

def loaded(p):
    p["low"] = min(5, p["low"] + 1)

def gamble_perk(p):
    p["low"] = 1
    p["bonus"] += 3

PERKS = {
    "Sharp Dice":   ("+1 to every die", inc("bonus", 1)),
    "Loaded Dice":  ("dice roll higher minimums", loaded),
    "Iron Heart":   ("+8 max HP and heal 8", iron_heart),
    "Vampire":      ("heal 2 whenever you hit", inc("vamp", 2)),
    "Reroll Charm": ("+1 reroll each fight", inc("rerolls", 1)),
    "Thorns":       ("enemies take 3 when they hit you", inc("thorns", 3)),
    "Potion Belt":  ("+2 potions", inc("pots", 2)),
    "Second Wind":  ("heal 15 now", lambda p: heal(p, 15)),
    "Iron Fists":   ("+2 strength (added to every hit)", inc("str", 2)),
    "Training":     ("ACTION (t): spend your turn, +1 strength forever", inc("train", 1)),
    "Focus":        ("ACTION (f): spend your turn, next dice +3", inc("focus", 3)),
    "Shield Wall":  ("+3 block whenever you guard", nothing),
    "Snake Eyes":   ("matching dice double your damage", nothing),
    "Poison Blade": ("your hits poison enemies (2/turn, 3 turns)", nothing),
    "Thick Skin":   ("take 1 less damage from every hit", inc("skin", 1)),
    "Berserker":    ("+3 damage while under half HP", nothing),
    
    # --- NEW PERKS ---
    "Gamble":       ("+3 to all dice, but minimum roll resets to 1", gamble_perk),
    "Juggernaut":   ("+15 max HP, but lose 1 strength", lambda p: [p.update({"max": p["max"] + 15, "str": p["str"] - 1}), heal(p, 15)][1]),
    "Toxic Blood":  ("immune to poison damage", inc("tox_imm", 1)),
    "Lucky Seven":  ("if dice total exactly 7, heal 5 HP", nothing),
    "Counter-Strike":("guarding deals damage equal to your block", nothing),
    "Precision":    ("15% chance for your hits to deal double damage", inc("crit", 15)),
    "Adrenaline":   ("+1 reroll and +1 strength under half HP", nothing),
    "Overheal":     ("potions can heal you up to 10 over your max HP", inc("overheal", 10)),
    "Iron Wall":    ("ACTION (w): spend your turn to gain 15 permanent block next turn", inc("wall", 15)),
    "Defiance":     ("gain +1 strength every time you take damage", inc("defiance", 1)),
}

# ---------------------------------------------------------------- combos
def weighted(p):
    p["bonus"] += 1
    p["low"] = max(p["low"], 3)

COMBOS = [
    ("Sharp Dice", "Loaded Dice", "Weighted Set", "+1 more per die, min roll 3", weighted),
    ("Vampire", "Poison Blade", "Blood Venom", "enemy poison heals you 2", nothing),
    ("Thorns", "Thick Skin", "Spiked Armor", "+4 thorns", inc("thorns", 4)),
    ("Iron Fists", "Training", "Gym Rat", "training gives +1 extra", inc("train", 1)),
    ("Snake Eyes", "Reroll Charm", "Loaded Luck", "+2 rerolls, doubles hit x3", inc("rerolls", 2)),
    ("Shield Wall", "Thick Skin", "Fortress", "heal 3 whenever you guard", nothing),
    ("Focus", "Sharp Dice", "Overcharge", "focus gives +2 more", inc("focus", 2)),
    ("Berserker", "Vampire", "Bloodlust", "hits heal 3 more under half HP", nothing),
    ("Second Wind", "Potion Belt", "Alchemist", "potions heal 8 more", inc("potheal", 8)),
    ("Iron Fists", "Berserker", "Rampage", "+3 strength", inc("str", 3)),
    
    # --- NEW COMBOS ---
    ("Juggernaut", "Thick Skin", "Unstoppable", "+4 block when guarding", nothing),
    ("Toxic Blood", "Poison Blade", "Antidote", "poison fully heals you instead", nothing),
    ("Gamble", "Snake Eyes", "Risky Business", "matching dice triple your damage", nothing),
    ("Precision", "Focus", "Calculated Strike", "focus gives +3 more", inc("focus", 3)),
]

def combo_for(p, perk):
    have = p["perks"] + [perk]
    for a, b, name, desc, f in COMBOS:
        if perk in (a, b) and a in have and b in have:
            return name
    return None

def check_combos(p):
    for a, b, name, desc, f in COMBOS:
        if name not in p["combos"] and a in p["perks"] and b in p["perks"]:
            f(p)
            p["combos"].append(name)
            say(color(f"\n  *** COMBO UNLOCKED: {name}! ({desc}) ***", C["C"] + C["BOLD"]), 0.8)

def pick_perk(p):
    pool = [k for k in PERKS if k not in p["perks"]]
    choices = random.sample(pool, min(3, len(pool)))
    partners = [k for k in pool if combo_for(p, k)]
    if partners and random.random() < 0.6 and not any(k in partners for k in choices):
        choices[0] = random.choice(partners)
    print(color("\nChoose a perk:", C["Y"] + C["BOLD"]))
    for i, k in enumerate(choices, 1):
        cn = combo_for(p, k)
        combo_str = color(f"   <- COMBO: {cn}!", C["C"]) if cn else ""
        print(f"  {i}. {color(f'{k:14}', C['Y'])} {PERKS[k][0]}{combo_str}")
    k = choices[int(ask(color("Perk: ", C["Y"]), [str(i) for i in range(1, len(choices) + 1)])) - 1]
    PERKS[k][1](p)
    p["perks"].append(k)
    check_combos(p)

# ---------------------------------------------------------------- enemy perks
EPERKS = {
    "Armored":      "takes 2 less damage",
    "Frenzied":     "+2 attack",
    "Regenerating": "heals 3 every turn",
    "Venomous":     "its hits poison you",
    "Thorny":       "hurts you for 2 when you hit it",
    "Swift":        "25% chance to strike twice",
    "Vampiric":     "heals half the damage it deals",
    "Shielded":     "starts with an 8 point shield",
    "Enraged":      "+3 attack under half HP",
    "Cunning":      "braces much more often",
}

# ---------------------------------------------------------------- combat
def roll(p, extra=0):
    return [random.randint(p["low"], 6) + p["bonus"] + extra for _ in range(2)]

def fight(p, floor):
    boss = floor % 5 == 0
    ep = random.sample(list(EPERKS), 1 + (floor >= 6) + boss)
    kind = random.choice(["Dragon", "Lich", "Titan"] if boss else
                         ["Slime", "Goblin", "Skeleton", "Orc", "Wraith", "Imp"])
    name = f"{ep[0]} {kind}"
    mx = hp = int((10 + floor * 4) * (1.6 if boss else 1))
    base = int((2 + floor * 0.8) * (1.3 if boss else 1)) + (2 if "Frenzied" in ep else 0)
    shield = 8 if "Shielded" in ep else 0
    mpois = 0
    
    half_hp_perks = p["hp"] < p["max"] / 2
    rr = p["rerolls"] + (1 if "Adrenaline" in p["perks"] and half_hp_perks else 0)
    current_str = p["str"] + (1 if "Adrenaline" in p["perks"] and half_hp_perks else 0)
    
    p["poison"] = 0
    perks, combos = p["perks"], p["combos"]
    wall_block = 0

    floor_tag = color("BOSS ", C["M"] + C["BOLD"]) if boss else ""
    say(color(f"\n=== Floor {floor}: {floor_tag}{name} ({hp} HP) ===", C["C"] + C["BOLD"]), 0.4)
    for k in ep:
        print(f"  enemy perk: {color(k, C['R'])} - {EPERKS[k]}")
    if not SPEED_RUN:
        time.sleep(0.5)

    while True:
        half_hp_perks = p["hp"] < p["max"] / 2
        current_str = p["str"] + (1 if "Adrenaline" in perks and half_hp_perks else 0)

        if p["poison"]:
            if "Antidote" in combos:
                heal(p, 2)
                say(color("  Antidote converts poison into 2 healing!", C["G"]))
            elif p["tox_imm"]:
                say(color("  Toxic Blood negates the poison damage!", C["Y"]))
            else:
                p["hp"] -= 2
                say(color("  Poison burns you for 2.", C["R"]))
                if p["hp"] <= 0:
                    return False
            p["poison"] -= 1
            
        if mpois:
            hp -= 2
            mpois -= 1
            say(color(f"  The {kind} suffers 2 poison damage.", C["G"]))
            if "Blood Venom" in combos:
                heal(p, 2)
            if hp <= 0:
                return True
        if "Regenerating" in ep and hp < mx:
            hp = min(mx, hp + 3)
            say(color(f"  The {kind} regenerates 3 HP.", C["R"]))

        atk = base + (3 if "Enraged" in ep and hp < mx / 2 else 0)
        brace = random.random() < (0.5 if "Cunning" in ep else 0.3)
        intent = 0 if brace else atk + random.randint(0, 2)

        shield_str = color(f" +{shield} shield", C["C"]) if shield else ""
        pois_str = color("  [poisoned]", C["G"]) if mpois else ""
        print(f"\n{color(kind, C['R']):18} {bar(hp, mx, C['R'])} {color(hp, C['R'])}{shield_str}{pois_str}")
        
        p_pois_str = color("  [poisoned]", C["R"]) if p["poison"] else ""
        print(f"{color('You', C['G']):18} {bar(p['hp'], p['max'], C['G'])} {color(f'{p['hp']}/{p['max']}', C['G'])}  STR {color(current_str, C['Y'])}{p_pois_str}")
        
        move_str = color('BRACE (halves your damage)', C['B']) if brace else color(f'ATTACK for {intent}', C['R'])
        print(f"Planned Move: {move_str}")

        extra, p["next"] = p["next"], 0
        d = roll(p, extra)
        while True:
            dice_str = color(f"[{d[0]}][{d[1]}]", C["C"] + C["BOLD"])
            print(f"Dice {dice_str}  rerolls {color(rr, C['Y'])}  potions {color(p['pots'], C['G'])}")
            opts = {"a": "attack", "g": "guard", "s": "split", "p": "potion"}
            if rr:
                opts["r"] = "reroll"
            if "Training" in perks:
                opts["t"] = "train"
            if "Focus" in perks:
                opts["f"] = "focus"
            if "Iron Wall" in perks:
                opts["w"] = "wall"
            prompt_str = " ".join(f"({color(k, C['Y'])}){v[1:]}" for k, v in opts.items()) + ": "
            c = ask(prompt_str, list(opts))
            if c == "r":
                rr -= 1
                d = roll(p, extra)
            elif c == "p" and p["pots"] == 0:
                print(color("No potions!", C["R"]))
            else:
                break

        dmg = block = 0
        if c == "a":
            dmg = sum(d)
        elif c == "g":
            block = sum(d)
        elif c == "s":
            dmg, block = max(d), min(d)
        elif c == "p":
            p["pots"] -= 1
            max_limit = p["max"] + p["overheal"]
            p["hp"] = min(max_limit, p["hp"] + p["potheal"])
            say(color(f"You drink a potion: +{p['potheal']} HP (Overheal allowed)", C["G"]))
        elif c == "t":
            p["str"] += p["train"]
            current_str += p["train"]
            say(color(f"You train hard! Strength +{p['train']} (now {p['str']})", C["Y"]))
        elif c == "w":
            wall_block = p["wall"]
            say(color(f"You brace behind an Iron Wall! Preparing {p['wall']} block next turn.", C["B"]))
        else:
            p["next"] = p["focus"]
            say(color(f"You focus... next dice +{p['focus']}", C["Y"]))

        if sum(d) == 7 and "Lucky Seven" in perks:
            heal(p, 5)
            say(color("  Lucky Seven! You regain 5 HP.", C["G"]))

        if block:
            if "Shield Wall" in perks:
                block += 3
            if "Unstoppable" in combos:
                block += 4
            if "Counter-Strike" in perks:
                hp -= block
                say(color(f"  Counter-Strike deals {block} damage from your guard!", C["R"]))

        block += wall_block
        wall_block = 0

        if dmg:
            if d[0] == d[1] and ("Snake Eyes" in perks or "Risky Business" in combos):
                dmg *= 3 if ("Loaded Luck" in combos or "Risky Business" in combos) else 2
                say(color("  SNAKE EYES!", C["C"] + C["BOLD"]))
            dmg += current_str
            if "Berserker" in perks and half_hp_perks:
                dmg += 3
            if brace:
                dmg //= 2
            if "Armored" in ep:
                dmg = max(0, dmg - 2)
            
            if p["crit"] > 0 and random.randint(1, 100) <= p["crit"]:
                dmg *= 2
                say(color("  CRITICAL HIT! Double damage!", C["Y"] + C["BOLD"]))

            absorbed = min(shield, dmg)
            shield -= absorbed
            dmg -= absorbed
            if absorbed:
                say(f"  Its shield absorbs {absorbed}!")
            if dmg:
                hp -= dmg
                say(color(f"You hit for {dmg}!", C["G"]))
                if p["vamp"]:
                    heal(p, p["vamp"] + (3 if "Bloodlust" in combos and half_hp_perks else 0))
                if "Poison Blade" in perks:
                    mpois = 3
                    say(color(f"  The {kind} is poisoned!", C["G"]))
            else:
                say("Your blow glances off!")
            if "Thorny" in ep:
                p["hp"] -= 2
                say(color("  Its spikes cut you for 2!", C["R"]))
                if p["defiance"]:
                    p["str"] += p["defiance"]
                    say(color(f"  Defiance sparks! Strength increased to {p['str']}", C["Y"]))
                if p["hp"] <= 0:
                    return False
            if hp <= 0:
                return True

        if block and "Fortress" in combos:
            heal(p, 3)
            say(color("  Fortress: you recover 3 HP.", C["G"]))

        if not brace:
            for _ in range(2 if "Swift" in ep and random.random() < 0.25 else 1):
                taken = max(0, intent - block)
                taken = max(0, taken - p["skin"]) if taken else 0
                if taken:
                    p["hp"] -= taken
                    say(color(f"The {kind} hits you for {taken}!", C["R"]))
                    if p["defiance"]:
                        p["str"] += p["defiance"]
                        say(color(f"  Defiance sparks! Strength increased to {p['str']}", C["Y"]))
                    if "Venomous" in ep:
                        p["poison"] = 3
                        say(color("  You are poisoned!", C["R"]))
                    if "Vampiric" in ep:
                        hp = min(mx, hp + taken // 2)
                    if p["thorns"]:
                        hp -= p["thorns"]
                        say(color(f"  Thorns deal {p['thorns']}!", C["G"]))
                else:
                    say(color("You block it all!", C["B"]))
        if p["hp"] <= 0:
            return False
        if hp <= 0:
            return True

# ---------------------------------------------------------------- game
def play():
    global SPEED_RUN
    
    print(color("\n" + "=" * 40, C["C"]))
    print(color("  DICE DUNGEON+ - Settings", C["C"] + C["BOLD"]))
    print(color("=" * 40, C["C"]))
    
    # Prompt user for Speed Run preference right when they launch
    choice = ask("Enable Speed Run Mode? (Removes all text delays) (y/n): ", ["y", "n"])
    SPEED_RUN = (choice == "y")
    
    p = {"hp": 30, "max": 30, "bonus": 0, "low": 1, "rerolls": 1, "vamp": 0,
         "thorns": 0, "pots": 1, "potheal": 12, "str": 0, "train": 0, "focus": 0,
         "next": 0, "skin": 0, "poison": 0, "perks": [], "combos": [],
         "tox_imm": 0, "crit": 0, "overheal": 0, "wall": 0, "defiance": 0}
         
    print(color("\n" + "=" * 40, C["C"]))
    print(color("  DICE DUNGEON+ - survive 10 floors", C["C"] + C["BOLD"]))
    print(color("=" * 40, C["C"]))
    print("Split: high die attacks, low die guards.")
    print(f"Pair up perks to unlock {color('COMBOS!', C['C'])}")
    pick_perk(p)

    for floor in range(1, FLOORS + 1):
        if not fight(p, floor):
            print(color(f"\nYou fell on floor {floor}.", C["R"] + C["BOLD"]))
            break
        if floor < FLOORS:
            p["hp"] = min(p["max"], p["hp"] + p["max"] // 5)
            say(color(f"\nVictory! You recover a little. HP {p['hp']}/{p['max']}", C["G"]))
            pick_perk(p)
    else:
        print(color("\n*** YOU CONQUERED THE DUNGEON! ***", C["G"] + C["BOLD"]))
        floor = FLOORS + 1
    print(color("Perks:", C["Y"]), ", ".join(p["perks"]))
    print(color("Combos:", C["C"]), ", ".join(p["combos"]) or "none")
    return (floor - 1) * 100 + (p["hp"] if floor > FLOORS else 0)

def main():
    best = 0
    while True:
        s = play()
        best = max(best, s)
        print(f"Score: {color(s, C['G'])}   Best: {color(best, C['Y'])}")
        if ask(color("Play again? (y/n): ", C["Y"]), ["y", "n"]) == "n":
            break

if __name__ == "__main__":
    main()
