import csv
import json
import math
import queue
import threading
from pathlib import Path
from PySide6.QtCore import QObject, Slot, QTimer, QUrl, QFile, Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QLabel, QHBoxLayout
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebChannel import QWebChannel
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from client import send_request

BASE = Path(__file__).resolve().parent
MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']

class Bridge(QObject):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller

    @Slot(float, float)
    def selectLocation(self, lat, lon):
        self.controller.ui.lat.setText(f'{lat:.6f}')
        self.controller.ui.lon.setText(f'{lon:.6f}')

class Controller:
    def __init__(self):
        loader = QUiLoader()
        file = QFile(str(BASE / 'mainwindow.ui'))
        if not file.open(QFile.OpenModeFlag.ReadOnly):
            raise RuntimeError('Cannot open mainwindow.ui')
        self.ui = loader.load(file)
        file.close()
        if self.ui is None:
            raise RuntimeError(loader.errorString())
        u = self.ui
        u.setWindowIcon(QIcon(str(BASE / 'icon.ico')))
        QApplication.instance().setWindowIcon(u.windowIcon())
        # Keep the existing title and add the emblem beside it.
        title = u.titleLabel
        layout = u.mainLayout
        index = layout.indexOf(title)
        layout.removeWidget(title)
        header = QHBoxLayout()
        emblem = QLabel(u)
        emblem.setPixmap(QPixmap(str(BASE / 'emblem.png')).scaled(48, 48, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        header.addWidget(emblem)
        header.addWidget(title, 1)
        layout.insertLayout(index, header)
        self.response = None
        self.results = queue.Queue()
        self.dark = True
        self.map = QWebEngineView(u.mapTab)
        u.mapTabLayout.addWidget(self.map)
        self.map.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        self.bridge = Bridge(self)
        self.channel = QWebChannel(self.map.page())
        self.channel.registerObject('bridge', self.bridge)
        self.map.page().setWebChannel(self.channel)
        self.map.titleChanged.connect(self.map_selection)
        self.map.load(QUrl.fromLocalFile(str(BASE / 'map.html')))
        self.figure = Figure(layout='tight')
        self.ax = self.figure.add_subplot(111)
        self.canvas = FigureCanvasQTAgg(self.figure)
        u.chartTabLayout.addWidget(NavigationToolbar2QT(self.canvas, u.chartTab))
        u.chartTabLayout.addWidget(self.canvas)
        u.fetchButton.clicked.connect(self.retrieve)
        u.jsonButton.clicked.connect(self.export_json)
        u.csvButton.clicked.connect(self.export_csv)
        u.themeButton.clicked.connect(self.toggle_theme)
        u.lat.editingFinished.connect(self.sync_marker)
        u.lon.editingFinished.connect(self.sync_marker)
        self.apply_theme()
        self.clear()
        self.timer = QTimer(u)
        self.timer.timeout.connect(self.poll)
        self.timer.start(100)

    def map_selection(self, title):
        if not title.startswith("COORDS:"):
            return
        try:
            lat, lon = map(float, title[7:].split(","))
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                self.bridge.selectLocation(lat, lon)
        except ValueError:
            pass

    def sync_marker(self):
        try:
            lat, lon = float(self.ui.lat.text()), float(self.ui.lon.text())
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                self.map.page().runJavaScript(f'if(window.updateMarker) updateMarker({lat},{lon});')
        except ValueError:
            pass

    def apply_theme(self):
        filename = 'style.qss' if self.dark else 'light.qss'
        source_style = """
        QWidget#sourceSelector { background: transparent; }
        QWidget#sourceSelector QPushButton { padding: 7px 4px; }
        QWidget#sourceSelector QPushButton:checked {
            background: #0369a1; color: white; border: 1px solid #38bdf8;
        }
        QWidget#sourceSelector QPushButton:disabled { color: #94a3b8; }
        """
        self.ui.setStyleSheet((BASE / filename).read_text(encoding='utf-8') + source_style)
        self.draw(self.response['stats']['monthly_mean'] if self.response else [None]*12)

    def toggle_theme(self):
        self.dark = not self.dark
        self.apply_theme()

    def draw(self, values):
        bg, panel, fg, accent = ('#111827','#1e293b','#e2e8f0','#38bdf8') if self.dark else ('#f1f5f9','#ffffff','#172554','#0369a1')
        self.figure.set_facecolor(bg)
        self.ax.clear()
        self.ax.set_facecolor(panel)
        self.ax.plot(MONTHS, [float('nan') if v is None else v for v in values], color=accent, marker='o', linewidth=2)
        self.ax.set_title('Monthly mean temperature', color=fg)
        self.ax.set_ylabel('Temperature (°C)', color=fg)
        self.ax.tick_params(colors=fg)
        for spine in self.ax.spines.values(): spine.set_color(fg)
        self.ax.grid(axis='y', alpha=.2)
        self.canvas.draw_idle()

    def clear(self):
        self.response = None
        for i in range(4): getattr(self.ui, f'value{i}').setText('—')
        self.ui.summaryLabel.setText('Hot days: —  |  Frost days: —  |  Available days: —')
        self.ui.details.clear()
        self.ui.jsonButton.setEnabled(False)
        self.ui.csvButton.setEnabled(False)
        self.draw([None]*12)

    def retrieve(self):
        u = self.ui
        try:
            host = u.host.text().strip()
            port = int(u.port.text())
            request = {'year':int(u.year.text()),'lat':float(u.lat.text()),'lon':float(u.lon.text()),
                       'source': 'meteostat' if u.meteostatButton.isChecked() else 'open-meteo'}
            if not host or not 1 <= port <= 65535 or not all(math.isfinite(request[k]) for k in ('lat','lon')):
                raise ValueError('Enter a valid host, port and coordinates.')
        except ValueError as e:
            QMessageBox.warning(u,'Invalid input',str(e))
            return
        self.clear()
        u.fetchButton.setEnabled(False)
        u.sourceSelector.setEnabled(False)
        u.statusLabel.setText(f"Waiting for Raspberry Pi… ({request['source']})")
        threading.Thread(target=self.worker,args=(host,port,request),daemon=True).start()

    def worker(self, host, port, request):
        try: self.results.put((True,send_request(host,port,request)))
        except Exception as e: self.results.put((False,str(e)))

    def poll(self):
        try: ok, result = self.results.get_nowait()
        except queue.Empty: return
        self.ui.fetchButton.setEnabled(True)
        self.ui.sourceSelector.setEnabled(True)
        try:
            if not ok: raise RuntimeError(result)
            self.ui.details.setPlainText(json.dumps(result,indent=2,ensure_ascii=False))
            if result.get('status') == 'error':
                self.ui.statusLabel.setText(f"{result.get('code')}: {result.get('message')}")
                self.ui.tabs.setCurrentWidget(self.ui.detailsTab)
                return
            if result.get('status') != 'ok': raise ValueError('Invalid response')
            self.display(result)
        except Exception as e:
            self.ui.statusLabel.setText(f'Error: {e}')

    def display(self, r):
        s=r['stats']; h=r['hottest_day']; c=r['coldest_day']; d=r['max_range_day']; u=self.ui
        vals=[f"{s['mean']:.2f} °C", f"{h['tavg']:.2f} °C\n{h['date']}",f"{c['tavg']:.2f} °C\n{c['date']}",f"{d['range']:.2f} °C\n{d['date']}"]
        for i,val in enumerate(vals): getattr(u,f'value{i}').setText(val)
        u.summaryLabel.setText(f"Hot days: {s['hot_days']}  |  Frost days: {s['frost_days']}  |  Available days: {s['count']}/{s['expected_days']}")
        self.draw(s['monthly_mean'])
        self.response=r
        u.statusLabel.setText(f"Success | {r['source']} | {r['year']} | {r['elapsed_ms']} ms")
        u.jsonButton.setEnabled(True); u.csvButton.setEnabled(True)
        u.tabs.setCurrentWidget(u.chartTab)

    def export_json(self):
        path,_=QFileDialog.getSaveFileName(self.ui,'Export JSON','temperature.json','JSON (*.json)')
        if path:
            try: Path(path).write_text(json.dumps(self.response,indent=2,ensure_ascii=False),encoding='utf-8')
            except OSError as e: QMessageBox.warning(self.ui,'Export failed',str(e))

    def export_csv(self):
        path,_=QFileDialog.getSaveFileName(self.ui,'Export CSV','temperature.csv','CSV (*.csv)')
        if path:
            try:
                with open(path,'w',encoding='utf-8-sig',newline='') as f:
                    w=csv.writer(f); r=self.response
                    w.writerow(['year','latitude','longitude','source','month','mean_temperature_c'])
                    for m,v in zip(MONTHS,r['stats']['monthly_mean']): w.writerow([r['year'],r['location']['lat'],r['location']['lon'],r['source'],m,v])
            except OSError as e: QMessageBox.warning(self.ui,'Export failed',str(e))

if __name__ == '__main__':
    app=QApplication([])
    app.setStyle('Fusion')
    controller=Controller()
    controller.ui.show()
    app.exec()
