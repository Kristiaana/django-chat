# Tērzētava

4. laboratorijas darbs: tērzēšanas lietotne ar Django.

Var izveidot tērzēšanas istabas un sarakstīties reāllaikā (Django Channels + WebSocket). Katrā istabā glabājas tikai pēdējās 30 ziņas, vecākās tiek dzēstas no datubāzes.

Kas ir iekšā:
- istabu saraksts sānjoslā, jaunu istabu var izveidot ar "+"
- ziņas parādās uzreiz visiem istabā esošajiem
- "... raksta" indikators
- savienojuma statuss un dalībnieku skaits
- pie savām ziņām "Sūta..." / "Nosūtīts ✓"
- neizlasīto ziņu skaits citās istabās
- jaunas ziņas parādās ar fade-in animāciju

## Palaišana

```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Atver http://localhost:8000. Lai pamēģinātu ar diviem lietotājiem, otrā cilnē atver http://127.0.0.1:8000 (tā ir cita sesija, tāpēc var ievadīt citu vārdu).

Testi: `python manage.py test chat`

## Faili

- `chat/models.py` - Room un Message modeļi
- `chat/views.py` - lapas, vārda saglabāšana, istabas izveide
- `chat/consumers.py` - websocket loģika
- `chat/templates/chat/room.html` - galvenā lapa
- `chat/static/chat/js/room.js` - frontend
