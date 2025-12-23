import sys
import os
import json
import sqlite3
import math
from collections import defaultdict
from PyQt6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QWidget, QMessageBox, QTreeWidget, QTreeWidgetItem, QHeaderView, QLineEdit, QLabel, QPushButton
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineSettings
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtCore import QUrl, QObject, pyqtSlot, pyqtSignal, QFile, QIODevice, Qt
import requests
import pycountry
from geo_manager import GeoManager
import ctypes

# Esto le dice a Windows: "Soy una app única, no solo Python"
myappid = 'codigo_charlie.g_apt_monitor.v1' 
ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)

# FUNCIÓN AUXILIAR PARA RUTAS DE RECURSOS (IMPORTANTE PARA PYINSTALLER)
def resource_path(relative_path):
    """ Obtiene la ruta absoluta al recurso, funciona para dev y para PyInstaller """
    try:
        # PyInstaller crea una carpeta temporal y guarda la ruta en _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

DB_NAME = "apts.db"

class Backend(QObject):
    """
    Bridge class to communicate between Python and JavaScript
    """
    # Define Signal: Emits APT ID when clicked on Map
    apt_selected_signal = pyqtSignal(str)
    # Define Signal: Trigger Full Screen toggle
    fullscreen_signal = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.geo_manager = GeoManager()

    @pyqtSlot(result=str)
    def get_apts(self):
        # ... (Existing get_apts logic remains unchanged) ...
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("SELECT id, name, origin, lat, lon, targets, description FROM apts")
            rows = cursor.fetchall()
            
            data = []
            for row in rows:
                data.append({
                    "id": row[0],
                    "name": row[1],
                    "origin": row[2],
                    "lat": row[3],
                    "lng": row[4], # Globe.gl uses 'lng'
                    "targets": row[5],
                    "tactics": row[6] # Map description to tactics key for frontend compatibility
                })
            
            conn.close()

            # --- GEOSPATIAL DISTRIBUTION ---
            # 1. Count APTs per country to determine strategy
            country_counts = defaultdict(int)
            for apt in data:
                country_counts[apt['origin']] += 1

            # 2. Assign coordinates
            for i, apt in enumerate(data):
                country_name = apt['origin']
                count = country_counts[country_name]
                
                coords = None
                if count == 1:
                    # Single APT: Place in visual center
                    coords = self.geo_manager.get_central_point(country_name)
                    # If central point fails (e.g. valid country but bad processing), fallback to random
                    if not coords:
                        coords = self.geo_manager.get_random_point_in_country(country_name)
                else:
                    # Multiple APTs: Spread randomly
                    coords = self.geo_manager.get_random_point_in_country(country_name)
                
                if coords:
                    data[i]['lat'] = coords[0]
                    data[i]['lng'] = coords[1]
                # If None, keep original DB coords
            
            return json.dumps(data)
        except Exception as e:
            print(f"Error fetching data: {e}")
            return "[]"

    @pyqtSlot(str)
    def on_apt_clicked(self, apt_id):
        """
        Handle click event from the Globe
        """
        print(f"APT Clicked: {apt_id}")
        self.apt_selected_signal.emit(str(apt_id))

    @pyqtSlot()
    def toggle_fullscreen_js(self):
        """
        Handle Full Screen Toggle from JavaScript
        """
        self.fullscreen_signal.emit()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # Aseguramos que la ventana y la barra de tareas usen NUESTRO icono
        # Asumimos que la imagen está en la raíz junto al exe o empaquetada
        icon_path = resource_path("CODIGO_CHARLIE_PNG.png")
        self.setWindowIcon(QIcon(icon_path))
        # ... (Init code mostly same, just connecting signal at the end) ...
        self.setWindowTitle("G-APT | CODIGO CHARLIE")
        self.resize(1400, 900)
        
        # Main Layout (Horizontal for Sidebar + Map)
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # --- Sidebar (Container with Search + Tree) ---
        sidebar_widget = QWidget()
        sidebar_widget.setFixedWidth(300)
        # Apply dark background to the entire sidebar container
        sidebar_widget.setStyleSheet("background-color: #050505;")
        sidebar_layout = QVBoxLayout(sidebar_widget)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(5)



        # 1. Search Input (APTs)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search for a specific APT...")
        self.search_input.setStyleSheet("""
            QLineEdit {
                background-color: #1a1a1a;
                border: 1px solid #00ff00;
                color: #e0e0e0;
                font-family: 'Consolas', monospace;
                padding: 5px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 1px solid #00ffcc;
            }
        """)
        self.search_input.textChanged.connect(self.filter_apts)
        sidebar_layout.addWidget(self.search_input)

        # 2. Search Input (Countries)
        self.country_search_input = QLineEdit()
        self.country_search_input.setPlaceholderText("Search for a specific country...")
        self.country_search_input.setStyleSheet("""
            QLineEdit {
                background-color: #1a1a1a;
                border: 1px solid #00ff00;
                color: #e0e0e0;
                font-family: 'Consolas', monospace;
                padding: 5px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 1px solid #00ffcc;
            }
        """)
        self.country_search_input.textChanged.connect(self.filter_countries)
        sidebar_layout.addWidget(self.country_search_input)

        # 3. Tree Widget
        self.sidebar = QTreeWidget()
        self.sidebar.setHeaderLabel("APT GROUPS // TARGETS")
        self.sidebar.setStyleSheet("""
            QTreeWidget {
                background-color: #050505;
                color: #00ffcc;
                border: none;
                font-family: 'Consolas', monospace;
                font-size: 14px;
            }
            QTreeWidget::item {
                padding: 10px;
            }
            QTreeWidget::item:hover {
                background-color: #112222;
            }
            QTreeWidget::item:selected {
                background-color: #003333;
                color: #ffffff;
            }
            QHeaderView::section {
                background-color: #001111;
                color: #00ffcc;
                padding: 5px;
                border: 1px solid #00ffcc;
            }
        """)
        self.sidebar.itemClicked.connect(self.on_tree_item_clicked)
        sidebar_layout.addWidget(self.sidebar)
        
        # --- Footer Widget ---
        footer_widget = QWidget()
        footer_widget.setStyleSheet("""
            background-color: #050505;
            border-top: 1px solid #333;
        """)
        footer_layout = QHBoxLayout(footer_widget)
        footer_layout.setContentsMargins(10, 10, 10, 10)
        footer_layout.setSpacing(10)

        # 1. Logo
        logo_label = QLabel()
        logo_label.setFixedSize(40, 40)
        logo_label.setStyleSheet("border: none;")
        
        logo_path = resource_path("CODIGO_CHARLIE_PNG.png")
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path)
            if not pixmap.isNull():
                pixmap = pixmap.scaled(40, 40, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                logo_label.setPixmap(pixmap)
            else:
                 logo_label.setText("IMG")
        else:
            logo_label.setText("LOGO")
            
        footer_layout.addWidget(logo_label)

        # Right side: Text Stack (Creator + Link)
        text_container = QWidget()
        text_layout = QVBoxLayout(text_container)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(2) # Close spacing between lines

        # 2. Creator Name
        creator_label = QLabel("Creator: Carlos Alvarez Diaz")
        creator_label.setStyleSheet("color: #00ff00; font-weight: bold; border: none; font-size: 11px;")
        text_layout.addWidget(creator_label)

        # 3. LinkedIn Link
        link_label = QLabel()
        link_label.setText('<a href="https://www.linkedin.com/in/carlos-alvarez-diaz-codigo-charlie" style="color: #00ff00; text-decoration: none; font-weight: bold;">Connect on LinkedIn</a>')
        link_label.setOpenExternalLinks(True)
        link_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        link_label.setStyleSheet("border: none; color: #00ff00; font-size: 11px;") 
        text_layout.addWidget(link_label)
        
        footer_layout.addWidget(text_container)
        
        # Add Footer to Sidebar (TreeWidget should auto-expand above this)
        sidebar_layout.addWidget(footer_widget)
        
        main_layout.addWidget(sidebar_widget)

        # --- Map View ---
        # Container for map to take remaining space
        map_container = QWidget()
        map_layout = QVBoxLayout(map_container)
        map_layout.setContentsMargins(0, 0, 0, 0)
        
        # Web Engine View
        self.browser = QWebEngineView()
        
        # Security Settings for Local File Access to CDN
        settings = self.browser.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        
        # Setup Web Channel
        self.channel = QWebChannel()
        self.backend = Backend()
        # Connect Signal
        self.backend = Backend()
        # Connect Signals
        self.backend.apt_selected_signal.connect(self.select_apt_in_sidebar)
        self.backend.fullscreen_signal.connect(self.toggle_fullscreen)

        self.channel.registerObject("backend", self.backend)
        self.browser.page().setWebChannel(self.channel)
        
        # Load HTML
        file_path = resource_path("map_view.html")
        self.browser.setUrl(QUrl.fromLocalFile(file_path))
        
        map_layout.addWidget(self.browser)
        main_layout.addWidget(map_container)

        # Inject Data when page loads
        self.browser.loadFinished.connect(self.on_load_finished)

    def get_flag_icon(self, country_name):
        # Mapeo manual simple: Nombre en DB -> Código ISO
        mapping = {
            "Russia": "ru", "Russian Federation": "ru",
            "North Korea": "kp", "Democratic People's Republic of Korea": "kp",
            "China": "cn",
            "Iran": "ir", "Islamic Republic of Iran": "ir",
            "USA": "us", "United States": "us",
            "US": "us",
            "Israel": "il",
            "Vietnam": "vn",
            "India": "in",
            "Pakistan": "pk",
            "Turkey": "tr",
            "Syria": "sy",
            "Lebanon": "lb",
            "South Korea": "kr",
            "France": "fr",
            "Germany": "de",
            "Spain": "es",
            "United Kingdom": "gb",
            "Belarus": "by",
            "Ukraine": "ua"
        }

        # Normalize: Try exact match first, then case-insensitive
        code = mapping.get(country_name)
        if not code:
            lower_map = {k.lower(): v for k, v in mapping.items()}
            code = lower_map.get(country_name.lower())
        
        # Fallback: Use pycountry to find ISO code dynamically
        if not code:
            try:
                # Try by name
                country = pycountry.countries.get(name=country_name)
                if not country:
                    # Try fuzzy search
                    matches = pycountry.countries.search_fuzzy(country_name)
                    if matches:
                        country = matches[0]
                
                if country:
                    code = country.alpha_2.lower()
                    print(f"Found ISO code for '{country_name}': {code}")
            except Exception as e:
                print(f"Pycountry lookup failed for '{country_name}': {e}")
        
        if not code:
            return None

        # Ensure directory exists
        folder = resource_path(os.path.join("assets", "flags"))
        if not os.path.exists(folder):
            os.makedirs(folder)
        
        filepath = os.path.join(folder, f"{code}.png")

        # Cleanup: If file exists but is invalid (e.g. 404 text), delete it
        if os.path.exists(filepath):
            try:
                if os.path.getsize(filepath) < 100:
                    print(f"Deleting invalid flag file: {filepath}")
                    os.remove(filepath)
            except Exception as e:
                print(f"Error checking file size: {e}")

        # Download if missing
        if not os.path.exists(filepath):
            # Using flagcdn.com (w80 size is sufficient for icon)
            url = f"https://flagcdn.com/w80/{code}.png"
            try:
                print(f"Downloading flag for {country_name} from {url}")
                response = requests.get(url, timeout=5)
                if response.status_code == 200:
                    with open(filepath, "wb") as f:
                        f.write(response.content)
                else:
                    print(f"Failed to download flag: {response.status_code}")
                    return None
            except Exception as e:
                print(f"Download exception: {e}")
                return None

        return QIcon(filepath)

    def populate_sidebar(self, data_json):
        """
        Parse JSON and populate QTreeWidget grouped by Origin
        """
        data = json.loads(data_json)
        
        # Group by Origin
        origins = {}
        for apt in data:
            origin = apt['origin']
            if origin not in origins:
                origins[origin] = []
            origins[origin].append(apt)
            
        self.sidebar.clear()
        
        for origin, apts in origins.items():
            # Create Parent (Country)
            country_item = QTreeWidgetItem(self.sidebar)
            country_item.setText(0, f"[{origin.upper()}]")
            
            # Add Flag Icon
            icon = self.get_flag_icon(origin)
            if icon:
                country_item.setIcon(0, icon)
            
            # country_item.setExpanded(True) # Removed to start collapsed
            
            for apt in apts:
                # Create Child (APT)
                apt_item = QTreeWidgetItem(country_item)
                apt_item.setText(0, apt['name'])
                # Store FULL APT data (including name, origin, targets, tactics...)
                # Using setData with Qt.UserRole
                apt_item.setData(0, Qt.ItemDataRole.UserRole, apt)

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showMaximized()
        else:
            self.showFullScreen()



    def filter_apts(self, text):
        """
        Live filter for APTs in the sidebar
        """
        search_text = text.lower().strip()
        
        # UX: Clear the OTHER search bar if this one is active, to avoid conflicts
        if search_text:
            self.country_search_input.blockSignals(True)
            self.country_search_input.clear()
            self.country_search_input.blockSignals(False)

        # If search is cleared, collapse all and show all
        if not search_text:
            for i in range(self.sidebar.topLevelItemCount()):
                country_item = self.sidebar.topLevelItem(i)
                country_item.setHidden(False)
                country_item.setExpanded(False)
                for j in range(country_item.childCount()):
                    country_item.child(j).setHidden(False)
            return
        
        # Iterate over Top Level Items (Countries)
        for i in range(self.sidebar.topLevelItemCount()):
            country_item = self.sidebar.topLevelItem(i)
            country_visible_children = 0
            
            # Iterate over Children (APTs)
            for j in range(country_item.childCount()):
                apt_item = country_item.child(j)
                apt_name = apt_item.text(0).lower()
                
                if search_text in apt_name:
                    apt_item.setHidden(False)
                    country_visible_children += 1
                else:
                    apt_item.setHidden(True)
            
            # Visibility logic for Country
            if country_visible_children > 0:
                country_item.setHidden(False)
                country_item.setExpanded(True) # Auto-expand if match found
            else:
                country_item.setHidden(True)

    def filter_countries(self, text):
        """
        Live filter for COUNTRIES in the sidebar
        """
        search_text = text.lower().strip()

        # UX: Clear the OTHER search bar if this one is active
        if search_text:
            self.search_input.blockSignals(True)
            self.search_input.clear()
            self.search_input.blockSignals(False)

        # If empty, reset
        if not search_text:
            for i in range(self.sidebar.topLevelItemCount()):
                country_item = self.sidebar.topLevelItem(i)
                country_item.setHidden(False)
                country_item.setExpanded(False)
            return

        # Iterate over Top Level Items (Countries)
        for i in range(self.sidebar.topLevelItemCount()):
            country_item = self.sidebar.topLevelItem(i)
            country_name = country_item.text(0).lower()

            if search_text in country_name:
                country_item.setHidden(False)
                country_item.setExpanded(True) # Expand to show all children in that country
                # Ensure all children are visible
                for j in range(country_item.childCount()):
                    country_item.child(j).setHidden(False)
            else:
                country_item.setHidden(True)

    def select_apt_in_sidebar(self, apt_id):
        """
        Find and select the sidebar item corresponding to the clicked APT
        """
        # Ensure string comparison
        apt_id = str(apt_id)

        # Clear current selection
        self.sidebar.clearSelection()

        # Iterate all top level items
        for i in range(self.sidebar.topLevelItemCount()):
            country_item = self.sidebar.topLevelItem(i)
            # Iterate children
            for j in range(country_item.childCount()):
                apt_item = country_item.child(j)
                data = apt_item.data(0, Qt.ItemDataRole.UserRole)
                
                if data and str(data.get("id")) == apt_id:
                    # Found match
                    # 1. Expand Parent
                    country_item.setExpanded(True)
                    # 2. Select Item
                    apt_item.setSelected(True)
                    # 3. Scroll to Item
                    self.sidebar.scrollToItem(apt_item)
                    return
    
    def on_tree_item_clicked(self, item, column):
        """
        Handle Sidebar Click -> Fly To Location
        """
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if data:
            lat = data['lat']
            lng = data['lng']
            print(f"Flying to: {lat}, {lng}")
            
            # 1. Move Camera
            self.browser.page().runJavaScript(f"focusOnLocation({lat}, {lng});")
            
            # 2. Show Intel Card (Synced)
            # Pass the full data object to the JS function
            self.browser.page().runJavaScript(f"showIntelCard({json.dumps(data)});")
            
            # 3. Highlight Visuals (Green Column)
            name = data.get('name', '')
            if name:
                self.browser.page().runJavaScript(f"highlightAPT({json.dumps(name)});")

    def on_load_finished(self, ok):
        if ok:
            print("Page loaded successfully")
            apt_json = self.backend.get_apts()
            
            # Populate Sidebar
            self.populate_sidebar(apt_json)
            
            # Load Globe Data
            self.browser.page().runJavaScript(f"loadData({json.dumps(apt_json)});")
        else:
            print("Failed to load page")
    
def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MainWindow()
    window.showMaximized()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
