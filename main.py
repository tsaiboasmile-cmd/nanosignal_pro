import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPalette, QColor
from PySide6.QtCore import Qt

from models.signal_model import SignalModel
from views.main_window import MainWindow
from controllers.main_controller import MainController

def get_dark_palette():
    """Returns a modern dark color palette for Qt widgets."""
    palette = QPalette()
    
    # Backgrounds
    palette.setColor(QPalette.Window, QColor(24, 24, 24))
    palette.setColor(QPalette.Base, QColor(18, 18, 18))
    palette.setColor(QPalette.AlternateBase, QColor(30, 30, 30))
    
    # Text and Foregrounds
    palette.setColor(QPalette.WindowText, QColor(224, 224, 224))
    palette.setColor(QPalette.Text, QColor(224, 224, 224))
    palette.setColor(QPalette.ButtonText, QColor(224, 224, 224))
    
    # Buttons and Controls
    palette.setColor(QPalette.Button, QColor(36, 36, 36))
    
    # Accents (Neon Teal accent)
    palette.setColor(QPalette.Highlight, QColor(0, 173, 181))
    palette.setColor(QPalette.HighlightedText, QColor(18, 18, 18))
    
    # Tooltips
    palette.setColor(QPalette.ToolTipBase, QColor(36, 36, 36))
    palette.setColor(QPalette.ToolTipText, QColor(224, 224, 224))
    
    # Disabled state colors
    palette.setColor(QPalette.Disabled, QPalette.WindowText, QColor(100, 100, 100))
    palette.setColor(QPalette.Disabled, QPalette.Text, QColor(100, 100, 100))
    palette.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(100, 100, 100))
    
    return palette

def main():
    # Enable high-DPI scaling
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setPalette(get_dark_palette())
    
    # Application global stylesheet tweaks
    app.setStyleSheet("""
        QToolTip { 
            color: #e0e0e0; 
            background-color: #242424; 
            border: 1px solid #444444; 
            border-radius: 4px;
        }
        QScrollBar:vertical {
            border: none;
            background: #181818;
            width: 10px;
            margin: 0px;
        }
        QScrollBar::handle:vertical {
            background: #444444;
            min-height: 20px;
            border-radius: 5px;
        }
        QScrollBar::handle:vertical:hover {
            background: #00adb5;
        }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
            height: 0px;
        }
        QScrollBar:horizontal {
            border: none;
            background: #181818;
            height: 10px;
            margin: 0px;
        }
        QScrollBar::handle:horizontal {
            background: #444444;
            min-width: 20px;
            border-radius: 5px;
        }
        QScrollBar::handle:horizontal:hover {
            background: #00adb5;
        }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
            width: 0px;
        }
    """)
    
    # Instantiate MVC layers
    model = SignalModel()
    view = MainWindow()
    controller = MainController(model, view)
    
    view.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
