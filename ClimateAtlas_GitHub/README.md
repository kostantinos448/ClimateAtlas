# Climate Atlas — Historical Temperature Service

Υπηρεσία ιστορικών θερμοκρασιών σε Raspberry Pi και γραφικός client Windows. Επικοινωνία TCP/IP στη θύρα 5000, με JSON UTF-8. Προεπιλεγμένη πηγή Open-Meteo (ERA5), προαιρετική Meteostat με χωρική παρεμβολή. Ο server υποστηρίζει ταυτόχρονους clients, logging και αυτόματη ανάκαμψη μέσω systemd.

## Δομή

- `server/`: TCP server, validation, providers, στατιστική επεξεργασία, requirements.
- `client/`: CLI, Qt GUI, χάρτης Leaflet, αρχεία εμφάνισης, λογότυπο και script δημιουργίας EXE.
- `deployment/`: πρότυπο systemd και journald.
- `tests/`: unit tests και ανεξάρτητος έλεγχος Open-Meteo.

## 1. Εγκατάσταση Raspberry Pi

Απαιτούνται Raspberry Pi OS, Python 3.13, SSH (για μεταφορά), τοπικό δίκτυο και πρόσβαση στο διαδίκτυο. Αντικαταστήστε `X_USER` με το όνομα χρήστη, `X_IP` με την IP του Pi και `X_PATH` με την απόλυτη διαδρομή εγκατάστασης. Παρακάτω θεωρούμε ότι ο αποσυμπιεσμένος φάκελος ονομάζεται `ClimateAtlas`.

Από CMD Windows, στον γονικό φάκελο του project:

```cmd
scp -r ClimateAtlas X_USER@X_IP:~/
ssh X_USER@X_IP
```

Στο Pi:

```bash
cd ~/ClimateAtlas
sudo apt update
sudo apt install python3-venv
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r server/requirements.txt
python -m server.server
```

Αναμένεται `Server running on 0.0.0.0:5000`. Η IP εμφανίζεται με `hostname -I`. Τερματισμός χειροκίνητης εκτέλεσης: Ctrl+C. Το `.venv` δημιουργείται στη συσκευή, δεν μεταφέρεται από Windows.

## 2. Αυτόματη εκκίνηση

Σταματήστε τη χειροκίνητη εκτέλεση. Στο `deployment/temperature.service` αντικαταστήστε `X_USER` και `X_PATH` (π.χ. `/home/X_USER/ClimateAtlas`) με τις πραγματικές τιμές. Το `ExecStart` πρέπει να δείχνει στην Python της νέας `.venv`.

```bash
sudo cp deployment/temperature.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now temperature.service
sudo systemctl status temperature.service
```

Διαχείριση: `sudo systemctl restart temperature.service`, `sudo systemctl stop temperature.service`. Η υπηρεσία ξεκινά στο boot και επανεκκινείται μετά από αποτυχία (5 sec).

### Logging

```bash
sudo journalctl -u temperature.service -f
sudo journalctl -u temperature.service -n 20 --no-pager
```

Προαιρετική μόνιμη αποθήκευση (οι περιορισμοί χώρου αφορούν όλο το journald):

```bash
sudo mkdir -p /etc/systemd/journald.conf.d
sudo cp deployment/temperature.conf /etc/systemd/journald.conf.d/
sudo systemctl restart systemd-journald
sudo journalctl --flush
```

## 3. Client Windows

Από τον κεντρικό φάκελο:

```cmd
cd client
py client.py X_IP 2023 39.63 22.42
py client.py X_IP 2023 39.63 22.42 --port 5000
```

Ο CLI χρησιμοποιεί Open-Meteo ως προεπιλογή, χωρίς επιπλέον βιβλιοθήκες. Exit codes: 0 επιτυχία, 1 σφάλμα server, 2 σφάλμα επικοινωνίας ή απάντησης. Timeout απάντησης 30 sec.

### GUI Climate Atlas

```cmd
py -m pip install -r requirements_qt.txt
py client_qt.py
```

Συμπληρώστε την πραγματική IP του Pi (η αρχική τιμή localhost είναι μόνο ενδεικτική), θύρα και έτος. Επιλέξτε τοποθεσία στον χάρτη, πηγή Open-Meteo ή Meteostat και Analyze temperature. Υποστηρίζονται μηνιαίο γράφημα, JSON/CSV και dark/light mode. Ο χάρτης απαιτεί internet. Η εμφάνιση επεξεργάζεται στο Qt Designer (`mainwindow.ui`), με τα QSS αρχεία.

### EXE

Εφόσον διαθέτετε έτοιμο Windows release, αποσυμπιέστε ολόκληρο τον φάκελο και ανοίξτε `ClimateAtlas.exe`. Ο `_internal` πρέπει να παραμείνει δίπλα του. Για δημιουργία από πηγαίο κώδικα:

```cmd
py -m pip install pyinstaller
build_windows.bat
```

Αποτέλεσμα: `client/dist/ClimateAtlas/`. Το build εκτελείται σε Windows. Η έκδοση release είναι client, όχι server.

## 4. Πρωτόκολλο TCP

Παράδειγμα αιτήματος:

```json
{"year":2023,"lat":39.63,"lon":22.42,"source":"meteostat"}
```

Το `source` είναι προαιρετικό και προεπιλέγεται `open-meteo`. Κάθε αίτημα και απάντηση είναι μία γραμμή JSON UTF-8 με `\n`. Μία σύνδεση ανά αίτημα. Έτη από 1940 έως το τελευταίο ολοκληρωμένο έτος, latitude -90…90, longitude -180…180. Η επιτυχής απάντηση περιλαμβάνει ακραίες ημέρες, μέγιστη ημερήσια διαφορά, στατιστικά, 12 μηνιαίες μέσες τιμές, hot/frost days και χρόνο επεξεργασίας. Ελλιπή δεδομένα δηλώνονται με null όπου προβλέπεται.

## 5. Tests

Στο Pi, από τον κεντρικό φάκελο, με ενεργοποιημένο `.venv`:

```bash
python -m unittest discover -s tests -v
```

Οι unit tests δεν χρειάζονται δίκτυο. Ο ανεξάρτητος έλεγχος της πραγματικής πηγής απαιτεί internet:

```bash
python tests/smoke_open_meteo.py
```

## 6. Αντιμετώπιση προβλημάτων

- Connection error: ελέγξτε IP, θύρα, τοπικό δίκτυο και κατάσταση systemd.
- Address already in use: σταματήστε τυχόν δεύτερη εκτέλεση του server.
- SOURCE_UNAVAILABLE: ελέγξτε internet και διαθεσιμότητα πηγής.
- NO_DATA: ανεπαρκή δεδομένα για το επιλεγμένο σημείο/έτος.
- Meteostat: η χωρική παρεμβολή μπορεί να ξεπεράσει το timeout των 30 sec.

Η υπηρεσία προορίζεται για έμπιστο τοπικό δίκτυο. Δεν υλοποιεί authentication ή κρυπτογράφηση TCP· μην εκθέτετε τη θύρα 5000 στο δημόσιο Internet.
