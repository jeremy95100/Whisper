import customtkinter
import os
import sys
from transcription import Transcription

customtkinter.set_appearance_mode("Dark")  # Modes: "System" (standard), "Dark", "Light"
customtkinter.set_default_color_theme("blue")  # Themes: "blue" (standard), "green", "dark-blue"

LANGUAGE_DISPLAY = {
    "auto":       "Détection auto",
    "ar": "Arabic",
    "en": "English", "fr": "French"}

class App(customtkinter.CTk):
    def __init__(self, transcription):
        super().__init__()
        self.transcription = transcription
        self.input_dir = ""
        self.title("Whisper - Transcription")
        self.geometry(f"{3000}x{1200}") 
        self.selected_language = None

        # configure grid layout (4x4)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure((2, 5), weight=0)
        self.grid_rowconfigure((0, 1, 2), weight=1)

        
        
        # create sidebar frame with widgets
        self.sidebar_frame = customtkinter.CTkFrame(self, width=180, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, rowspan=4, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(4, weight=1)
        
        self.logo_label = customtkinter.CTkLabel(self.sidebar_frame, text="Transcription", font=customtkinter.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))
        
        self.sidebar_button_1 = customtkinter.CTkButton(self.sidebar_frame, command=self.sidebar_button_select_folder_event)
        self.sidebar_button_1.grid(row=1, column=0, padx=20, pady=10)
        
        self.sidebar_button_2 = customtkinter.CTkButton(self.sidebar_frame, command=self.sidebar_button_open_input_folder_event)
        self.sidebar_button_2.grid(row=2, column=0, padx=20, pady=10)
        
        self.timestamp_switch_var = customtkinter.StringVar(value="on")
        self.timestamp_switch = customtkinter.CTkSwitch(self.sidebar_frame, text="Timestamps", command=self.timestamp_switch_event,
                                                        variable=self.timestamp_switch_var, onvalue="on", offvalue="off")
        self.timestamp_switch.grid(row=3, column=0, padx=20, pady=10)
        
        self.clear_button = customtkinter.CTkButton(self.sidebar_frame, text="Clear", command=self.clear_textbox_event, fg_color="#c42121", hover_color="#942525")
        self.clear_button.grid(row=9, column=0, padx=20, pady=10)
        
        self.model_label = customtkinter.CTkLabel(self.sidebar_frame, text="Model:", anchor="w")
        self.model_label.grid(row=5, column=0, padx=20, pady=(10, 0))
        
        self.model_optionemenu = customtkinter.CTkOptionMenu(self.sidebar_frame, values=["small", "medium", "large-v3"], command=self.change_model_event)
        self.model_optionemenu.grid(row=6, column=0, padx=20, pady=(10, 20))
        self.model_optionemenu.set("large-v3")  # set default value
        
        self.appearance_mode_label = customtkinter.CTkLabel(self.sidebar_frame, text="Appearance Mode:", anchor="w")
        self.appearance_mode_label.grid(row=7, column=0, padx=20, pady=(10, 0))
        self.appearance_mode_optionemenu = customtkinter.CTkOptionMenu(self.sidebar_frame, values=["Light", "Dark", "System"],command=self.change_appearance_mode_event)
        self.appearance_mode_optionemenu.grid(row=8, column=0, padx=20, pady=(10, 10))

                # -------- Langue selector stable avec CTkOptionMenu --------
        self.language_label = customtkinter.CTkLabel(self.sidebar_frame, text="Langue:", anchor="w")
        self.language_label.grid(row=14, column=0, padx=20, pady=(10, 0))

        # Liste des noms d'affichage
        self.language_names = list(LANGUAGE_DISPLAY.values())
        # Mapping display_name => code
        self.language_code_lookup = {v: k for k, v in LANGUAGE_DISPLAY.items()}

        self.language_optionemenu = customtkinter.CTkOptionMenu(
            self.sidebar_frame,
            values=self.language_names,
            command=self.change_language_event
        )
        self.language_optionemenu.grid(row=15, column=0, padx=20, pady=(5, 20))
        self.language_optionemenu.set("Détection auto")  # Valeur par défaut

        # Initialisation de la langue
        self.selected_language = None
        
        # Beam Size
        self.beam_size_label = customtkinter.CTkLabel(self.sidebar_frame, text="Beam Size:", anchor="w")
        self.beam_size_label.grid(row=10, column=0, padx=20, pady=(10, 0))
        
        self.beam_size_entry = customtkinter.CTkEntry(self.sidebar_frame, placeholder_text="ex: 5 (défaut)")
        self.beam_size_entry.grid(row=11, column=0, padx=20, pady=(5, 10))
        
        # Temperature
        self.temperature_label = customtkinter.CTkLabel(self.sidebar_frame, text="Temperature:", anchor="w")
        self.temperature_label.grid(row=12, column=0, padx=20, pady=(10, 0))
        
        self.temperature_entry = customtkinter.CTkEntry(self.sidebar_frame, placeholder_text="ex: 0.0 - 1.0")
        self.temperature_entry.grid(row=13, column=0, padx=20, pady=(5, 10))

        # Start Time
        self.start_time_label = customtkinter.CTkLabel(self.sidebar_frame, text="Start Time (s):", anchor="w")
        self.start_time_label.grid(row=18, column=0, padx=20, pady=(10, 0))
        self.start_time_entry = customtkinter.CTkEntry(self.sidebar_frame, placeholder_text="ex: 0")
        self.start_time_entry.grid(row=19, column=0, padx=20, pady=(5, 10))

        # End Time
        self.end_time_label = customtkinter.CTkLabel(self.sidebar_frame, text="End Time (s):", anchor="w")
        self.end_time_label.grid(row=20, column=0, padx=20, pady=(10, 0))
        self.end_time_entry = customtkinter.CTkEntry(self.sidebar_frame, placeholder_text="ex: 60")
        self.end_time_entry.grid(row=21, column=0, padx=20, pady=(5, 10))
        
        # Condition on previous text
        self.condition_prev_text_var = customtkinter.StringVar(value="default")
        self.condition_prev_text_switch = customtkinter.CTkSwitch(
            self.sidebar_frame, 
            text="Condition on prev text",
            variable=self.condition_prev_text_var,
            onvalue="True",
            offvalue="False"
        )
        self.condition_prev_text_switch.grid(row=16, column=0, padx=20, pady=10)
        
        # Reset parameters button
        self.reset_params_button = customtkinter.CTkButton(
            self.sidebar_frame, 
            text="Reset Parameters", 
            command=self.reset_parameters_event,
            fg_color="#6b6b6b",
            hover_color="#5a5a5a"
        )
        self.reset_params_button.grid(row=17, column=0, padx=20, pady=10)


        # create textbox
        self.textbox = customtkinter.CTkTextbox(self, width=250, height=530, font=customtkinter.CTkFont(family="Consolas", size=12))
        self.textbox.grid(row=0, column=1, padx=(20), pady=(15), sticky="nsew")

        # redirect stdout to the textbox
        sys.stdout = TextRedirector(self.textbox)
        
        # default values
        self.sidebar_button_1.configure(text="Selectionner un dossier")
        self.sidebar_button_2.configure(text="Ouvrir le dossier d'entrée")
        self.appearance_mode_optionemenu.set("Dark")
        self.textbox.insert("0.0", "Logs\n\n")
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
	

    def on_closing(self):
        self.destroy()

    def change_appearance_mode_event(self, new_appearance_mode: str):
        customtkinter.set_appearance_mode(new_appearance_mode)

    def clear_textbox_event(self):
        self.textbox.delete("1.0", "end")
        
    def change_model_event(self, new_model: str):
        self.transcription = Transcription(new_model)
        
        if new_model == "small":
            print("Vous avez sélectionné le modèle 'small'. Ce modèle est le plus rapide mais le moins précis.")
        elif new_model == "medium":
            print("Vous avez sélectionné le modèle 'medium'. Ce modèle est plus lent mais plus précis que le modèle 'small'.")
        elif new_model == "large-v3":
            print("Vous avez sélectionné le modèle 'large-v3'. Ce modèle est le plus lent mais le plus précis.")

    def change_language_event(self, selected_display_name):
        code = self.language_code_lookup.get(selected_display_name)
        if code == "auto":
            self.selected_language = None
        else:
            self.selected_language = code
        print(f"Langue sélectionnée : {selected_display_name} ({code})")

    def reset_parameters_event(self):
        """Reset tous les paramètres Whisper aux valeurs par défaut."""
        self.beam_size_entry.delete(0, "end")
        self.temperature_entry.delete(0, "end")
        self.condition_prev_text_var.set("default")
        self.condition_prev_text_switch.deselect()
        
        # Reset dans l'objet transcription
        self.transcription.beam_size = None
        self.transcription.temperature = None
        self.transcription.condition_on_previous_text = None
        
        print("Paramètres Whisper réinitialisés aux valeurs par défaut.")
    
    def update_transcription_parameters(self):
        """Met à jour les paramètres de transcription à partir des champs de l'interface."""
        
        # Beam Size
        beam_size_text = self.beam_size_entry.get().strip()
        if beam_size_text:
            try:
                self.transcription.beam_size = int(beam_size_text)
                print(f"Beam size défini à : {self.transcription.beam_size}")
            except ValueError:
                print(f"Erreur : Beam size '{beam_size_text}' n'est pas un nombre entier valide. Ignoré.")
                self.transcription.beam_size = None
        else:
            self.transcription.beam_size = None
        
        # Temperature
        temperature_text = self.temperature_entry.get().strip()
        if temperature_text:
            try:
                temp_value = float(temperature_text)
                if 0.0 <= temp_value <= 1.0:
                    self.transcription.temperature = temp_value
                    print(f"Temperature définie à : {self.transcription.temperature}")
                else:
                    print(f"Erreur : Temperature '{temp_value}' doit être entre 0.0 et 1.0. Ignoré.")
                    self.transcription.temperature = None
            except ValueError:
                print(f"Erreur : Temperature '{temperature_text}' n'est pas un nombre valide. Ignoré.")
                self.transcription.temperature = None
        else:
            self.transcription.temperature = None
        
        # Condition on previous text
        condition_value = self.condition_prev_text_var.get()
        if condition_value == "True":
            self.transcription.condition_on_previous_text = True
        elif condition_value == "False":
            self.transcription.condition_on_previous_text = False
        else:
            self.transcription.condition_on_previous_text = None

        
    def sidebar_button_select_folder_event(self):
        timestamps = True if self.timestamp_switch_var.get() == "on" else False
        self.clear_textbox_event()
        self.transcription.selected_language = self.selected_language

        # Récupération des intervalles
        start_time_sec = None
        end_time_sec = None
        start_text = self.start_time_entry.get().strip()
        end_text = self.end_time_entry.get().strip()
        if start_text:
            try:
                start_time_sec = float(start_text)
            except ValueError:
                print(f"Erreur : Start Time '{start_text}' invalide. Ignoré.")
        if end_text:
            try:
                end_time_sec = float(end_text)
            except ValueError:
                print(f"Erreur : End Time '{end_text}' invalide. Ignoré.")

        self.transcription.start_transcription(self.textbox, self, timestamps, start_time_sec, end_time_sec)

    def sidebar_button_open_input_folder_event(self):
        if os.path.exists(self.input_dir):
            os.startfile(self.input_dir)
        else:
            print(f"Le dossier {self.input_dir} n'existe pas.")
        
    def timestamp_switch_event(self):
        print(f"Transcription de fichiers avec timestamps: {self.timestamp_switch_var.get()}")
    

class TextRedirector(object):
    def __init__(self, widget):
        self.widget = widget

    def write(self, str):
        self.widget.insert("end", str)
        self.widget.see("end")

    def flush(self):
        pass

if __name__ == "__main__":
    transcription = Transcription()
    app = App(transcription)
    app.mainloop()