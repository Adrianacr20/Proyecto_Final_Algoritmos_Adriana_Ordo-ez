
# mario_inteligente.py
# Evelyn_Adriana_Ordóñez_Cruz
# 25-10-2025
# Ingenieria en Sistemas- Segundo Semestre

import random
import time
import os
import sys

# ---------- CONFIGURACIÓN BASE ----------
MAX_LIVES = 3
FRAME_DELAY = 0.10        
LEVELS = 6                
QUESTIONS_PER_LEVEL = 3
MAP_LENGTH_BASE = 28
OBSTACLE_BASE_CHANCE = 0.10  
# -----------------------------------------

# Banco de preguntas 
QUESTION_BANK = [
    {"category": "Cultura General", "question": "¿Cuál es la capital de Francia?",
     "options": ["1) Berlín", "2) Madrid", "3) París", "4) Roma"], "answer": 3},
    {"category": "Historia", "question": "¿En qué año llegó Cristóbal Colón a América?",
     "options": ["1) 1492", "2) 1500", "3) 1488", "4) 1512"], "answer": 1},
    {"category": "Ciencia", "question": "¿Qué gas respiramos principalmente?",
     "options": ["1) Dióxido de carbono", "2) Oxígeno", "3) Helio", "4) Hidrógeno"], "answer": 2},
    {"category": "Música", "question": "¿Quién compuso la 'Novena Sinfonía'?",
     "options": ["1) Mozart", "2) Beethoven", "3) Bach", "4) Chopin"], "answer": 2},
    {"category": "Geografía", "question": "¿Cuál es el río Amazonas principalmente ubicado en qué continente?",
     "options": ["1) África", "2) Asia", "3) América", "4) Europa"], "answer": 3},
    {"category": "Curiosidades", "question": "¿Cuántas patas tiene una araña?",
     "options": ["1) 6", "2) 8", "3) 10", "4) 12"], "answer": 2},
    # preguntas más abiertas (se pueden usar como base)
    {"category": "Arte", "question": "¿Quién pintó 'La Gioconda' (Mona Lisa)?",
     "options": ["1) Picasso", "2) Leonardo da Vinci", "3) Van Gogh", "4) Dalí"], "answer": 2},
]

# Items desbloqueables
ITEMS = [
    {"name": "Salto+ (mejor salto)", "unlock_level": 2, "desc": "Permite saltar obstáculos altos más fácilmente."},
    {"name": "Capa Protectora", "unlock_level": 3, "desc": "Reduce la probabilidad de perder vida al chocar."},
    {"name": "Estrella", "unlock_level": 5, "desc": "Racha de 3 aciertos da invencibilidad 1 turno."}
]

# ---------- UTILIDADES ----------
def clear_screen():
    if os.name == "nt":
        os.system("cls")
    else:
        os.system("clear")

def slow_print(text, delay=0.02):
    for ch in text:
        print(ch, end='', flush=True)
        time.sleep(delay)
    print()


MARIO_STAND = ["  ʕ•ᴥ•ʔ ", "  /█\\ ", "  / \\ "]
MARIO_JUMP  = ["  ʕ•ᴥ•ʔ ", "  / \\", "   |  "]
MARIO_DUCK  = ["  ʕ-_-ʔ ", "  \\_/ ", "      "]

OBST_SYMBOLS = {"low": "^", "high": "!", "enemy": "E", "pit": "_"}

# ---------- CLASES ----------
class Player:
    def __init__(self, name):
        self.name = name
        self.lives = MAX_LIVES
        self.score = 0
        self.unlocked_items = []
        self.level = 1
        self.correct_in_row = 0
        self.pos = 0
        self.action = "stand"
        self.invincible = False
        self.invincible_turns = 0

    def unlock_for_level(self, level):
        unlocked = []
        for item in ITEMS:
            if item["unlock_level"] == level and item["name"] not in self.unlocked_items:
                self.unlocked_items.append(item["name"])
                unlocked.append(item)
        return unlocked

# ---------- GENERACIÓN Y ESCALADO DE MAPA ----------
def generate_map(level):
    """
    Genera mapa con longitud creciente y más obstáculos según el nivel.
    A medida que sube level:
      - aumenta longitud
      - aumenta probabilidad de obstáculo
      - aumenta probabilidad de 'enemy' y 'pit'
    """
    length = MAP_LENGTH_BASE + (level - 1) * 6
    # la probabilidad escala con sqrt del nivel para no crecer demasiado rápido
    obst_chance = OBSTACLE_BASE_CHANCE + (level - 1) * 0.02
    obst_chance = min(obst_chance, 0.32)  # tope
    obstacles = {}
    for i in range(3, length - 3):
        if random.random() < obst_chance:
            # en niveles altos, mayor chance de enemy/pit
            weights = [0.45, 0.35, 0.15]  # low, high, enemy
            if level >= 4:
                weights = [0.35, 0.35, 0.2]
            if level >= 5:
                weights = [0.25, 0.35, 0.3]
            t = random.choices(["low", "high", "enemy"], weights=weights, k=1)[0]
            # introducir pits 
            if level >= 4 and random.random() < 0.06:
                t = "pit"
            obstacles[i] = {"type": t}
    return length, obstacles

def render_map(player, length, obstacles):
    line = []
    for i in range(length):
        if i == player.pos:
            if player.action == "jump":
                line.append("M")
            elif player.action == "duck":
                line.append("m")
            else:
                line.append("☺")
        elif i in obstacles:
            line.append(OBST_SYMBOLS.get(obstacles[i]["type"], "?"))
        elif i == length - 1:
            line.append("G")
        else:
            line.append(".")
    map_str = "".join(line)
    clear_screen()
    print("".center(70, "="))
    print(f"Nivel {player.level}  |  Vidas: {player.lives}  |  Score: {player.score}")
    print("Items: " + (", ".join(player.unlocked_items) if player.unlocked_items else "Ninguno"))
    print("".center(70, "="))
    art = MARIO_STAND
    if player.action == "jump":
        art = MARIO_JUMP
    elif player.action == "duck":
        art = MARIO_DUCK
    for a in art:
        print(a)
    print()
    # Ventana cerca del jugador si mapa muy largo
    if len(map_str) > 100:
        win = 80
        start = max(0, player.pos - win // 2)
        end = min(len(map_str), start + win)
        if end - start < win:
            start = max(0, end - win)
        visible = map_str[start:end]
        # marcar posición dentro de la ventana
        rel = player.pos - start
        print(visible)
        print(" " * rel + "^ jugador")
    else:
        print(map_str)
    print("".center(70, "-"))
    print(f"Posición: {player.pos+1}/{length} (portal = G)  |  Accion: {player.action}")
    if player.invincible:
        print(f"Invencible por {player.invincible_turns} turnos.")

# ---------- PREGUNTAS CON ESCALADO ----------
def generate_math_question(level):
    """
    Genera preguntas matemáticas con dificultad según nivel:
      - niveles bajos: multiplicaciones simples / sumas
      - niveles medios: operaciones combinadas, divisiones exactas
      - niveles altos: pequeños problemas con 2-3 operaciones
    Devuelve dict con misma estructura que QUESTION_BANK entries.
    """
    if level <= 2:
        a = random.randint(2, 9 + level * 2)
        b = random.randint(2, 9 + level * 2)
        ans = a * b
        opts = [ans,
                ans + random.randint(1, 6),
                ans - random.randint(1, 6),
                ans + random.randint(7, 12)]
        random.shuffle(opts)
        correct_index = opts.index(ans) + 1
        q = {"category": "Matemáticas",
             "question": f"¿Cuánto es {a} × {b}?",
             "options": [f"{i}) {opt}" for i, opt in enumerate(opts, 1)],
             "answer": correct_index}
        return q
    elif level <= 4:
        a = random.randint(3, 20 + level * 3)
        b = random.randint(2, 12 + level * 2)
        c = random.randint(1, 10 + level * 2)
        ans = a * b + c
        opts = [ans, ans + random.randint(1, 20), ans - random.randint(1, 20), ans + random.randint(21, 40)]
        random.shuffle(opts)
        correct_index = opts.index(ans) + 1
        q = {"category": "Matemáticas",
             "question": f"Resuelve: {a} × {b} + {c} = ?",
             "options": [f"{i}) {opt}" for i, opt in enumerate(opts, 1)],
             "answer": correct_index}
        return q
    else:
        # nivel alto: 
        a = random.randint(10, 50 + level * 10)
        b = random.randint(2, 9)
        if random.random() < 0.5:
            ans = a * b - random.randint(1, 30)
            expr = f"{a} × {b} - {ans - (a*b)}"  
            # simpler: do two ops
            x = a + random.randint(1, 30)
            y = b + random.randint(1, 5)
            ans = a * b + (x // y)
            opts = [ans, ans + random.randint(5, 60), ans - random.randint(3, 40), ans + random.randint(61, 120)]
        else:
            # potencia pequeña
            base = random.randint(2, 6)
            exp = random.randint(2, 4)
            ans = base ** exp
            opts = [ans, ans + random.randint(1, 20), ans - random.randint(1, 5), ans + random.randint(21, 60)]
        random.shuffle(opts)
        correct_index = opts.index(ans) + 1
        q = {"category": "Matemáticas Avanzadas",
             "question": f"Calcula: {base} ^ {exp}" if 'base' in locals() else "Calcula la expresión",
             "options": [f"{i}) {opt}" for i, opt in enumerate(opts, 1)],
             "answer": correct_index}
        return q

def get_question_for_level(level):
    """
    Decide si usar una pregunta del banco o generar (math) dependiendo del nivel.
    En niveles altos, mayor probabilidad de generar preguntas matemáticas o 'difíciles'.
    """
    # base probabilities
    gen_math_prob = 0.15 + (level - 1) * 0.12  # sube por nivel
    gen_math_prob = min(gen_math_prob, 0.7)
    if random.random() < gen_math_prob:
        return generate_math_question(level)
    else:
        # elegir del banco pero preferir categorías más duras en niveles altos
        if level >= 4:
            # preferir preguntas de Historia/Ciencia/Arte si hay
            hard_cats = ["Historia", "Ciencia", "Arte", "Matemáticas"]
            candidates = [q for q in QUESTION_BANK if q["category"] in hard_cats]
            if candidates:
                q = random.choice(candidates)
                return q
        # fallback: cualquiera del banco
        return random.choice(QUESTION_BANK)

def ask_question(player):
    q = get_question_for_level(player.level)
    print()
    print(f"Pregunta ({q['category']}): {q['question']}")
    for opt in q["options"]:
        print(opt)
    while True:
        ans = input("Ingresa el número de la respuesta: ").strip()
        if ans.isdigit() and 1 <= int(ans) <= len(q["options"]):
            ans = int(ans)
            break
        else:
            print("Entrada inválida. Usa el número de la opción.")
    correct = (ans == q["answer"])
    if correct:
        slow_print("¡Correcto! 🎉", 0.02)
        player.score += 10 * player.level
        player.correct_in_row += 1
        if player.correct_in_row % 3 == 0:
            slow_print("¡Racha de 3! Bonus +20 puntos.", 0.02)
            player.score += 20
            if "Estrella" in player.unlocked_items:
                player.invincible = True
                player.invincible_turns = 1
    else:
        slow_print(f"Incorrecto. La respuesta correcta era la opción {q['answer']}.", 0.02)
        # la Capa Protectora tiene menos efecto en niveles altos
        capa_prot = "Capa Protectora" in player.unlocked_items
        if capa_prot and random.random() < (0.45 if player.level < 4 else 0.25):
            slow_print("La Capa Protectora te salvó esta vez (no perdiste vida).", 0.02)
        else:
            player.lives -= 1
            slow_print("Perdiste 1 vida.", 0.02)
        player.correct_in_row = 0
    time.sleep(0.9)
    return correct

def portal_quiz(player):
    slow_print("Has llegado al portal. Responde preguntas para abrirlo.", 0.02)
    correct_needed = QUESTIONS_PER_LEVEL
    correct_count = 0
    while correct_count < correct_needed and player.lives > 0:
        if ask_question(player):
            correct_count += 1
    return correct_count >= correct_needed

# ---------- COLISIONES y MECANICAS ----------
def check_collision(player, obstacles):
    pos = player.pos
    if pos in obstacles:
        otype = obstacles[pos]["type"]
        if player.invincible:
            slow_print("¡Impacto pero estás invencible! No pasa nada.", 0.02)
            del obstacles[pos]
            return
        if otype == "low":
            if player.action == "duck":
                slow_print("Evitas el obstáculo agachándote.", 0.01)
                player.score += 5
            else:
                slow_print("Chocaste con un obstáculo bajo.", 0.02)
                player.lives -= 1
        elif otype == "high":
            # si tiene Salto+, aumentan las chances de evitarlo automáticamente
            salto_plus = "Salto+ (mejor salto)" in player.unlocked_items
            if player.action == "jump" or (salto_plus and random.random() < 0.6):
                slow_print("Saltaste sobre el obstáculo. Bien hecho.", 0.01)
                player.score += 7
            else:
                slow_print("No alcanzaste a saltar el obstáculo.", 0.02)
                player.lives -= 1
        elif otype == "enemy":
            slow_print("¡Un enemigo te bloquea! Responde una mini-pregunta para distraerlo.", 0.02)
            if ask_question(player):
                slow_print("Lo distraíste y seguiste.", 0.01)
                player.score += 12
            else:
                slow_print("El enemigo te dañó.", 0.02)
                player.lives -= 1
        elif otype == "pit":
            # fosa: si saltas la evitas, si no pierdes 1 o 2 vidas en niveles altos
            if player.action == "jump":
                slow_print("Saltaste la fosa. Seguro.", 0.01)
                player.score += 10
            else:
                dmg = 1 if player.level < 4 else 1 + (1 if random.random() < 0.4 else 0)
                slow_print(f"Caíste en una fosa y perdiste {dmg} vida(s).", 0.02)
                player.lives -= dmg
        # eliminar obstáculo tras interacción
        del obstacles[pos]

# ---------- JUEGO POR NIVEL ----------
def play_level(player):
    length, obstacles = generate_map(player.level)
    player.pos = 0
    player.action = "stand"
    slow_print(f"--- Nivel {player.level} ---", 0.02)
    time.sleep(0.6)

    while player.lives > 0 and player.pos < length - 1:
        # reducir invencible
        if player.invincible:
            player.invincible_turns -= 1
            if player.invincible_turns <= 0:
                player.invincible = False

        render_map(player, length, obstacles)
        print()
        print("Controles: [d] Avanzar | [a] Retroceder | [w] Saltar | [s] Agacharse | [q] Pregunta")
        cmd = input("Ingresa acción: ").strip().lower()
        # default
        player.action = "stand"

        if cmd == "d":
            player.pos = min(length - 1, player.pos + 1)
        elif cmd == "a":
            player.pos = max(0, player.pos - 1)
        elif cmd == "w":
            player.action = "jump"
            # salto te adelanta 1 celda; en niveles altos debes usarlo con timing
            player.pos = min(length - 1, player.pos + 1)
        elif cmd == "s":
            player.action = "duck"
        elif cmd == "q":
            slow_print("Pregunta solicitada:", 0.02)
            ask_question(player)
        else:
            slow_print("Comando no reconocido.", 0.01)

        # colisiones y mecánicas
        check_collision(player, obstacles)
        # pequeño retraso para sensación de juego
        time.sleep(FRAME_DELAY)

    if player.lives > 0 and player.pos >= length - 1:
        clear_screen()
        slow_print("Has llegado a la puerta final del nivel!", 0.02)
        success = portal_quiz(player)
        if success:
            slow_print("¡Portal abierto! Nivel completado.", 0.02)
            player.score += 30 * player.level
            unlocked = player.unlock_for_level(player.level)
            if unlocked:
                for it in unlocked:
                    slow_print(f"Desbloqueaste: {it['name']} - {it['desc']}", 0.02)
            # recompensa por nivel: vida ocasional
            if player.level % 2 == 0 and player.lives < MAX_LIVES:
                player.lives += 1
                slow_print("Recuperaste 1 vida por avanzar.", 0.02)
            time.sleep(1.0)
            return True
        else:
            slow_print("No pudiste abrir el portal. Vuelve a intentarlo si te quedan vidas.", 0.02)
            time.sleep(1.0)
            return False
    else:
        slow_print("Te quedaste sin vidas antes de llegar al portal.", 0.02)
        return False

# ---------- PANTALLAS FINALES ----------
def game_over_screen(player):
    clear_screen()
    slow_print("===== GAME OVER =====", 0.03)
    print(f"Jugador: {player.name}")
    print(f"Nivel alcanzado: {player.level}")
    print(f"Puntaje final: {player.score}")
    print("Items: " + (", ".join(player.unlocked_items) if player.unlocked_items else "ninguno"))
    slow_print("Gracias por jugar :)", 0.02)

def victory_screen(player):
    clear_screen()
    slow_print("===== ¡FELICIDADES, GANASTE TODO EL JUEGO! =====", 0.03)
    print(f"Jugador: {player.name}")
    print(f"Puntaje final: {player.score}")
    print("Items: " + (", ".join(player.unlocked_items) if player.unlocked_items else "ninguno"))
    slow_print("Eres todo un/a campeón/a de preguntas. ", 0.02)

# ---------- PANTALLA PRINCIPAL ----------
def welcome():
    clear_screen()
    slow_print("=== MARIO DE INTELIGENTE ===", 0.03)
    slow_print("Usa d/a/w/s para moverte. Las preguntas se vuelven más difíciles por nivel.", 0.01)
    print()

def main():
    welcome()
    name = input("Ingresa tu nombre: ").strip()
    if not name:
        name = "Jugador"
    player = Player(name)
    clear_screen()
    slow_print(f"¡Hola {player.name}! Preparando mundos...", 0.02)
    time.sleep(0.8)

    while player.lives > 0 and player.level <= LEVELS:
        completed = play_level(player)
        if not completed:
            if player.lives <= 0:
                break
            slow_print("¿Deseas intentar el nivel otra vez? (s = intentar, n = salir)", 0.02)
            choice = input("Ingresa opción: ").strip().lower()
            if choice != "s":
                break
            else:
                continue
        player.level += 1
        if player.level <= LEVELS:
            slow_print("Viajando al siguiente mundo...", 0.02)
            time.sleep(0.7)
        # vida extra ocasional
        if player.level % 2 == 0 and player.lives < MAX_LIVES:
            player.lives += 1
            slow_print("Recuperaste 1 vida por avanzar.", 0.02)
            time.sleep(0.4)

    if player.lives > 0 and player.level > LEVELS:
        victory_screen(player)
    else:
        game_over_screen(player)

    again = input("¿Deseas jugar otra vez? (s/n): ").strip().lower()
    if again == "s":
        main()
    else:
        slow_print("Adiós! D", 0.02)
        sys.exit()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        clear_screen()
        print("\nJuego interrumpido. ¡Hasta luego!")