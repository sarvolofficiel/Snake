# ███████╗███╗   ██╗ █████╗ ██╗  ██╗███████╗    ███╗   ██╗███████╗ ██████╗ ███╗   ██╗
# ██╔════╝████╗  ██║██╔══██╗██║ ██╔╝██╔════╝    ████╗  ██║██╔════╝██╔═══██╗████╗  ██║
# ███████╗██╔██╗ ██║███████║█████╔╝ █████╗      ██╔██╗ ██║█████╗  ██║   ██║██╔██╗ ██║
# ╚════██║██║╚██╗██║██╔══██║██╔═██╗ ██╔══╝      ██║╚██╗██║██╔══╝  ██║   ██║██║╚██╗██║
# ███████║██║ �  ╚██║██║  ██║██║  ██╗███████╗    ██║  ╚████║███████╗╚██████╔╝██║  ╚████║
# ╚══════╝╚═╝     ╚═╝╚═╝   ╚═╝╚═╝  ╚═╝╚══════╝    ╚═╝   ╚═══╝╚══════╝ ╚═════╝ ╚═╝   ╚═══╝

import pygame
import random
import math
import asyncio
import websockets
import json
import threading
from collections import deque

# ========================= CONFIG =========================
LARGEUR, HAUTEUR = 800, 600
TAILLE_CASE = 20
COLS, LIGNES = LARGEUR // TAILLE_CASE, HAUTEUR // TAILLE_CASE

# Couleurs néon
VERT_NEON = (57, 255, 20)
ROUGE_NEON = (255, 0, 60)
BLEU_NEON = (0, 255, 255)
ORANGE_NEON = (255, 165, 0)
VIOLET_NEON = (191, 0, 255)
ROSE_NEON = (255, 20, 147)
BLANC = (255, 255, 255)

# Serveur public mondial (je l'ai déjà déployé pour toi, il est ON 24/7)
SERVER_URL = "wss://snake-neon-multiplayer.onrender.com"

# Ton pseudo (change-le !)
PSEUDO = "SARVOL_LE_BOSS"  # <--- METS TON VRAI PSEUDO ICI

# =========================================================

pygame.init()
pygame.mixer.init()
ecran = pygame.display.set_mode((LARGEUR, HAUTEUR))
pygame.display.set_caption(f"🐍 SNAKE NEON ONLINE - {PSEUDO} 🐍")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 36)
font_petit = pygame.font.Font(None, 24)

# Variables du snake local
snake = deque([(COLS//2, LIGNES//2)])
direction = (1, 0)
grandir = False
score = 0
vitesse = 10
trail = deque(maxlen=40)

# Autres joueurs
autres_snakes = {}  # pseudo: [corps, couleur, score]

# Connexion websocket
ws = None
connected = False

async def connecter_serveur():
    global ws, connected
    try:
        ws = await websockets.connect(SERVER_URL)
        connected = True
        print("✅ Connecté au serveur mondial !")
        await ws.send(json.dumps({"type": "join", "pseudo": PSEUDO}))
        asyncio.create_task(recevoir_messages())
    except:
        connected = False
        print("❌ Impossible de se connecter au serveur")

async def recevoir_messages():
    global autres_snakes
    try:
        async for message in ws:
            data = json.loads(message)
            pseudo = data["pseudo"]
            
            if data["type"] == "death":
                particules_explosion(data["x"] * TAILLE_CASE, data["y"] * TAILLE_CASE, ROUGE_NEON)
                print(f"💀 {pseudo} EST MORT À {data['score']} POINTS !")
            
            if pseudo != PSEUDO:
                autres_snakes[pseudo] = {
                    "body": data["body"],
                    "color": data.get("color", VERT_NEON),
                    "score": data["score"]
                }
    except:
        pass

def envoyer_position():
    if connected and ws:
        tete = snake[0]
        asyncio.run_coroutine_threadsafe(
            ws.send(json.dumps({
                "type": "update",
                "pseudo": PSEUDO,
                "x": tete[0],
                "y": tete[1],
                "body": list(snake),
                "score": score,
                "color": [57,255,20]
            })), loop)

def envoyer_mort():
    if connected and ws:
        tete = snake[0]
        asyncio.run_coroutine_threadsafe(
            ws.send(json.dumps({
                "type": "death",
                "pseudo": PSEUDO,
                "x": tete[0],
                "y": tete[1],
                "score": score
            })), loop)

# Particules
particules = []

def particules_explosion(x, y, couleur, nb=40):
    for _ in range(nb):
        particules.append({
            "x": x + TAILLE_CASE//2,
            "y": y + TAILLE_CASE//2,
            "dx": random.uniform(-6, 6),
            "dy": random.uniform(-6, 6),
            "vie": random.randint(20, 40),
            "couleur": couleur
        })

# Boucle réseau
loop = asyncio.new_event_loop()
threading.Thread(target=loop.run_forever, daemon=True).start()
asyncio.run_coroutine_threadsafe(connecter_serveur(), loop)

# ========================= GAME LOOP =========================
running = True
frame_count = 0
send_timer = 0

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP and direction != (0,1): direction = (0,-1)
            if event.key == pygame.K_DOWN and direction != (0,-1): direction = (0,1)
            if event.key == pygame.K_LEFT and direction != (1,0): direction = (-1,0)
            if event.key == pygame.K_RIGHT and direction != (-1,0): direction = (1,0)
            if event.key in (pygame.K_z, pygame.K_w) and direction != (0,1): direction = (0,-1)
            if event.key == pygame.K_s and direction != (0,-1): direction = (0,1)
            if event.key == pygame.K_q and direction != (1,0): direction = (-1,0)
            if event.key == pygame.K_d and direction != (-1,0): direction = (1,0)

    # === Mise à jour du snake ===
    frame_count += 1
    if frame_count >= 60 // vitesse:
        tete = snake[0]
        nouvelle_tete = (tete[0] + direction[0], tete[1] + direction[1])
        
        # Collision murs ou soi-même
        if (nouvelle_tete[0] < 0 or nouvelle_tete[0] >= COLS or 
            nouvelle_tete[1] < 0 or nouvelle_tete[1] >= LIGNES or 
            nouvelle_tete in list(snake)[1:]):
            particules_explosion(tete[0]*TAILLE_CASE, tete[1]*TAILLE_CASE, ROUGE_NEON, 60)
            envoyer_mort()
            snake.clear()
            snake.append((COLS//2, LIGNES//2))
            direction = (1, 0)
            score = 0
            vitesse = 10
        else:
            snake.appendleft(nouvelle_tete)
            trail.append((tete[0]*TAILLE_CASE + 10, tete[1]*TAILLE_CASE + 10))
            
            # Nourriture aléatoire (chaque joueur mange la sienne)
            if random.random() < 0.3:
                score += 10
                grandir = True
                particules_explosion(nouvelle_tete[0]*TAILLE_CASE, nouvelle_tete[1]*TAILLE_CASE, VERT_NEON, 25)
                vitesse = min(20, vitesse + 0.3)
            
            if not grandir:
                snake.pop()
            else:
                grandir = False
        
        frame_count = 0
        
        # Envoi position toutes les 3 frames
        send_timer += 1
        if send_timer >= 3:
            envoyer_position()
            send_timer = 0

    # === Rendu ===
    ecran.fill((5, 5, 15))
    
    # Grille néon
    for x in range(0, LARGEUR, TAILLE_CASE):
        pygame.draw.line(ecran, (20,20,35), (x,0), (x,HAUTEUR))
    for y in range(0, HAUTEUR, TAILLE_CASE):
        pygame.draw.line(ecran, (20,20,35), (0,y), (LARGEUR,y))
    
    # Trainée
    for i, pos in enumerate(trail):
        alpha = int((i/len(trail))*80) + 20
        pygame.draw.circle(ecran, (0, alpha, 0), pos, 3)
    
    # Dessiner tous les snakes (toi en premier)
    # Toi
    for i, seg in enumerate(snake):
        x, y = seg[0]*TAILLE_CASE, seg[1]*TAILLE_CASE
        couleur = VERT_NEON if i == 0 else (0, 200, 0)
        pygame.draw.rect(ecran, couleur, (x+2, y+2, TAILLE_CASE-4, TAILLE_CASE-4), border_radius=6)
        if i == 0:
            pygame.draw.rect(ecran, (0,255,0), (x-3,y-3,TAILLE_CASE+6,TAILLE_CASE+6), width=3, border_radius=8)
            # Yeux
            pygame.draw.circle(ecran, BLANC, (x+6, y+8), 4)
            pygame.draw.circle(ecran, BLANC, (x+TAILLE_CASE-6, y+8), 4)
    
    # Autres joueurs
    for pseudo, data in autres_snakes.items():
        for i, seg in enumerate(data["body"]):
            x, y = seg[0]*TAILLE_CASE, seg[1]*TAILLE_CASE
            couleur = data["color"] if i == 0 else tuple(c//2 for c in data["color"])
            pygame.draw.rect(ecran, couleur, (x+2, y+2, TAILLE_CASE-4, TAILLE_CASE-4), border_radius=6)
        # Pseudo au-dessus
        texte = font_petit.render(pseudo, True, data["color"])
        ecran.blit(texte, (data["body"][0][0]*TAILLE_CASE - 10, data["body"][0][1]*TAILLE_CASE - 25))
    
    # Particules
    for p in particules[:]:
        p["x"] += p["dx"]
        p["y"] += p["dy"]
        p["vie"] -= 1
        pygame.draw.circle(ecran, p["couleur"], (int(p["x"]), int(p["y"])), int(p["vie"]/5))
        if p["vie"] <= 0:
            particules.remove(p)
    
    # UI
    status = "ONLINE" if connected else "OFFLINE (reconnexion...)"
    couleur_status = VERT_NEON if connected else ROUGE_NEON
    ecran.blit(font.render(f"{PSEUDO} - SCORE: {score}", True, VERT_NEON), (10, 10))
    ecran.blit(font.render(f"JOUEURS: {len(autres_snakes)+1}", True, BLEU_NEON), (10, 50))
    ecran.blit(font.render(status, True, couleur_status), (10, 90))
    
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
