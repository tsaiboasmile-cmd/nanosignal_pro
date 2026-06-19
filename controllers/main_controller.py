from PySide6.QtCore import QObject, Slot
from models.signal_model import SignalModel
from views.main_window import MainWindow

class MainController(QObject):
    def __init__(self, model: SignalModel, view: MainWindow):
        super().__init__()
        self.model = model
        self.view = view
        
        # Connect View signals to Controller/Model slots
        self.view.file_selected.connect(self.load_file)
        self.view.parameter_changed.connect(self.update_model_parameters)
        
        # Connect Model signals to View updates
        self.model.data_loaded.connect(self.on_data_loaded)
        self.model.data_processed.connect(self.on_data_processed)
        self.model.error_occurred.connect(self.view.show_error)
        self.model.physics_extracted.connect(self.view.display_extracted_physics)

    @Slot(str)
    def load_file(self, filepath: str):
        """Triggers the model to load and parse a file."""
        self.view.update_status(f"Loading {filepath.split('/')[-1]}...")
        self.model.load_data(filepath)

    @Slot(dict)
    def update_model_parameters(self, params: dict):
        """Propagates UI parameter modifications to the Model."""
        self.model.update_parameters(params)

    @Slot(str)
    def on_data_loaded(self, filepath: str):
        """Handles post-loading view updates (labels, statuses)."""
        self.view.set_file_info(filepath)
        self.view.update_status(f"Loaded successfully.")

    @Slot(float)
    def on_data_processed(self, duration_sec: float):
        """Retrieves processed signals from the model and updates plots."""
        # Retrieve time and signal vectors from the Model
        raw_time = self.model.raw_time
        raw_signal = self.model.raw_signal
        
        processed_time = self.model.raw_time # Assumed same time vector
        processed_signal = self.model.processed_signal
        
        # Update view
        self.view.update_plots(raw_time, raw_signal, processed_time, processed_signal)
        self.view.update_status("Signal processed successfully.", duration_sec)
