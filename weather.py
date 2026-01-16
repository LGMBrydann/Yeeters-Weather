import pygame, sys, requests, random, math

# ---------------- INIT ----------------
pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()
WIDTH, HEIGHT = 800, 450
FPS = 60
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Yeeter's Weather Ultra")
clock = pygame.time.Clock()

# ---------------- FONTS ----------------
FONT_BIG = pygame.font.Font(None, 48)
FONT_MED = pygame.font.Font(None, 24)
FONT_SMALL = pygame.font.Font(None, 18)

# ---------------- SOUNDS ----------------
def load_sound(path):
    try: return pygame.mixer.Sound(path)
    except: return None

click_sound = load_sound("sounds/click.wav")
whoosh_sound = load_sound("sounds/whoosh.wav")
tada_sound = load_sound("sounds/win31.wav")  # converted from mp3
broken_sound = load_sound("sounds/broken.wav")

def play(sound):
    if sound: sound.play()

# ---------------- STATES ----------------
LOADING = "loading"
WEATHER = "weather"
FORECAST = "forecast"
BREAK = "break"
state = LOADING

# ---------------- LOADING ----------------
fade_alpha = 0
fade_dir = 1
title_surface = FONT_BIG.render("Yeeter's Weather", True, (255,255,255))
title_rect = title_surface.get_rect(center=(WIDTH//2, HEIGHT//2))

# ---------------- WEATHER ----------------
API_KEY = "499c7491eea446459e8185459261601"
BASE_URL = "http://api.weatherapi.com/v1/forecast.json"
city_text = ""
weather_lines = []
forecast_lines = []
bg_mode = "sun"
particles = []

# ---------------- SIDEBAR ----------------
SIDEBAR_W = 160
hamburger_rect = pygame.Rect(10,10,40,30)
sidebar_open = False
sidebar_anim_x = -SIDEBAR_W

# ---------------- PARTICLES ----------------
class RainDrop:
    def __init__(self):
        self.x=random.randint(0,WIDTH)
        self.y=random.randint(-HEIGHT,0)
        self.speed=random.randint(6,12)
    def update(self):
        self.y += self.speed
        if self.y>HEIGHT:
            self.y=random.randint(-100,0)
            self.x=random.randint(0,WIDTH)
    def draw(self):
        pygame.draw.line(screen,(100,150,255),(self.x,self.y),(self.x,self.y+10))

class SnowFlake:
    def __init__(self):
        self.x=random.randint(0,WIDTH)
        self.y=random.randint(-HEIGHT,0)
        self.speed=random.uniform(1,3)
        self.size=random.randint(2,4)
        self.angle=random.uniform(0,2*math.pi)
    def update(self):
        self.y += self.speed
        self.x += math.sin(self.angle)
        self.angle += 0.02
        if self.y>HEIGHT:
            self.y=random.randint(-50,0)
            self.x=random.randint(0,WIDTH)
    def draw(self):
        pygame.draw.circle(screen,(255,255,255),(int(self.x),int(self.y)),self.size)

class Fog:
    def __init__(self):
        self.x=random.randint(-200,WIDTH)
        self.y=random.randint(0,HEIGHT)
        self.speed=random.uniform(0.3,0.8)
    def update(self):
        self.x+=self.speed
        if self.x>WIDTH: self.x=-200
    def draw(self):
        surf = pygame.Surface((200,80),pygame.SRCALPHA)
        surf.fill((200,200,200,30))
        screen.blit(surf,(self.x,self.y))

class GlassShard:
    def __init__(self):
        self.x=WIDTH//2
        self.y=HEIGHT//2
        self.vx=random.uniform(-5,5)
        self.vy=random.uniform(-8,-3)
        self.size=random.randint(10,25)
    def update(self):
        self.x+=self.vx
        self.y+=self.vy
        self.vy+=0.3
    def draw(self):
        pygame.draw.polygon(screen,(180,220,255),[(self.x,self.y),(self.x+self.size,self.y),(self.x+self.size/2,self.y+self.size)])

# ---------------- BUTTON ----------------
class Button:
    def __init__(self,x,y,w,h,text):
        self.rect=pygame.Rect(x,y,w,h)
        self.text=text
    def draw(self):
        pygame.draw.rect(screen,(40,40,40),self.rect,border_radius=8)
        pygame.draw.rect(screen,(120,120,120),self.rect,2,border_radius=8)
        txt=FONT_SMALL.render(self.text,True,(255,255,255))
        screen.blit(txt,txt.get_rect(center=self.rect.center))
    def clicked(self,event):
        return event.type==pygame.MOUSEBUTTONDOWN and self.rect.collidepoint(event.pos)

get_btn = Button(360,60,140,36,"Get Weather")
forecast_btn = Button(520,60,140,36,"Forecast")

# ---------------- WEATHER FUNCTIONS ----------------
def set_background(condition):
    global bg_mode, particles
    particles.clear()
    c = condition.lower()
    if "rain" in c: bg_mode="rain"; particles=[RainDrop() for _ in range(120)]
    elif "snow" in c: bg_mode="snow"; particles=[SnowFlake() for _ in range(100)]
    elif "fog" in c or "mist" in c: bg_mode="fog"; particles=[Fog() for _ in range(12)]
    elif "cloud" in c: bg_mode="cloud"
    else: bg_mode="sun"

def get_weather(city):
    global weather_lines, forecast_lines
    try:
        params = {"key":API_KEY,"q":city,"days":3,"aqi":"no"}
        r = requests.get(BASE_URL, params=params)
        if r.status_code!=200: return ["City not found 💀"], []
        data = r.json()
        cur=data["current"]; loc=data["location"]; cond=cur["condition"]["text"]
        set_background(cond)
        emoji="🌈"; c=cond.lower()
        if "rain" in c: emoji="🌧️"
        elif "snow" in c: emoji="❄️"
        elif "sun" in c or "clear" in c: emoji="☀️"
        elif "cloud" in c: emoji="☁️"
        weather=[
            f"{emoji} {loc['name']}, {loc['country']}",
            f"Temp: {cur['temp_f']}°F",
            f"Feels Like: {cur['feelslike_f']}°F",
            f"Humidity: {cur['humidity']}%",
            cur["condition"]["text"]
        ]
        forecast=[]
        for day in data["forecast"]["forecastday"]:
            forecast.append(f"{day['date']} - {day['day']['avgtemp_f']}°F - {day['day']['condition']['text']}")
        return weather, forecast
    except: return ["API error 🤡"], []

# ---------------- BREAK ----------------
break_shards=[]
break_triggered=False
# ---------- KEYBOARD REPEAT ----------
pygame.key.set_repeat(200,50)

# ---------- SUN DRIFT ----------
sun_x = 700
sun_dir = -0.2

# ---------- MAIN LOOP ----------
t = 0
while True:
    clock.tick(FPS)
    t += 1

    for event in pygame.event.get():
        if event.type==pygame.QUIT: pygame.quit(); sys.exit()

        # ---------- HAMBURGER ----------
        if event.type==pygame.MOUSEBUTTONDOWN and hamburger_rect.collidepoint(event.pos):
            sidebar_open = not sidebar_open

        # Sidebar option clicks
        if sidebar_anim_x > -SIDEBAR_W and event.type==pygame.MOUSEBUTTONDOWN:
            rel_x = event.pos[0] - sidebar_anim_x
            rel_y = event.pos[1]
            if 10 <= rel_x <= SIDEBAR_W-10:
                if 50 <= rel_y <= 90: state = WEATHER; sidebar_open=False
                elif 110 <= rel_y <= 150: city_text=""; weather_lines.clear(); state=WEATHER; sidebar_open=False
                elif 170 <= rel_y <= 210: state=BREAK; sidebar_open=False

        # ---------- WEATHER INPUT ----------
        if state in [WEATHER, FORECAST]:
            if event.type==pygame.KEYDOWN:
                if event.key==pygame.K_BACKSPACE: city_text = city_text[:-1]
                elif event.key==pygame.K_RETURN:
                    weather_lines, forecast_lines = get_weather(city_text)
                    play(whoosh_sound); pygame.time.delay(200); play(tada_sound)
                else:
                    if len(city_text) < 20: city_text += event.unicode

            if get_btn.clicked(event):
                weather_lines, forecast_lines = get_weather(city_text)
                play(click_sound)

            if forecast_btn.clicked(event) and forecast_lines:
                state = FORECAST
                play(whoosh_sound); pygame.time.delay(200); play(tada_sound)

        # ---------- BREAK TABLE CLICK ----------
        if state == BREAK and event.type==pygame.MOUSEBUTTONDOWN and not break_triggered:
            table_rect = pygame.Rect(WIDTH//2-100, HEIGHT//2-20, 200, 40)
            if table_rect.collidepoint(event.pos):
                play(broken_sound)
                break_shards = [GlassShard() for _ in range(30)]
                break_triggered = True

    # ---------- BACKGROUND ----------
    screen.fill((20,20,30))

    # Sun drift
    if bg_mode=="sun":
        sun_x += sun_dir
        if sun_x < 100 or sun_x > WIDTH: sun_dir *= -1
        pygame.draw.circle(screen,(255,200,50),(int(sun_x),80),40)

    # Clouds
    if bg_mode=="cloud":
        cloud_x = 200 + 50*math.sin(t*0.02)
        pygame.draw.circle(screen,(180,180,180),(int(cloud_x),100),40)
        pygame.draw.circle(screen,(180,180,180),(int(cloud_x)+40,100),50)

    # Update & draw particles
    for p in particles: p.update(); p.draw()

    # ---------- LOADING ----------
    if state==LOADING:
        fade_alpha += fade_dir*5
        if fade_alpha >= 255: fade_dir=-1
        if fade_alpha <= 0: state=WEATHER
        temp = title_surface.copy(); temp.set_alpha(fade_alpha); screen.blit(temp,title_rect)

    # ---------- SIDEBAR ----------
    if sidebar_open and sidebar_anim_x<0: sidebar_anim_x+=20
    elif not sidebar_open and sidebar_anim_x>-SIDEBAR_W: sidebar_anim_x-=20

    if sidebar_anim_x>-SIDEBAR_W:
        pygame.draw.rect(screen,(40,40,40),(sidebar_anim_x,0,SIDEBAR_W,HEIGHT))
        options = ["Home","Change City","Break"]
        for idx,opt in enumerate(options):
            btn_rect = pygame.Rect(sidebar_anim_x+10,50+idx*60,SIDEBAR_W-20,40)
            pygame.draw.rect(screen,(60,60,60),btn_rect)
            txt = FONT_MED.render(opt,True,(255,255,255))
            screen.blit(txt,txt.get_rect(center=btn_rect.center))

    # Hamburger button
    pygame.draw.rect(screen,(30,30,30),hamburger_rect)
    for i in range(3):
        pygame.draw.line(screen,(255,255,255),(hamburger_rect.x+5,hamburger_rect.y+7+i*10),(hamburger_rect.x+35,hamburger_rect.y+7+i*10),3)

    # ---------- WEATHER SCREEN ----------
    if state==WEATHER:
        title = FONT_MED.render("City:", True, (255,255,255))
        screen.blit(title,(30,30))
        input_box = pygame.Rect(80,28,240,32)
        pygame.draw.rect(screen,(30,30,30),input_box,border_radius=6)
        pygame.draw.rect(screen,(120,120,120),input_box,2,border_radius=6)
        txt_surf = FONT_SMALL.render(city_text,True,(255,255,255))
        screen.blit(txt_surf,(input_box.x+6,input_box.y+6))
        get_btn.draw(); forecast_btn.draw()
        y=120
        for line in weather_lines: screen.blit(FONT_SMALL.render(line,True,(230,230,230)),(30,y)); y+=26

    # ---------- FORECAST SCREEN ----------
    elif state==FORECAST:
        back = FONT_SMALL.render("Click Forecast button to go back", True, (200,200,200))
        screen.blit(back,(30,30))
        y=90
        for line in forecast_lines: screen.blit(FONT_SMALL.render(line,True,(255,255,255)),(30,y)); y+=30
        forecast_btn.draw()

    # ---------- BREAK SCREEN ----------
    elif state==BREAK:
        screen.fill((20,20,20))
        txt = FONT_MED.render("Click the table!",True,(255,255,255))
        screen.blit(txt,txt.get_rect(center=(WIDTH//2,50)))
        table_rect = pygame.Rect(WIDTH//2-100, HEIGHT//2-20, 200, 40)
        pygame.draw.rect(screen,(100,100,100),table_rect)

        if break_triggered:
            all_done=True
            for s in break_shards: s.update(); s.draw(); 
            if any(s.y<HEIGHT for s in break_shards): all_done=False
            if all_done: state=WEATHER; break_triggered=False

    # ---------- FOOTER: Powered by WeatherAPI ----------
    footer_text = "Powered by WeatherAPI.com"
    footer_surf = FONT_SMALL.render(footer_text, True, (180,180,180))
    screen.blit(footer_surf, ((WIDTH-footer_surf.get_width())//2, HEIGHT-25))

    pygame.display.flip()
