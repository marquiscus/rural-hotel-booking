# Rural hotel booking

Web application to manage the rooms and bookings of a rural hotel.
Built by a team of two for the Software Engineering course (Universidad de Zaragoza). Code and comments are in Spanish.

**Stack:** Python, Django 5.2, SQLite.

- The owner logs in to manage rooms and bookings; guests access their own booking with a code
- Booking validation: dates, room capacity, overlapping bookings and one booking per phone number at a time
- Bookings can be sent by WhatsApp, Telegram or the server console, using the Bridge pattern
- Unit tests designed with equivalence partitioning, plus volume and stress tests

## Layout
- `reservas/`: models, forms, views, templates and tests
- `send/`: message sending (Bridge pattern), completed from the course skeleton
- `T243_hotel/`: project settings and URLs

## Run it
```
pip install "Django>=5.2,<5.3"
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Then open http://localhost:8000/. The user created is the hotel owner.

## Tests
```
python manage.py test reservas
```
The long tests (100,000 bookings and memory exhaustion) are skipped unless the `PRUEBAS_LARGAS` environment variable is set.

The default settings are for local development only. `generar_doc.py` generates the API documentation (requires pdoc).
