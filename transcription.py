import os, threading, magic, time, json
from tkinter import END, filedialog
from faster_whisper import WhisperModel
import subprocess
import tempfile


MODEL_SIZE = "large-v3"  # small, medium, large-v3
DEVICE = "cuda"  # cpu, cuda
COMPUTE_TYPE = "float16"  # float16, int8_float16, int8

class Transcription:
    def __init__(self, model_size=MODEL_SIZE):
        self.model = WhisperModel(model_size, device=DEVICE, compute_type=COMPUTE_TYPE)
        # self.model.encoder.to("cuda:0")
        # self.model.encoder.to("cuda:1")
        # self.model.decoder.register_forward_pre_hook(lambda _, inputs: tuple([inputs[0].to("cuda:1"), inputs[1].to("cuda:1")] + list(inputs[2:])))
        # self.model.decoder.register_forward_hook(lambda _, inputs, outputs: outputs.to("cuda:0"))
        self.transcribed_files = 0
        self.selected_language = None 
        self.beam_size = None 
        self.temperature = None 
        self.condition_on_previous_text = None

    def get_files_from_directory(self, directory):
        """Get all audio and video files from a directory."""
        return [os.path.join(directory, f) for f in os.listdir(directory) if self.is_audio_video(os.path.join(directory, f))]

    def is_audio_video(self, file_path):
        """Check if a file is audio or video."""
        mime = magic.Magic(mime=True)        
        # print(f"mime: {mime.from_file(file_path)}")
        try:
            file_type = mime.from_file(file_path)
        except UnicodeDecodeError:
            print(f"Impossible de détecter le type de fichier pour {file_path}")
            return False
        
        valid_file_types = ['audio/', 'video/', 'application/ogg', 'application/octet-stream']
        return any(file_type.startswith(file_type_prefix) for file_type_prefix in valid_file_types)
    
    ''' BEAM_SIZE = nombre de chemin possible avant que Whisper transcrit : 
        - Langue arabe standard : conférence et autres METTRE 5 à 7 
        - Dialecte, accent régionaux... : 7 à 10 
        - Usage rapide, temp réel au détriment de la qualité : 1 à 3 

        TEMPERATURE = contrôle la randomisation dans la génération de texte. Plus elle est basse, plus le modèle est strict. Plus elle est haute, plus il est créatif / flexible, ce qui peut mener à des erreurs ou des hallucinations.
        - 0 : Quand tu veux la transcription la plus fiable possible (audio clair ou bruité). Choisis la réponse la plus probable 
        - 0.2 - 0.4 : Légère flexibilité, corrige des hésitations, donne des alternatives utiles. Quand le modèle semble rater quelques mots ou inverser les phrases.
                                                                                    
    '''
    
    def transcribe_file(self, file, text_widget, timestamps, total_files,start_time_sec=None,end_time_sec=None):
        """Transcribe a single file after converting it to 16kHz WAV format."""
        start_time = time.time()
        file = file.replace("\\", "/")

        # Crée un fichier temporaire WAV 16kHz mono
        temp_fd, wav_path = tempfile.mkstemp(suffix=".wav")
        os.close(temp_fd)

        # Conversion universelle avec ffmpeg
        convert_cmd = [
            "ffmpeg", "-y", "-i", file,
            "-ar", "16000",       # 16 kHz
            "-ac", "1",           # mono
            "-c:a", "pcm_s16le",  # format WAV standard
        ]
        

        if start_time_sec is not None:
            convert_cmd.extend(["-ss", str(start_time_sec)])
        if end_time_sec is not None:
            convert_cmd.extend(["-to", str(end_time_sec)])

        convert_cmd.append(wav_path)

        try:
            subprocess.run(convert_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print(f"Conversion en WAV réussie : {file} → {wav_path}")
        except subprocess.CalledProcessError:
            print(f"Erreur lors de la conversion de {file}.")
            return

        # Suppression des 3 premières secondes pour les fichiers "telio"
        if "telio" in os.path.normpath(file).split(os.sep):
            temp_fd2, trimmed_path = tempfile.mkstemp(suffix=".wav")
            os.close(temp_fd2)
            trim_cmd = [
                "ffmpeg", "-y", "-i", wav_path,
                "-ss", "3", "-c", "copy", trimmed_path
            ]

            try:
                subprocess.run(trim_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                file_to_transcribe = trimmed_path
                print(f"Fichier telio raccourci de 3s : {file_to_transcribe}")
            except subprocess.CalledProcessError:
                print(f"Échec du raccourcissement. Utilisation du fichier WAV brut.")
                file_to_transcribe = wav_path
        else:
            file_to_transcribe = wav_path

         # Préparation des paramètres de transcription
        transcribe_params = {
            "word_timestamps": True,
            "language": self.selected_language
        }
        
        # Ajout des paramètres optionnels s'ils sont définis
        if self.beam_size is not None:
            transcribe_params["beam_size"] = self.beam_size
            print(f"Utilisation de beam_size: {self.beam_size}")
        
        if self.temperature is not None:
            transcribe_params["temperature"] = self.temperature
            print(f"Utilisation de temperature: {self.temperature}")
            
        if self.condition_on_previous_text is not None:
            transcribe_params["condition_on_previous_text"] = self.condition_on_previous_text
            print(f"Utilisation de condition_on_previous_text: {self.condition_on_previous_text}")

        # Transcription avec les paramètres configurés
        segments, info = self.model.transcribe(file_to_transcribe, **transcribe_params)

        # Suppression des fichiers temporaires
        if os.path.exists(wav_path):
            os.remove(wav_path)
        if 'trimmed_path' in locals() and os.path.exists(trimmed_path):
            os.remove(trimmed_path)

        # Sauvegarde JSON + TXT
        json_output = {"data": []}
        formatted_text = ""
        for segment in segments:
            if segment.words is None:
                continue
            segment_dict = {
                "start": segment.start,
                "end": segment.end,
                "text": segment.text,
                "language_detected": info.language,
                "language_probability": info.language_probability,
                "words": []
            }
            for word in segment.words:
                word_dict = {
                    "start": word.start,
                    "end": word.end,
                    "word": word.word,
                }
                segment_dict["words"].append(word_dict)
            json_output["data"].append(segment_dict)

            # Format .txt
            start_ts = self.format_timestamp(segment.start)
            end_ts = self.format_timestamp(segment.end)
            formatted_text += f"[{start_ts} -> {end_ts}]  {segment.text.strip()}\n"

        with open(file + ".json", 'w', encoding='utf-8') as f:
            json.dump(json_output, f, indent=4, ensure_ascii=False)
            print(f"Sauvegarde du fichier {file}.json")

        with open(file + ".txt", 'w', encoding='utf-8') as f:
            f.write(formatted_text.strip())
            print(f"Sauvegarde du fichier {file}.txt")

        end_time = time.time()
        print(f"Transcription terminée en {self.format_time(end_time - start_time)}\n")

        self.transcribed_files += 1
        if self.transcribed_files == total_files:
            print(f"\n\nTranscription terminée pour {total_files} fichier(s).")


    def format_timestamp(self, seconds):
        """Format seconds to 00h:00m:00s"""
        hours, remainder = divmod(int(seconds), 3600)
        minutes, secs = divmod(remainder, 60)
        return f"{hours:02d}h:{minutes:02d}m:{secs:02d}s"

    def format_time(self, seconds):
        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{int(hours):02d}h:{int(minutes):02d}m:{int(seconds):02d}s"

    def transcribe_files(self, files, text_widget, timestamps, start_time_sec=None, end_time_sec=None):
        total_files = len(files)
        for file in files:
            threading.Thread(
                target=self.transcribe_file,
                args=(file, text_widget, timestamps, total_files, start_time_sec, end_time_sec)
            ).start()


    def start_transcription(self, textbox, app, timestamps, start_time_sec=None, end_time_sec=None):
        dirname = filedialog.askdirectory()
        app.input_dir = dirname
        files = self.get_files_from_directory(dirname)
        timestamps = True if app.timestamp_switch_var.get() == "on" else False
        num_files = len(files)
        textbox.insert(END, f"{num_files} fichier(s) trouvé(s) dans le dossier {dirname}\n\n")
        self.transcribe_files(files, textbox, timestamps, start_time_sec, end_time_sec)

